"""Lapisan akses data: koneksi DuckDB ke Parquet tanpa memuatnya ke memori.

Dua sumber data yang didukung:

1. **Lokal** — hasil ``scripts/build_dataset.py`` di ``data/processed/``.
2. **HuggingFace Datasets** — set environment variable ``HF_DATASET`` (mis.
   ``USERNAME_HF/nyc-taxi-2024``). DuckDB membaca Parquet langsung lewat
   ``hf://datasets/...`` tanpa token bila dataset publik.

Contoh di Streamlit:

    @st.cache_resource
    def get_con():
        return buat_koneksi()
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
HF_DATASET_ENV = "HF_DATASET"


def dataset_tersedia(processed_dir: Path = PROCESSED_DIR) -> bool:
    """True bila hasil ``scripts/build_dataset.py`` sudah ada secara lokal."""
    return (processed_dir / "trips").is_dir() and (processed_dir / "zones.parquet").exists()


def id_dataset_hf(hf_dataset: str | None = None) -> str:
    """Mengembalikan ID dataset HuggingFace dari argumen atau environment ``HF_DATASET``."""
    nilai = hf_dataset if hf_dataset is not None else os.environ.get(HF_DATASET_ENV, "")
    return nilai.strip().strip("/")


def sumber_data(
    processed_dir: Path = PROCESSED_DIR,
    hf_dataset: str | None = None,
) -> tuple[str, str]:
    """Menentukan sumber data yang dipakai.

    Returns:
        ``("lokal", path)`` bila data hasil build ada di disk,
        ``("huggingface", dataset_id)`` bila ``HF_DATASET`` diisi,
        ``("tidak ada", "")`` bila keduanya tidak tersedia.
    """
    if dataset_tersedia(processed_dir):
        return "lokal", processed_dir.as_posix()

    dataset_id = id_dataset_hf(hf_dataset)
    if dataset_id:
        return "huggingface", dataset_id

    return "tidak ada", ""


def buat_koneksi(
    processed_dir: Path = PROCESSED_DIR,
    memory_limit: str = "800MB",
    threads: int | None = None,
    hf_dataset: str | None = None,
) -> duckdb.DuckDBPyConnection:
    """Membuat koneksi DuckDB in-process dengan view `trips` dan `zones`.

    View `trips` membaca langsung Parquet berpartisi `bulan=YYYY-MM` (hive
    partitioning), sehingga filter tanggal/bulan hanya menyentuh partisi yang
    relevan. Pada mode HuggingFace, DuckDB memakai protokol ``hf://`` sehingga
    data tidak perlu diunduh manual.

    Args:
        processed_dir: Folder hasil build lokal (berisi `trips/` dan `zones.parquet`).
        memory_limit: Batas memori DuckDB, aman untuk Streamlit Community Cloud.
        threads: Jumlah thread DuckDB (None = otomatis).
        hf_dataset: ID dataset HuggingFace; default dari environment ``HF_DATASET``.

    Raises:
        FileNotFoundError: Bila data lokal maupun ``HF_DATASET`` tidak tersedia.
    """
    jenis_sumber, lokasi = sumber_data(processed_dir, hf_dataset)

    if jenis_sumber == "tidak ada":
        raise FileNotFoundError(
            f"Dataset belum tersedia di {processed_dir} dan environment HF_DATASET kosong. "
            "Jalankan scripts/download_data.py lalu scripts/build_dataset.py, atau set "
            "HF_DATASET=USERNAME_HF/nama-dataset."
        )

    con = duckdb.connect(database=":memory:")
    con.execute(f"SET memory_limit = '{memory_limit}'")
    if threads:
        con.execute(f"SET threads = {int(threads)}")

    if jenis_sumber == "lokal":
        pola_trips = (Path(lokasi) / "trips" / "*" / "*.parquet").as_posix()
        berkas_zona = (Path(lokasi) / "zones.parquet").as_posix()
        asal = f"lokal: {lokasi}"
    else:
        basis = f"hf://datasets/{lokasi}"
        pola_trips = f"{basis}/trips/*/*.parquet"
        berkas_zona = f"{basis}/zones.parquet"
        asal = f"HuggingFace Datasets: {lokasi}"

    try:
        con.execute(
            f"CREATE VIEW trips AS SELECT * FROM read_parquet('{pola_trips}', hive_partitioning = true)"
        )
        con.execute(f"CREATE VIEW zones AS SELECT * FROM read_parquet('{berkas_zona}')")
    except Exception as exc:  # pesan lebih jelas saat jaringan/dataset bermasalah
        con.close()
        raise RuntimeError(
            f"Gagal membaca dataset dari {asal}. Periksa koneksi internet, nama dataset, "
            "dan struktur folder (trips/bulan=YYYY-MM/*.parquet + zones.parquet)."
        ) from exc

    return con
