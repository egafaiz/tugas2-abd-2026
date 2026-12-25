"""Membersihkan data mentah TLC dengan DuckDB lalu menyimpannya sebagai Parquet berpartisi per bulan.

Input : data/raw/yellow_tripdata_*.parquet dan data/raw/taxi_zone_lookup.csv
Output: data/processed/trips/bulan=YYYY-MM/*.parquet dan data/processed/zones.parquet

Setiap baris mentah dinilai dengan aturan validasi yang sama, lalu jumlah yang dibuang dilaporkan
per alasan. Baris kembar (semua kolom sumbernya sama) disimpan satu kali saja.

Contoh:
    python scripts/build_dataset.py
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"

# Tahap 1: ambil kolom yang dipakai dan beri `alasan_buang` (NULL = lolos).
# Urutan CASE menentukan alasan yang dicatat bila satu baris melanggar beberapa aturan.
SQL_DINILAI = """
CREATE OR REPLACE TEMP VIEW trips_dinilai AS
WITH mentah AS (
    SELECT
        CAST(VendorID AS INTEGER)                AS vendor_id,
        CAST(tpep_pickup_datetime AS TIMESTAMP)  AS pickup_ts,
        CAST(tpep_dropoff_datetime AS TIMESTAMP) AS dropoff_ts,
        CAST(PULocationID AS INTEGER)            AS pu_location_id,
        CAST(DOLocationID AS INTEGER)            AS do_location_id,
        CAST(passenger_count AS SMALLINT)        AS penumpang,
        CAST(trip_distance AS DOUBLE)            AS jarak_mil,
        CAST(fare_amount AS DOUBLE)              AS tarif,
        CAST(tip_amount AS DOUBLE)               AS tip,
        CAST(total_amount AS DOUBLE)             AS total,
        CAST(payment_type AS INTEGER)            AS payment_type,
        -- bulan asal file, dipakai untuk membuang tanggal yang salah ketik
        regexp_extract(filename, '(\\d{4}-\\d{2})\\.parquet$', 1) AS bulan_file
    FROM read_parquet({sumber}, filename = true, union_by_name = true)
)
SELECT
    *,
    CASE
        WHEN pickup_ts IS NULL OR dropoff_ts IS NULL OR jarak_mil IS NULL OR tarif IS NULL
            THEN 'Nilai wajib kosong'
        WHEN strftime(pickup_ts, '%Y-%m') <> bulan_file
            THEN 'Tanggal di luar bulan file'
        WHEN tarif <= 0 OR tarif > 1000
            THEN 'Tarif tidak wajar'
        WHEN jarak_mil <= 0 OR jarak_mil > 100
            THEN 'Jarak tidak wajar'
        WHEN dropoff_ts <= pickup_ts OR date_diff('minute', pickup_ts, dropoff_ts) > 360
            THEN 'Durasi tidak wajar'
    END AS alasan_buang
FROM mentah
"""

# Tahap 2: buang duplikat. Dua baris dianggap kembar hanya bila vendor, waktu sampai detik, zona,
# jarak, penumpang, dan semua nilai uangnya sama. Kunci yang lebih longgar (vendor + waktu + zona)
# tidak dipakai karena ikut menangkap baris yang jarak atau tarifnya berbeda.
# GROUP BY dikerjakan DuckDB dan bisa meluap ke disk, jadi aman untuk data yang melebihi memori.
KOLOM_IDENTITAS = (
    "vendor_id, pickup_ts, dropoff_ts, pu_location_id, do_location_id, penumpang, "
    "jarak_mil, tarif, tip, total, payment_type"
)
SQL_UNIK = f"""
CREATE OR REPLACE TEMP VIEW trips_unik AS
SELECT {KOLOM_IDENTITAS}
FROM trips_dinilai
WHERE alasan_buang IS NULL
GROUP BY {KOLOM_IDENTITAS}
"""

# Tahap 3: gabungkan nama zona dan hitung kolom turunan.
SQL_BERSIH = """
CREATE OR REPLACE TEMP VIEW trips_bersih AS
SELECT
    m.pickup_ts,
    m.dropoff_ts,
    CAST(m.pickup_ts AS DATE)                                   AS tanggal,
    CAST(hour(m.pickup_ts) AS TINYINT)                          AS jam,
    CAST(dayofweek(m.pickup_ts) AS TINYINT)                     AS hari,
    strftime(m.pickup_ts, '%Y-%m')                              AS bulan,
    m.pu_location_id,
    COALESCE(zp.Borough, 'Unknown')                             AS pu_borough,
    COALESCE(zp.Zone, 'Unknown')                                AS pu_zone,
    m.do_location_id,
    COALESCE(zd.Borough, 'Unknown')                             AS do_borough,
    COALESCE(zd.Zone, 'Unknown')                                AS do_zone,
    m.penumpang,
    m.jarak_mil,
    ROUND(date_diff('second', m.pickup_ts, m.dropoff_ts) / 60.0, 2) AS durasi_menit,
    m.tarif,
    m.tip,
    m.total,
    ROUND(100.0 * m.tip / m.tarif, 2)                           AS tip_persen,
    ROUND(m.tarif / m.jarak_mil, 2)                             AS tarif_per_mil,
    CASE m.payment_type
        WHEN 1 THEN 'Kartu Kredit'
        WHEN 2 THEN 'Tunai'
        WHEN 3 THEN 'Tanpa Biaya'
        WHEN 4 THEN 'Sengketa'
        ELSE 'Lainnya'
    END                                                         AS metode_bayar
