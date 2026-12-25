"""Kueri analitik DuckDB untuk dashboard taksi. Setiap fungsi mengembalikan Polars DataFrame ringkas.

Semua fungsi menerima `Filter` yang sama sehingga hasilnya konsisten dengan widget sidebar,
dan nilai filter dikirim sebagai parameter (bukan disambung ke string SQL).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

import duckdb
import polars as pl


@dataclass(frozen=True)
class Filter:
    """Kriteria filter dashboard. List kosong berarti 'semua'.

    `frozen=True` + tuple membuat objek ini hashable, sehingga bisa dipakai sebagai
    kunci `@st.cache_data`.
    """

    tanggal_awal: date | None = None
    tanggal_akhir: date | None = None
    borough: tuple[str, ...] = field(default_factory=tuple)
    metode_bayar: tuple[str, ...] = field(default_factory=tuple)

    def ke_sql(self) -> tuple[str, dict[str, Any]]:
        """Menghasilkan klausa WHERE dan parameter bernama untuk DuckDB."""
        kondisi, param = ["1 = 1"], {}
        if self.tanggal_awal:
            kondisi.append("tanggal >= $tgl_awal")
            # bulan ikut difilter agar DuckDB bisa melewati partisi yang tidak relevan
            kondisi.append("bulan >= $bln_awal")
            param["tgl_awal"] = self.tanggal_awal
            param["bln_awal"] = self.tanggal_awal.strftime("%Y-%m")
        if self.tanggal_akhir:
            kondisi.append("tanggal <= $tgl_akhir")
            kondisi.append("bulan <= $bln_akhir")
            param["tgl_akhir"] = self.tanggal_akhir
            param["bln_akhir"] = self.tanggal_akhir.strftime("%Y-%m")
        if self.borough:
            kondisi.append("list_contains($borough, pu_borough)")
            param["borough"] = list(self.borough)
        if self.metode_bayar:
            kondisi.append("list_contains($metode, metode_bayar)")
            param["metode"] = list(self.metode_bayar)
        return " AND ".join(kondisi), param


SEMUA = Filter()


def _ke_polars(con: duckdb.DuckDBPyConnection, sql: str, param: dict[str, Any] | None = None) -> pl.DataFrame:
    """Menjalankan SQL berparameter dan mengembalikan Polars DataFrame.

    Memakai `con.sql(..., params=...)` karena API ini tersedia di DuckDB 1.x maupun 2.x.
    Setiap kueri memakai cursor sendiri karena satu koneksi dibagi ke semua sesi Streamlit,
    dan DuckDB menolak dua kueri bersamaan pada koneksi yang sama.
    """
    return con.cursor().sql(sql, params=param or {}).pl()


# ---------------------------------------------------------------------------
# Metadata untuk widget sidebar
# ---------------------------------------------------------------------------

def rentang_tanggal(con: duckdb.DuckDBPyConnection) -> tuple[date, date]:
    """Tanggal paling awal dan paling akhir di dataset (untuk slider tanggal)."""
    return con.cursor().execute("SELECT MIN(tanggal), MAX(tanggal) FROM trips").fetchone()


def daftar_borough(con: duckdb.DuckDBPyConnection) -> list[str]:
    return [r[0] for r in con.cursor().execute("SELECT DISTINCT pu_borough FROM trips ORDER BY 1").fetchall()]


def daftar_metode_bayar(con: duckdb.DuckDBPyConnection) -> list[str]:
    return [r[0] for r in con.cursor().execute("SELECT DISTINCT metode_bayar FROM trips ORDER BY 1").fetchall()]


# ---------------------------------------------------------------------------
# KPI & ringkasan
# ---------------------------------------------------------------------------

def query_kpi(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> dict[str, float]:
    """Empat angka KPI utama + beberapa angka pendukung."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            COUNT(*)                         AS total_perjalanan,
            COALESCE(SUM(total), 0)          AS total_pendapatan,
            COALESCE(AVG(tarif), 0)          AS rata_tarif,
            COALESCE(AVG(tip_persen) FILTER (WHERE metode_bayar = 'Kartu Kredit'), 0) AS rata_tip_persen,
            COALESCE(AVG(jarak_mil), 0)      AS rata_jarak,
            COALESCE(AVG(durasi_menit), 0)   AS rata_durasi,
            COALESCE(MAX(total), 0)          AS rekor_total
        FROM trips WHERE {where}
    """
    return _ke_polars(con, sql, param).row(0, named=True)


def query_ringkasan_borough(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> pl.DataFrame:
    """Statistik per borough penjemputan, termasuk perkiraan median dan persentil 90.

    Memakai APPROX_QUANTILE karena QUANTILE_CONT menyimpan semua nilai tarif di memori,
    terlalu besar untuk batas sekitar 1 GB di Streamlit Community Cloud.
    """
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            pu_borough                                   AS borough,
            COUNT(*)                                     AS perjalanan,
            ROUND(SUM(total), 2)                         AS pendapatan,
            ROUND(AVG(tarif), 2)                         AS rata_tarif,
            ROUND(APPROX_QUANTILE(tarif, 0.5), 2)        AS median_tarif,
            ROUND(APPROX_QUANTILE(tarif, 0.9), 2)        AS p90_tarif,
            ROUND(AVG(jarak_mil), 2)                     AS rata_jarak,
            ROUND(AVG(durasi_menit), 2)                  AS rata_durasi,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS persen_perjalanan
        FROM trips WHERE {where}
        GROUP BY 1
        ORDER BY perjalanan DESC
    """
    return _ke_polars(con, sql, param)


