"""Test aturan validasi dan penanganan duplikat di scripts/build_dataset.py."""

from collections import Counter
from datetime import datetime

import duckdb
import polars as pl
import pytest

from scripts.build_dataset import siapkan_view

NORMAL = {
    "VendorID": 2,
    "tpep_pickup_datetime": datetime(2024, 1, 10, 8, 0, 0),
    "tpep_dropoff_datetime": datetime(2024, 1, 10, 8, 15, 0),
    "passenger_count": 1,
    "trip_distance": 2.5,
    "PULocationID": 1,
    "DOLocationID": 2,
    "payment_type": 1,
    "fare_amount": 15.0,
    "tip_amount": 3.0,
    "total_amount": 22.0,
}


@pytest.fixture
def bangun(tmp_path):
    """Mengembalikan fungsi yang menulis baris mentah lalu menyiapkan view pembersihan."""

    def _bangun(*perubahan):
        zona = tmp_path / "taxi_zone_lookup.csv"
        zona.write_text(
            "LocationID,Borough,Zone,service_zone\n1,Queens,JFK Airport,Airports\n2,Manhattan,Midtown,Yellow Zone\n"
        )
        berkas = tmp_path / "yellow_tripdata_2024-01.parquet"
        pl.DataFrame([{**NORMAL, **p} for p in perubahan], infer_schema_length=None).write_parquet(berkas)
        con = duckdb.connect()
        siapkan_view(con, [berkas], zona)
        return con

    return _bangun


def jumlah_bersih(con):
    return con.execute("SELECT COUNT(*) FROM trips_bersih").fetchone()[0]


def test_baris_kembar_disimpan_satu_kali(bangun):
    con = bangun({}, {}, {}, {"PULocationID": 2})
    assert jumlah_bersih(con) == 2


def test_baris_kembar_dengan_penumpang_kosong_tetap_terdeteksi(bangun):
    """NULL = NULL tidak bernilai benar di SQL, jadi kasus ini mudah terlewat."""
    con = bangun({"passenger_count": 1}, {"passenger_count": None}, {"passenger_count": None})
    assert jumlah_bersih(con) == 2


@pytest.mark.parametrize("beda", [{"trip_distance": 2.6}, {"tip_amount": 4.0}, {"VendorID": 1}])
def test_perjalanan_mirip_tidak_dianggap_duplikat(bangun, beda):
    assert jumlah_bersih(bangun({}, beda)) == 2


def test_setiap_pelanggaran_dicatat_dengan_alasannya(bangun):
    con = bangun(
        {},
        {"trip_distance": 0.0},
        {"trip_distance": None},
        {"fare_amount": -15.0},
        {"tpep_dropoff_datetime": NORMAL["tpep_pickup_datetime"]},
        {
            "tpep_pickup_datetime": datetime(2009, 1, 1, 8, 0),
            "tpep_dropoff_datetime": datetime(2009, 1, 1, 8, 15),
        },
    )
    alasan = Counter(r[0] for r in con.execute("SELECT alasan_buang FROM trips_dinilai").fetchall())
    assert alasan == {
        None: 1,
        "Jarak tidak wajar": 1,
        "Nilai wajib kosong": 1,
        "Tarif tidak wajar": 1,
        "Durasi tidak wajar": 1,
        "Tanggal di luar bulan file": 1,
    }
    assert jumlah_bersih(con) == 1


def test_zona_tidak_dikenal_tidak_menghilangkan_perjalanan(bangun):
    con = bangun({}, {"PULocationID": 999})
    hasil = con.execute("SELECT pu_borough FROM trips_bersih ORDER BY pu_location_id").fetchall()
    assert hasil == [("Queens",), ("Unknown",)]
