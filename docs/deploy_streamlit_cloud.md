# Panduan Deploy — Streamlit Community Cloud + HuggingFace Datasets

Panduan ini menggantikan deploy Docker ke HuggingFace Spaces, karena Space dengan SDK
Docker di akun gratis sekarang memerlukan langganan PRO. Arsitektur baru:

```text
GitHub (kode + CI) ──deploy otomatis──▶ Streamlit Community Cloud (app live)
                                              │
                                              │ baca Parquet via hf://
                                              ▼
                                  HuggingFace Datasets (gratis)
```

- **GitHub** — kode, GitHub Actions, pull request.
- **HuggingFace Datasets** — menyimpan `data/processed/` (Parquet hasil build).
- **Streamlit Community Cloud** — menjalankan `app.py` secara publik, gratis.
- **Dockerfile** — tidak dipakai untuk deploy; hanya bukti aplikasi bisa jalan di mana pun.

Aplikasi mendukung dua sumber data (lihat `src/pipeline.py`):

1. **Lokal** — `data/processed/` (untuk laptop dan Docker).
2. **HuggingFace** — environment variable `HF_DATASET=USERNAME_HF/nama-dataset`.

---

## 0. Prasyarat

- Fork `egafaiz/tugas2-abd-2026` sudah berisi kode Phase 3 dan sudah di-push.
- Akun <https://huggingface.co> (gratis).
- Akun <https://share.streamlit.io> yang terhubung ke GitHub.
- Fork sudah di-sync dengan template terbaru (`docs/tutorial_deploy.md`, `tests/`,
  workflow cron) agar mengikuti alur resmi.

---

## 1. Unggah dataset ke HuggingFace Datasets

### 1a. Buat token

1. Buka **HuggingFace → Settings → Access Tokens → Create new token**.
2. Pilih tipe **Write**, salin token (hanya ditampilkan sekali).

### 1b. Login dari terminal

```powershell
pip install -U huggingface_hub
hf auth login
# tempel token saat diminta; token tidak ditulis di kode dan tidak di-commit
```

### 1c. Unggah hasil build

Dari akar repo (pastikan `data/processed/` berisi `trips/` dan `zones.parquet`):

```powershell
hf upload USERNAME_HF/nyc-taxi-2024 data/processed . --repo-type dataset
```

Ganti `USERNAME_HF/nyc-taxi-2024` dengan nama dataset Anda. Perintah ini membuat dataset
publik bila belum ada, lalu mengunggah isi `data/processed/` ke akar dataset. Ukuran hasil
build 6 bulan saat ini sekitar **360 MB**.

Struktur di HuggingFace setelah upload:

```text
nyc-taxi-2024/
├── trips/
│   ├── bulan=2024-01/data_0.parquet
│   ├── ...
│   └── bulan=2024-06/data_0.parquet
└── zones.parquet
```

Setiap kali data berubah, jalankan ulang perintah `hf upload` yang sama.

### 1d. Verifikasi dataset

Buka `https://huggingface.co/datasets/USERNAME_HF/nyc-taxi-2024`, pastikan **Public** dan
file Parquet terlihat. Uji baca langsung dengan DuckDB:

```powershell
python -c "import duckdb; con=duckdb.connect(); print(con.sql(\"SELECT COUNT(*) FROM read_parquet('hf://datasets/USERNAME_HF/nyc-taxi-2024/trips/*/*.parquet', hive_partitioning=true)\").fetchone())"
```

Jika angka keluar (sekitar 19,6 juta), dataset siap dipakai dashboard.

> Jika dataset ingin privat, tambahkan `HF_TOKEN` di Secrets Streamlit dan buat secret
> DuckDB. Untuk tugas ini dataset publik lebih sederhana.

---

## 2. Konfigurasi `HF_DATASET`

Aplikasi membaca `HF_DATASET` dari environment variable atau Secrets Streamlit.

**Lokal (PowerShell):**

```powershell
$env:HF_DATASET = "USERNAME_HF/nyc-taxi-2024"
streamlit run app.py
```

**Streamlit Community Cloud:** isi di **Advanced settings → Secrets** (format TOML):

```toml
HF_DATASET = "USERNAME_HF/nyc-taxi-2024"
```

Nilai ini bukan rahasia, tetapi Secrets adalah tempat konfigurasi yang tersedia di
Streamlit Cloud. `app.py` membacanya lalu meneruskan ke `src/pipeline.py`.

Jika `data/processed/` juga ada di laptop, sumber lokal diprioritaskan; untuk menguji mode
HuggingFace, jalankan dari clone bersih atau pindahkan sementara folder `data/processed/`.

---

## 3. Deploy ke Streamlit Community Cloud

1. Buka <https://share.streamlit.io> → **Continue with GitHub**.
2. **Create app → Deploy a public app from GitHub**.
3. Isi:

| Isian | Nilai |
|---|---|
| Repository | `egafaiz/tugas2-abd-2026` |
| Branch | `main` |
| Main file path | `app.py` |
| App URL | mis. `nyc-taxi-2024` → `https://nyc-taxi-2024.streamlit.app` |

4. **Advanced settings**:
   - **Python version: 3.12** (tidak bisa diubah setelah deploy).
   - **Secrets**: `HF_DATASET = "USERNAME_HF/nyc-taxi-2024"`.
5. Klik **Deploy** dan pantau log di **Manage app**.
6. Uji dari laptop dan HP:
   - 4 kartu KPI tampil,
   - filter tanggal/borough/metode bayar mengubah chart,
   - keempat tab tampil tanpa error,
   - tombol unduh CSV bekerja,
   - sidebar menampilkan sumber data HuggingFace.