# ---------------------------------------------------------------------------
# Temporal
# ---------------------------------------------------------------------------

def query_tren_harian(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> pl.DataFrame:
    """Jumlah perjalanan & pendapatan per hari, plus running total pendapatan (window function)."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            tanggal,
            COUNT(*)                AS perjalanan,
            ROUND(SUM(total), 2)    AS pendapatan,
            ROUND(AVG(tarif), 2)    AS rata_tarif,
            ROUND(SUM(SUM(total)) OVER (ORDER BY tanggal), 2) AS pendapatan_kumulatif
        FROM trips WHERE {where}
        GROUP BY tanggal
        ORDER BY tanggal
    """
    return _ke_polars(con, sql, param)


def query_tren_bulanan(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> pl.DataFrame:
    """Ringkasan per bulan + pertumbuhan dibanding bulan sebelumnya (LAG)."""
    where, param = f.ke_sql()
    sql = f"""
        WITH per_bulan AS (
            SELECT bulan, COUNT(*) AS perjalanan, SUM(total) AS pendapatan
            FROM trips WHERE {where}
            GROUP BY bulan
        )
        SELECT
            bulan,
            perjalanan,
            ROUND(pendapatan, 2) AS pendapatan,
            ROUND(100.0 * (perjalanan - LAG(perjalanan) OVER w) / LAG(perjalanan) OVER w, 2)
                AS pertumbuhan_perjalanan_persen
        FROM per_bulan
        WINDOW w AS (ORDER BY bulan)
        ORDER BY bulan
    """
    return _ke_polars(con, sql, param)


def query_jam_hari(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> pl.DataFrame:
    """Jumlah perjalanan per (hari, jam) dalam format panjang; pivot ke heatmap di transforms.py."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT hari, jam, COUNT(*) AS perjalanan, ROUND(AVG(durasi_menit), 2) AS rata_durasi
        FROM trips WHERE {where}
        GROUP BY hari, jam
        ORDER BY hari, jam
    """
    return _ke_polars(con, sql, param)


# ---------------------------------------------------------------------------
# Spasial / zona
# ---------------------------------------------------------------------------

def query_top_zona(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA, n: int = 10) -> pl.DataFrame:
    """Top-N zona penjemputan berdasarkan jumlah perjalanan."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            pu_location_id AS location_id,
            pu_zone        AS zona,
            pu_borough     AS borough,
            COUNT(*)       AS perjalanan,
            ROUND(SUM(total), 2) AS pendapatan,
            ROUND(AVG(tip_persen), 2) AS rata_tip_persen
        FROM trips WHERE {where}
        GROUP BY ALL
        ORDER BY perjalanan DESC
        LIMIT $n
    """
    return _ke_polars(con, sql, {**param, "n": n})


def query_top_rute(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA, n: int = 10) -> pl.DataFrame:
    """Top-N pasangan zona asal → tujuan."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            pu_zone || ' → ' || do_zone AS rute,
            pu_borough, do_borough,
            COUNT(*)                     AS perjalanan,
            ROUND(AVG(durasi_menit), 1)  AS rata_durasi,
            ROUND(AVG(tarif), 2)         AS rata_tarif
        FROM trips WHERE {where}
        GROUP BY ALL
        ORDER BY perjalanan DESC
        LIMIT $n
    """
    return _ke_polars(con, sql, {**param, "n": n})


def query_ranking_zona_bulanan(
    con: duckdb.DuckDBPyConnection, f: Filter = SEMUA, n: int = 5
) -> pl.DataFrame:
    """Top-N zona per bulan menggunakan window function RANK() + QUALIFY."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            bulan, pu_zone AS zona, COUNT(*) AS perjalanan,
            RANK() OVER (PARTITION BY bulan ORDER BY COUNT(*) DESC) AS peringkat
        FROM trips WHERE {where}
        GROUP BY bulan, pu_zone
        QUALIFY peringkat <= $n
        ORDER BY bulan, peringkat
    """
    return _ke_polars(con, sql, {**param, "n": n})


# ---------------------------------------------------------------------------
# Distribusi & data detail
# ---------------------------------------------------------------------------

def query_metode_bayar(con: duckdb.DuckDBPyConnection, f: Filter = SEMUA) -> pl.DataFrame:
    """Komposisi metode pembayaran beserta kontribusi persentase."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            metode_bayar,
            COUNT(*) AS perjalanan,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS persen,
            ROUND(AVG(tip), 2) AS rata_tip
        FROM trips WHERE {where}
        GROUP BY 1
        ORDER BY perjalanan DESC
    """
    return _ke_polars(con, sql, param)


def query_histogram_jarak(
    con: duckdb.DuckDBPyConnection, f: Filter = SEMUA, lebar_bin: float = 1.0, maks: float = 30.0
) -> pl.DataFrame:
    """Histogram jarak dihitung di DuckDB, jadi hanya ±30 baris yang dikirim ke UI."""
    where, param = f.ke_sql()
    sql = f"""
        SELECT
            FLOOR(LEAST(jarak_mil, $maks) / $lebar) * $lebar AS bin_mil,
            COUNT(*) AS perjalanan
        FROM trips WHERE {where}
        GROUP BY 1
        ORDER BY 1
    """
    return _ke_polars(con, sql, {**param, "lebar": lebar_bin, "maks": maks})


def query_sampel(
    con: duckdb.DuckDBPyConnection, f: Filter = SEMUA, n: int = 50_000, seed: int = 42
) -> pl.DataFrame:
    """Sampel acak perjalanan terfilter untuk box plot, deteksi anomali, dan tabel detail.

    Memakai reservoir sampling sehingga memori tetap kecil walau data puluhan juta baris.
    """
    where, param = f.ke_sql()
    # Sampling dilakukan SETELAH filter (subkueri), karena USING SAMPLE pada FROM
    # akan mengambil sampel sebelum WHERE dijalankan.
    sql = f"""
        SELECT * FROM (
            SELECT pickup_ts, pu_borough, pu_zone, do_borough, do_zone, penumpang,
                   jarak_mil, durasi_menit, tarif, tip, total, tip_persen, tarif_per_mil, metode_bayar
            FROM trips WHERE {where}
        ) AS terfilter
        USING SAMPLE reservoir({int(n)} ROWS) REPEATABLE ({int(seed)})
    """
    return _ke_polars(con, sql, param)
