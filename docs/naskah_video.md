# Naskah Video Presentasi (3–4 Menit)

Target durasi **3 menit 40 detik**. Di bawah 3:00 atau di atas 4:15, nilai video dikurangi 10.
Segmen dan waktunya mengikuti bagian **Video Presentasi** di [`README.md`](../README.md).

Kalimat di bawah adalah contoh. Ucapkan dengan kata-kata sendiri, karena penjelasan masing-masing
dinilai sebagai **Pemahaman perorangan**. Ega dan Tengku harus sama-sama terlihat dan bersuara.

| Waktu | Segmen | Penyaji |
|---|---|---|
| 0:00–0:20 | Pembuka | Ega dan Tengku |
| 0:20–1:00 | Pipeline data | Ega (Data Backend) |
| 1:00–2:30 | Demo dashboard | Tengku (Aplikasi Frontend) |
| 2:30–3:10 | Repo dan deploy | Ega (Maintainer) |
| 3:10–3:40 | Etika dan penutup | Tengku, lalu Ega |

## Yang harus dilengkapi sebelum merekam

- [ ] **Model dan metrik evaluasi** di segmen pipeline, setelah analitik lanjutan masuk `main`.
- [ ] **Penanganan duplikat** di segmen pipeline. Cocokkan lagi semua angka di naskah ini dengan
      dashboard, karena jumlah baris bisa berubah jika ada duplikat yang dibuang.
- [ ] Workflow **Jaga Dashboard Tetap Aktif** sudah punya run hijau.
- [ ] Rilis **v1.0** sudah bisa ditampilkan.

## 0:00–0:20 — Pembuka (Ega dan Tengku)

**Layar:** bagian atas dashboard, dengan wajah kedua penyaji terlihat.

> **Ega:** "Halo, saya Muhammad Ega Faiz Fadlillah, Data Backend dan Maintainer."
>
> **Tengku:** "Saya Tengku Rabbani Fitrah Jayakaton, Aplikasi Frontend. Pertanyaan kami: kapan dan
> di mana taksi New York paling dibutuhkan? Datanya dari TLC, Januari sampai Juni 2024, berisi
> sekitar 19,7 juta perjalanan dalam 378 megabita Parquet."

## 0:20–1:00 — Pipeline data (Ega)

**Layar:** diagram di `docs/architecture.md`, lalu `scripts/build_dataset.py`, halaman dataset di
HuggingFace, dan fungsi `query_ringkasan_borough` di `src/queries.py`.

> "Data mentah dari TLC dibersihkan dengan DuckDB. Jarak, tarif, durasi, dan tanggal yang tidak
> wajar dibuang. Hasilnya disimpan sebagai Parquet per bulan, lalu diunggah ke HuggingFace Datasets.
>
> Dashboard membaca Parquet itu langsung lewat DuckDB. Contohnya kueri ini, yang menghitung jumlah
> perjalanan dan rata-rata tarif per borough. Nilai filternya dikirim sebagai parameter, dan hanya
> hasil ringkasannya yang masuk ke aplikasi, jadi memorinya tetap hemat."

> **[BELUM TERISI: penanganan duplikat]** satu kalimat tentang aturan dan jumlah baris yang dibuang.
>
> **[BELUM TERISI: analitik lanjutan]** dua kalimat: apa yang diprediksi, pembagian data latih dan
> uji, lalu metriknya dan apa artinya.

## 1:00–2:30 — Demo dashboard (Tengku)

**Layar:** https://nyc-taxi-2024.streamlit.app dengan alamatnya terlihat, bukan localhost.

| Waktu | Yang dilakukan | Yang diucapkan |
|---|---|---|
| 1:00–1:15 | Tunjukkan alamat dan empat kartu KPI. | "Ini dashboard kami yang sudah live. Total pendapatannya 552,4 juta dolar, dan tip pengguna kartu kredit rata-rata 25,3 persen." |
| 1:15–1:35 | Gulir ke grafik **Jumlah perjalanan per jam**. | "Permintaan memuncak pukul enam sore, sekitar 1,4 juta perjalanan. Itu 12,6 kali jam tersepi, pukul empat pagi. Jadi armada terbanyak sebaiknya siap menjelang jam enam." |
| 1:35–1:50 | Tunjuk grafik **Porsi perjalanan pukul 00.00–04.59**. | "Dini hari berbeda. Porsinya 18,8 persen di hari Minggu, tetapi hanya 2,4 persen di hari Selasa. Sif malam lebih berguna di akhir pekan." |
| 1:50–2:15 | Di panel samping, sisakan **Queens** pada filter borough. Tunjukkan KPI berubah. | "Sekarang saya pilih Queens saja. Porsinya hanya 8,8 persen penjemputan, tetapi rata-rata tarifnya 53 dolar, sedangkan Manhattan sekitar 16 dolar. Kemungkinan besar karena ada bandara JFK dan LaGuardia." |
| 2:15–2:30 | Ubah rentang tanggal, lalu buka tab **Zona & rute**. | "Filter tanggal dan metode pembayaran juga mengubah semua grafik. Di tab ini terlihat zona dan rute terpopuler." |

## 2:30–3:10 — Repo dan deploy (Ega)

**Layar, berurutan:** daftar pull request yang sudah di-merge, satu PR dengan review Tengku dan CI
hijau (misalnya PR 5), aturan proteksi `main`, tab Actions, lalu halaman Releases.

> "Setiap perubahan masuk lewat pull request. Branch main dilindungi: perlu persetujuan satu
> anggota lain, dan CI harus hijau. CI ini menjalankan pemeriksaan kode dan test otomatis.
>
> Setelah merge, Streamlit Cloud memperbarui aplikasi sendiri. Workflow terjadwal juga membuka
> dashboard setiap enam jam supaya tidak tidur. Versi akhirnya kami tandai sebagai rilis v1.0."

## 3:10–3:40 — Etika dan penutup (Tengku, lalu Ega)

**Layar:** bagian **Etika Data dan UU PDP** di README, lalu kembali ke dashboard.

> **Tengku:** "Data ini tidak memuat nama atau nomor kartu. Namun, orang yang tahu waktu dan zona
> jemput seseorang bisa menebak perjalanannya. Sesuai semangat UU PDP, kami hanya menyimpan kolom
> yang perlu dan menampilkan lokasi per zona. Keterbatasannya, data hanya mencakup taksi kuning
> selama enam bulan, dan tip tunai tidak tercatat."
>
> **Ega:** "Kesimpulannya, siapkan armada menjelang pukul enam sore, tambah sif malam di akhir
> pekan, dan perhatikan Queens. Terima kasih."

## Tips rekaman

- Buka dashboard beberapa menit sebelum merekam. Pemuatan pertama bisa memakan waktu sekitar 2 menit.
- Coba dulu semua filter yang akan dipakai, supaya hasilnya muncul lebih cepat saat direkam.
- Siapkan setiap halaman di tab browser terpisah sesuai urutan segmen.
- Rekam layar 1080p dan pastikan suara kedua penyaji jelas.
- Latihan sekali dengan stopwatch. Jika lewat dari 4:00, persingkat bagian 2:15–2:30 dulu.
- Unggah ke YouTube (*unlisted*) atau Google Drive yang bisa dibuka siapa saja. Coba tautannya di
  jendela penyamaran, lalu isi **Video Presentasi** di bagian **Tautan Produk Data** di README.
