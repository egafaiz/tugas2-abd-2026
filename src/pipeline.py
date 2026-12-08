"""Lapisan akses data: koneksi DuckDB yang membaca Parquet hasil build tanpa memuatnya ke memori.

Di Streamlit, bungkus `buat_koneksi` dengan `@st.cache_resource` agar koneksi dibuat sekali saja:

    @st.cache_resource
    def get_con():
        return buat_koneksi()
"""

from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"


def dataset_tersedia(processed_dir: Path = PROCESSED_DIR) -> bool:
    """True bila hasil scripts/build_dataset.py sudah ada."""
    return (processed_dir / "trips").is_dir() and (processed_dir / "zones.parquet").exists()


def buat_koneksi(
    processed_dir: Path = PROCESSED_DIR,
    memory_limit: str = "4GB",
    threads: int | None = None,
) -> duckdb.DuckDBPyConnection:
    """Membuat koneksi DuckDB in-process dengan view `trips` dan `zones`.

    View `trips` membaca langsung Parquet berpartisi `bulan=YYYY-MM` (hive partitioning),
    sehingga filter tanggal/bulan hanya menyentuh partisi yang relevan.

    Args:
        processed_dir: Folder hasil build (berisi `trips/` dan `zones.parquet`).
        memory_limit: Batas memori DuckDB, aman untuk HuggingFace Spaces gratis.
        threads: Jumlah thread DuckDB (None = otomatis).

    Raises:
        FileNotFoundError: Bila dataset belum dibangun.
    """
    if not dataset_tersedia(processed_dir):
        raise FileNotFoundError(
            f"Dataset belum tersedia di {processed_dir}. Jalankan scripts/download_data.py "
            "lalu scripts/build_dataset.py."
        )
    con = duckdb.connect(database=":memory:")
    con.execute(f"SET memory_limit = '{memory_limit}'")
    if threads:
        con.execute(f"SET threads = {int(threads)}")

    pola_trips = (processed_dir / "trips" / "*" / "*.parquet").as_posix()
    con.execute(
        f"CREATE VIEW trips AS SELECT * FROM read_parquet('{pola_trips}', hive_partitioning = true)"
    )
    con.execute(
        f"CREATE VIEW zones AS SELECT * FROM read_parquet('{(processed_dir / 'zones.parquet').as_posix()}')"
    )
    return con
