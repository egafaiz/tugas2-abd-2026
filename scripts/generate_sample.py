"""Membuat data sintetis berskema sama dengan NYC Yellow Taxi untuk uji coba tanpa internet.

Hasil ditulis ke data/raw/ dengan nama file yang sama seperti data asli, sehingga
scripts/build_dataset.py bisa langsung dijalankan.

Contoh:
    python scripts/generate_sample.py --rows 1000000 --months 2024-01 2024-02
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import numpy as np
import polars as pl

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

BOROUGHS = ["Manhattan", "Queens", "Brooklyn", "Bronx", "Staten Island", "EWR"]
BOBOT_BOROUGH = [0.80, 0.12, 0.05, 0.02, 0.005, 0.005]


def buat_zona(rng: np.random.Generator) -> pl.DataFrame:
    borough = rng.choice(BOROUGHS[:5], size=263, p=[0.3, 0.27, 0.23, 0.15, 0.05])
    borough[0] = "EWR"
    return pl.DataFrame(
        {
            "LocationID": np.arange(1, 264, dtype=np.int32),
            "Borough": borough,
            "Zone": [f"Zona {i}" for i in range(1, 264)],
            "service_zone": ["Yellow Zone" if b == "Manhattan" else "Boro Zone" for b in borough],
        }
    )


def buat_bulan(rng: np.random.Generator, bulan: str, n: int, zona: pl.DataFrame) -> pl.DataFrame:
    tahun, bln = map(int, bulan.split("-"))
    awal = datetime(tahun, bln, 1)
    akhir = datetime(tahun + (bln == 12), bln % 12 + 1, 1)
    detik_bulan = int((akhir - awal).total_seconds())

    # Jam sibuk: lebih banyak perjalanan sore hari.
    hari_ke = rng.integers(0, detik_bulan // 86400, n)
    bobot_jam = np.array([2, 1, 1, 1, 1, 2, 3, 5, 6, 6, 6, 6, 6, 6, 6, 7, 7, 8, 8, 7, 6, 5, 4, 3], dtype=float)
    jam = rng.choice(24, size=n, p=bobot_jam / bobot_jam.sum())
    offset = hari_ke * 86400 + jam * 3600 + rng.integers(0, 3600, n)
    pickup = np.datetime64(awal, "us") + offset.astype("timedelta64[s]")

    jarak = np.round(rng.gamma(1.6, 2.0, n), 2)
    durasi_s = (jarak * rng.uniform(150, 420, n) + rng.integers(60, 300, n)).astype(np.int64)
    dropoff = pickup + durasi_s.astype("timedelta64[s]")
    tarif = np.round(3.0 + jarak * 2.8 + durasi_s / 60 * 0.7, 2)
    bayar = rng.choice([1, 2, 3, 4], size=n, p=[0.78, 0.18, 0.02, 0.02])
    tip = np.where(bayar == 1, np.round(tarif * rng.uniform(0.0, 0.3, n), 2), 0.0)

    # Sisipkan sedikit data kotor agar proses cleaning benar-benar teruji.
    kotor = rng.random(n) < 0.01
    jarak = np.where(kotor, 0.0, jarak)
    tarif = np.where(rng.random(n) < 0.005, -tarif, tarif)

    id_zona = zona["LocationID"].to_numpy()
    bobot = np.array([BOBOT_BOROUGH[BOROUGHS.index(b)] for b in zona["Borough"]])
    bobot = bobot / bobot.sum()
    total = np.round(tarif + tip + 0.5 + 1.0 + 2.5, 2)

    return pl.DataFrame(
        {
            "VendorID": rng.integers(1, 3, n).astype(np.int32),
            "tpep_pickup_datetime": pickup,
            "tpep_dropoff_datetime": dropoff,
            "passenger_count": rng.choice([1, 1, 1, 2, 3, 4], size=n).astype(np.int64),
            "trip_distance": jarak,
            "RatecodeID": np.ones(n, dtype=np.int64),
            "store_and_fwd_flag": np.full(n, "N"),
            "PULocationID": rng.choice(id_zona, size=n, p=bobot),
            "DOLocationID": rng.choice(id_zona, size=n, p=bobot),
            "payment_type": bayar.astype(np.int64),
            "fare_amount": tarif,
            "extra": np.full(n, 1.0),
            "mta_tax": np.full(n, 0.5),
            "tip_amount": tip,
            "tolls_amount": np.zeros(n),
            "improvement_surcharge": np.full(n, 1.0),
            "total_amount": total,
            "congestion_surcharge": np.full(n, 2.5),
            "Airport_fee": np.zeros(n),
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=1_000_000, help="Total baris untuk semua bulan")
    parser.add_argument("--months", nargs="+", default=["2024-01", "2024-02", "2024-03"])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zona = buat_zona(rng)
    zona.write_csv(RAW_DIR / "taxi_zone_lookup.csv")
    per_bulan = args.rows // len(args.months)
    for bulan in args.months:
        df = buat_bulan(rng, bulan, per_bulan, zona)
        df.write_parquet(RAW_DIR / f"yellow_tripdata_{bulan}.parquet")
        print(f"[sintetis] yellow_tripdata_{bulan}.parquet: {df.height:,} baris")


if __name__ == "__main__":
    main()