Setiap merge ke `main` otomatis dideploy ulang. Perubahan `requirements.txt` memicu build
ulang environment.

---

## 4. "Penjaga" agar aplikasi tidak tidur

### Apa itu?
Streamlit Community Cloud menidurkan aplikasi setelah sekitar **12 jam** tanpa pengunjung.
Saat dosen/pengguna membuka dashboard yang sedang tidur, mereka melihat tombol
**"Yes, get this app back up!"** dan harus menunggu aplikasi bangun. "Penjaga" adalah
**GitHub Actions terjadwal** yang membuka dashboard secara berkala agar aplikasi tetap
aktif menjelang penilaian/presentasi.

### Mengapa tidak cukup `curl`?
Permintaan HTTP biasa hanya mengambil halaman pembungkus; aplikasi Streamlit baru berjalan
saat **browser** membuka koneksi WebSocket. Karena itu template memakai **Playwright**
(Chromium headless) untuk membuka halaman, mengklik tombol bangun bila perlu, dan menunggu
antarmuka Streamlit tampil.

### File dari template
Setelah sync dengan template, akan tersedia:

| File | Fungsi |
|---|---|
| `.github/workflows/jaga_app_aktif.yml` | Jadwal cron setiap 6 jam + tombol **Run workflow** |
| `.github/scripts/bangunkan_app.py` | Membuka dashboard dengan Playwright dan menunggu UI tampil |

### Cara mengaktifkan
1. Di GitHub repo: **Settings → Secrets and variables → Actions → Variables → New repository variable**.
2. Nama: `STREAMLIT_URL`, nilai: `https://nyc-taxi-2024.streamlit.app` (URL persis seperti di README).
3. Buka tab **Actions → Jaga Dashboard Tetap Aktif**.
4. Jika muncul tombol **Enable workflow**, klik.
5. Klik **Run workflow** untuk uji manual.
6. Log yang benar berisi `Aplikasi tampil setelah ... detik.`

Workflow berjalan otomatis pada menit ke-17 setiap 6 jam (UTC). Jika `STREAMLIT_URL`
kosong, workflow dilewati dan tidak gagal.

### Batasan
- Jadwal hanya berjalan dari workflow di branch `main`.
- GitHub bisa menonaktifkan workflow terjadwal di repo publik yang tidak ada commit selama
  60 hari.
- Penjaga hanya mencegah tidur; jika aplikasi crash atau kehabisan memori, perbaiki lewat
  log **Manage app**.
- Tetap buka dashboard beberapa menit sebelum presentasi.

---

## 5. Branch protection dan alur PR (maintainer)

Streamlit Cloud mendeploy **setiap** perubahan di `main`, jadi lindungi branch:

1. **Settings → Branches → Add classic branch protection rule**, pattern `main`.
2. Centang:
   - Require a pull request before merging (1 approval),
   - Require status checks to pass (`validate`),
   - Require branches to be up to date,
   - Do not allow bypassing.
3. Semua perubahan berikutnya lewat branch + PR:
   ```powershell
   git switch -c frontend/perbaikan-filter
   # edit, uji, commit
   git push -u origin frontend/perbaikan-filter
   ```
   Lalu buka PR di GitHub, tunggu CI hijau, minta review, merge.

---

## 6. Finalisasi README dan rilis

- Ganti link HF Spaces dengan URL Streamlit Cloud.
- Cantumkan link HuggingFace Dataset.
- Perbarui `data/README.md` dengan lokasi dataset dan cara upload.
- Isi tabel pembagian tugas, nama tim di `docs/architecture.md`, dan **AI Disclosure**.
- Setelah stabil: **Releases → Draft a new release → tag `v1.0` → target `main`**, isi
  tautan dashboard dan video demo.

---

## 7. Troubleshooting

| Gejala | Penyebab | Solusi |
|---|---|---|
| App error saat start | `HF_DATASET` salah/kosong | Periksa Secrets, format `USERNAME_HF/nama-dataset` |
| `HTTP 401/404` saat baca `hf://` | Dataset privat atau path salah | Jadikan publik atau isi token; cek struktur folder |
| Lambat saat ganti filter | Scan remote 20 juta baris | Pastikan filter tanggal mengisi `bulan`; pertimbangkan dataset agregasi |
| *This app has gone over its resource limits* | Data terlalu besar masuk memori | Jangan load mentah ke pandas; pertahankan agregasi + sampel |
| Perubahan `main` tidak tampil | Build gagal | Cek **Manage app** → log, lalu **Reboot app** |
| App tetap tidur | `STREAMLIT_URL` kosong / workflow belum enable / run gagal | Lengkapi variable dan uji **Run workflow** |
| CI merah di `pytest` | Test template belum disesuaikan | Jalankan `python -m pytest -q` lokal, perbaiki test |
| `ModuleNotFoundError` di Cloud | Paket belum ada di `requirements.txt` | Tambahkan paket lewat PR |

---

## 8. Checklist deploy

- [ ] Dataset publik ada di HuggingFace Datasets.
- [ ] `HF_DATASET` diisi di Secrets Streamlit.
- [ ] Aplikasi live di Streamlit Community Cloud.
- [ ] Semua tab dan filter diuji dari laptop dan HP.
- [ ] `STREAMLIT_URL` diisi dan workflow penjaga berhasil dijalankan.
- [ ] CI hijau dan branch `main` dilindungi.
- [ ] README berisi link app, dataset, video, pembagian tugas, dan AI Disclosure.
- [ ] Release `v1.0` dibuat.
