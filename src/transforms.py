"""Transformasi Polars di atas hasil agregasi DuckDB (data sudah kecil, jadi cepat)."""

from __future__ import annotations

import polars as pl

NAMA_HARI = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]


def tambah_moving_average(
    df: pl.DataFrame, kolom: str = "perjalanan", window: int = 7, urut: str = "tanggal"
) -> pl.DataFrame:
    """Menambah kolom moving average `ma_{window}d_{kolom}`."""
    return df.sort(urut).with_columns(
        pl.col(kolom).rolling_mean(window_size=window).round(2).alias(f"ma_{window}d_{kolom}")
    )


def tambah_perubahan(
    df: pl.DataFrame, kolom: str = "perjalanan", lag: int = 7, urut: str = "tanggal"
) -> pl.DataFrame:
    """Menambah fitur lag dan perubahan persentase dibanding `lag` periode sebelumnya."""
    return df.sort(urut).with_columns(
        pl.col(kolom).shift(lag).alias(f"{kolom}_lag{lag}"),
        (pl.col(kolom).pct_change(n=lag) * 100).round(2).alias(f"{kolom}_ubah{lag}_persen"),
    )


def pivot_jam_hari(df: pl.DataFrame, nilai: str = "perjalanan") -> pl.DataFrame:
    """Mengubah hasil `query_jam_hari` menjadi matriks hari × jam (0–23) untuk heatmap."""
    lengkap = (
        pl.DataFrame({"hari": list(range(7))}, schema={"hari": pl.Int8})
        .join(pl.DataFrame({"jam": list(range(24))}, schema={"jam": pl.Int8}), how="cross")
        .join(df.with_columns(pl.col("hari", "jam").cast(pl.Int8)), on=["hari", "jam"], how="left")
        .with_columns(pl.col(nilai).fill_null(0))
    )
    return (
        lengkap.pivot(on="jam", index="hari", values=nilai, aggregate_function="first")
        .sort("hari")
        .with_columns(pl.col("hari").map_elements(lambda h: NAMA_HARI[h], return_dtype=pl.Utf8))
    )


def deteksi_anomali_iqr(
    df: pl.DataFrame, kolom: str = "tarif", pengali: float = 1.5, per: str | None = None
) -> pl.DataFrame:
    """Menandai pencilan dengan metode IQR, opsional dihitung per grup (mis. per borough).

    Menambah kolom `batas_bawah`, `batas_atas`, dan `is_outlier`.
    """
    over = [per] if per else None
    q1 = pl.col(kolom).quantile(0.25)
    q3 = pl.col(kolom).quantile(0.75)
    if over:
        q1, q3 = q1.over(over), q3.over(over)
    return (
        df.with_columns(q1.alias("_q1"), q3.alias("_q3"))
        .with_columns(
            (pl.col("_q1") - pengali * (pl.col("_q3") - pl.col("_q1"))).alias("batas_bawah"),
            (pl.col("_q3") + pengali * (pl.col("_q3") - pl.col("_q1"))).alias("batas_atas"),
        )
        .with_columns(
            ((pl.col(kolom) < pl.col("batas_bawah")) | (pl.col(kolom) > pl.col("batas_atas"))).alias("is_outlier")
        )
        .drop("_q1", "_q3")
    )


def ringkas_anomali(df_flag: pl.DataFrame, per: str = "pu_borough") -> pl.DataFrame:
    """Jumlah dan persentase pencilan per grup dari hasil `deteksi_anomali_iqr`."""
    return (
        df_flag.group_by(per)
        .agg(
            pl.len().alias("jumlah_sampel"),
            pl.col("is_outlier").sum().alias("jumlah_outlier"),
        )
        .with_columns((100 * pl.col("jumlah_outlier") / pl.col("jumlah_sampel")).round(2).alias("persen_outlier"))
        .sort("persen_outlier", descending=True)
    )
