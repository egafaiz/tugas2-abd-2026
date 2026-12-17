"""Entrypoint container Streamlit untuk uji lokal dengan Docker.

Deploy utama tugas ini memakai Streamlit Community Cloud (tanpa Docker) dan data
dibaca dari HuggingFace Datasets lewat environment variable `HF_DATASET`. Container
ini tetap disediakan sebagai bukti aplikasi bisa berjalan di mana pun.

Bila `HF_DATASET` diisi, container tidak perlu menyiapkan data lokal. Bila tidak,
dataset disiapkan otomatis saat start:

- `DATA_MODE=sample` (default): buat data sintetis lalu jalankan `build_dataset.py`.
- `DATA_MODE=full`: unduh 6 bulan data resmi NYC TLC lalu jalankan `build_dataset.py`.

Variabel lingkungan yang didukung:
    HF_DATASET=user/nama-dataset  baca langsung dari HuggingFace Datasets
    DATA_MODE=sample|full         mode penyiapan data lokal (default: sample)
    SAMPLE_ROWS=300000            jumlah baris sintetis (mode sample)
    START_MONTH=2024-01           bulan awal unduhan (mode full)
    END_MONTH=2024-06             bulan akhir unduhan (mode full)
    PORT=8501                     port Streamlit
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


def dataset_siap() -> bool:
    if os.environ.get("HF_DATASET", "").strip():
        return True
    return (PROCESSED / "trips").is_dir() and (PROCESSED / "zones.parquet").exists()


def jalankan(args: list[str]) -> None:
    print("[start_space] menjalankan:", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def siapkan_data() -> None:
    if dataset_siap():
        if os.environ.get("HF_DATASET", "").strip():
            print("[start_space] HF_DATASET diisi, data dibaca dari HuggingFace.", flush=True)
        else:
            print("[start_space] dataset lokal sudah tersedia, lewati penyiapan data.", flush=True)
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
