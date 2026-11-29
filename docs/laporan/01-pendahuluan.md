# BAB 1 PENDAHULUAN

## 1.1 Latar Belakang

Warung dan kafe kecil di Indonesia umumnya masih mencatat penjualan secara
manual: nominal ditulis di buku, atau bahkan hanya diingat. Cara ini bertahan
karena sederhana, tetapi menyimpan tiga masalah yang muncul berulang.

Pertama, **stok tidak pernah benar-benar diketahui**. Barang keluar lewat
penjualan bercampur dengan barang yang rusak, dipakai sendiri, atau salah hitung.
Tanpa catatan keluar-masuk, pemilik baru menyadari selisih stok saat barang sudah
habis, dan pada titik itu penyebabnya sudah tidak bisa ditelusuri.

Kedua, **omzet harian tidak tersedia saat dibutuhkan**. Pemilik yang ingin tahu
"hari ini dapat berapa?" harus menjumlah ulang catatan, dan hasilnya sering
berbeda dari uang di laci. Perbedaan kecil yang dibiarkan menumpuk menjadi
kebocoran yang tidak terlihat.

Ketiga, **harga mudah berubah tanpa jejak**. Ketika harga kulakan naik, harga
jual diubah. Transaksi lama yang tercatat memakai harga baru, sehingga laba
bulan lalu dihitung dengan angka yang salah. Kesalahan ini tidak bisa
diperbaiki setelahnya karena harga lama sudah tidak tersimpan di mana pun.

Aplikasi kasir (Point of Sale, POS) menjawab ketiganya sekaligus: setiap
penjualan mengurangi stok dan menulis jejak mutasi, omzet harian dihitung
otomatis dari transaksi yang tercatat, dan harga disalin ke baris transaksi pada
saat kejadian sehingga riwayat tidak berubah. KASIRKU dibangun sebagai
implementasi dari gagasan tersebut untuk skala satu warung: satu terminal, satu
keranjang, satu struk, tanpa server basis data terpisah dan tanpa langkah build
JavaScript yang rumit dipasang di komputer warung.

## 1.2 Rumusan Masalah

Berdasarkan latar belakang di atas, rumusan masalah proyek ini adalah:

1. Bagaimana merancang aplikasi kasir yang mencatat penjualan sekaligus
   mengendalikan stok secara konsisten, sehingga stok tidak pernah menjadi
   negatif dan setiap perubahan stok dapat ditelusuri?
2. Bagaimana menyimpan riwayat transaksi sehingga struk dan laba historis tidak
   berubah ketika harga produk diubah di kemudian hari?
3. Bagaimana memisahkan hak akses kasir dan pemilik sehingga pembatalan
   transaksi serta laporan keuangan hanya dapat dilakukan oleh pemilik?
4. Bagaimana menyajikan laporan harian (omzet, laba kotor, produk terlaris)
   yang dapat langsung dipakai dan diekspor ke spreadsheet?

## 1.3 Tujuan

1. Membangun aplikasi kasir berbasis web yang berjalan pada satu komputer
   warung dengan dua perintah: menyiapkan basis data dan menjalankan server.
2. Menerapkan aturan bisnis stok dan uang secara terpusat di lapisan *service*,
   sehingga aturan yang sama berlaku pada semua jalur pemakaian.
3. Menyediakan mekanisme *void* (pembatalan) yang mengembalikan stok tanpa
   menghapus riwayat transaksi.
4. Menyediakan laporan harian beserta ekspor CSV, dan membuktikan kebenarannya
   melalui pengujian otomatis.

## 1.4 Batasan Masalah

Batasan berikut adalah keputusan lingkup, bukan kekurangan yang terlewat. Semua
butir juga tercantum pada bagian "Batasan yang diketahui" di `README.md`
sehingga dokumen dan kode menyatakan hal yang sama.

1. **Satu terminal, satu kasir aktif.** Basis data memakai SQLite; beberapa
   kasir yang menulis bersamaan akan saling mengunci. Skala lebih besar
   memerlukan PostgreSQL.
2. **Tanpa migrasi skema.** Tabel dibuat dengan `create_all`. Perubahan skema
   setelah ada data produksi memerlukan Alembic, yang belum disertakan.
3. **Tanpa proteksi CSRF.** Formulir mengandalkan cookie sesi `HttpOnly` dan
   `SameSite=Lax`. Cukup untuk proyek kuliah, belum standar produksi.
4. **Struk dicetak melalui peramban** menggunakan CSS `@media print`, bukan
   integrasi printer thermal ESC/POS.
5. **Tanpa pemindai barcode.** Produk dipilih dengan pencarian nama atau SKU.
6. **Tanpa multi-outlet, pelanggan langganan, pesanan pembelian, atau retur
   sebagian.** Pembatalan yang tersedia adalah void penuh atas satu transaksi.
7. **Uang disimpan sebagai bilangan bulat Rupiah.** Rupiah tidak memiliki
   pecahan yang beredar, sehingga tidak ada pembulatan tersembunyi; pajak
   bawaan 0 karena warung umumnya tidak memungut PPN.

## 1.5 Manfaat

**Bagi pemilik warung.** Stok dan omzet harian tersedia tanpa menghitung ulang;
transaksi yang salah dapat dibatalkan dengan stok kembali secara otomatis; laba
kotor harian dapat dilihat sebelum menutup toko.

**Bagi kasir.** Alur kerja menjadi tiga langkah: cari produk, masukkan ke
keranjang, bayar. Struk tercetak dengan kembalian yang sudah dihitung.

**Bagi penulis.** Proyek ini menjadi latihan menerapkan siklus rekayasa
perangkat lunak secara utuh: menurunkan kebutuhan menjadi user story, merancang
basis data dan diagram UML, menulis kode berlapis, lalu membuktikan perilakunya
dengan 120 pengujian otomatis.

## 1.6 Sistematika Penulisan

- **Bab 1 Pendahuluan** — latar belakang, rumusan masalah, tujuan, batasan,
  manfaat.
- **Bab 2 Landasan Teori** — POS, arsitektur perangkat lunak, user story, UML,
  dan teknologi yang dipakai.
- **Bab 3 Analisis dan Perancangan** — kebutuhan fungsional dan nonfungsional,
  use case, activity, sequence, class diagram, ERD, dan rancangan antarmuka.
- **Bab 4 Implementasi** — lingkungan, struktur berkas, keterlacakan kebutuhan
  ke kode, dan potongan kode untuk aturan-aturan inti.
- **Bab 5 Pengujian dan Kesimpulan** — tabel pengujian black box, inventaris
  pengujian unit dengan keluaran nyata, kesimpulan, dan saran.