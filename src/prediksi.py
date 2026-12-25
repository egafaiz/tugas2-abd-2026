"""Analitik lanjutan: memprediksi jumlah penjemputan per zona per jam, 24 jam ke depan.

Alurnya dibuat hemat memori. DuckDB meringkas belasan juta perjalanan menjadi panel zona x jam dan
menghitung semua fitur lag di SQL, sehingga yang masuk ke Python hanya tabel ringkas bertipe 32-bit.

Semua fitur permintaan berumur minimal 24 jam. Artinya prediksi untuk besok pukul 18.00 hanya
memakai data sampai hari ini pukul 18.00, sama seperti kondisi saat model benar-benar dipakai.
"""

from __future__ import annotations

from datetime import date

import duckdb
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

# Libur federal AS di rentang dataset. Permintaan taksi pada hari ini berbeda dari hari kerja biasa.
HARI_LIBUR = [
    date(2024, 1, 1),
    date(2024, 1, 15),
    date(2024, 2, 19),
    date(2024, 5, 27),
    date(2024, 6, 19),
]

FITUR = [
    "zona",
    "jam",
    "hari",
    "libur",
    "lag_24",
    "lag_48",
    "lag_168",
    "lag_336",
    "rata_jam_sama_7h",
    "rata_24_jam",
]
FITUR_KATEGORI = ["zona"]

SQL_PANEL = """
WITH per_jam AS (
    SELECT pu_location_id, date_trunc('hour', pickup_ts) AS waktu, COUNT(*) AS perjalanan
    FROM trips
    GROUP BY 1, 2
),
rentang AS (
    SELECT MIN(tanggal) AS awal, MAX(tanggal) AS akhir FROM trips
),
jam_lengkap AS (
    SELECT UNNEST(generate_series(
        CAST(awal AS TIMESTAMP), CAST(akhir AS TIMESTAMP) + INTERVAL 23 HOUR, INTERVAL 1 HOUR
    )) AS waktu
    FROM rentang
),
zona_ramai AS (
    -- Dipilih dari periode latih saja, supaya data uji tidak ikut menentukan zona yang dinilai.
    SELECT pu_location_id, ROW_NUMBER() OVER (ORDER BY pu_location_id) - 1 AS zona
    FROM per_jam
    WHERE waktu < CAST($awal_uji AS DATE)
    GROUP BY 1
    HAVING SUM(perjalanan) >= $min_per_jam
        * (SELECT COUNT(*) FROM jam_lengkap WHERE waktu < CAST($awal_uji AS DATE))
),
panel AS (
    -- Jam tanpa penjemputan harus tetap ada dengan nilai 0, kalau tidak lag-nya bergeser.
    SELECT z.pu_location_id, z.zona, j.waktu, COALESCE(p.perjalanan, 0) AS perjalanan
    FROM zona_ramai z
    CROSS JOIN jam_lengkap j
    LEFT JOIN per_jam p ON p.pu_location_id = z.pu_location_id AND p.waktu = j.waktu
),
berfitur AS (
    SELECT
        pu_location_id,
        waktu,
        CAST(zona AS SMALLINT)                           AS zona,
        CAST(hour(waktu) AS TINYINT)                     AS jam,
        CAST(dayofweek(waktu) AS TINYINT)                AS hari,
        CAST(list_contains($libur, CAST(waktu AS DATE)) AS TINYINT) AS libur,
        CAST(LAG(perjalanan, 24)  OVER w AS FLOAT)       AS lag_24,
        CAST(LAG(perjalanan, 48)  OVER w AS FLOAT)       AS lag_48,
        CAST(LAG(perjalanan, 168) OVER w AS FLOAT)       AS lag_168,
        CAST(LAG(perjalanan, 336) OVER w AS FLOAT)       AS lag_336,
        CAST((LAG(perjalanan, 24) OVER w + LAG(perjalanan, 48) OVER w + LAG(perjalanan, 72) OVER w
            + LAG(perjalanan, 96) OVER w + LAG(perjalanan, 120) OVER w + LAG(perjalanan, 144) OVER w
            + LAG(perjalanan, 168) OVER w) / 7.0 AS FLOAT) AS rata_jam_sama_7h,
        CAST(AVG(perjalanan) OVER (
            PARTITION BY pu_location_id ORDER BY waktu ROWS BETWEEN 47 PRECEDING AND 24 PRECEDING
        ) AS FLOAT)                                      AS rata_24_jam,
        CAST(perjalanan AS FLOAT)                        AS perjalanan
    FROM panel
    WINDOW w AS (PARTITION BY pu_location_id ORDER BY waktu)
)
SELECT * FROM berfitur
WHERE lag_336 IS NOT NULL   -- dua minggu pertama belum punya riwayat lengkap
ORDER BY waktu, zona
"""


def buat_panel(con: duckdb.DuckDBPyConnection, awal_uji: date, min_per_jam: float = 1.0) -> pl.DataFrame:
    """Meringkas view `trips` menjadi panel zona x jam lengkap dengan fitur dan target.

    Args:
        con: Koneksi yang sudah punya view `trips`.
        awal_uji: Hari pertama data uji. Zona dipilih hanya dari data sebelum tanggal ini.
        min_per_jam: Rata-rata penjemputan per jam minimal agar sebuah zona ikut dimodelkan.
    """
    param = {"awal_uji": awal_uji, "min_per_jam": min_per_jam, "libur": HARI_LIBUR}
    return con.cursor().sql(SQL_PANEL, params=param).pl()


def bagi_waktu(panel: pl.DataFrame, batas: date) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Membagi panel menurut waktu: sebelum `batas`, dan mulai `batas`.

    Pembagian acak tidak dipakai karena model akan melihat jam-jam di sekitar data uji.
    """
    return panel.filter(pl.col("waktu") < batas), panel.filter(pl.col("waktu") >= batas)


def latih(data: pl.DataFrame, **parameter) -> HistGradientBoostingRegressor:
    """Melatih gradient boosting berbasis histogram, yang menyimpan fitur sebagai bin 8-bit."""
    model = HistGradientBoostingRegressor(
        categorical_features=[FITUR.index(k) for k in FITUR_KATEGORI],
        early_stopping=False,
        random_state=42,
        **parameter,
    )
    return model.fit(_matriks(data), data["perjalanan"].to_numpy())


def prediksi(model: HistGradientBoostingRegressor, data: pl.DataFrame) -> np.ndarray:
    """Prediksi jumlah penjemputan. Nilai negatif dibulatkan ke 0."""
    return np.clip(model.predict(_matriks(data)), 0, None)


def hitung_metrik(aktual: np.ndarray, tebakan: np.ndarray) -> dict[str, float]:
    """RMSE, MAE, WAPE (persen galat terhadap total permintaan), dan R2."""
    aktual = np.asarray(aktual, dtype=np.float64)
    galat = np.asarray(tebakan, dtype=np.float64) - aktual
    ragam = float(((aktual - aktual.mean()) ** 2).sum())
    total = float(aktual.sum())
    return {
        "rmse": float(np.sqrt((galat**2).mean())),
        "mae": float(np.abs(galat).mean()),
        "wape_persen": 100 * float(np.abs(galat).sum()) / total if total else float("nan"),
        "r2": 1 - float((galat**2).sum()) / ragam if ragam else float("nan"),
    }


def _matriks(data: pl.DataFrame) -> np.ndarray:
    return data.select(pl.col(FITUR).cast(pl.Float32)).to_numpy()
