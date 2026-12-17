# Naskah Video Demo (3–5 Menit)

Target durasi: **3–5 menit**. Rekam layar dashboard production (atau lokal dengan data final
6 bulan) sambil menyebut poin-poin di bawah. Bagi peran sesuai kesepakatan tim.

## 0:00–0:30 — Pembuka & Masalah
- Salam dan perkenalan anggota tim.
- Masalah: data perjalanan taksi kota sangat besar (jutaan baris per bulan) sehingga sulit
  dieksplorasi dengan spreadsheet.
- Solusi: dashboard interaktif NYC Yellow Taxi 2024 (Januari–Juni 2024, ±20 juta baris)
  berbasis DuckDB + Polars + Streamlit + Plotly.

## 0:30–1:15 — Sumber Data & Arsitektur
- Sumber: NYC TLC Trip Record Data (format Parquet bulanan) + Taxi Zone Lookup Table.
- Alur: `download_data.py` → `build_dataset.py` (cleaning + join zona + kolom turunan,
  simpan Parquet berpartisi per bulan) → unggah ke **HuggingFace Datasets** →
  `src/pipeline.py` (view DuckDB via `hf://`) → `src/queries.py` (agregasi SQL) →
  `src/transforms.py` (Polars: MA, pivot, IQR) → **Streamlit Community Cloud** + Plotly.
- Tekankan: data mentah tidak pernah dimuat utuh ke memori; DuckDB membaca Parquet langsung
  dan hanya hasil agregasi kecil yang dikirim ke UI. Koneksi di-cache `@st.cache_resource`,
  kueri di-cache `@st.cache_data` per kombinasi filter.

## 1:15–2:15 — Demo Dashboard
- Tunjukkan 4 kartu KPI: total perjalanan, total pendapatan, rata-rata tarif, rata-rata tip
  kartu kredit (serta caption rata-rata jarak/durasi).
- Ubah filter sidebar: rentang tanggal, borough penjemputan, metode pembayaran.
  Jelaskan bahwa grafik dan KPI ikut berubah.
- Tab **Tren Temporal**: line/bar harian + moving average 7 hari, pertumbuhan bulanan, dan
  heatmap jam × hari (tunjukkan jam sibuk dan hari ramai).
- Tab **Distribusi & Anomali**: histogram jarak, box plot tarif/durasi per borough,
  tabel pencilan IQR, komposisi metode pembayaran.
- Tab **Wilayah & Zona**: Top-N zona penjemputan, rute terpopuler, ringkasan borough,
  ranking zona per bulan.
- Tab **Tabel Data Detail**: cuplikan data dan tombol unduh CSV.

## 2:15–3:15 — Insight Utama
Sebutkan 3–4 temuan konkret dari data final, misalnya:
- borough dengan volume perjalanan dan pendapatan terbesar,
- jam dan hari tersibuk,
- zona penjemputan teratas dan rute favorit,
- persentase pencilan tarif/durasi per borough,
- perbedaan rata-rata tip antar metode pembayaran.
(Ganti angka contoh dengan angka sebenarnya yang tampil di dashboard.)

## 3:15–4:00 — Penutup
- Ringkas keterbatasan: data hanya Januari–Juni 2024, dashboard memakai sampel 50.000
  perjalanan untuk box plot, tabel detail, dan deteksi anomali.
- Sebutkan tautan dashboard Streamlit Community Cloud, dataset HuggingFace, dan repositori GitHub.
- Ucapan terima kasih.

## Tips Rekaman
- Rekam dengan resolusi 1080p, browser fullscreen, zoom 100%.
- Gunakan data final (bukan data sintetis) agar insight meyakinkan.
- Latihan sekali sebelum merekam; jaga tempo bicara agar total 3–5 menit.
- Upload ke YouTube (unlisted) atau Google Drive (akses lihat), lalu tempel tautannya ke README.
