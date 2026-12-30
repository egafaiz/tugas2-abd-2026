# Tugas 2: Data Product — Dashboard Analitik Interaktif

Laporan dan kode tim untuk **Tugas 2** mata kuliah **Analisis Big Data** (S1 Teknik Informatika / Sistem Informasi).

---

## Ringkasan Proyek

**Dashboard Analitik Mobilitas Taksi Perkotaan (NYC Yellow Taxi 2024)** membantu perencana transportasi dan operator armada melihat kapan dan di mana taksi paling dibutuhkan, serta berapa yang dibayar penumpang.

| Aspek | Keterangan |
|-------|------------|
| **Sumber data** | [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), Yellow Taxi, Januari–Juni 2024 |
| **Skala** | 19.657.417 perjalanan setelah dibersihkan, 378 MB Parquet |
| **Pengolahan** | DuckDB membersihkan data mentah dan menyimpannya sebagai Parquet berpartisi per bulan; Polars mengolah hasil agregasi |
| **Model** | Gradient boosting untuk memprediksi permintaan per zona dan jam, 24 jam ke depan (RMSE 17,47 di data uji) |
| **Dashboard** | Streamlit dan Plotly, dengan filter tanggal, borough, dan metode pembayaran |
| **Publikasi** | Data di HuggingFace Datasets, aplikasi di Streamlit Community Cloud |

Alur data dan alasan rancangannya ada di [`docs/architecture.md`](docs/architecture.md).

---

## Informasi Umum

