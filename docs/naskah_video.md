# Naskah Video Presentasi (3–4 Menit)

Target durasi **4 menit**. Di bawah 3:00 atau di atas 4:15, nilai video dikurangi 10.
Segmen mengikuti bagian **Video Presentasi** di [`README.md`](../README.md), dan waktu bicara kedua
penyaji seimbang, masing-masing sekitar 2 menit.

| Waktu | Segmen | Penyaji |
|---|---|---|
| 0:00–0:27 | Pembuka | Fitrah |
| 0:27–1:25 | Pipeline data | Ega (Data Backend) |
| 1:25–2:57 | Demo dashboard | Fitrah (Aplikasi Frontend) |
| 2:57–3:28 | Repo dan deploy | Ega (Maintainer) |
| 3:28–4:00 | Etika dan penutup | Ega |

## 1. Pembuka (Fitrah, 0:00–0:27)

**Layar:** bagian atas dashboard, dengan wajah kedua penyaji terlihat.

> Halo, perkenalkan, saya Tengku Rabbani Fitrah Jayakaton, bagian aplikasi frontend. Bersama saya
> ada Muhammad Ega Faiz Fadlillah, bagian data backend dan maintainer. Proyek kami adalah dashboard
> analitik taksi kuning New York. Pertanyaannya, kapan dan di mana taksi paling dibutuhkan? Datanya
> dari TLC, Januari sampai Juni 2024, sekitar 19,7 juta perjalanan dalam 378 megabita Parquet. Ega
> akan menjelaskan pengolahan datanya.

## 2. Pipeline data (Ega, 0:27–1:25)

**Layar:** diagram di `docs/architecture.md`, lalu `scripts/build_dataset.py`.

> Terima kasih, saya Ega. Data mentah dari TLC berjumlah 20,3 juta baris. Data ini kami bersihkan
> dengan DuckDB. Baris dengan jarak, tarif, durasi, atau tanggal yang tidak wajar kami buang, begitu
> juga baris ganda. Totalnya sekitar 3,3 persen.

**Layar:** halaman dataset di HuggingFace, lalu `query_ringkasan_borough` di `src/queries.py`.

> Hasilnya disimpan sebagai Parquet per bulan di HuggingFace, dan dashboard membacanya langsung dari
> sana. Contohnya kueri ini, yang menghitung jumlah perjalanan dan rata-rata tarif per borough.
> Perhitungannya dikerjakan DuckDB, jadi hanya ringkasannya yang masuk ke aplikasi dan memorinya
> tetap hemat.

**Layar:** tabel hasil model di bagian **Prediksi Permintaan Taksi** di README.

> Kami juga melatih model gradient boosting untuk memprediksi jumlah penjemputan per zona per jam,
> sehari ke depan. Model diuji dengan data Juni yang tidak dipakai saat melatih. RMSE-nya 17,5, atau
> 28 persen lebih rendah daripada memakai angka minggu lalu. Sekarang Fitrah akan menunjukkan
> dashboardnya.

## 3. Demo dashboard (Fitrah, 1:25–2:57)

**Tunjuk alamat `nyc-taxi-2024.streamlit.app` (bukan localhost), lalu kartu KPI.**

> Ini dashboard kami yang sudah live di Streamlit Cloud. Kartu di bagian atas merangkum keseluruhan
> data, sebelum ada filter yang dipakai. Total pendapatannya 552,4 juta dolar, dan tip pengguna kartu
> kredit rata-rata 25,3 persen dari tarif.

**Gulir ke grafik "Jumlah perjalanan per jam".**

> Insight pertama tentang jam sibuk. Permintaan memuncak pukul enam sore, sekitar 1,4 juta perjalanan
> selama enam bulan. Itu 12,6 kali jam tersepi, yaitu pukul empat pagi. Kalau dilihat per hari, waktu
> terpadatnya adalah Kamis pukul enam sore. Artinya, operator sebaiknya menyiapkan armada terbanyak
> menjelang jam enam sore.

**Tunjuk grafik "Porsi perjalanan pukul 00.00–04.59".**

> Insight kedua tentang dini hari. Di hari Minggu, dini hari menyumbang 18,8 persen perjalanan, tetapi
> di hari Selasa hanya 2,4 persen. Jadi, jadwal sif malam perlu dibedakan, lebih banyak di akhir pekan
> daripada di hari kerja.

**Di panel samping, sisakan Queens pada filter borough.**

> Insight ketiga tentang wilayah. Saya pilih Queens saja, dan semua angkanya ikut berubah. Queens hanya
> 8,8 persen penjemputan, tetapi menghasilkan sekitar 22,8 persen pendapatan. Rata-rata tarifnya
> 53 dolar, sedangkan Manhattan sekitar 16 dolar. Kemungkinan besar karena bandara JFK dan LaGuardia
> ada di sana, sehingga perjalanannya lebih jauh.

**Kembalikan semua borough, ubah tanggal, lalu buka tab "Zona & rute".**

> Dashboard juga bisa difilter menurut tanggal dan metode pembayaran. Setiap kali filter diubah, kartu
> dan grafiknya dihitung ulang. Di tab ini terlihat zona dan rute terpopuler. Selanjutnya, Ega akan
> menjelaskan repo dan deploy.

## 4. Repo dan deploy (Ega, 2:57–3:28)

**Layar:** [PR 5](https://github.com/egafaiz/tugas2-abd-2026/pull/5) dengan review dan CI hijau, lalu
aturan proteksi `main`.

> Sebagai maintainer, saya mengatur agar setiap perubahan masuk lewat pull request, seperti contoh ini.
> Branch main dilindungi: perlu persetujuan anggota lain, dan CI harus hijau. CI ini memeriksa kode dan
> menjalankan test otomatis, sehingga kesalahan ketahuan sebelum digabung.

**Layar:** [Actions](https://github.com/egafaiz/tugas2-abd-2026/actions), workflow "Jaga Dashboard Tetap
Aktif", lalu [rilis v1.0](https://github.com/egafaiz/tugas2-abd-2026/releases/tag/v1.0).

> Setelah merge, Streamlit Cloud memperbarui aplikasi secara otomatis. Ada juga workflow terjadwal yang
> membuka dashboard setiap enam jam supaya tidak tidur. Versi akhirnya kami tandai sebagai rilis v1.0.

## 5. Etika dan penutup (Ega, 3:28–4:00)

**Layar:** bagian **Etika Data dan UU PDP** di README, lalu dashboard dengan wajah kedua penyaji.

> Dari sisi etika, data ini tidak memuat nama atau nomor kartu. Namun, waktu dan zona jemput bisa dipakai
> menebak perjalanan seseorang. Sesuai semangat UU PDP, kami hanya menyimpan kolom yang perlu.
> Keterbatasannya, data hanya mencakup taksi kuning selama enam bulan, dan tip tunai tidak tercatat.
>
> Kesimpulannya, siapkan armada menjelang jam enam sore, tambah sif malam di akhir pekan, dan perhatikan
> Queens. Sekian dari kami, terima kasih.
