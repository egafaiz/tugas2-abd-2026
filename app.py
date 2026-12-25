"""Dashboard analitik interaktif NYC Yellow Taxi 2024 (Tugas 2 Analisis Big Data).

Arsitektur:
- DuckDB membaca Parquet berpartisi lewat `src.pipeline` (tanpa memuat data mentah ke memori).
- Kueri agregasi ada di `src.queries`, transformasi Polars di `src.transforms`.
- Tampilan: tema di `.streamlit/config.toml`, gaya di `assets/gaya.css`, ilustrasi di `assets/hero.svg`.
- Semua kueri dibungkus `@st.cache_data` dengan `Filter` hashable sebagai kunci cache.

Menjalankan:
    streamlit run app.py
"""

from __future__ import annotations

import base64
import os
import sys
from datetime import date
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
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
    initial_sidebar_state="auto",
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
# Format angka gaya Indonesia dan gaya grafik
# ---------------------------------------------------------------------------

BIRU, ORANYE, UNGU, HIJAU = "#3B82D6", "#E0762B", "#8B4FCF", "#4F9A35"
PUDAR = "#C9C3D3"
# Warna tetap per borough, supaya tidak berubah saat filter diganti.
WARNA_BOROUGH = {
    "Manhattan": BIRU,
    "Queens": ORANYE,
    "Brooklyn": UNGU,
    "Bronx": HIJAU,
    "Staten Island": "#D1457F",
}
WARNA_LAIN = "#8A8296"

NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def angka(nilai: float, desimal: int = 0) -> str:
    """1234567.8 menjadi '1.234.568' (titik ribuan, koma desimal)."""
    return f"{nilai:,.{desimal}f}".translate(str.maketrans(",.", ".,"))


def usd(nilai: float, desimal: int = 0) -> str:
    return f"${angka(nilai, desimal)}"


def ringkas(nilai: float) -> str:
    """Angka besar dalam ribu, juta, atau miliar agar muat di kartu KPI."""
    for batas, satuan in ((1e9, "miliar"), (1e6, "juta"), (1e3, "ribu")):
        if nilai >= batas:
            return f"{angka(nilai / batas, 1)} {satuan}"
    return angka(nilai)


def tanggal_id(t: date) -> str:
    return f"{t.day} {NAMA_BULAN[t.month - 1]} {t.year}"


def label_bulan(bulan: str) -> str:
    """'2024-01' menjadi 'Jan 2024'."""
    tahun, nomor = bulan.split("-")
    return f"{NAMA_BULAN[int(nomor) - 1]} {tahun}"


