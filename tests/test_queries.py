"""Test untuk src/queries.py dan src/transforms.py.

Jalankan dari akar repo:
    python -m pytest -q

Test memakai tabel `trips` kecil buatan sendiri, bukan dataset asli, sehingga bisa berjalan di
GitHub Actions tanpa mengunduh data.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

import duckdb
import pytest

from src import queries as q
from src.transforms import pivot_jam_hari


@pytest.fixture
def con():
    """100 perjalanan: 15 Januari s.d. 13 Februari 2024, 3 borough, 2 metode bayar."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE trips AS
        WITH dasar AS (
            SELECT range AS i,
                   TIMESTAMP '2024-01-15 00:00:00'
                       + INTERVAL (range % 30) DAYS + INTERVAL (range % 24) HOURS AS pickup_ts
            FROM range(100)
        )
        SELECT
            pickup_ts,
            CAST(pickup_ts AS DATE)                                    AS tanggal,
            CAST(EXTRACT(hour FROM pickup_ts) AS TINYINT)              AS jam,
            CAST(EXTRACT(dow FROM pickup_ts) AS TINYINT)               AS hari,
            STRFTIME(pickup_ts, '%Y-%m')                               AS bulan,
            CAST(i % 5 AS INTEGER)                                     AS pu_location_id,
            CASE i % 5 WHEN 0 THEN 'Queens' WHEN 1 THEN 'Brooklyn' ELSE 'Manhattan' END AS pu_borough,
            'Zona ' || (i % 5)                                         AS pu_zone,
            'Manhattan'                                                AS do_borough,
            'Zona ' || (i % 3)                                         AS do_zone,
            1                                                          AS penumpang,
            CAST(i % 40 + 0.5 AS DOUBLE)                               AS jarak_mil,
            10.0                                                       AS durasi_menit,
            20.0                                                       AS tarif,
            CASE WHEN i % 4 = 0 THEN 0.0 ELSE 4.0 END                  AS tip,
            CASE WHEN i % 4 = 0 THEN 20.0 ELSE 24.0 END                AS total,
            CASE WHEN i % 4 = 0 THEN 0.0 ELSE 20.0 END                 AS tip_persen,
            2.0                                                        AS tarif_per_mil,
            CASE WHEN i % 4 = 0 THEN 'Tunai' ELSE 'Kartu Kredit' END   AS metode_bayar
        FROM dasar
    """)
    yield con
    con.close()


def test_kpi_menghitung_total_dan_tip_kartu_kredit_saja(con):
    kpi = q.query_kpi(con)
    assert kpi["total_perjalanan"] == 100
    assert kpi["total_pendapatan"] == pytest.approx(25 * 20 + 75 * 24)
    assert kpi["rata_tip_persen"] == pytest.approx(20.0)


def test_filter_tanggal_borough_dan_metode_bayar(con):
    f = q.Filter(
        tanggal_awal=date(2024, 2, 1),
        tanggal_akhir=date(2024, 2, 5),
        borough=("Manhattan",),
        metode_bayar=("Tunai",),
    )
    harapan = con.execute("""
        SELECT COUNT(*) FROM trips
        WHERE tanggal BETWEEN DATE '2024-02-01' AND DATE '2024-02-05'
          AND pu_borough = 'Manhattan' AND metode_bayar = 'Tunai'
    """).fetchall()[0][0]
    assert harapan > 0
    assert q.query_kpi(con, f)["total_perjalanan"] == harapan


def test_filter_tanpa_hasil_tidak_error(con):
    f = q.Filter(borough=("Tidak Ada",))
    kpi = q.query_kpi(con, f)
    assert kpi["total_perjalanan"] == 0
    assert kpi["total_pendapatan"] == 0
    assert q.query_tren_harian(con, f).height == 0


def test_nilai_filter_dikirim_sebagai_parameter(con):
    f = q.Filter(borough=("x') OR 1=1 --",))
    assert q.query_kpi(con, f)["total_perjalanan"] == 0


def test_tren_harian_terurut_dan_kumulatif_benar(con):
    hasil = q.query_tren_harian(con)
    assert hasil.height == 30
    assert hasil["tanggal"].is_sorted()
    assert hasil["perjalanan"].sum() == 100
    assert hasil["pendapatan_kumulatif"][-1] == pytest.approx(hasil["pendapatan"].sum())


def test_metode_bayar_total_100_persen(con):
    hasil = q.query_metode_bayar(con)
    assert hasil["persen"].sum() == pytest.approx(100.0)


def test_histogram_menggabungkan_jarak_jauh_ke_bin_terakhir(con):
    hasil = q.query_histogram_jarak(con, lebar_bin=1.0, maks=30.0)
    assert hasil["bin_mil"].max() == 30.0
    assert hasil["perjalanan"].sum() == 100


def test_pivot_jam_hari_lengkap_7x24(con):
    matriks = pivot_jam_hari(q.query_jam_hari(con))
    assert matriks.shape == (7, 25)  # kolom hari + 24 jam
    assert matriks.drop("hari").to_numpy().sum() == 100


def test_ringkasan_borough_median_dan_persen(con):
    hasil = q.query_ringkasan_borough(con)
    assert hasil["median_tarif"].to_list() == pytest.approx([20.0] * 3)
    assert hasil["persen_perjalanan"].sum() == pytest.approx(100.0)


def test_satu_koneksi_melayani_kueri_bersamaan(con):
    """Koneksi dibagi ke semua sesi Streamlit, jadi kueri paralel tidak boleh saling menolak."""

    def satu_pengunjung(_):
        q.rentang_tanggal(con)
        q.daftar_borough(con)
        return q.query_kpi(con)["total_perjalanan"]

    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(satu_pengunjung, range(100))) == [100] * 100
