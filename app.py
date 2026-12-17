"""Dashboard analitik interaktif NYC Yellow Taxi 2024 (Tugas 2 Analisis Big Data).

Arsitektur:
- DuckDB membaca Parquet berpartisi lewat `src.pipeline` (tanpa memuat data mentah ke memori).
- Kueri agregasi ada di `src.queries`, transformasi Polars di `src.transforms`.
- Semua kueri dibungkus `@st.cache_data` dengan `Filter` hashable sebagai kunci cache.

Menjalankan:
    streamlit run app.py
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline import HF_DATASET_ENV, buat_koneksi, sumber_data
from src.queries import (
    Filter,
    daftar_borough,
    daftar_metode_bayar,
    query_histogram_jarak,
    query_jam_hari,
    query_kpi,
    query_metode_bayar,
    query_ranking_zona_bulanan,
    query_ringkasan_borough,
    query_sampel,
    query_top_rute,
    query_top_zona,
    query_tren_bulanan,
    query_tren_harian,
    rentang_tanggal,
)
from src.transforms import (
    deteksi_anomali_iqr,
    pivot_jam_hari,
    ringkas_anomali,
    tambah_moving_average,
)

st.set_page_config(
    page_title="Dashboard NYC Yellow Taxi 2024",
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Caching: koneksi sekali, kueri ringkas di-cache per kombinasi Filter
# ---------------------------------------------------------------------------


@st.cache_resource
def get_con():
    """Koneksi DuckDB in-process (dibuat sekali untuk semua sesi)."""
    return buat_koneksi()


@st.cache_data(show_spinner=False)
def ambil_metadata() -> tuple[tuple[date, date], list[str], list[str]]:
    con = get_con()
    return rentang_tanggal(con), daftar_borough(con), daftar_metode_bayar(con)


@st.cache_data(show_spinner=False)
def ambil_kpi(f: Filter) -> dict:
    return query_kpi(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_tren_harian(f: Filter):
    return query_tren_harian(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_tren_bulanan(f: Filter):
    return query_tren_bulanan(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_jam_hari(f: Filter):
    return query_jam_hari(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_top_zona(f: Filter, n: int):
    return query_top_zona(get_con(), f, n)


@st.cache_data(show_spinner=False)
def ambil_top_rute(f: Filter, n: int):
    return query_top_rute(get_con(), f, n)


@st.cache_data(show_spinner=False)
def ambil_ranking_zona(f: Filter, n: int):
    return query_ranking_zona_bulanan(get_con(), f, n)


@st.cache_data(show_spinner=False)
def ambil_ringkasan_borough(f: Filter):
    return query_ringkasan_borough(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_metode_bayar(f: Filter):
    return query_metode_bayar(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_histogram(f: Filter):
    return query_histogram_jarak(get_con(), f)


@st.cache_data(show_spinner=False)
def ambil_sampel(f: Filter, n: int = 50_000):
    return query_sampel(get_con(), f, n=n)


# ---------------------------------------------------------------------------
# Utilitas format
# ---------------------------------------------------------------------------


def usd(nilai: float, desimal: int = 0) -> str:
    return f"${nilai:,.{desimal}f}"


def angka(nilai: float) -> str:
    return f"{nilai:,.0f}"


# ---------------------------------------------------------------------------
# Header & pemeriksaan dataset
# ---------------------------------------------------------------------------

st.title("🚕 Dashboard Analitik NYC Yellow Taxi 2024")
st.markdown(
    "Produk Data Interaktif — Tugas 2 Analisis Big Data · "
    "Sumber: NYC TLC Trip Record Data (Januari–Juni 2024)"
)

# Di Streamlit Community Cloud, konfigurasi non-rahasia bisa disimpan di Secrets.
try:
    hf_dari_secrets = str(st.secrets.get(HF_DATASET_ENV, "") or "").strip()
except Exception:
    hf_dari_secrets = ""
if hf_dari_secrets and not os.environ.get(HF_DATASET_ENV):
    os.environ[HF_DATASET_ENV] = hf_dari_secrets

jenis_sumber, lokasi_sumber = sumber_data()

if jenis_sumber == "tidak ada":
    st.error(
        "Dataset belum tersedia. Pilih salah satu sumber: bangun data lokal di "
        "`data/processed/`, atau set `HF_DATASET=USERNAME_HF/nama-dataset` "
        "(environment variable / Secrets Streamlit) untuk membaca dari HuggingFace Datasets."
    )
    st.code(
        "# Opsi A — data asli lokal (butuh internet)\n"
        "python scripts/download_data.py\n"
        "python scripts/build_dataset.py",
        language="bash",
    )
    st.code(
        "# Opsi B — data sintetis untuk uji coba offline\n"
        "python scripts/generate_sample.py --rows 1000000\n"
        "python scripts/build_dataset.py",
        language="bash",
    )
    st.code(
        "# Opsi C — baca dataset dari HuggingFace Datasets\n"
        "$env:HF_DATASET = \"USERNAME_HF/nama-dataset\"   # PowerShell\n"
        "streamlit run app.py",
        language="powershell",
    )
    st.stop()

try:
    (tgl_min, tgl_max), semua_borough, semua_metode = ambil_metadata()
except Exception as exc:  # dataset ada tetapi rusak/kosong
    st.error(f"Gagal membaca metadata dataset: {exc}")
    st.stop()

if tgl_min is None or tgl_max is None:
    st.warning("Dataset `trips` kosong. Jalankan ulang `scripts/build_dataset.py`.")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar filter
# ---------------------------------------------------------------------------

st.sidebar.header("🔍 Filter Analisis")

rentang = st.sidebar.date_input(
    "Rentang tanggal penjemputan",
    value=(tgl_min, tgl_max),
    min_value=tgl_min,
    max_value=tgl_max,
)
if isinstance(rentang, (tuple, list)):
    tgl_awal = rentang[0]
    tgl_akhir = rentang[-1] if len(rentang) > 1 else rentang[0]
else:
    tgl_awal = tgl_akhir = rentang

borough_terpilih = st.sidebar.multiselect(
    "Borough penjemputan",
    options=semua_borough,
    default=semua_borough,
)

metode_terpilih = st.sidebar.multiselect(
    "Metode pembayaran",
    options=semua_metode,
    default=semua_metode,
)

if not borough_terpilih or not metode_terpilih:
    st.sidebar.warning("Pilih minimal satu borough dan satu metode pembayaran.")
    st.info("Filter kosong — pilih minimal satu borough dan metode pembayaran di sidebar.")
    st.stop()

filter_aktif = Filter(
    tanggal_awal=tgl_awal,
    tanggal_akhir=tgl_akhir,
    borough=tuple(borough_terpilih),
    metode_bayar=tuple(metode_terpilih),
)

st.sidebar.divider()
if jenis_sumber == "huggingface":
    label_sumber = f"HuggingFace Datasets · `{lokasi_sumber}`"
else:
    label_sumber = "Parquet lokal `data/processed/`"
st.sidebar.caption(
    f"Sumber data: {label_sumber}\n\n"
    f"Periode data: {tgl_min:%d %b %Y} – {tgl_max:%d %b %Y}\n\n"
    "DuckDB membaca Parquet berpartisi per bulan; hanya hasil agregasi "
    "yang dikirim ke Streamlit."
)

# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------

with st.spinner("Menghitung KPI..."):
    kpi = ambil_kpi(filter_aktif)

total_perjalanan = kpi.get("total_perjalanan", 0) or 0
total_pendapatan = kpi.get("total_pendapatan", 0.0) or 0.0
rata_tarif = kpi.get("rata_tarif", 0.0) or 0.0
rata_tip_persen = kpi.get("rata_tip_persen", 0.0) or 0.0
rata_jarak = kpi.get("rata_jarak", 0.0) or 0.0
rata_durasi = kpi.get("rata_durasi", 0.0) or 0.0
rekor_total = kpi.get("rekor_total", 0.0) or 0.0

kolom_kpi = st.columns(4)
kolom_kpi[0].metric("Total Perjalanan", angka(total_perjalanan))
kolom_kpi[1].metric("Total Pendapatan", usd(total_pendapatan))
kolom_kpi[2].metric("Rata-rata Tarif", usd(rata_tarif, 2))
kolom_kpi[3].metric("Rata-rata Tip (Kartu Kredit)", f"{rata_tip_persen:.1f}%")

st.caption(
    f"Rata-rata jarak {rata_jarak:.2f} mil · Rata-rata durasi {rata_durasi:.1f} menit · "
    f"Transaksi tertinggi {usd(rekor_total, 2)}"
)

if total_perjalanan == 0:
    st.warning("Tidak ada perjalanan yang cocok dengan kombinasi filter terpilih.")
    st.stop()

# ---------------------------------------------------------------------------
# Tab utama
# ---------------------------------------------------------------------------

tab_tren, tab_distribusi, tab_zona, tab_tabel = st.tabs(
    [
        "📈 Tren Temporal",
        "📊 Distribusi & Anomali",
        "🗺️ Wilayah & Zona",
        "📋 Tabel Data Detail",
    ]
)

# ============================ Tab 1: Tren ==================================

with tab_tren:
    st.subheader("Tren Harian Perjalanan & Pendapatan")

    with st.spinner("Menyiapkan tren harian..."):
        df_tren = ambil_tren_harian(filter_aktif)
        df_tren = tambah_moving_average(df_tren, kolom="perjalanan", window=7)
        df_tren = tambah_moving_average(df_tren, kolom="pendapatan", window=7)
        pdf_tren = df_tren.to_pandas()

    fig_tren = make_subplots(specs=[[{"secondary_y": True}]])
    fig_tren.add_trace(
        go.Bar(
            x=pdf_tren["tanggal"],
            y=pdf_tren["perjalanan"],
            name="Perjalanan harian",
            marker_color="#bfdbfe",
        ),
        secondary_y=False,
    )
    fig_tren.add_trace(
        go.Scatter(
            x=pdf_tren["tanggal"],
            y=pdf_tren["ma_7d_perjalanan"],
            mode="lines",
            name="MA 7 hari (perjalanan)",
            line=dict(color="#1d4ed8", width=2.5),
        ),
        secondary_y=False,
    )
    fig_tren.add_trace(
        go.Scatter(
            x=pdf_tren["tanggal"],
            y=pdf_tren["pendapatan"],
            mode="lines",
            name="Pendapatan harian",
            line=dict(color="#f59e0b", width=1),
        ),
        secondary_y=True,
    )
    fig_tren.add_trace(
        go.Scatter(
            x=pdf_tren["tanggal"],
            y=pdf_tren["ma_7d_pendapatan"],
            mode="lines",
            name="MA 7 hari (pendapatan)",
            line=dict(color="#b45309", width=2.5, dash="dot"),
        ),
        secondary_y=True,
    )
    fig_tren.update_layout(
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(t=60, b=40),
    )
    fig_tren.update_yaxes(title_text="Jumlah perjalanan", secondary_y=False)
    fig_tren.update_yaxes(title_text="Pendapatan (USD)", secondary_y=True)
    fig_tren.update_xaxes(rangeslider=dict(visible=True))
    st.plotly_chart(fig_tren, use_container_width=True)

    with st.expander("Lihat tabel tren harian (10 hari terakhir)"):
        st.dataframe(
            pdf_tren[
                [
                    "tanggal",
                    "perjalanan",
                    "pendapatan",
                    "rata_tarif",
                    "pendapatan_kumulatif",
                    "ma_7d_perjalanan",
                    "ma_7d_pendapatan",
                ]
            ].tail(10),
            use_container_width=True,
            hide_index=True,
        )

    st.divider()
    st.subheader("Pertumbuhan Bulanan")
    df_bulanan = ambil_tren_bulanan(filter_aktif)
    if df_bulanan.height > 0:
        pdf_bulanan = df_bulanan.to_pandas()
        fig_bulanan = make_subplots(specs=[[{"secondary_y": True}]])
        fig_bulanan.add_trace(
            go.Bar(
                x=pdf_bulanan["bulan"],
                y=pdf_bulanan["perjalanan"],
                name="Perjalanan",
                marker_color="#93c5fd",
            ),
            secondary_y=False,
        )
        fig_bulanan.add_trace(
            go.Scatter(
                x=pdf_bulanan["bulan"],
                y=pdf_bulanan["pertumbuhan_perjalanan_persen"],
                mode="lines+markers+text",
                text=[f"{v:.1f}%" if v == v else "—" for v in pdf_bulanan["pertumbuhan_perjalanan_persen"]],
                textposition="top center",
                name="Pertumbuhan (%)",
                line=dict(color="#dc2626", width=2),
            ),
            secondary_y=True,
        )
        fig_bulanan.update_layout(
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            margin=dict(t=60, b=40),
        )
        fig_bulanan.update_yaxes(title_text="Jumlah perjalanan", secondary_y=False)
        fig_bulanan.update_yaxes(title_text="Pertumbuhan (%)", secondary_y=True)
        st.plotly_chart(fig_bulanan, use_container_width=True)
        with st.expander("Lihat tabel ringkasan bulanan"):
            st.dataframe(pdf_bulanan, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Heatmap Jam × Hari")
    with st.spinner("Menyiapkan heatmap..."):
        df_jam = ambil_jam_hari(filter_aktif)
        matriks = pivot_jam_hari(df_jam, nilai="perjalanan")
        pdf_heat = matriks.to_pandas().set_index("hari")
        # Kolom hasil pivot adalah jam (0–23); urutkan numerik.
        pdf_heat = pdf_heat.reindex(sorted(pdf_heat.columns, key=lambda c: int(c)), axis=1)

    fig_heat = go.Figure(
        data=go.Heatmap(
            z=pdf_heat.values,
            x=[int(c) for c in pdf_heat.columns],
            y=pdf_heat.index.tolist(),
            colorscale="Blues",
            colorbar=dict(title="Perjalanan"),
            hovertemplate="Hari: %{y}<br>Jam: %{x}:00<br>Perjalanan: %{z:,}<extra></extra>",
        )
    )
    fig_heat.update_layout(
        template="plotly_white",
        xaxis_title="Jam penjemputan (0–23)",
        yaxis_title="Hari",
        title="Jumlah perjalanan per hari dan jam",
        margin=dict(t=60, b=40),
    )
    st.plotly_chart(fig_heat, use_container_width=True)

# ======================= Tab 2: Distribusi & Anomali =======================

with tab_distribusi:
    st.subheader("Histogram Jarak Tempuh")
    df_hist = ambil_histogram(filter_aktif)
    if df_hist.height > 0:
        pdf_hist = df_hist.to_pandas()
        fig_hist = px.bar(
            pdf_hist,
            x="bin_mil",
            y="perjalanan",
            labels={"bin_mil": "Jarak (mil)", "perjalanan": "Jumlah perjalanan"},
            template="plotly_white",
        )
        fig_hist.update_layout(bargap=0.05, margin=dict(t=30, b=40))
        st.plotly_chart(fig_hist, use_container_width=True)
        st.caption("Perjalanan dengan jarak di atas 30 mil digabung ke bin terakhir.")
    else:
        st.info("Tidak ada data jarak untuk filter ini.")

    st.divider()
    st.subheader("Distribusi Tarif / Durasi per Borough (sampel 50.000 perjalanan)")
    with st.spinner("Mengambil sampel perjalanan..."):
        df_sampel = ambil_sampel(filter_aktif, 50_000)

    if df_sampel.height > 0:
        pdf_sampel = df_sampel.to_pandas()
        label_metrik = {
            "tarif": "Tarif (USD)",
            "durasi_menit": "Durasi (menit)",
            "jarak_mil": "Jarak (mil)",
        }
        kolom_metrik = st.selectbox(
            "Pilih metrik distribusi",
            options=list(label_metrik.keys()),
            format_func=lambda k: label_metrik[k],
        )
        fig_box = px.box(
            pdf_sampel,
            x="pu_borough",
            y=kolom_metrik,
            color="pu_borough",
            points=False,
            labels={
                "pu_borough": "Borough penjemputan",
                kolom_metrik: label_metrik[kolom_metrik],
            },
            template="plotly_white",
        )
        fig_box.update_layout(showlegend=False, margin=dict(t=30, b=40))
        st.plotly_chart(fig_box, use_container_width=True)

        st.divider()
        st.subheader("Deteksi Anomali dengan IQR per Borough")
        df_flag = deteksi_anomali_iqr(df_sampel, kolom=kolom_metrik, pengali=1.5, per="pu_borough")
        df_anomali = ringkas_anomali(df_flag, per="pu_borough").to_pandas()
        st.caption(
            f"Pencilan dihitung pada sampel untuk metrik {label_metrik[kolom_metrik]} "
            "dengan batas Q1 − 1,5·IQR dan Q3 + 1,5·IQR per borough."
        )
        st.dataframe(df_anomali, use_container_width=True, hide_index=True)
        if not df_anomali.empty:
            fig_anomali = px.bar(
                df_anomali.sort_values("persen_outlier"),
                x="persen_outlier",
                y="pu_borough",
                orientation="h",
                labels={"persen_outlier": "Persentase pencilan (%)", "pu_borough": "Borough"},
                template="plotly_white",
            )
            fig_anomali.update_layout(margin=dict(t=30, b=40))
            st.plotly_chart(fig_anomali, use_container_width=True)
    else:
        st.info("Tidak ada sampel perjalanan untuk filter ini.")

    st.divider()
    st.subheader("Komposisi Metode Pembayaran")
    df_metode = ambil_metode_bayar(filter_aktif)
    if df_metode.height > 0:
        pdf_metode = df_metode.to_pandas()
        kolom_pie, kolom_bar = st.columns([1, 1])
        fig_pie = px.pie(
            pdf_metode,
            names="metode_bayar",
            values="perjalanan",
            hole=0.45,
            template="plotly_white",
            labels={"metode_bayar": "Metode pembayaran", "perjalanan": "Perjalanan"},
        )
        fig_pie.update_layout(margin=dict(t=30, b=30))
        kolom_pie.plotly_chart(fig_pie, use_container_width=True)
        fig_metode = px.bar(
            pdf_metode,
            x="metode_bayar",
            y="rata_tip",
            labels={"metode_bayar": "Metode pembayaran", "rata_tip": "Rata-rata tip (USD)"},
            template="plotly_white",
        )
        fig_metode.update_layout(margin=dict(t=30, b=40))
        kolom_bar.plotly_chart(fig_metode, use_container_width=True)
        with st.expander("Lihat tabel metode pembayaran"):
            st.dataframe(pdf_metode, use_container_width=True, hide_index=True)

# ========================= Tab 3: Wilayah & Zona ===========================

with tab_zona:
    n_top = st.select_slider(
        "Jumlah zona/rute teratas",
        options=[5, 10, 15, 20],
        value=10,
    )

    kolom_zona, kolom_rute = st.columns(2)

    with kolom_zona:
        st.subheader(f"Top {n_top} Zona Penjemputan")
        df_zona = ambil_top_zona(filter_aktif, n_top)
        if df_zona.height > 0:
            pdf_zona = df_zona.to_pandas().sort_values("perjalanan")
            fig_zona = px.bar(
                pdf_zona,
                x="perjalanan",
                y="zona",
                orientation="h",
                color="borough",
                labels={"perjalanan": "Jumlah perjalanan", "zona": "Zona penjemputan"},
                template="plotly_white",
            )
            fig_zona.update_layout(margin=dict(t=30, b=40), legend_title="Borough")
            st.plotly_chart(fig_zona, use_container_width=True)
        else:
            st.info("Tidak ada data zona untuk filter ini.")

    with kolom_rute:
        st.subheader(f"Top {n_top} Rute Terpopuler")
        df_rute = ambil_top_rute(filter_aktif, n_top)
        if df_rute.height > 0:
            st.dataframe(df_rute.to_pandas(), use_container_width=True, hide_index=True)
        else:
            st.info("Tidak ada data rute untuk filter ini.")

    st.divider()
    st.subheader("Ringkasan per Borough")
    df_borough = ambil_ringkasan_borough(filter_aktif)
    if df_borough.height > 0:
        pdf_borough = df_borough.to_pandas()
        fig_borough = make_subplots(specs=[[{"secondary_y": True}]])
        fig_borough.add_trace(
            go.Bar(
                x=pdf_borough["borough"],
                y=pdf_borough["perjalanan"],
                name="Perjalanan",
                marker_color="#93c5fd",
            ),
            secondary_y=False,
        )
        fig_borough.add_trace(
            go.Scatter(
                x=pdf_borough["borough"],
                y=pdf_borough["pendapatan"],
                mode="lines+markers",
                name="Pendapatan",
                line=dict(color="#16a34a", width=2.5),
            ),
            secondary_y=True,
        )
        fig_borough.update_layout(
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            margin=dict(t=60, b=40),
        )
        fig_borough.update_yaxes(title_text="Jumlah perjalanan", secondary_y=False)
        fig_borough.update_yaxes(title_text="Pendapatan (USD)", secondary_y=True)
        st.plotly_chart(fig_borough, use_container_width=True)
        st.dataframe(pdf_borough, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Ranking Zona per Bulan")
    df_ranking = ambil_ranking_zona(filter_aktif, min(n_top, 5))
    if df_ranking.height > 0:
        st.dataframe(df_ranking.to_pandas(), use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada data ranking untuk filter ini.")

# ========================= Tab 4: Tabel Data Detail ========================

with tab_tabel:
    st.subheader("Cuplikan Data Perjalanan Terfilter (100 baris dari sampel)")
    with st.spinner("Mengambil sampel data detail..."):
        df_sampel_detail = ambil_sampel(filter_aktif, 50_000)

    if df_sampel_detail.height > 0:
        pdf_detail = df_sampel_detail.head(100).to_pandas()
        st.dataframe(pdf_detail, use_container_width=True, hide_index=True)

        csv_cuplikan = df_sampel_detail.head(1_000).to_pandas().to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Unduh cuplikan CSV (1.000 baris)",
            data=csv_cuplikan,
            file_name="cuplikan_perjalanan_nyc_taxi.csv",
            mime="text/csv",
        )
        st.caption(
            "Tabel dan unduhan memakai sampel acak berfilter yang sama seperti tab "
            "Distribusi (maksimal 50.000 perjalanan), bukan seluruh data."
        )

        st.divider()
        st.subheader("Unduh Ringkasan per Borough")
        df_ringkas_csv = ambil_ringkasan_borough(filter_aktif)
        if df_ringkas_csv.height > 0:
            csv_ringkas = df_ringkas_csv.to_pandas().to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Unduh ringkasan borough CSV",
                data=csv_ringkas,
                file_name="ringkasan_borough_nyc_taxi.csv",
                mime="text/csv",
                key="unduh_ringkasan_borough",
            )
    else:
        st.info("Tidak ada data untuk filter ini.")