| Parameter | Keterangan |
|-----------|------------|
| **Tipe Tugas** | Kelompok (2–3 Mahasiswa) |
| **Diumumkan** | Pertemuan 8 (Phase 1); repositori dibagikan Pertemuan 9 |
| **Platform Pengumpulan** | GitHub (fork dari [`UMM-GURU/tugas2-abd-2026`](https://github.com/UMM-GURU/tugas2-abd-2026)) & Streamlit Community Cloud |
| **Bobot Penilaian** | 30% dari Nilai Akhir Mata Kuliah (Sub-CPMK 3 dan 4) |
| **Deadline Final** | Minggu 14 |

---

## Jenis Data

- Data **tabular** (CSV/Parquet), minimal >1 juta baris atau >500 MB, dengan kolom waktu dan kategori/wilayah.
- Data **teks** (ulasan, tweet, berita) boleh, asalkan tiap baris punya metadata (waktu, kategori/wilayah) dan dihitung per dokumen.
- Pemrosesan NLP (sentimen, topik, kata kunci) dilakukan **offline**; dashboard hanya membaca hasilnya dalam Parquet.
- Korpus teks murni tanpa metadata **tidak diterima**.

---

## Tahapan Milestone Pengerjaan (Incremental Milestones)

| Fase | Diberikan | Target Check-in | Deliverable Utama |
|------|:---------:|:---------------:|-------------------|
| **Phase 1: Pitch dan Architecture** | Pertemuan 8 | Pertemuan 10 | Pembentukan tim, fork repositori dan pengisian `identitas.md`, pengajuan proposal topik dan skema arsitektur data di `docs/architecture.md`. |
| **Phase 2: Data Pipeline dan Query Engine** | Pertemuan 10 | Pertemuan 11 | Integrasi DuckDB/Polars backend, skrip ekstraksi data dan caching efisien siap dihubungkan ke Streamlit. |
| **Phase 3: Streamlit UI dan Deploy** | Pertemuan 11 | Pertemuan 12 | Prototype dashboard live di Streamlit Community Cloud, CI hijau di GitHub Actions, pengujian interaktivitas widget dan chart Plotly. |
| **Final Release dan Presentasi** | Pertemuan 12 | Minggu 14 | Final deployment production, video presentasi 3–4 menit, penyelesaian laporan `README.md`. Tautan video dan dashboard di README paling lambat Minggu 14 (lihat **Video Presentasi**). Tidak ada presentasi di kelas. |

---

## Persiapan GitHub

### 1. Fork Repositori Tugas (oleh satu anggota)

Anggota yang berperan **Repo & Deploy Maintainer** melakukan fork repositori berikut ke akun GitHub-nya. Di repo milik akun pribadi, hanya pemilik yang bisa mengatur *Settings* (branch protection, GitHub Actions), jadi pemilik fork sebaiknya sekaligus Maintainer:

https://github.com/UMM-GURU/tugas2-abd-2026

1. Login ke GitHub dan buka repositori di atas.
2. Klik tombol **Fork** di pojok kanan atas.
3. Hasil fork akan berada di `https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026`.

### 2. Tambahkan Anggota Lain sebagai Collaborator

Pada repositori hasil fork, buka **Settings → Collaborators → Add people**, lalu undang akun GitHub anggota lain. Setiap anggota wajib menerima undangan tersebut agar dapat melakukan push.

### 3. Clone Repositori

Setiap anggota melakukan clone repositori hasil fork milik ketua:

```bash
git clone https://github.com/USERNAME-MAINTAINER/tugas2-abd-2026.git
cd tugas2-abd-2026
```

### 4. Isi `identitas.md`

Isi nama, NIM, dan akun GitHub seluruh anggota pada file [`identitas.md`](identitas.md), lalu commit dan push sebagai commit pertama kelompok:

```bash
git add identitas.md
git commit -m "Isi identitas kelompok"
git push origin main
```

Kontribusi setiap anggota dinilai dari riwayat commit, jadi pastikan akun GitHub yang dicantumkan sama dengan akun yang digunakan untuk commit.

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub, peran) dicantumkan di [`identitas.md`](identitas.md). Setiap anggota memegang **satu peran**, dan peran itulah dasar nilai perorangan (lihat [Penilaian](#penilaian)).

| No | Nama | Peran | Wilayah Kerja Utama |
|:--:|------|-------|---------------------|
| 1 | Muhammad Ega Faiz Fadlillah ([@egafaiz](https://github.com/egafaiz)) | **Data Backend** | `src/`, `tests/`, `data/README.md`, dataset di HuggingFace Datasets |
| 2 | Tengku Rabbani Fitrah Jayakaton ([@Trafit](https://github.com/Trafit)) | **Aplikasi Frontend** | `app.py`, `pages/` (jika ada), `.streamlit/config.toml` |
| 1 | Muhammad Ega Faiz Fadlillah (merangkap) | **Repo & Deploy Maintainer** | `.github/`, `Dockerfile`, `requirements.txt`, `README.md`, pengaturan repo dan Streamlit Community Cloud |

Kelompok kami beranggotakan 2 orang, jadi Ega merangkap **Repo & Deploy Maintainer**.

---

## Tautan Produk Data

- **Live Dashboard (Streamlit Community Cloud):** https://nyc-taxi-2024.streamlit.app
- **Dataset Olahan (HuggingFace Datasets):** https://huggingface.co/datasets/Fitruy/nyc-taxi-2024
- **Video Presentasi (3–4 Menit):** https://youtu.be/aPypuniLJp4

---

## Prasyarat dan Menjalankan Dashboard Secara Lokal

Butuh Python 3.12 (versi yang dipakai CI dan aplikasi live).

### 0. Menyiapkan Dataset (sekali di awal)

Pilih salah satu cara.

**Cara A, membaca dataset olahan dari HuggingFace** (tanpa mengunduh data, butuh internet):
```bash
export HF_DATASET="Fitruy/nyc-taxi-2024"        # macOS / Linux
$env:HF_DATASET = "Fitruy/nyc-taxi-2024"        # Windows PowerShell
```

**Cara B, membangun ulang dari data mentah TLC:**
```bash
pip install -r requirements.txt
python scripts/download_data.py      # unduh Parquet NYC Yellow Taxi 2024-01 s.d. 2024-06 ke data/raw/
python scripts/build_dataset.py      # cleaning + join zona, simpan Parquet berpartisi ke data/processed/
```
Tanpa internet, jalankan `python scripts/generate_sample.py` (data sintetis berskema sama) sebelum `build_dataset.py`.
Detail dataset dan skema kolom ada di [`data/README.md`](data/README.md).

**Melatih ulang model (opsional):**
```bash
python scripts/latih_model.py        # hasil evaluasi ditulis ke data/hasil_model.json
```

### 1. Menjalankan Langsung dengan Python (Lokal)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Akses dashboard di browser melalui: `http://localhost:8501`

### 2. Menjalankan di Lingkungan Docker (bukti reprodusibilitas)
```bash
docker build -t bigdata-dashboard .
docker run -p 8501:8501 -e HF_DATASET=Fitruy/nyc-taxi-2024 bigdata-dashboard
```
Tanpa `HF_DATASET`, container membuat data sintetis, jadi angkanya berbeda dari dashboard live.

### 3. Menjalankan Test
```bash
pip install pytest
python -m pytest -q
```
Test memakai tabel kecil buatan sendiri, jadi tidak perlu mengunduh dataset.

---

## Deploy dan CI/CD

Langkah lengkap ada di **[`docs/tutorial_deploy.md`](docs/tutorial_deploy.md)**. Ringkasnya:

```text
branch fitur ──PR──▶ GitHub Actions (lint + test) ──lolos + review──▶ merge ke main ──▶ Streamlit Community Cloud deploy otomatis
                                                                                          │
                                         dataset olahan (Parquet) di HuggingFace Datasets ┘  dibaca lewat hf://
```

Streamlit Community Cloud **tidak memakai Docker**: environment dibangun dari `requirements.txt` (dan `packages.txt` untuk paket sistem). `Dockerfile` tetap dipertahankan untuk menjalankan dashboard secara lokal dan dinilai sebagai bukti reprodusibilitas.

---

## Struktur Folder Repositori

```text
.
├── .github/
│   ├── scripts/
│   │   └── bangunkan_app.py     # Membuka dashboard agar tidak tidur (dipakai jaga_app_aktif.yml)
│   └── workflows/
│       ├── lint_check.yml       # CI GitHub Actions: compile, lint, test
│       └── jaga_app_aktif.yml   # Cron setiap 6 jam: jaga dashboard Streamlit tetap aktif
├── data/
│   ├── README.md                # Petunjuk pengunduhan dataset besar
│   └── hasil_model.json         # Hasil evaluasi model prediksi
├── docs/
│   ├── architecture.md          # Dokumen Pitch & Arsitektur Data Product (Phase 1)
│   ├── tutorial_deploy.md       # Tutorial deploy & CI/CD dari template (Phase 3)
│   ├── deploy_streamlit_cloud.md # Panduan deploy khusus dataset tim
│   ├── materi_presentasi.md     # Catatan materi dan tanya jawab teknis
│   └── naskah_video.md          # Naskah video presentasi
├── scripts/
│   ├── download_data.py         # Unduh data mentah TLC ke data/raw/
│   ├── generate_sample.py       # Data sintetis untuk uji coba offline
│   ├── build_dataset.py         # Cleaning DuckDB → Parquet berpartisi per bulan
│   ├── latih_model.py           # Latih, pilih parameter, dan uji model prediksi
│   └── start_space.py           # Entrypoint Docker: siapkan data lalu jalankan Streamlit
├── src/
│   ├── pipeline.py              # Koneksi DuckDB + view `trips` dan `zones`
│   ├── queries.py               # Kueri analitik DuckDB (KPI, tren, zona, distribusi)
│   ├── prediksi.py              # Fitur, model, dan metrik prediksi permintaan
│   └── transforms.py            # Transformasi Polars (moving average, lag, pivot, IQR)
├── tests/
│   ├── test_build_dataset.py    # Test aturan validasi dan duplikat
│   ├── test_prediksi.py         # Test fitur, pembagian data, dan metrik model
│   └── test_queries.py          # Test kueri dashboard
├── assets/
│   ├── gaya.css                 # Gaya tampilan dashboard
│   └── hero.svg                 # Ilustrasi bagian atas dashboard
├── .streamlit/
│   └── config.toml              # Tema dashboard (warna, huruf, sudut)
├── app.py                       # Skrip utama aplikasi Streamlit
├── Dockerfile                   # Container untuk menjalankan lokal (bukan untuk deploy)
├── identitas.md                 # Nama, NIM, akun GitHub, dan peran anggota
├── requirements.txt             # Daftar pustaka Python (juga dipakai Streamlit Community Cloud)
└── README.md                    # Laporan utama proyek tim
```

---

## Insight Utama

Semua angka berasal dari [dashboard live](https://nyc-taxi-2024.streamlit.app) tanpa filter tambahan (1 Januari–30 Juni 2024, semua borough dan metode pembayaran), dibaca pada 25 Desember 2026.

1. **Permintaan memuncak pukul 18.00.** Jam ini mencatat 1.409.375 perjalanan, atau 7,2% dari total dan 12,6 kali jam tersepi (pukul 4.00). Kotak terpadat di heatmap adalah Kamis pukul 18.00. Operator sebaiknya menempatkan armada terbanyak menjelang pukul 18.00. *(Grafik: Jumlah perjalanan per jam; Kapan taksi paling sibuk)*
2. **Permintaan dini hari terkumpul di akhir pekan.** Pukul 00.00–04.59 menyumbang 18,8% perjalanan hari Minggu dan 14,3% hari Sabtu, tetapi hanya 2,4% hari Selasa. Jadwal sif malam karena itu perlu dibedakan antara akhir pekan dan hari kerja. *(Grafik: Porsi perjalanan pukul 00.00–04.59)*
3. **Taksi lebih banyak dipakai untuk jarak pendek.** Sebanyak 71,5% perjalanan kurang dari 3 mil (sekitar 4,8 km), dan hanya 7,9% yang mencapai 10 mil atau lebih. Rata-ratanya 3,36 mil dengan waktu tempuh 16,3 menit. Rata-rata ini tertarik ke atas oleh sebagian kecil perjalanan jauh, jadi kurang mewakili perjalanan yang umum. *(Grafik: Sebaran jarak tempuh)*
4. **Queens kecil jumlahnya, besar pendapatannya.** Manhattan mencakup 89,4% penjemputan dan Queens hanya 8,8%, tetapi Queens menghasilkan $125,7 juta dari total $552,4 juta (sekitar 22,8%). Rata-rata tarifnya $53,07 untuk 12,6 mil, dibanding $15,83 untuk 2,4 mil di Manhattan. Dua bandara di Queens, JFK dan LaGuardia, masuk 10 zona penjemputan teratas, sehingga perjalanan bandara kemungkinan menjadi penyebab utamanya. *(Grafik: Perjalanan, Pendapatan, dan Rata-rata tarif per borough; 10 zona penjemputan teratas)*
5. **Kartu kredit mendominasi, dan data tip hanya lengkap untuk kartu.** Kartu kredit dipakai di 76,2% perjalanan dan tunai 13,5%. Tip pengguna kartu rata-rata $4,28, atau 25,3% dari tarif. TLC tidak mencatat tip tunai, jadi tip yang hampir nol pada pembayaran tunai tidak berarti penumpangnya tidak memberi tip. *(Grafik: Porsi metode pembayaran; Rata-rata tip yang tercatat)*

### Prediksi Permintaan Taksi

Model memprediksi **jumlah penjemputan per zona per jam, 24 jam ke depan**, supaya operator bisa menempatkan armada sehari sebelumnya. Data dibagi menurut waktu, bukan diacak, agar model tidak melihat masa depan:

| Bagian | Periode (2024) | Baris (zona × jam) | Kegunaan |
|--------|----------------|-------------------:|----------|
| Latih | 15 Januari–30 April | 243.960 | Melatih model |
| Validasi | Mei | 70.680 | Memilih parameter |
| Uji | Juni | 68.400 | Dinilai satu kali di akhir, setelah model dilatih ulang dengan data latih dan validasi |

Hasil di data uji:

| Metode | RMSE | MAE | WAPE | R² |
|--------|-----:|----:|-----:|---:|
| **Gradient boosting** | **17,47** | **8,25** | **16,7%** | **0,954** |
| Pembanding: jam yang sama minggu lalu | 24,25 | 11,12 | 22,5% | 0,911 |
| Pembanding: rata-rata jam yang sama 7 hari | 30,14 | 13,65 | 27,6% | 0,862 |
| Pembanding: jam yang sama kemarin | 33,66 | 14,67 | 29,7% | 0,828 |

- **Artinya:** tebakan model rata-rata meleset sekitar 8 penjemputan per zona per jam, dan RMSE-nya 28% lebih rendah daripada pembanding terbaik. Untuk total harian, galatnya 5,6%, sedangkan pembanding minggu lalu 9,6%.
- **Fitur terpenting** adalah permintaan pada jam yang sama minggu lalu, disusul rata-rata jam yang sama selama 7 hari.
- **Cakupan:** 95 zona dengan rata-rata minimal satu penjemputan per jam. Zona ini memuat 99% perjalanan.
- **Hemat memori:** DuckDB meringkas 19,7 juta perjalanan menjadi 383 ribu baris (16 MB) dan menghitung fitur lag di SQL. Puncak memori seluruh proses latih dan uji sekitar 360 MB.
- **Kelemahan:** model terlalu rendah pada 1–3 Juni kemungkinan karena fiturnya masih memuat pekan libur Memorial Day yang sepi. Cuaca dan acara kota belum dipakai, dan pengujian baru mencakup satu bulan.

Kode ada di [`src/prediksi.py`](src/prediksi.py) dan [`scripts/latih_model.py`](scripts/latih_model.py); hasil lengkapnya di [`data/hasil_model.json`](data/hasil_model.json).

### Keterbatasan Analisis

- Data hanya mencakup taksi kuning selama enam bulan, sehingga tidak mewakili seluruh transportasi New York dan belum bisa menunjukkan pola musiman setahun penuh.
- Catatan perjalanan dikirim oleh penyedia teknologi argo. TLC [tidak menjamin akurasinya](https://www.nyc.gov/assets/tlc/downloads/pdf/trip_record_user_guide.pdf).
- Pembersihan membuang jarak, tarif, durasi, dan tanggal yang tidak wajar (aturannya di [`data/README.md`](data/README.md)) dan baris duplikat. Hanya ada 1 duplikat di data enam bulan. Baris itu masih ada di dataset HuggingFace yang dibaca dashboard, dan tidak mengubah angka yang ditampilkan secara berarti.
- Sekitar 204 ribu perjalanan (1%) punya baris pembatalan dengan nilai negatif di data TLC. Pembersihan membuang baris negatifnya, tetapi perjalanannya tetap dihitung, sehingga total pendapatan bisa terlalu tinggi sekitar $5,6 juta (1%).
- Box plot, deteksi anomali IQR, dan tabel data memakai sampel acak 50.000 perjalanan, bukan seluruh data.
- Model prediksi baru diuji pada satu bulan (Juni 2024), jadi ketepatannya di musim lain belum diketahui.

---

## Etika Data dan UU PDP

**Apakah dataset memuat data pribadi?** Tidak secara langsung. Tidak ada nama, nomor telepon, nomor kartu, pelat kendaraan, atau identitas pengemudi maupun penumpang. Lokasi dicatat sebagai zona taksi, bukan alamat atau koordinat.

Meski begitu, [UU No. 27 Tahun 2022](https://pasal.id/peraturan/uu/uu-27-2022) mendefinisikan data pribadi sebagai data tentang orang yang teridentifikasi atau dapat diidentifikasi (Pasal 1), termasuk data yang dikombinasikan untuk mengidentifikasi seseorang (Pasal 4 ayat 3). Setiap baris dataset ini adalah satu perjalanan nyata, jadi kami memperlakukannya dengan hati-hati walaupun datanya terbuka dan berasal dari luar Indonesia.

**Risiko yang mungkin muncul**

- **Identifikasi ulang.** Orang yang sudah tahu kapan dan di zona mana seseorang naik taksi bisa mencari baris yang cocok, lalu mengetahui tujuan, ongkos, dan tipnya. Risikonya lebih besar di zona sepi: selama enam bulan, Staten Island hanya mencatat 528 penjemputan dan Newark (EWR) 506.
- **Pelajaran dari kasus nyata.** Pada 2014, data lebih dari 173 juta perjalanan taksi New York dirilis dengan nomor identitas yang disamarkan, tetapi [penyamarannya berhasil dibongkar](https://www.privacyinternational.org/examples/1800/improperly-anonymised-taxi-logs-pose-reidentification-risks). Menyamarkan identitas saja tidak cukup.
- **Salah tafsir.** Angka per wilayah bisa dipakai untuk melabeli warga suatu borough, misalnya soal kebiasaan memberi tip, padahal tip tunai tidak tercatat.

**Cara tim melindunginya**

- Hanya kolom yang diperlukan untuk analisis yang disimpan. Kolom lain dari TLC, seperti kode vendor, dibuang saat pembersihan di `scripts/build_dataset.py`.
- Lokasi hanya ditampilkan pada tingkat zona dan borough, dan data tidak digabungkan dengan sumber lain yang bisa mengungkap identitas.
- KPI dan hampir semua grafik menampilkan hasil agregasi. Box plot dan deteksi anomali meringkas sampel acak.
- Keterbatasan data tip dijelaskan langsung di dashboard agar tidak salah dibaca.

**Risiko yang masih tersisa.** Tab *Tabel data* menampilkan 100 baris perjalanan dan menyediakan unduhan 1.000 baris, lengkap dengan waktu jemput sampai detik. Dataset olahan di HuggingFace juga berisi data per perjalanan. Data yang sama sudah dipublikasikan TLC, jadi dashboard tidak membuka informasi baru, tetapi membulatkan waktu jemput ke jam akan memperkecil risiko identifikasi ulang.

---

## Penilaian

Tugas 2 menghasilkan **dua nilai per mahasiswa**: **Sub-CPMK 3** (analitik skala besar, model, dan evaluasi) dan **Sub-CPMK 4** (data app, deployment, Docker, dan etika data). Setiap nilai dihitung dari tiga komponen:

| Komponen | Bobot | Dinilai dari |
|----------|:-----:|--------------|
| **Produk tim** | 40% | Sama untuk semua anggota |
| **Peran perorangan** | 50% | Rubrik sesuai peran di `identitas.md`, hanya dari commit dan PR milik sendiri |
| **Pemahaman perorangan** | 10% | Penjelasan Anda sendiri di video tentang bagian yang Anda kerjakan |

Setiap kriteria dimulai dari 100 dan dikurangi dengan alasan tertulis, seperti Tugas 1. Bobot di tabel berikut adalah bobot di dalam Sub-CPMK yang sama.

### Produk Tim (40%)

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Skala data | 3 | 50% | Dataset > 1 juta baris atau > 500 MB, terverifikasi lewat tautan HF Datasets |
| Relevansi & insight | 3 | 50% | `docs/architecture.md` terisi; minimal 5 butir di bagian **Insight Utama** |
| Dashboard live & berfungsi | 4 | 40% | URL `*.streamlit.app` di README bisa dibuka; semua filter dan grafik berjalan saat dicoba dosen di masa penilaian |
| Video presentasi & demo | 4 | 35% | Video 3–4 menit sesuai isi wajib di bagian **Video Presentasi** di bawah |
| Etika data & UU PDP | 4 | 25% | Bagian **Etika Data dan UU PDP** di README: risiko data pribadi dan cara melindunginya |

### Video Presentasi

Presentasi kelompok **seluruhnya berupa video rekaman** berdurasi **3–4 menit**; tidak ada presentasi di kelas. Unggah ke YouTube (boleh *unlisted*) atau Google Drive yang bisa dibuka siapa saja, lalu cantumkan tautannya di **Tautan Produk Data**. Setiap anggota **tampil dan bersuara** menjelaskan bagian perannya sendiri; penjelasan ini menjadi nilai **Pemahaman perorangan** (anggota yang tidak tampil mendapat 0).

| Perkiraan waktu | Segmen | Penyaji | Wajib terlihat |
|---|---|---|---|
| 0:00–0:20 | Pembuka | bebas | Kelompok dan anggota, pertanyaan bisnis, sumber dan skala data (jumlah baris, ukuran) |
| 0:20–1:00 | Pipeline data | Data Backend | Alur data mentah → Parquet → HF Datasets, contoh query DuckDB, model dan metrik evaluasi (jika ada) |
| 1:00–2:30 | Demo dashboard | Aplikasi Frontend | Dibuka dari URL `*.streamlit.app` (bukan localhost), memakai filter, KPI dan grafik, **2–3 insight utama beserta angkanya** |
| 2:30–3:10 | Repo dan deploy | Maintainer | PR yang di-review, CI hijau, proteksi `main`, redeploy otomatis setelah merge, cron keep-alive, rilis `v1.0` |
| 3:10–3:40 | Etika dan penutup | bebas | Risiko data pribadi dan UU PDP, keterbatasan analisis, kesimpulan |

Nilai video dimulai dari 100 dan dikurangi:

| Temuan | Pengurangan |
|---|---|
| Durasi di luar 3:00–4:15 | −10 |
| Segmen wajib tidak ada | −10 per segmen |
| Demo dari localhost, bukan URL Streamlit Cloud | −15 |
| Insight hanya membaca grafik, tanpa angka dan maknanya | −10 |
| Suara atau tampilan tidak jelas | −5 |
| Tautan tidak ada atau tidak bisa dibuka | nilai video 0 |

Kelompok dengan anggota kurang dari tiga tetap menyajikan semua segmen.

**Dashboard harus tetap live** sampai nilai diumumkan: dosen membuka URL dan mencoba filter serta grafik sendiri (Langkah 8 tutorial menjaga aplikasi tidak tidur).

### Rubrik Peran (50%)

Bukti diambil dari **commit dan pull request akun GitHub Anda sendiri**: baris yang Anda tulis (dilihat dengan `git blame`) di wilayah peran Anda. Pekerjaan anggota lain di wilayah peran Anda tidak dihitung untuk Anda; membantu peran lain boleh, tetapi tidak menggantikan pekerjaan di peran sendiri.

**Data Backend** — wilayah: `src/`, `tests/`, `scripts/`, `notebooks/`, `data/README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Pipeline data skala besar | 3 | 40% | Skrip unduh dan pembersihan yang bisa dijalankan ulang; DuckDB/Polars (bukan Pandas); pemrosesan out-of-core; output Parquet; data besar tidak di-commit |
| Analitik lanjutan & evaluasi model | 3 | 35% | Minimal satu analitik lanjutan (ML, NLP/sentimen, forecasting, clustering, atau deteksi anomali) dengan data latih/uji, metrik evaluasi (F1, RMSE, AUC, dll.), dan strategi hemat memori |
| Kualitas data & test | 3 | 25% | Aturan validasi dan penanganan null/duplikat; minimal 3 test sendiri di `tests/` |
| Query engine untuk dashboard | 4 | 60% | `src/queries.py` dipakai `app.py`: kueri berparameter (`?`), agregasi di DuckDB, data dibaca dari HF Datasets (`hf://`) |
| Dokumentasi & publikasi data | 4 | 40% | `data/README.md` diisi sendiri; Parquet olahan dipublikasikan di HuggingFace Datasets |

**Aplikasi Frontend** — wilayah: `app.py`, `pages/`, `.streamlit/config.toml`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Analisis & narasi insight | 3 | 100% | Minimal 5 narasi insight di dashboard yang menjelaskan grafik dan hasil model |
| Interaktivitas | 4 | 30% | Minimal 3 widget filter; hasil kosong ditangani dengan pesan, bukan error |
| Visualisasi | 4 | 35% | Minimal 6 grafik Plotly/Altair, minimal 3 jenis, dengan judul dan label sumbu |
| Performa & caching | 4 | 20% | `@st.cache_data`/`@st.cache_resource`; data mentah tidak dibaca langsung di aplikasi |
| Tata letak & KPI | 4 | 15% | Kartu KPI (`st.metric`), tab/kolom, filter di sidebar |

**Repo & Deploy Maintainer** — wilayah: `.github/`, `Dockerfile`, `requirements.txt`, `packages.txt`, `README.md`

| Kriteria | Sub-CPMK | Bobot | Yang dinilai |
|----------|:--------:|:-----:|--------------|
| Reprodusibilitas & pengujian otomatis | 3 | 100% | `requirements.txt` dengan versi; CI menjalankan `pytest` dan hijau di `main`; README menjelaskan cara menjalankan |
| Alur kerja Git & pull request | 4 | 35% | Branch protection + status check wajib di `main`; minimal 5 PR di-merge, mayoritas di-review anggota lain; pesan commit bermakna |
| Deploy & Docker | 4 | 40% | Aplikasi live dari `main` di Streamlit Community Cloud; tidak ada token/rahasia di repo; `Dockerfile` menjalankan Streamlit |
| Dokumentasi & rilis | 4 | 25% | README tanpa isian template, AI disclosure terisi, rilis/tag `v1.0` |

Kelompok 2 orang: anggota yang merangkap Maintainer dinilai dengan rata-rata rubrik kedua perannya. Mahasiswa yang mengerjakan sendiri memegang ketiga peran.

### Aturan Kontribusi

- Anggota **tanpa commit sendiri** di wilayah perannya mendapat nilai peran 0.
- Kerjakan bertahap: commit sendiri yang hanya tersebar di kurang dari 3 hari mengurangi nilai peran 10 poin.
- Akun GitHub di `identitas.md` harus sama dengan akun yang dipakai untuk commit, karena kontribusi dihitung dari riwayat commit. Pastikan email commit terhubung ke akun GitHub (*Settings → Emails*).
- Baris `identitas.md` yang belum diisi nama dan NIM mengurangi 10 poin di tiap Sub-CPMK.

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI (ChatGPT / Claude / GitHub Copilot / LLM lain)?** Ya
- **Alat yang digunakan:** Claude (Anthropic), lewat Claude Code
- **Komponen yang dibantu AI pada commit akun @egafaiz:** Claude menulis sebagian besar isinya atas arahan Ega, dan commit terkait memuat keterangan `Co-Authored-By: Claude`.
  - **Data dan pipeline:** pemilihan topik dan dataset, `docs/architecture.md`, `data/README.md`, skrip unduh dan pembersihan di `scripts/`, pemeriksaan duplikat, model prediksi (`src/prediksi.py`), serta `src/pipeline.py`, `src/queries.py`, dan `src/transforms.py`.
  - **Perbaikan dan test:** penyelesaian konflik dengan template dosen, test di `tests/`, dukungan kueri bersamaan, dan penghematan memori DuckDB.
  - **Tampilan dashboard:** desain ulang `app.py`, tema, `assets/gaya.css`, ilustrasi `assets/hero.svg`, dan narasi lima temuan di dashboard.
  - **Laporan:** penyusunan README ini, termasuk Insight Utama dan Etika Data, serta naskah video versi akhir. Angkanya dicocokkan dengan dashboard live.
- **Komponen yang dibantu AI pada commit akun @Trafit:** sama seperti di atas, Claude menulis sebagian besar isinya atas arahan Tengku.
  - **Dashboard:** versi awal `app.py`, termasuk filter, grafik, dan caching.
  - **Data dan deploy:** pembacaan data dari HuggingFace Datasets dan batas memori di `src/pipeline.py`, `scripts/start_space.py`, serta penyesuaian `Dockerfile`.
  - **Dokumen:** `docs/deploy_streamlit_cloud.md`, `docs/materi_presentasi.md`, dan `docs/naskah_video.md`.
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.
