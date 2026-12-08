"""Membersihkan data mentah TLC dengan DuckDB lalu menyimpannya sebagai Parquet berpartisi per bulan.

Input : data/raw/yellow_tripdata_*.parquet dan data/raw/taxi_zone_lookup.csv
Output: data/processed/trips/bulan=YYYY-MM/*.parquet dan data/processed/zones.parquet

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

SQL_BERSIH = """
CREATE OR REPLACE TEMP VIEW trips_bersih AS
WITH mentah AS (
    SELECT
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
FROM mentah m
LEFT JOIN zones zp ON m.pu_location_id = zp.LocationID
LEFT JOIN zones zd ON m.do_location_id = zd.LocationID
WHERE m.jarak_mil > 0 AND m.jarak_mil <= 100
  AND m.tarif > 0 AND m.tarif <= 1000
  AND m.dropoff_ts > m.pickup_ts
  AND date_diff('minute', m.pickup_ts, m.dropoff_ts) <= 360
  AND strftime(m.pickup_ts, '%Y-%m') = m.bulan_file
"""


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
    con.execute("CREATE TABLE zones AS SELECT * FROM read_csv_auto(?)", [str(file_zona)])
    # CREATE VIEW tidak menerima parameter, jadi daftar file disisipkan sebagai literal list SQL.
    daftar_file = "[" + ", ".join("'" + p.as_posix().replace("'", "''") + "'" for p in file_trip) + "]"
    con.execute(SQL_BERSIH.replace("{sumber}", daftar_file))

    jumlah_mentah = con.execute(
        "SELECT COUNT(*) FROM read_parquet(?)", [[str(p) for p in file_trip]]
    ).fetchone()[0]
    jumlah_bersih = con.execute("SELECT COUNT(*) FROM trips_bersih").fetchone()[0]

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

    dibuang = jumlah_mentah - jumlah_bersih
    print(f"Baris mentah   : {jumlah_mentah:,}")
    print(f"Baris bersih   : {jumlah_bersih:,}")
    print(f"Baris dibuang  : {dibuang:,} ({100 * dibuang / max(jumlah_mentah, 1):.2f}%)")
    print(f"Output         : {trips_dir}")
    print(f"Waktu proses   : {time.perf_counter() - mulai:.1f} detik")
    return 0


if __name__ == "__main__":
    sys.exit(main())