FROM trips_unik m
LEFT JOIN zones zp ON m.pu_location_id = zp.LocationID
LEFT JOIN zones zd ON m.do_location_id = zd.LocationID
"""


def siapkan_view(con: duckdb.DuckDBPyConnection, file_trip: list[Path], file_zona: Path) -> None:
    """Membuat tabel `zones` serta view `trips_dinilai`, `trips_unik`, dan `trips_bersih`."""
    con.execute("CREATE OR REPLACE TABLE zones AS SELECT * FROM read_csv_auto(?)", [str(file_zona)])
    # CREATE VIEW tidak menerima parameter, jadi daftar file disisipkan sebagai literal list SQL.
    daftar_file = "[" + ", ".join("'" + p.as_posix().replace("'", "''") + "'" for p in file_trip) + "]"
    con.execute(SQL_DINILAI.replace("{sumber}", daftar_file))
    con.execute(SQL_UNIK)
    con.execute(SQL_BERSIH)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--memory-limit", default="4GB", help="Batas memori DuckDB")
    args = parser.parse_args()

    file_trip = sorted(args.raw_dir.glob("yellow_tripdata_*.parquet"))
    file_zona = args.raw_dir / "taxi_zone_lookup.csv"
    if not file_trip or not file_zona.exists():
        print("Data mentah belum ada. Jalankan dulu: python scripts/download_data.py", file=sys.stderr)
        return 1

    mulai = time.perf_counter()
    con = duckdb.connect()
    con.execute(f"SET memory_limit = '{args.memory_limit}'")
    siapkan_view(con, file_trip, file_zona)

    alasan = con.execute(
        "SELECT alasan_buang, COUNT(*) FROM trips_dinilai GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    jumlah_mentah = sum(n for _, n in alasan)
    jumlah_lolos = sum(n for nama, n in alasan if nama is None)

    trips_dir = args.out_dir / "trips"
    if trips_dir.exists():
        shutil.rmtree(trips_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    con.execute(
        f"COPY (SELECT * FROM trips_bersih ORDER BY pickup_ts) TO '{trips_dir.as_posix()}' "
        "(FORMAT PARQUET, PARTITION_BY (bulan), COMPRESSION ZSTD)"
    )
    con.execute(
        f"COPY (SELECT LocationID AS location_id, Borough AS borough, Zone AS zone, "
        f"service_zone FROM zones) TO '{(args.out_dir / 'zones.parquet').as_posix()}' (FORMAT PARQUET)"
    )

    # Dihitung dari hasil yang sudah ditulis, supaya angkanya pasti sama dengan isi Parquet.
    jumlah_bersih = con.execute(
        "SELECT COUNT(*) FROM read_parquet(?)", [f"{trips_dir.as_posix()}/*/*.parquet"]
    ).fetchone()[0]
    dibuang = jumlah_mentah - jumlah_bersih
    print(f"Baris mentah   : {jumlah_mentah:,}")
    print(f"Baris bersih   : {jumlah_bersih:,}")
    print(f"Baris dibuang  : {dibuang:,} ({100 * dibuang / max(jumlah_mentah, 1):.2f}%)")
    for nama, n in alasan:
        if nama is not None:
            print(f"  - {nama:<27}: {n:,}")
    print(f"  - {'Duplikat':<27}: {jumlah_lolos - jumlah_bersih:,}")
    print(f"Output         : {trips_dir}")
    print(f"Waktu proses   : {time.perf_counter() - mulai:.1f} detik")
    return 0


if __name__ == "__main__":
    sys.exit(main())
