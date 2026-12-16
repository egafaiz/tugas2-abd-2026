"""Entrypoint container Streamlit untuk lokal (Docker) maupun HuggingFace Spaces.

Karena data besar tidak pernah di-commit ke repositori, container menyiapkan dataset
secara otomatis saat start bila `data/processed/` belum ada:

- `DATA_MODE=sample` (default): buat data sintetis lalu jalankan `build_dataset.py`.
  Cocok untuk staging dan deployment cepat.
- `DATA_MODE=full`: unduh 6 bulan data resmi NYC TLC lalu jalankan `build_dataset.py`.
  Cocok untuk production (butuh waktu unduh + build lebih lama).

Variabel lingkungan yang didukung:
    DATA_MODE=sample|full      mode penyiapan data (default: sample)
    SAMPLE_ROWS=300000         jumlah baris sintetis (mode sample)
    START_MONTH=2024-01        bulan awal unduhan (mode full)
    END_MONTH=2024-06          bulan akhir unduhan (mode full)
    PORT=8501                  port Streamlit
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


def dataset_siap() -> bool:
    return (PROCESSED / "trips").is_dir() and (PROCESSED / "zones.parquet").exists()


def jalankan(args: list[str]) -> None:
    print("[start_space] menjalankan:", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def siapkan_data() -> None:
    if dataset_siap():
        print("[start_space] dataset sudah tersedia, lewati penyiapan data.", flush=True)
        return

    mode = os.environ.get("DATA_MODE", "sample").strip().lower()
    if mode == "full":
        start = os.environ.get("START_MONTH", "2024-01")
        end = os.environ.get("END_MONTH", "2024-06")
        jalankan(["scripts/download_data.py", "--start", start, "--end", end])
    else:
        rows = os.environ.get("SAMPLE_ROWS", "300000")
        jalankan(["scripts/generate_sample.py", "--rows", rows])
    jalankan(["scripts/build_dataset.py"])


def main() -> int:
    siapkan_data()
    port = os.environ.get("PORT", "8501")
    cmd = [
        "-m",
        "streamlit",
        "run",
        "app.py",
        f"--server.port={port}",
        "--server.address=0.0.0.0",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ]
    print(f"[start_space] menjalankan Streamlit di port {port}", flush=True)
    return subprocess.call([sys.executable, *cmd], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
