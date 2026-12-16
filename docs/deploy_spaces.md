# Panduan Deploy Staging & Production ke HuggingFace Spaces

Dokumen ini melengkapi Phase 3 (staging) dan Final Release (production) untuk Tugas 2.
Aplikasi Streamlit berjalan di dalam Docker pada port **8501**. Karena data besar tidak
di-commit ke repositori, container menyiapkan dataset otomatis lewat `scripts/start_space.py`.

## 1. Menyiapkan Space Staging

1. Login ke <https://huggingface.co> dengan akun yang akan dipakai.
2. Klik **New → Space**.
3. Isi:
   - **Space name:** misalnya `dashboard-nyc-taxi-2024`
   - **License:** bebas (mis. `mit` atau `other`)
   - **SDK:** pilih **Docker**
   - **Docker template:** pilih **Blank** (karena kita sudah punya `Dockerfile` sendiri)
   - **Hardware:** CPU basic (gratis)
   - **Visibility:** Public
4. Klik **Create Space**.
5. Hubungkan repositori GitHub fork ke Space. Ada dua cara:
   - **Cara A (remote Space sebagai tujuan push):**
     ```bash
     git remote add space https://huggingface.co/spaces/USERNAME_HF/NAMA_SPACE
     git push space main
     ```
     Saat diminta password, gunakan **Access Token** HuggingFace (Settings → Access Tokens, role Write), bukan password akun.
   - **Cara B (clone Space lalu salin file):**
     ```bash
     git clone https://huggingface.co/spaces/USERNAME_HF/NAMA_SPACE
     # salin isi repositori fork ke folder Space, lalu commit & push
     ```
6. Pastikan blok YAML di baris paling atas `README.md` tetap ada:
   ```yaml
   ---
   title: Dashboard Analitik Big Data
   emoji: 📊
   colorFrom: blue
   colorTo: green
   sdk: docker
   app_port: 8501
   pinned: false
   ---
   ```
7. Space akan otomatis build image Docker. Saat container start, `scripts/start_space.py`
   menjalankan `generate_sample.py --rows 300000` lalu `build_dataset.py`, kemudian
   menjalankan Streamlit di port 8501. Tunggu status **Running**.
8. Buka URL Space (`https://huggingface.co/spaces/USERNAME_HF/NAMA_SPACE`) untuk uji staging:
   - cek 4 kartu KPI, filter sidebar, dan keempat tab,
   - coba ubah rentang tanggal, borough, metode bayar, jumlah top zona.

### Mode data container

| Variabel lingkungan | Nilai | Efek |
|---|---|---|
| `DATA_MODE` | `sample` (default) | Data sintetis (`SAMPLE_ROWS`, default 300.000 baris). Cepat, cocok untuk staging. |
| `DATA_MODE` | `full` | Unduh data resmi NYC TLC (`START_MONTH` s.d. `END_MONTH`, default 2024-01..2024-06) lalu build. Cocok untuk production. |
| `SAMPLE_ROWS` | angka | Jumlah baris data sintetis. |
| `START_MONTH` / `END_MONTH` | `YYYY-MM` | Rentang bulan mode full. |

Set variabel di Space melalui **Settings → Variables and secrets**. Untuk production,
tambahkan `DATA_MODE=full` (siapkan waktu build/start cukup lama dan ruang disk yang cukup;
disarankan juga mengatur `memory_limit` DuckDB tetap 4GB seperti default `src/pipeline.py`).

## 2. Menyiapkan Production (Final Release)

1. Buat Space final terpisah (atau gunakan Space staging setelah stabil) dengan SDK Docker.
2. Set variable `DATA_MODE=full` agar dashboard memakai 6 bulan data resmi (±20 juta baris).
3. Push kode final dari branch `main` repositori fork ke Space.
4. Tunggu container selesai mengunduh + build dataset dan status menjadi **Running**.
5. Salin URL Space final ke bagian **Tautan Produk Data** di `README.md`.
6. Uji ulang semua fitur di URL production sebelum presentasi.

## 3. Menjalankan Docker Secara Lokal

```bash
# Build image
docker build -t bigdata-dashboard .

# Mode sampel (default) — container menyiapkan data sintetis otomatis
docker run -p 8501:8501 bigdata-dashboard

# Mode data resmi 6 bulan
docker run -p 8501:8501 -e DATA_MODE=full bigdata-dashboard
```

Buka <http://localhost:8501>. Jika ingin memakai data hasil build di laptop tanpa menyiapkan
ulang di dalam container, jalankan `streamlit run app.py` langsung dengan Python.
