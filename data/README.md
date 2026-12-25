# Panduan Dataset — Tugas 2 (Data Product)

Folder ini digunakan untuk menempatkan dataset yang dipakai dalam dashboard analitik.

> **PENTING:** Jangan pernah melakukan `git commit` atau `git push` file dataset besar (>100MB) langsung ke repository GitHub! File data besar harus diabaikan melalui `.gitignore`.

---

> **Data teks:** boleh jika setiap baris memiliki kolom waktu dan kategori/wilayah. Hasil NLP disimpan sebagai kolom baru dalam Parquet (lihat README utama, bagian Jenis Data).

## Informasi Dataset Kelompok

- **Nama Dataset:** NYC TLC Trip Record Data — Yellow Taxi (Januari–Juni 2024)
- **Sumber Data:** https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- **Ukuran File Mentah:** ± 300 MB (6 file Parquet bulanan, ± 50 MB per bulan) + `taxi_zone_lookup.csv` (± 12 KB)
- **Jumlah Baris:** ± 20 juta baris (± 3 juta perjalanan per bulan), jauh di atas syarat minimal 1 juta baris
- **Dataset Olahan:** https://huggingface.co/datasets/Fitruy/nyc-taxi-2024 (19.657.682 baris setelah dibersihkan, 378 MB)
- **Format File:** Parquet (data perjalanan) dan CSV (lookup zona)

---

## Instruksi Pengunduhan & Penyiapan Data

```bash
# 1. Unduh data mentah (default: 2024-01 s.d. 2024-06) ke data/raw/
python scripts/download_data.py

#    Contoh mengatur rentang bulan sendiri:
python scripts/download_data.py --start 2024-01 --end 2024-03

# 2. Bersihkan, gabungkan dengan zona, dan simpan sebagai Parquet berpartisi per bulan
python scripts/build_dataset.py

#    Hasilnya ada di data/processed/trips/bulan=YYYY-MM/*.parquet
#    dan data/processed/zones.parquet
```

Untuk uji coba tanpa internet, buat data sintetis dengan skema yang sama:

```bash
python scripts/generate_sample.py --rows 1000000
python scripts/build_dataset.py
```

## Menyimpan Dataset untuk Dashboard Live (HuggingFace Datasets)

Dashboard Streamlit Community Cloud tidak memakai `Dockerfile` dan tidak membaca folder
lokal. Unggah hasil build ke HuggingFace Datasets (gratis), lalu set `HF_DATASET`:

```bash
pip install -U huggingface_hub
hf auth login                                   # token tipe Write
hf upload Fitruy/nyc-taxi-2024 data/processed . --repo-type dataset
```

Di laptop:

```powershell
$env:HF_DATASET = "Fitruy/nyc-taxi-2024"
streamlit run app.py
```

Di Streamlit Community Cloud, isi `HF_DATASET = "Fitruy/nyc-taxi-2024"` pada
**Advanced settings → Secrets**. Panduan lengkap: [`docs/deploy_streamlit_cloud.md`](../docs/deploy_streamlit_cloud.md).

Struktur folder setelah semua langkah dijalankan:

```text
data/
├── raw/                         # diabaikan git
│   ├── yellow_tripdata_2024-01.parquet
│   ├── ...
│   └── taxi_zone_lookup.csv
└── processed/                   # diabaikan git
    ├── zones.parquet
    └── trips/
        ├── bulan=2024-01/data_0.parquet
        └── ...
```

---

## Skema Struktur Kolom Data (hasil `build_dataset.py`)

| Nama Kolom | Tipe Data | Deskripsi Makna Bisnis |
|------------|:---------:|------------------------|
| `pickup_ts` | Datetime | Waktu penumpang dijemput |
| `dropoff_ts` | Datetime | Waktu penumpang diantar |
| `tanggal` | Date | Tanggal penjemputan |
| `jam` | Int8 | Jam penjemputan (0–23) |
| `hari` | Int8 | Hari dalam minggu (0 = Minggu … 6 = Sabtu) |
| `bulan` | Utf8 | Bulan penjemputan `YYYY-MM` (kolom partisi) |
| `pu_location_id` | Int32 | ID zona penjemputan |
| `pu_borough` | Utf8 | Borough penjemputan (Manhattan, Queens, dst.) |
| `pu_zone` | Utf8 | Nama zona penjemputan |
| `do_location_id` | Int32 | ID zona pengantaran |
| `do_borough` | Utf8 | Borough pengantaran |
| `do_zone` | Utf8 | Nama zona pengantaran |
| `penumpang` | Int16 | Jumlah penumpang |
| `jarak_mil` | Float64 | Jarak tempuh (mil) |
| `durasi_menit` | Float64 | Lama perjalanan (menit) |
| `tarif` | Float64 | Tarif argo (`fare_amount`, USD) |
| `tip` | Float64 | Tip (USD) |
| `total` | Float64 | Total yang dibayar penumpang (USD) |
| `tip_persen` | Float64 | Tip sebagai persentase dari tarif |
| `tarif_per_mil` | Float64 | Tarif dibagi jarak |
| `metode_bayar` | Utf8 | Kartu Kredit / Tunai / Tanpa Biaya / Sengketa / Lainnya |

Aturan pembersihan: jarak 0–100 mil, tarif 0–1.000 USD, durasi 0–360 menit, dan tanggal penjemputan harus
berada di dalam bulan file sumbernya.
