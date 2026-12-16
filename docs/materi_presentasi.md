# Materi Presentasi Tim & Tanya Jawab Teknis

Gunakan sebagai pegangan presentasi minggu 12–14. Semua anggota harus memahami bagian
arsitektur (`docs/architecture.md`), kueri (`src/queries.py`), dan dashboard (`app.py`).

## Alur Presentasi (10–15 menit)

1. **Pembuka & masalah** — data mobilitas kota besar sulit dieksplorasi dengan spreadsheet;
   target pengguna: perencana transportasi, operator armada, analis data.
2. **Dataset** — NYC Yellow Taxi 2024 Januari–Juni (±20 juta baris, Parquet bulanan) +
   Taxi Zone Lookup Table; kolom kunci: waktu jemput/antar, lokasi, jarak, tarif, tip,
   penumpang, metode bayar.
3. **Arsitektur** — tunjukkan diagram di `docs/architecture.md`:
   `download_data.py` → `data/raw/` → `build_dataset.py` (DuckDB cleaning + join + kolom
   turunan → Parquet berpartisi `bulan=YYYY-MM`) → `src/pipeline.py` (view `trips` dan
   `zones` di DuckDB) → `src/queries.py` (agregasi SQL) → `src/transforms.py` (Polars) →
   Streamlit (`@st.cache_resource`/`@st.cache_data`) → Plotly.
4. **Data cleaning** — jarak 0–100 mil, tarif 0–1.000 USD, durasi 0–360 menit, dropoff >
   pickup, tanggal penjemputan harus di dalam bulan file sumber.
5. **Demo dashboard live** — 4 KPI, filter sidebar (tanggal, borough, metode bayar), 4 tab.
6. **Insight** — sebutkan temuan nyata dari data final.
7. **Pembagian tugas & penutup** — sebutkan kontribusi tiap anggota (lihat riwayat commit).

## Pertanyaan yang Sering Ditanyakan

**Kenapa DuckDB, bukan pandas?**
DuckDB membaca Parquet langsung dari disk dengan projection & filter pushdown dan
paralel, tanpa memuat seluruh data ke RAM. Hanya hasil agregasi kecil yang dikirim ke Polars
dan Streamlit, sehingga aman di HuggingFace Spaces gratis (RAM 16 GB).

**Apa fungsi partisi `bulan=YYYY-MM`?**
Filter tanggal di `Filter.ke_sql()` menambahkan kondisi `bulan >= $bln_awal` dan
`bulan <= $bln_akhir`, sehingga DuckDB hanya membaca partisi bulan yang relevan.

**Bagaimana keamanan kueri?**
Nilai filter dikirim sebagai parameter bernama (`$tgl_awal`, `$borough`, `$metode`, `$n`),
bukan disambung ke string SQL.

**Apa itu `Filter` dan kenapa `frozen=True`?**
`Filter` adalah dataclass hashable (dengan tuple untuk borough dan metode bayar) sehingga
bisa dipakai sebagai kunci cache `@st.cache_data`; kombinasi filter yang sama tidak
dihitung ulang. List kosong berarti "semua" di `ke_sql()`.

**Kueri apa saja yang memakai window function?**
`query_ringkasan_borough` (SUM(COUNT(*)) OVER untuk persentase), `query_tren_harian`
(running total pendapatan), `query_tren_bulanan` (LAG pertumbuhan), dan
`query_ranking_zona_bulanan` (RANK() OVER PARTITION BY bulan + QUALIFY).

**Apa peran Polars?**
Transformasi di atas hasil agregasi yang sudah kecil: moving average 7 hari & lag/pct_change
(`tambah_moving_average`, `tambah_perubahan`), pivot jam × hari untuk heatmap
(`pivot_jam_hari`), serta deteksi anomali IQR per borough (`deteksi_anomali_iqr`,
`ringkas_anomali`).

**Kenapa sampel 50.000 untuk box plot dan tabel?**
Agar memori dan waktu respons tetap kecil; diambil dengan reservoir sampling setelah filter
(`USING SAMPLE reservoir(...) REPEATABLE (42)`), sehingga hasilnya konsisten).

**Kenapa data tidak di-commit?**
Ukuran data besar (>100 MB); `.gitignore` mengecualikan `data/raw/`, `data/processed/`,
`*.parquet`, dan `*.csv`. Repositori hanya berisi skrip unduh, skrip build, dan skema kolom
di `data/README.md`. Di HuggingFace Spaces data disiapkan saat container start melalui
`scripts/start_space.py` (mode sampel untuk staging, mode full untuk production).

**Bagaimana caching bekerja?**
Koneksi DuckDB dibuat sekali dengan `@st.cache_resource` (`get_con`); setiap fungsi kueri
dibungkus `@st.cache_data` dan menerima `Filter` sebagai argumen/kunci cache. Tidak ada
DataFrame mentah yang disimpan di `st.session_state`.

**Apa keterbatasan dashboard?**
Data hanya Januari–Juni 2024; hasil box plot/tabel/anomali berbasis sampel; mode data
container default memakai data sintetis sampai `DATA_MODE=full` diaktifkan di production.

## Pemeriksaan Sebelum Presentasi
- [ ] Dashboard production bisa dibuka dan semua tab tampil tanpa error.
- [ ] Filter sidebar diuji untuk beberapa kombinasi.
- [ ] README berisi link dashboard, video demo, pembagian tugas, dan AI Disclosure.
- [ ] Setiap anggota bisa menjelaskan `architecture.md`, `queries.py`, dan alur data.
- [ ] Tautan video demo dapat diakses publik/unlisted.
