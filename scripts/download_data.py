"""Unduh data perjalanan NYC Yellow Taxi (Parquet bulanan) dan lookup zona ke data/raw/.

Contoh:
    python scripts/download_data.py                       # 2024-01 s.d. 2024-06
    python scripts/download_data.py --start 2024-01 --end 2024-03
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

BASE_URL = "https://d37ci6vzurychx.cloudfront.net"
TRIP_URL = BASE_URL + "/trip-data/yellow_tripdata_{bulan}.parquet"
ZONE_URL = BASE_URL + "/misc/taxi_zone_lookup.csv"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def daftar_bulan(start: str, end: str) -> list[str]:
    """Menghasilkan daftar bulan 'YYYY-MM' dari start sampai end (inklusif)."""
    tahun, bulan = map(int, start.split("-"))
    tahun_akhir, bulan_akhir = map(int, end.split("-"))
    hasil = []
    while (tahun, bulan) <= (tahun_akhir, bulan_akhir):
        hasil.append(f"{tahun:04d}-{bulan:02d}")
        bulan += 1
        if bulan > 12:
            tahun, bulan = tahun + 1, 1
    return hasil


def unduh(url: str, tujuan: Path, paksa: bool = False) -> None:
    """Mengunduh satu file; dilewati bila sudah ada (kecuali --force)."""
    if tujuan.exists() and not paksa:
        print(f"[lewati] {tujuan.name} sudah ada")
        return
    print(f"[unduh ] {url}")
    sementara = tujuan.with_suffix(tujuan.suffix + ".part")
    with urllib.request.urlopen(url) as resp, open(sementara, "wb") as f:
        while blok := resp.read(1 << 20):
            f.write(blok)
    sementara.rename(tujuan)
    print(f"[selesai] {tujuan.name} ({tujuan.stat().st_size / 1e6:.1f} MB)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2024-01", help="Bulan awal YYYY-MM")
    parser.add_argument("--end", default="2024-06", help="Bulan akhir YYYY-MM")
    parser.add_argument("--force", action="store_true", help="Unduh ulang walau file sudah ada")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    unduh(ZONE_URL, RAW_DIR / "taxi_zone_lookup.csv", args.force)
    for bulan in daftar_bulan(args.start, args.end):
        unduh(TRIP_URL.format(bulan=bulan), RAW_DIR / f"yellow_tripdata_{bulan}.parquet", args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
