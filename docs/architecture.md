# Dokumen Arsitektur & Pitch Proposal Produk Data (Phase 1)

**Mata Kuliah:** Analisis Big Data  
**Target Check-in:** Pertemuan 10 (Diumumkan Pertemuan 8, repositori dibagikan Pertemuan 9)  
**Nama Tim:** Muhammad Ega Faiz Fadlillah & Tengku Rabbani Fitrah Jayakaton  
**Topik / Judul Produk Data:** Dashboard Analitik Mobilitas Taksi Perkotaan (NYC Yellow Taxi 2024)

---

## 1. Problem Statement & Sasaran Pengguna (The Pitch)

### 1.1 Latar Belakang Masalah
Layanan transportasi kota menghasilkan jutaan catatan perjalanan setiap bulan. Data sebesar ini sulit dibaca
dengan spreadsheet biasa, padahal di dalamnya ada pola penting: jam sibuk, wilayah dengan permintaan tertinggi,
perubahan tarif, kebiasaan memberi tip, sampai perjalanan janggal (jarak nol, tarif negatif, durasi tidak wajar).

Dataset NYC Taxi & Limousine Commission (TLC) dipilih karena terbuka, terdokumentasi, berformat Parquet, dan
volumenya benar-benar "big data" (sekitar 3 juta baris per bulan). Dashboard interaktif membuat pola-pola tersebut
bisa dieksplorasi cepat tanpa harus menulis kueri sendiri. Pendekatan yang sama bisa diterapkan ke data mobilitas
kota di Indonesia (misalnya data ojek daring atau Transjakarta) jika data serupa tersedia.

### 1.2 Target Pengguna (Target Audience)
- Perencana transportasi dan dinas perhubungan kota.
- Operator armada taksi yang ingin menempatkan armada di zona dan jam paling ramai.
- Analis data / mahasiswa yang mempelajari pola mobilitas perkotaan.

### 1.3 Nilai Tambah & Wawasan Utama
- Mengetahui **jam dan hari tersibuk** sehingga armada bisa dijadwalkan lebih efisien.
- Mengetahui **zona penjemputan dan borough terpadat** serta rute favorit.
- Memantau **tren pendapatan, tarif per mil, dan persentase tip** dari bulan ke bulan.
- Mendeteksi **perjalanan anomali** (tarif atau durasi di luar kewajaran) dengan metode IQR.

---

## 2. Sumber Dataset & Skala Data

| Parameter | Keterangan |
|-----------|------------|
| **Nama Dataset** | NYC TLC Trip Record Data — Yellow Taxi |
| **Sumber Resmi** | https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page |
| **Format Awal** | Parquet (satu file per bulan) + CSV lookup zona (`taxi_zone_lookup.csv`) |
| **Ukuran Data** | Januari–Juni 2024: ± 20 juta baris, ± 300 MB Parquet terkompresi (> 1 juta baris) |
| **Dimensi Waktu / Temporal** | Januari 2024 – Juni 2024, granularitas per perjalanan (detik) |
| **Fitur / Kolom Kunci** | `tpep_pickup_datetime`, `tpep_dropoff_datetime`, `PULocationID`, `DOLocationID`, `trip_distance`, `fare_amount`, `tip_amount`, `total_amount`, `payment_type`, `passenger_count` |

Rentang bulan bisa ditambah atau dikurangi lewat argumen skrip `scripts/download_data.py`.

---

## 3. Diagram Arsitektur Data & Aliran Informasi

```mermaid
flowchart TD
    A[TLC Parquet bulanan + taxi_zone_lookup.csv] -->|scripts/download_data.py| B[data/raw/]
    B -->|scripts/build_dataset.py| C[DuckDB: cleaning + join zona + kolom turunan]
    C -->|COPY ... PARTITION_BY bulan| D[data/processed/trips/bulan=YYYY-MM/*.parquet]
    D -->|hf upload| D2[HuggingFace Datasets]
    D --> E[src/pipeline.py: view DuckDB di atas Parquet lokal]
    D2 -->|hf://datasets/...| E
    E -->|src/queries.py: agregasi SQL| F[Polars DataFrame ringkas]
    F -->|src/transforms.py: MA, lag, IQR, pivot| G[Streamlit @st.cache_data]
    G --> H[Sidebar Widgets: tanggal, borough, pembayaran]
    H --> I[Plotly Express Charts]
    I --> J[Streamlit Community Cloud Live Web App]
```

Prinsip utama: **data mentah tidak pernah dimuat utuh ke memori Streamlit**. DuckDB membaca Parquet langsung dari
disk (dengan *projection & filter pushdown*), lalu hanya hasil agregasi yang berukuran kecil (puluhan sampai ribuan
baris) yang dikirim ke Polars dan Streamlit.

---

## 4. Rencana Pemrosesan Data & Strategi Caching