def tampilkan(fig: go.Figure, judul: str, x: str, y: str, kunci: str, tinggi: int = 380) -> None:
    """Menerapkan gaya yang sama ke semua grafik: judul, label sumbu, dan format angka."""
    fig.update_layout(
        template="plotly_white",
        title=dict(text=f"<b>{judul}</b>", font=dict(size=17, color="#433A4D"), x=0, xref="container", y=0.98, yanchor="top"),
        font=dict(family="Nunito, sans-serif", size=13, color="#665C72"),
        height=tinggi,
        margin=dict(t=84 if len(fig.data) > 1 else 56, b=10, l=10, r=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        separators=",.",
        bargap=0.28,
        barcornerradius=5,
        hoverlabel=dict(font=dict(family="Nunito, sans-serif", size=13)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title_text=""),
    )
    mendatar = fig.data[0].type == "bar" and fig.data[0].orientation == "h"
    sumbu = dict(automargin=True, gridcolor="#ECE9F1", zeroline=False, exponentformat="none", separatethousands=True)
    fig.update_xaxes(title_text=x, showgrid=mendatar, **sumbu)
    fig.update_yaxes(title_text=y, showgrid=not mendatar, **sumbu)
    st.plotly_chart(fig, width="stretch", theme=None, key=kunci, config={"displayModeBar": False})


def cerita(judul: str, isi: str, warna: str, catatan: str = "") -> None:
    """Judul besar dan narasi insight di samping grafik."""
    tambahan = f'<p class="catatan">{catatan}</p>' if catatan else ""
    st.html(f'<div class="cerita {warna}"><h2>{judul}</h2><p>{isi}</p>{tambahan}</div>')


# ---------------------------------------------------------------------------
# Navigasi & pemeriksaan dataset
# ---------------------------------------------------------------------------

st.html(ROOT / "assets" / "gaya.css")

with st.container(key="pita_nav"):
    st.html(
        '<div class="navigasi"><div class="merek">taksi nyc</div><nav aria-label="Navigasi halaman">'
        '<a class="pil" href="#ringkasan">Ringkasan</a>'
        '<a class="pil" href="#cerita">Cerita data</a>'
        '<a class="pil" href="#eksplorasi">Eksplorasi</a></nav></div>'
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
    with st.container(key="pita_pesan"):
        st.error(
            "Dataset belum tersedia. Pilih salah satu sumber: bangun data lokal di "
            "`data/processed/`, atau set `HF_DATASET=USERNAME_HF/nama-dataset` "
            "(environment variable / Secrets Streamlit) untuk membaca dari HuggingFace Datasets."
        )
        st.code(
            "# Opsi A: data resmi NYC TLC\n"
            "python scripts/download_data.py\n"
            "python scripts/build_dataset.py\n\n"
            "# Opsi B: data sintetis untuk uji coba offline\n"
            "python scripts/generate_sample.py --rows 1000000\n"
            "python scripts/build_dataset.py\n\n"
            "# Opsi C: baca dataset dari HuggingFace Datasets\n"
            'export HF_DATASET="USERNAME_HF/nama-dataset"        # macOS / Linux\n'
            '$env:HF_DATASET = "USERNAME_HF/nama-dataset"        # PowerShell\n'
            "streamlit run app.py",
            language="bash",
        )
    st.stop()

try:
    with st.spinner("Menghubungkan ke dataset..."):
        (tgl_min, tgl_max), semua_borough, semua_metode = ambil_metadata()
except Exception as exc:  # dataset ada tetapi rusak/kosong
    with st.container(key="pita_pesan"):
        st.error(f"Gagal membaca metadata dataset: {exc}")
    st.stop()

if tgl_min is None or tgl_max is None:
    with st.container(key="pita_pesan"):
        st.warning("Dataset `trips` kosong. Jalankan ulang `scripts/build_dataset.py`.")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar filter
# ---------------------------------------------------------------------------

st.sidebar.header("Filter analisis")

rentang = st.sidebar.date_input(
    "Rentang tanggal penjemputan",
    value=(tgl_min, tgl_max),
    min_value=tgl_min,
    max_value=tgl_max,
    format="DD/MM/YYYY",
)
if isinstance(rentang, (tuple, list)):
    tgl_awal = rentang[0] if rentang else tgl_min
    tgl_akhir = rentang[-1] if rentang else tgl_max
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

if jenis_sumber == "huggingface":
    label_sumber = f"[{lokasi_sumber}](https://huggingface.co/datasets/{lokasi_sumber}) di HuggingFace"
else:
    label_sumber = "Parquet lokal `data/processed/`"
st.sidebar.divider()
st.sidebar.caption(
    f"Sumber data: {label_sumber}\n\n"
    f"Periode data: {tanggal_id(tgl_min)} – {tanggal_id(tgl_max)}\n\n"
    "DuckDB membaca Parquet berpartisi per bulan. Hanya hasil agregasi "
    "yang dikirim ke Streamlit."
)

# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------

with st.container(key="pita_hero"):
    kolom_gambar, kolom_teks = st.columns([1, 1.1], gap="large", vertical_alignment="center")
    with kolom_gambar:
        # st.html membuang tag <svg>, jadi ilustrasi disisipkan sebagai gambar data URI.
        gambar_hero = base64.b64encode((ROOT / "assets" / "hero.svg").read_bytes()).decode()
        st.html(
            '<div class="hero-gambar"><div class="balon">Halo! Mau keliling New York lewat data?</div>'
            f'<img src="data:image/svg+xml;base64,{gambar_hero}" '
            'alt="Ilustrasi taksi kuning tersenyum di depan gedung-gedung kota"></div>'
        )
    with kolom_teks:
        st.html(
            '<div class="hero-teks"><h1>Ke mana taksi kuning New York pergi?</h1>'
            "<p>Lihat kapan kota paling ramai, seberapa jauh orang bepergian, dan berapa yang mereka bayar. "
            "Semua angka mengikuti filter di panel samping.</p>"
            '<div class="hero-aksi"><a class="pil utama" href="#cerita">Baca cerita datanya</a>'
            '<a class="pil" href="#eksplorasi">Jelajahi sendiri</a></div>'
            '<div class="filter-aktif">Filter aktif '
            f"<span>{tanggal_id(tgl_awal)} – {tanggal_id(tgl_akhir)}</span>"
            f"<span>{len(borough_terpilih)} dari {len(semua_borough)} borough</span>"
            f"<span>{len(metode_terpilih)} dari {len(semua_metode)} metode bayar</span></div></div>"
        )

if not borough_terpilih or not metode_terpilih:
    with st.container(key="pita_pesan"):
        st.info("Filter kosong. Pilih minimal satu borough dan satu metode pembayaran di panel samping.")
    st.stop()

filter_aktif = Filter(
    tanggal_awal=tgl_awal,
    tanggal_akhir=tgl_akhir,
    borough=tuple(borough_terpilih),
    metode_bayar=tuple(metode_terpilih),
)

# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------

with st.container(key="pita_kpi"):
    st.html('<div id="ringkasan"></div>')
    with st.spinner("Menghitung KPI..."):
        kpi = ambil_kpi(filter_aktif)

    total_perjalanan = kpi["total_perjalanan"] or 0
    if total_perjalanan == 0:
        st.warning("Tidak ada perjalanan yang cocok dengan kombinasi filter terpilih. Coba longgarkan filternya.")
        st.stop()

    kolom_kpi = st.columns(4)
    kolom_kpi[0].metric("Total perjalanan", ringkas(total_perjalanan), help=f"{angka(total_perjalanan)} perjalanan")
    kolom_kpi[1].metric("Total pendapatan", f"${ringkas(kpi['total_pendapatan'])}", help=usd(kpi["total_pendapatan"]))
    kolom_kpi[2].metric("Rata-rata tarif", usd(kpi["rata_tarif"], 2))
    kolom_kpi[3].metric("Rata-rata tip kartu kredit", f"{angka(kpi['rata_tip_persen'], 1)}%")
    st.caption(
        f"Rata-rata jarak {angka(kpi['rata_jarak'], 2)} mil dan durasi {angka(kpi['rata_durasi'], 1)} menit. "
        f"Transaksi tertinggi {usd(kpi['rekor_total'], 2)}.".replace("$", "\\$")
    )

# ---------------------------------------------------------------------------
# Lima cerita data: tiap insight dihitung ulang dari hasil kueri sesuai filter
# ---------------------------------------------------------------------------

with st.spinner("Menyiapkan cerita data..."):
    df_jam = ambil_jam_hari(filter_aktif)
    pdf_heat = pivot_jam_hari(df_jam, nilai="perjalanan").to_pandas().set_index("hari")
    # Kolom hasil pivot adalah jam (0–23); urutkan numerik, lalu mulai minggu dari Senin.
    pdf_heat = pdf_heat.reindex(sorted(pdf_heat.columns, key=int), axis=1)
    pdf_heat = pdf_heat.loc[["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]]
    pdf_hist = ambil_histogram(filter_aktif).to_pandas()
    pdf_borough = ambil_ringkasan_borough(filter_aktif).to_pandas()
    pdf_metode = ambil_metode_bayar(filter_aktif).to_pandas()

# --- Cerita 1: jam tersibuk ---
with st.container(key="pita_cerita1"):
    st.html('<div id="cerita"></div>')
    per_jam = pdf_heat.sum(axis=0)
    per_jam.index = per_jam.index.astype(int)
    jam_puncak, jam_sepi = int(per_jam.idxmax()), int(per_jam.idxmin())
    kolom_kartu, kolom_narasi = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with kolom_kartu, st.container(key="kartu_jam"):
        fig = go.Figure(
            go.Bar(
                x=per_jam.index,
                y=per_jam.values,
                marker_color=[ORANYE if j == jam_puncak else BIRU for j in per_jam.index],
                hovertemplate="Pukul %{x}.00<br>%{y:,} perjalanan<extra></extra>",
            )
        )
        fig.update_xaxes(tickvals=list(range(0, 24, 3)))
        tampilkan(fig, "Jumlah perjalanan per jam", "Jam penjemputan", "Perjalanan", "g_jam")
    with kolom_narasi:
        banding = (
            f", atau {angka(per_jam.max() / per_jam.min(), 1)} kali jam tersepi (pukul {jam_sepi}.00)"
            if per_jam.min() > 0
            else ""
        )
        cerita(
            f"paling ramai pukul {jam_puncak}.00",
            f"Jam ini mencatat <strong>{angka(per_jam.max())} perjalanan</strong>{banding}. "
            f"Porsinya {angka(100 * per_jam.max() / per_jam.sum(), 1)}% dari seluruh perjalanan, "
            "jadi di jam inilah armada paling dibutuhkan.",
            "biru",
        )

# --- Cerita 2: jarak pendek ---
with st.container(key="pita_cerita2"):
    persen_dekat = 100 * pdf_hist.loc[pdf_hist["bin_mil"] < 3, "perjalanan"].sum() / pdf_hist["perjalanan"].sum()
    persen_jauh = 100 * pdf_hist.loc[pdf_hist["bin_mil"] >= 10, "perjalanan"].sum() / pdf_hist["perjalanan"].sum()
    kolom_narasi, kolom_kartu = st.columns([1, 1.15], gap="large", vertical_alignment="center")
    with kolom_narasi:
        cerita(
            "kebanyakan cuma dekat" if persen_dekat >= 50 else "banyak yang pergi jauh",
            f"<strong>{angka(persen_dekat, 1)}% perjalanan</strong> kurang dari 3 mil (sekitar 4,8 km), "
            f"sedangkan yang mencapai 10 mil atau lebih {angka(persen_jauh, 1)}%. "
            f"Rata-rata jaraknya {angka(kpi['rata_jarak'], 2)} mil dengan waktu tempuh {angka(kpi['rata_durasi'], 1)} menit.",
            "hijau",
        )
    with kolom_kartu, st.container(key="kartu_jarak"):
        fig = go.Figure(
            go.Bar(
                x=pdf_hist["bin_mil"] + 0.5,
                y=pdf_hist["perjalanan"],
                marker_color=[HIJAU if b < 3 else PUDAR for b in pdf_hist["bin_mil"]],
                customdata=[("30 mil atau lebih" if b >= 30 else f"{b:.0f}–{b + 1:.0f} mil") for b in pdf_hist["bin_mil"]],
                hovertemplate="%{customdata}<br>%{y:,} perjalanan<extra></extra>",
            )
        )
        tampilkan(fig, "Sebaran jarak tempuh", "Jarak (mil)", "Perjalanan", "g_jarak")
        st.caption("Hijau: di bawah 3 mil. Jarak 30 mil ke atas digabung di batang terakhir.")

# --- Cerita 3: dini hari ---
with st.container(key="pita_cerita3"):
    kolom_malam = [k for k in pdf_heat.columns if int(k) < 5]
    total_hari = pdf_heat.sum(axis=1)
    porsi_malam = (100 * pdf_heat[kolom_malam].sum(axis=1) / total_hari.where(total_hari > 0)).dropna()
    hari_malam, hari_tenang = porsi_malam.idxmax(), porsi_malam.idxmin()
    kolom_kartu, kolom_narasi = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with kolom_kartu, st.container(key="kartu_malam"):
        fig = go.Figure(
            go.Bar(
                x=porsi_malam.index,
                y=porsi_malam.values,
                marker_color=[UNGU if h == hari_malam else PUDAR for h in porsi_malam.index],
                text=[f"{angka(v, 1)}%" for v in porsi_malam.values],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{x}<br>%{y:.1f}% perjalanan hari itu<extra></extra>",
            )
        )
        tampilkan(fig, "Porsi perjalanan pukul 00.00–04.59", "Hari", "Persen dari perjalanan hari itu", "g_malam")
    with kolom_narasi:
        isi_malam = (
            f"Pada hari {hari_malam}, <strong>{angka(porsi_malam.max(), 1)}% perjalanan</strong> "
            "dimulai antara tengah malam dan pukul 5 pagi."
        )
        if hari_malam != hari_tenang:
            isi_malam += f" Pada hari {hari_tenang} porsinya {angka(porsi_malam.min(), 1)}%."
        cerita(
            f"dini hari {hari_malam} paling hidup",
            isi_malam,
            "malam",
            "Porsi dihitung per hari, sehingga hari yang muncul lebih sering di rentang tanggal tidak diuntungkan.",
        )

# --- Cerita 4: borough ---
with st.container(key="pita_cerita4"):
    utama = pdf_borough.iloc[0]
    kolom_narasi, kolom_kartu = st.columns([1, 1.15], gap="large", vertical_alignment="center")
    with kolom_narasi:
        isi_borough = (
            f"<strong>{angka(utama['persen_perjalanan'], 1)}% penjemputan</strong> terjadi di {utama['borough']}, "
            f"dengan rata-rata tarif {usd(utama['rata_tarif'], 2)}."
        )
        # Bandingkan hanya dengan borough yang porsinya cukup besar agar rata-ratanya bermakna.
        pembanding = pdf_borough.iloc[1:].query("persen_perjalanan >= 1")
        if not pembanding.empty:
            lain = pembanding.iloc[0]
            isi_borough += (
                f" {lain['borough']} di urutan kedua dengan {angka(lain['persen_perjalanan'], 1)}% penjemputan, "
                f"dan rata-rata tarifnya {usd(lain['rata_tarif'], 2)}"
                f" untuk jarak {angka(lain['rata_jarak'], 1)} mil"
                f" (di {utama['borough']} {angka(utama['rata_jarak'], 1)} mil)."
            )
        cerita(f"{utama['borough']} jadi pusatnya", isi_borough, "bata")
    with kolom_kartu, st.container(key="kartu_borough"):
        ukuran_borough = st.segmented_control(
            "Ukuran per borough",
            ["Perjalanan", "Pendapatan", "Rata-rata tarif"],
            default="Perjalanan",
            required=True,
            label_visibility="collapsed",
        )
        kolom_ukuran, sumbu_ukuran, format_ukuran = {
            "Perjalanan": ("perjalanan", "Jumlah perjalanan", ringkas),
            "Pendapatan": ("pendapatan", "Pendapatan (USD)", lambda v: f"${ringkas(v)}"),
            "Rata-rata tarif": ("rata_tarif", "Rata-rata tarif (USD)", lambda v: usd(v, 2)),
        }[ukuran_borough]
        pdf_urut = pdf_borough.sort_values(kolom_ukuran)
        fig = go.Figure(
            go.Bar(
                x=pdf_urut[kolom_ukuran],
                y=pdf_urut["borough"],
                orientation="h",
                marker_color=[WARNA_BOROUGH.get(b, WARNA_LAIN) for b in pdf_urut["borough"]],
                text=[format_ukuran(v) for v in pdf_urut[kolom_ukuran]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>%{text}<extra></extra>",
            )
        )
        fig.update_xaxes(range=[0, pdf_urut[kolom_ukuran].max() * 1.22])
        tampilkan(fig, f"{ukuran_borough} per borough penjemputan", sumbu_ukuran, "Borough", "g_borough")

# --- Cerita 5: pembayaran ---
with st.container(key="pita_cerita5"):
    metode_utama = pdf_metode.iloc[0]
    kolom_kartu, kolom_narasi = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with kolom_kartu, st.container(key="kartu_bayar"):
        pdf_urut = pdf_metode.sort_values("persen")
        fig = go.Figure(
            go.Bar(
                x=pdf_urut["persen"],
                y=pdf_urut["metode_bayar"],
                orientation="h",
                marker_color=[UNGU if m == metode_utama["metode_bayar"] else PUDAR for m in pdf_urut["metode_bayar"]],
                text=[f"{angka(v, 1)}%" for v in pdf_urut["persen"]],
                textposition="outside",
                cliponaxis=False,
                customdata=pdf_urut["perjalanan"],
                hovertemplate="%{y}<br>%{customdata:,} perjalanan<extra></extra>",
            )
        )
        fig.update_xaxes(range=[0, pdf_urut["persen"].max() * 1.18])
        tampilkan(fig, "Porsi metode pembayaran", "Persen perjalanan", "Metode pembayaran", "g_bayar")
    with kolom_narasi:
        isi_bayar = (
            f"<strong>{angka(metode_utama['persen'], 1)}% perjalanan</strong> memakai metode "
            f"{metode_utama['metode_bayar'].lower()}."
        )
        if "Kartu Kredit" in set(pdf_metode["metode_bayar"]):
            tip_kartu = pdf_metode.set_index("metode_bayar").loc["Kartu Kredit", "rata_tip"]
            isi_bayar += (
                f" Penumpang yang memakai kartu kredit memberi tip rata-rata {usd(tip_kartu, 2)}, "
                f"atau {angka(kpi['rata_tip_persen'], 1)}%."
            )
        cerita(
            f"{metode_utama['metode_bayar'].lower()} paling sering dipakai",
            isi_bayar,
            "ungu",
            "TLC tidak mencatat tip tunai, jadi tip yang hampir nol pada pembayaran tunai "
            "bukan berarti penumpangnya tidak memberi tip.",
        )

# ---------------------------------------------------------------------------
# Eksplorasi
# ---------------------------------------------------------------------------

with st.container(key="pita_eksplorasi"):
    st.html(
        '<div class="pembuka" id="eksplorasi"><h2>jelajahi sendiri</h2>'
        "<p>Pilih topik di bawah. Grafik dan tabel mengikuti filter yang sama.</p></div>"
    )
    tab_tren, tab_distribusi, tab_zona, tab_tabel = st.tabs(
        ["Tren waktu", "Sebaran & anomali", "Zona & rute", "Tabel data"]
    )

    # ============================ Tab 1: Tren ==============================
    with tab_tren:
        with st.container(key="kartu_tren"):
            ukuran_tren = st.segmented_control(
                "Ukuran tren",
                ["Perjalanan", "Pendapatan"],
                default="Perjalanan",
                required=True,
                label_visibility="collapsed",
            )
            kolom_tren = ukuran_tren.lower()
            with st.spinner("Menyiapkan tren harian..."):
                df_tren = ambil_tren_harian(filter_aktif)
                df_tren = tambah_moving_average(df_tren, kolom="perjalanan", window=7)
                df_tren = tambah_moving_average(df_tren, kolom="pendapatan", window=7)
                pdf_tren = df_tren.to_pandas()
            awalan = "$" if kolom_tren == "pendapatan" else ""
            fig = go.Figure(
                [
                    go.Bar(
                        x=pdf_tren["tanggal"],
                        y=pdf_tren[kolom_tren],
                        name="Harian",
                        marker_color="#BCD8F5",
                        hovertemplate=f"{awalan}%{{y:,.0f}}",
                    ),
                    go.Scatter(
                        x=pdf_tren["tanggal"],
                        y=pdf_tren[f"ma_7d_{kolom_tren}"],
                        name="Rata-rata bergerak 7 hari",
                        mode="lines",
                        line=dict(color=ORANYE, width=2.5),
                        hovertemplate=f"{awalan}%{{y:,.0f}}",
                    ),
                ]
            )
            fig.update_layout(hovermode="x unified")
            fig.update_xaxes(tickformat="%d/%m/%y")
            tampilkan(
                fig,
                f"{ukuran_tren} per hari",
                "Tanggal penjemputan",
                "Pendapatan (USD)" if awalan else "Jumlah perjalanan",
                "g_tren",
                tinggi=430,
            )
            hari_ramai = pdf_tren.loc[pdf_tren[kolom_tren].idxmax()]
            hari_sepi = pdf_tren.loc[pdf_tren[kolom_tren].idxmin()]
            st.markdown(
                f"Puncaknya **{tanggal_id(hari_ramai['tanggal'])}** ({awalan}{angka(hari_ramai[kolom_tren])}) "
                f"dan titik terendahnya **{tanggal_id(hari_sepi['tanggal'])}** "
                f"({awalan}{angka(hari_sepi[kolom_tren])}).".replace("$", "\\$")
            )
            with st.expander("Lihat tabel harian"):
                st.dataframe(pdf_tren, width="stretch", hide_index=True)

        with st.container(key="kartu_bulanan"):
            pdf_bulanan = ambil_tren_bulanan(filter_aktif).to_pandas()
            tumbuh = pdf_bulanan["pertumbuhan_perjalanan_persen"]
            fig = go.Figure(
                go.Bar(
                    x=[label_bulan(b) for b in pdf_bulanan["bulan"]],
                    y=pdf_bulanan["perjalanan"],
                    marker_color=BIRU,
                    text=["" if v != v else f"{'+' if v >= 0 else ''}{angka(v, 1)}%" for v in tumbuh],
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="%{x}<br>%{y:,} perjalanan<extra></extra>",
                )
            )
            tampilkan(fig, "Perjalanan per bulan", "Bulan", "Jumlah perjalanan", "g_bulanan")
            st.caption(
                "Label persen adalah perubahan dari bulan sebelumnya. Bulan yang hanya "
                "sebagian masuk rentang tanggal akan terlihat lebih rendah."
            )
            with st.expander("Lihat tabel bulanan"):
                st.dataframe(pdf_bulanan, width="stretch", hide_index=True)

        with st.container(key="kartu_heatmap"):
            fig = go.Figure(
                go.Heatmap(
                    z=pdf_heat.values,
                    x=[int(c) for c in pdf_heat.columns],
                    y=pdf_heat.index.tolist(),
                    colorscale=[[0, "#EEF6FE"], [0.5, "#6FA8E4"], [1, "#1D4C8A"]],
                    colorbar=dict(title="Perjalanan", thickness=12),
                    xgap=2,
                    ygap=2,
                    hovertemplate="%{y}, pukul %{x}.00<br>%{z:,} perjalanan<extra></extra>",
                )
            )
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(tickvals=list(range(0, 24, 3)))
            tampilkan(fig, "Kapan taksi paling sibuk", "Jam penjemputan", "Hari", "g_heatmap")
            hari_sibuk, jam_sibuk = pdf_heat.stack().idxmax()
            st.markdown(f"Kotak paling padat adalah **{hari_sibuk} pukul {int(jam_sibuk)}.00**.")

    # ======================= Tab 2: Sebaran & anomali ======================
    with tab_distribusi:
        with st.spinner("Mengambil sampel perjalanan..."):
            df_sampel = ambil_sampel(filter_aktif, 50_000)

        if df_sampel.height > 0:
            label_metrik = {
                "tarif": "Tarif (USD)",
                "durasi_menit": "Durasi (menit)",
                "jarak_mil": "Jarak (mil)",
            }
            with st.container(key="kartu_box"):
                kolom_metrik = st.segmented_control(
                    "Metrik sebaran",
                    options=list(label_metrik),
                    format_func=lambda k: label_metrik[k],
                    default="tarif",
                    required=True,
                    label_visibility="collapsed",
                )
                nama_metrik = label_metrik[kolom_metrik]
                fig = px.box(
                    df_sampel.to_pandas(),
                    x="pu_borough",
                    y=kolom_metrik,
                    color="pu_borough",
                    points=False,
                    color_discrete_map={b: WARNA_BOROUGH.get(b, WARNA_LAIN) for b in semua_borough},
                    category_orders={"pu_borough": pdf_borough["borough"].tolist()},
                )
                fig.update_layout(showlegend=False)
                tampilkan(fig, f"Sebaran {nama_metrik.lower().replace('usd', 'USD')} per borough", "Borough penjemputan", nama_metrik, "g_box", 420)
                st.caption(f"Dari sampel acak {angka(df_sampel.height)} perjalanan sesuai filter.")

            with st.container(key="kartu_anomali"):
                df_flag = deteksi_anomali_iqr(df_sampel, kolom=kolom_metrik, pengali=1.5, per="pu_borough")
                pdf_anomali = ringkas_anomali(df_flag, per="pu_borough").to_pandas()
                pdf_urut = pdf_anomali.sort_values("persen_outlier")
                fig = go.Figure(
                    go.Bar(
                        x=pdf_urut["persen_outlier"],
                        y=pdf_urut["pu_borough"],
                        orientation="h",
                        marker_color=ORANYE,
                        text=[f"{angka(v, 1)}%" for v in pdf_urut["persen_outlier"]],
                        textposition="outside",
                        cliponaxis=False,
                        customdata=pdf_urut[["jumlah_outlier", "jumlah_sampel"]],
                        hovertemplate="%{y}<br>%{customdata[0]:,} dari %{customdata[1]:,} sampel<extra></extra>",
                    )
                )
                fig.update_xaxes(range=[0, max(pdf_urut["persen_outlier"].max(), 1) * 1.18])
                tampilkan(fig, f"Perjalanan tidak wajar menurut {nama_metrik.split(' ')[0].lower()}", "Persen pencilan", "Borough", "g_anomali")
                persen_total = 100 * pdf_anomali["jumlah_outlier"].sum() / pdf_anomali["jumlah_sampel"].sum()
                st.markdown(
                    f"**{angka(persen_total, 1)}% sampel** berada di luar batas wajar borough-nya. "
                    "Batasnya Q1 − 1,5·IQR sampai Q3 + 1,5·IQR. Pencilan belum tentu salah catat, "
                    "bisa juga perjalanan jauh yang memang jarang."
                )
                with st.expander("Lihat tabel anomali"):
                    st.dataframe(pdf_anomali, width="stretch", hide_index=True)
        else:
            st.info("Tidak ada sampel perjalanan untuk filter ini.")

        with st.container(key="kartu_tip"):
            fig = go.Figure(
                go.Bar(
                    x=pdf_metode["metode_bayar"],
                    y=pdf_metode["rata_tip"],
                    marker_color=UNGU,
                    text=[usd(v, 2) for v in pdf_metode["rata_tip"]],
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="%{x}<br>%{text}<extra></extra>",
                )
            )
            tampilkan(fig, "Rata-rata tip yang tercatat", "Metode pembayaran", "Tip (USD)", "g_tip")
            st.caption("Tip tunai tidak dicatat TLC, jadi nilainya tidak bisa dibandingkan langsung dengan kartu.")
            with st.expander("Lihat tabel metode pembayaran"):
                st.dataframe(pdf_metode, width="stretch", hide_index=True)

    # ========================= Tab 3: Zona & rute ==========================
    with tab_zona:
        n_top = st.select_slider("Jumlah zona dan rute teratas", options=[5, 10, 15, 20], value=10)

        with st.container(key="kartu_zona"):
            pdf_zona = ambil_top_zona(filter_aktif, n_top).to_pandas()
            fig = px.bar(
                pdf_zona,
                x="perjalanan",
                y="zona",
                orientation="h",
                color="borough",
                color_discrete_map={b: WARNA_BOROUGH.get(b, WARNA_LAIN) for b in semua_borough},
                hover_data={"perjalanan": ":,"},
            )
            fig.update_yaxes(categoryorder="total ascending")
            tampilkan(fig, f"{len(pdf_zona)} zona penjemputan teratas", "Jumlah perjalanan", "", "g_zona", 130 + 32 * len(pdf_zona))
            jumlah_zona = pdf_zona["perjalanan"].sum()
            st.markdown(
                f"**{pdf_zona.iloc[0]['zona']}** ada di urutan pertama. Seluruh zona di grafik ini mencakup "
                f"**{angka(100 * jumlah_zona / total_perjalanan, 1)}%** dari semua penjemputan."
            )

        with st.container(key="kartu_rute"):
            pdf_rute = ambil_top_rute(filter_aktif, n_top).to_pandas()
            fig = go.Figure(
                go.Bar(
                    x=pdf_rute["perjalanan"],
                    y=pdf_rute["rute"],
                    orientation="h",
                    marker_color=BIRU,
                    customdata=pdf_rute[["rata_durasi", "rata_tarif"]],
                    hovertemplate=(
                        "%{y}<br>%{x:,} perjalanan<br>%{customdata[0]:.1f} menit, "
                        "$%{customdata[1]:.2f}<extra></extra>"
                    ),
                )
            )
            fig.update_yaxes(autorange="reversed")
            tampilkan(fig, f"{len(pdf_rute)} rute terpopuler", "Jumlah perjalanan", "", "g_rute", 130 + 32 * len(pdf_rute))
            with st.expander("Lihat tabel rute"):
                st.dataframe(pdf_rute, width="stretch", hide_index=True)

        with st.container(key="kartu_ranking"):
            st.markdown("**Lima zona teratas tiap bulan**")
            df_ranking = ambil_ranking_zona(filter_aktif, 5)
            pdf_ranking = (
                df_ranking.to_pandas()
                .drop_duplicates(["bulan", "peringkat"])
                .pivot(index="peringkat", columns="bulan", values="zona")
                .rename(columns=label_bulan)
            )
            st.dataframe(pdf_ranking, width="stretch")

    # ========================= Tab 4: Tabel data ===========================
    with tab_tabel, st.container(key="kartu_tabel"):
        if df_sampel.height > 0:
            st.markdown("**Cuplikan 100 perjalanan**")
            st.dataframe(df_sampel.head(100).to_pandas(), width="stretch", hide_index=True)
            st.caption("Diambil dari sampel acak yang sama dengan tab Sebaran & anomali, bukan seluruh data.")
            kolom_unduh = st.columns(2)
            kolom_unduh[0].download_button(
                "Unduh cuplikan (1.000 baris)",
                data=df_sampel.head(1_000).write_csv(),
                file_name="cuplikan_perjalanan_nyc_taxi.csv",
                mime="text/csv",
                width="stretch",
            )
            kolom_unduh[1].download_button(
                "Unduh ringkasan borough",
                data=pdf_borough.to_csv(index=False),
                file_name="ringkasan_borough_nyc_taxi.csv",
                mime="text/csv",
                width="stretch",
            )
            with st.expander("Lihat tabel ringkasan borough"):
                st.dataframe(pdf_borough, width="stretch", hide_index=True)
        else:
            st.info("Tidak ada data untuk filter ini.")
