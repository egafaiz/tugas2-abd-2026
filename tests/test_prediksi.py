"""Test src/prediksi.py dengan data buatan 6 minggu yang polanya diketahui."""

from datetime import date, datetime, timedelta

import duckdb
import numpy as np
import polars as pl
import pytest

from src.prediksi import FITUR, bagi_waktu, buat_panel, hitung_metrik, latih, prediksi

AWAL_UJI = date(2024, 2, 5)


@pytest.fixture(scope="module")
def con():
    """Zona 10 dan 20 ramai, zona 30 hanya punya satu perjalanan. Pukul 03.00 selalu kosong."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE trips AS
        WITH jam AS (
            SELECT TIMESTAMP '2024-01-01' + to_hours(CAST(range AS INTEGER)) AS waktu FROM range(24 * 42)
        ),
        banyak AS (
            SELECT z.id, waktu,
                   CASE WHEN hour(waktu) = 3 THEN 0
                        ELSE z.dasar + hour(waktu) + (hash(waktu, z.id) % 4)::INTEGER END AS n
            FROM jam, (VALUES (10, 5), (20, 15)) z(id, dasar)
        )
        SELECT id AS pu_location_id, waktu AS pickup_ts, CAST(waktu AS DATE) AS tanggal
        FROM banyak, range(100) r WHERE r.range < n
        UNION ALL
        SELECT 30, TIMESTAMP '2024-01-03 10:00:00', DATE '2024-01-03'
    """)
    yield con
    con.close()


@pytest.fixture(scope="module")
def panel(con):
    return buat_panel(con, AWAL_UJI)


def test_panel_lengkap_dan_jam_kosong_bernilai_nol(panel):
    # Dua zona x 28 hari (42 hari dikurangi 14 hari pertama untuk riwayat) x 24 jam.
    assert panel.height == 2 * 28 * 24
    assert panel.filter(pl.col("jam") == 3)["perjalanan"].sum() == 0
    assert 30 not in panel["pu_location_id"].to_list()


def test_fitur_lag_sama_dengan_permintaan_di_jam_asalnya(con, panel):
    baris = panel.filter((pl.col("pu_location_id") == 20) & (pl.col("waktu") == datetime(2024, 2, 6, 18))).row(
        0, named=True
    )

    def permintaan(jam_lalu):
        waktu = baris["waktu"] - timedelta(hours=jam_lalu)
        return con.execute(
            "SELECT COUNT(*) FROM trips WHERE pu_location_id = 20 AND date_trunc('hour', pickup_ts) = ?", [waktu]
        ).fetchone()[0]

    for jam_lalu in (24, 48, 168, 336):
        assert baris[f"lag_{jam_lalu}"] == permintaan(jam_lalu)
    assert baris["rata_24_jam"] == pytest.approx(np.mean([permintaan(j) for j in range(24, 48)]))


def test_fitur_tidak_membocorkan_24_jam_terakhir(con, panel):
    """Mengubah permintaan pada satu hari tidak boleh mengubah fitur pada hari itu."""
    salinan = duckdb.connect()
    salinan.register("asal", con.cursor().sql("SELECT * FROM trips").pl())
    salinan.execute("CREATE TABLE trips AS SELECT * FROM asal")
    salinan.execute("""
        INSERT INTO trips SELECT 10, TIMESTAMP '2024-02-11 12:00:00', DATE '2024-02-11' FROM range(500)
    """)
    baru = buat_panel(salinan, AWAL_UJI)
    salinan.close()
    assert baru["perjalanan"].sum() == panel["perjalanan"].sum() + 500
    assert baru.select(FITUR).equals(panel.select(FITUR))


def test_pembagian_mengikuti_waktu(panel):
    latihan, uji = bagi_waktu(panel, AWAL_UJI)
    assert latihan.height + uji.height == panel.height
    assert latihan["waktu"].max() < datetime(2024, 2, 5) <= uji["waktu"].min()


def test_model_mengalahkan_tebakan_rata_rata_dan_tidak_negatif(panel):
    latihan, uji = bagi_waktu(panel, AWAL_UJI)
    tebakan = prediksi(latih(latihan, max_iter=50), uji)
    aktual = uji["perjalanan"].to_numpy()
    rata = np.full(len(aktual), latihan["perjalanan"].mean())
    assert tebakan.min() >= 0
    assert hitung_metrik(aktual, tebakan)["rmse"] < 0.5 * hitung_metrik(aktual, rata)["rmse"]


def test_hitung_metrik():
    m = hitung_metrik(np.array([10.0, 20.0, 30.0]), np.array([13.0, 20.0, 26.0]))
    assert m["rmse"] == pytest.approx((25 / 3) ** 0.5)
    assert m["mae"] == pytest.approx(7 / 3)
    assert m["wape_persen"] == pytest.approx(100 * 7 / 60)
    assert m["r2"] == pytest.approx(1 - 25 / 200)
