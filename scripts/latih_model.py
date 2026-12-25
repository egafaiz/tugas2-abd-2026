"""Melatih dan mengevaluasi model permintaan taksi per zona per jam (src/prediksi.py).

Pembagian data mengikuti urutan waktu:
    latih  : awal data s.d. sebelum --awal-validasi
    validasi: --awal-validasi s.d. sebelum --awal-uji, untuk memilih parameter
    uji    : --awal-uji s.d. akhir data, dipakai satu kali setelah parameter dipilih

Hasilnya ditulis ke data/hasil_model.json (kecil, ikut di-commit).

Contoh:
    python scripts/latih_model.py
    HF_DATASET=Fitruy/nyc-taxi-2024 python scripts/latih_model.py    # tanpa data lokal
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from itertools import product
from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.pipeline import PROCESSED_DIR, buat_koneksi  # noqa: E402
from src.prediksi import FITUR, bagi_waktu, buat_panel, hitung_metrik, latih, prediksi  # noqa: E402

KANDIDAT = [
    {"loss": loss, "max_leaf_nodes": daun, "learning_rate": 0.08, "max_iter": 300}
    for loss, daun in product(["squared_error", "poisson"], [31, 127])
]
PEMBANDING = {
    "Jam yang sama minggu lalu": "lag_168",
    "Jam yang sama kemarin": "lag_24",
    "Rata-rata jam yang sama 7 hari": "rata_jam_sama_7h",
}


def bulatkan(metrik: dict[str, float]) -> dict[str, float]:
    return {k: round(v, 4) for k, v in metrik.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--awal-validasi", type=date.fromisoformat, default=date(2024, 5, 1))
    parser.add_argument("--awal-uji", type=date.fromisoformat, default=date(2024, 6, 1))
    parser.add_argument("--min-per-jam", type=float, default=1.0)
    parser.add_argument("--memory-limit", default="800MB", help="Batas memori DuckDB")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "hasil_model.json")
    args = parser.parse_args()

    mulai = time.perf_counter()
    con = buat_koneksi(args.data_dir, memory_limit=args.memory_limit)
    jumlah_trip = con.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
    panel = buat_panel(con, args.awal_uji, args.min_per_jam)
    con.close()

    sebelum_uji, uji = bagi_waktu(panel, args.awal_uji)
    data_latih, validasi = bagi_waktu(sebelum_uji, args.awal_validasi)
    if min(data_latih.height, validasi.height, uji.height) == 0:
        print("Rentang data tidak cukup untuk latih, validasi, dan uji.", file=sys.stderr)
        return 1
    print(f"Perjalanan : {jumlah_trip:,}")
    print(f"Panel      : {panel.height:,} baris, {panel['zona'].n_unique()} zona, {panel.estimated_size('mb'):.0f} MB")
    print(f"Latih/validasi/uji: {data_latih.height:,} / {validasi.height:,} / {uji.height:,}")

    # Parameter dipilih dari data validasi. Data uji belum disentuh di tahap ini.
    hasil_validasi = []
    for parameter in KANDIDAT:
        tebakan = prediksi(latih(data_latih, **parameter), validasi)
        metrik = hitung_metrik(validasi["perjalanan"].to_numpy(), tebakan)
        hasil_validasi.append({"parameter": parameter, **bulatkan(metrik)})
        print(f"  validasi RMSE {metrik['rmse']:.3f}  {parameter}")
    terbaik = min(hasil_validasi, key=lambda h: h["rmse"])["parameter"]

    # Model akhir dilatih ulang dengan latih + validasi, lalu dinilai satu kali di data uji.
    model = latih(sebelum_uji, **terbaik)
    aktual = uji["perjalanan"].to_numpy()
    tebakan = prediksi(model, uji)
    metrik_uji = {"Gradient boosting": bulatkan(hitung_metrik(aktual, tebakan))}
    for nama, kolom in PEMBANDING.items():
        metrik_uji[nama] = bulatkan(hitung_metrik(aktual, uji[kolom].to_numpy()))

    # Pentingnya fitur: kenaikan RMSE di data uji bila satu fitur diacak.
    rng = np.random.default_rng(42)
    contoh = uji.sample(min(uji.height, 50_000), seed=42)
    target_contoh = contoh["perjalanan"].to_numpy()
    rmse_awal = hitung_metrik(target_contoh, prediksi(model, contoh))["rmse"]
    penting = {}
    for fitur in FITUR:
        acak = contoh.with_columns(pl.Series(fitur, rng.permutation(contoh[fitur].to_numpy())))
        penting[fitur] = round(hitung_metrik(target_contoh, prediksi(model, acak))["rmse"] - rmse_awal, 4)

    uji = uji.with_columns(pl.Series("prediksi", tebakan))
    harian = (
        uji.group_by(pl.col("waktu").dt.date().alias("tanggal"))
        .agg(pl.col("perjalanan", "prediksi").sum().round(0).cast(pl.Int64), pl.col("lag_168").sum().cast(pl.Int64))
        .rename({"lag_168": "minggu_lalu"})
        .sort("tanggal")
    )
    metrik_harian = {
        "Gradient boosting": bulatkan(hitung_metrik(harian["perjalanan"].to_numpy(), harian["prediksi"].to_numpy())),
        "Jam yang sama minggu lalu": bulatkan(
            hitung_metrik(harian["perjalanan"].to_numpy(), harian["minggu_lalu"].to_numpy())
        ),
    }

    hasil = {
        "target": "jumlah penjemputan per zona per jam, 24 jam ke depan",
        "jumlah_perjalanan": jumlah_trip,
        "jumlah_zona": panel["zona"].n_unique(),
        "min_penjemputan_per_jam": args.min_per_jam,
        "periode": {
            nama: {"awal": str(df["waktu"].min()), "akhir": str(df["waktu"].max()), "baris": df.height}
            for nama, df in (("latih", data_latih), ("validasi", validasi), ("uji", uji))
        },
        "validasi": hasil_validasi,
        "parameter_terpilih": terbaik,
        "metrik_uji": metrik_uji,
        "metrik_uji_total_harian": metrik_harian,
        "kenaikan_rmse_bila_fitur_diacak": dict(sorted(penting.items(), key=lambda x: -x[1])),
        "uji_harian": harian.with_columns(pl.col("tanggal").cast(pl.Utf8)).to_dicts(),
    }
    args.output.write_text(json.dumps(hasil, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\nHasil di data uji (per zona per jam)")
    for nama, m in metrik_uji.items():
        print(f"  {nama:<31} RMSE {m['rmse']:.2f}  MAE {m['mae']:.2f}  WAPE {m['wape_persen']:.1f}%  R2 {m['r2']:.3f}")
    print(f"Disimpan ke {args.output} ({time.perf_counter() - mulai:.0f} detik)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