### 4.1 Peran DuckDB (SQL Engine)
- Membaca file Parquet mentah dengan `read_parquet('data/raw/yellow_tripdata_*.parquet')`.
- **Cleaning** satu kali saat build: membuang perjalanan dengan jarak ≤ 0 atau > 100 mil, tarif ≤ 0 atau > 1.000 USD,
  durasi ≤ 0 atau > 6 jam, tanggal di luar rentang bulan yang diunduh, dan baris duplikat.
- **Enrichment**: join dengan tabel zona (borough & nama zona untuk penjemputan/pengantaran), kolom turunan
  `durasi_menit`, `jam`, `hari`, `bulan`, `tip_persen`, `tarif_per_mil`, `metode_bayar`.
- Menyimpan hasil ke Parquet **berpartisi per bulan** (`PARTITION_BY (bulan)`), sehingga filter tanggal hanya
  membaca partisi yang relevan.
- Kueri analitik berat di `src/queries.py`: KPI ringkasan, agregasi harian/bulanan, heatmap jam × hari,
  Top-N zona dan rute, distribusi metode pembayaran, statistik per borough (`APPROX_QUANTILE`), dan
  window function (running total pendapatan, ranking zona per bulan).

- **Model prediksi** (`src/prediksi.py`): DuckDB meringkas perjalanan menjadi panel zona × jam beserta fitur lag,
  lalu gradient boosting scikit-learn memprediksi permintaan 24 jam ke depan. Pelatihan dijalankan offline lewat
  `scripts/latih_model.py`, bukan di dalam dashboard.

### 4.2 Peran Polars (Transformasi Data)
- Moving average 7 hari dan perubahan persentase (*lag* / *pct_change*) pada deret waktu harian.
- Pivot jam × hari untuk heatmap.
- Deteksi anomali berbasis IQR pada sampel perjalanan terfilter.
- Konversi ke pandas hanya di tepi (saat diberikan ke Plotly).

### 4.3 Strategi Optimasi Memori & Caching Streamlit
- Koneksi DuckDB dibuat sekali dengan `@st.cache_resource`.
- Setiap fungsi kueri dibungkus `@st.cache_data` dengan argumen filter (tanggal, borough, metode bayar) sebagai
  kunci cache, sehingga kombinasi filter yang sama tidak dihitung ulang.
- Tabel detail dan box plot memakai **sampel terbatas** (mis. `USING SAMPLE 50000 ROWS`), bukan seluruh data.
- Streamlit Community Cloud gratis hanya menyediakan memori sekitar 1 GB per aplikasi. Karena itu Parquet hasil
  olahan disimpan di HuggingFace Datasets dan DuckDB hanya mengirim hasil ringkas. `memory_limit` di
  `src/pipeline.py` diset `800MB` agar aman di bawah batas 1 GB.
- Tidak ada DataFrame mentah yang disimpan di `st.session_state`.

---

## 5. Rencana Tampilan Dashboard (Wireframe & Fitur UI)

1. **Header & Key Metrics KPI:**
   - Total perjalanan, total pendapatan, rata-rata tarif per perjalanan, rata-rata persentase tip.
2. **Filter Interaktif (Sidebar):**
   - Slider rentang tanggal, pilihan borough penjemputan, pilihan metode pembayaran.
3. **Panel Visualisasi Utama:**
   - **Tab 1 — Tren Temporal:** line chart perjalanan & pendapatan harian + moving average 7 hari, heatmap jam × hari.
   - **Tab 2 — Distribusi & Anomali:** box plot tarif/durasi per borough, histogram jarak, tabel pencilan IQR.
   - **Tab 3 — Peta Wilayah / Spasial:** Top-N zona penjemputan, rute terpopuler, bar chart per borough
     (opsional: choropleth zona taksi dengan GeoJSON resmi TLC).
   - **Tab 4 — Tabel Data Detail:** cuplikan data terfilter dengan tombol unduh ringkasan CSV.

---

## 6. Pembagian Tugas & Tanggung Jawab Anggota Tim

Setiap anggota memegang satu peran, dan nilai perorangan dihitung dari rubrik peran tersebut (lihat bagian **Penilaian** di `README.md`).

| Anggota Tim | Peran | Tanggung Jawab Utama di Phase 1 - 4 |
|-------------|-------|-------------------------------------|
| Muhammad Ega Faiz Fadlillah | Data Backend + Maintainer | Pengunduhan dan pembersihan data (`scripts/`), Parquet di HuggingFace Datasets, `src/`, test di `tests/`, branch protection dan review PR, GitHub Actions, Dockerfile, deploy ke Streamlit Community Cloud, README |
| Tengku Rabbani Fitrah Jayakaton | Aplikasi Frontend | `app.py`: filter, visualisasi Plotly, caching, narasi insight |
