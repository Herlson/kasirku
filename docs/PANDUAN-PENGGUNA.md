# Panduan Singkat KASIRKU

Panduan ini ditulis untuk pemakai, bukan untuk programmer. Tidak ada istilah
teknis yang rumit. Ikuti dari atas ke bawah, dan aplikasi siap dipakai.

## Apa aplikasi ini

KASIRKU adalah aplikasi kasir untuk warung atau kafe. Aplikasi ini mencatat
penjualan, mencetak struk, mengembalikan stok ketika transaksi dibatalkan, dan
membuat laporan harian berisi omzet, laba kotor, dan produk terlaris.

Aplikasi dibuka lewat browser (Chrome, Edge, atau Firefox). Tidak perlu
dipasang di HP, tidak perlu membeli alat apa pun.

## Yang perlu disiapkan (sekali saja)

| Kebutuhan | Keterangan |
|---|---|
| Komputer Windows | Laptop biasa sudah cukup |
| Python 3.11 atau lebih baru | Gratis. Kalau belum ada, lihat langkah di bawah |
| Sambungan internet | Hanya saat pemakaian pertama, untuk mengunduh bahan |

Kalau Python belum terpasang: buka <https://www.python.org/downloads/>,
unduh versi terbaru, jalankan pemasangnya, dan **centang kotak "Add python.exe
to PATH"** pada layar pertama pemasangan. Centang itu penting; kalau terlewat,
aplikasi tidak akan menemukan Python.

## Cara menjalankan aplikasi

Cukup dua langkah:

1. Buka folder aplikasi, lalu **klik dua kali** berkas `JALANKAN-APLIKASI.bat`.
2. Tunggu. Browser akan terbuka sendiri ke alamat `http://127.0.0.1:8000`.

Pemakaian pertama terasa lebih lama (1–2 menit) karena aplikasi menyiapkan
bahan dan contoh data. Pemakaian berikutnya hanya beberapa detik.

Akan muncul jendela hitam berisi tulisan berjalan. **Jendela hitam itu adalah
mesin aplikasinya.** Jangan ditutup selama aplikasi dipakai. Kalau ditutup,
aplikasi berhenti dan browser akan menampilkan pesan tidak bisa tersambung.
Untuk menghentikan aplikasi dengan rapi: klik jendela hitam itu, tekan
`Ctrl` dan `C` bersamaan, lalu tutup jendelanya.

## Akun untuk masuk

| Peran | Nama pengguna | Kata sandi | Bisa apa saja |
|---|---|---|---|
| Admin (pemilik) | `admin` | `admin123` | Semua menu, termasuk produk, laporan, dan pembatalan transaksi |
| Kasir (petugas) | `kasir` | `kasir123` | Menjual, melihat transaksi, mencetak struk |

Kata sandi ini hanya untuk contoh. Untuk warung sungguhan, ganti sebelum
dipakai sehari-hari.

## Alur pemakaian sehari-hari

### 1. Masuk ke aplikasi

Buka alamat di atas, isi nama pengguna dan kata sandi, klik **Masuk**. Setelah
masuk, Anda melihat halaman Dashboard berisi ringkasan hari ini.

### 2. Menjual barang

Buka menu **Kasir**. Ketik nama atau kode barang di kotak pencarian, lalu klik
**Tambah** pada barang yang dibeli. Barang masuk ke keranjang di sebelah kanan.

- Mengubah jumlah: isi angka baru di kotak kecil pada keranjang, klik tombol ↻.
- Membuang satu barang: klik tanda ✕.
- Mengosongkan semuanya: klik **Kosongkan keranjang**.

Kalau jumlah yang diminta melebihi stok, muncul tulisan peringatan. Kurangi
jumlahnya dulu, karena aplikasi akan menolak menyimpan penjualan yang melebihi
stok.

### 3. Membayar dan mencetak struk

Klik **Lanjut ke pembayaran**. Periksa rincian belanjaan, isi **uang dibayar**,
pilih metode (Tunai, QRIS, atau Transfer), dan kalau perlu isi diskon. Klik
**Bayar & cetak struk**.

Struk muncul di layar dan siap dicetak. Klik **Cetak** untuk mengirimnya ke
printer. Struk lama bisa dibuka lagi kapan saja dari menu **Transaksi**, jadi
kalau kertasnya hilang tidak perlu mencatat ulang.

### 4. Membatalkan transaksi (khusus admin)

Buka menu **Transaksi**, cari baris transaksi yang salah, klik **Void**. Akan
muncul pertanyaan konfirmasi; klik OK. Stok barang otomatis kembali, dan
transaksi itu tidak lagi dihitung sebagai penjualan. Transaksinya tidak
dihapus, hanya ditandai batal, sehingga riwayatnya tetap jujur.

### 5. Melihat laporan dan mengunduh ke Excel

Buka menu **Laporan**. Pilih tanggal, lalu klik **Tampilkan**. Anda melihat
omzet, laba kotor, jumlah barang terjual, diskon, produk terlaris, dan rincian
metode pembayaran.

Klik **Unduh CSV** untuk menyimpan laporan hari itu. Berkasnya bisa langsung
dibuka dengan Excel.

### 6. Menambah barang dan menambah stok

Buka menu **Produk**, klik **+ Produk baru** untuk mendaftarkan barang baru
(kode, nama, kategori, harga jual, harga modal, satuan, stok awal).

Untuk menambah stok barang yang sudah ada, isi angka pada kotak kecil di kolom
paling kanan lalu klik tombol **+**. Semua penambahan stok tercatat, sehingga
jumlah stok selalu bisa ditelusuri asal-usulnya.

## Memeriksa aplikasi masih sehat

Ada pemeriksaan otomatis yang menguji 120 hal: hitungan uang, pengurangan stok,
struk, pembatalan, dan pembatasan hak akses.

1. Klik dua kali `JALANKAN-TES.bat`.
2. Tunggu 1–2 menit.
3. Baca baris terakhir.

| Yang tertulis | Artinya | Yang perlu dilakukan |
|---|---|---|
| `120 passed` dan "SEMUA LULUS" | Semua fitur bekerja benar | Tidak ada, aplikasi siap dipakai |
| `failed` dan "ADA PEMERIKSAAN YANG GAGAL" | Ada bagian yang rusak | Kirim tangkapan layar jendelanya ke pembuat aplikasi |

Pemeriksaan ini memakai data sementara, jadi data warung Anda tidak tersentuh.

## Melihat rancangan tampilan (wireframe)

Wireframe adalah gambar rancangan tampilan: kotak dan garis tanpa warna, dibuat
sebelum aplikasi jadi, untuk menyepakati susunan halaman lebih dulu.

| Berkas | Isi |
|---|---|
| `docs\wireframe\wireframe-kasirku.pdf` | Kesembilan layar dalam satu berkas, siap dibaca atau dicetak |
| `docs\wireframe\png\` | Gambar terpisah per layar (bisa dibuka dengan klik dua kali) |
| `docs\wireframe\png\00-semua-layar.png` | Semua layar dalam satu gambar panjang |
| `docs\wireframe\index.html` | Versi bisa diklik, terbuka di browser |

Cara membuka: klik dua kali berkasnya. Untuk PDF dan PNG, Windows langsung
membukanya dengan aplikasi bawaan.

## Laporan lengkap dan dokumen lain

| Berkas | Isi |
|---|---|
| `docs\laporan\kasirku-laporan.docx` | Laporan proyek Bab 1–5, siap cetak |
| `docs\user-stories.md` | Daftar kebutuhan pengguna |
| `docs\uml\` | Diagram rancangan perangkat lunak |
| `README.md` | Petunjuk teknis untuk yang paham pemrograman |

## Kalau ada masalah

| Yang terlihat | Kemungkinan penyebab | Yang perlu dilakukan |
|---|---|---|
| "Python belum terpasang" | Python belum ada di komputer | Unduh di python.org, centang "Add python.exe to PATH" |
| Browser bilang "tidak bisa tersambung" | Jendela hitam sudah ditutup | Jalankan lagi `JALANKAN-APLIKASI.bat` |
| "Gagal mengunduh bahan" | Tidak ada internet | Sambungkan internet, jalankan lagi |
| Layar minta sandi terus | Salah ketik sandi | Gunakan `admin` / `admin123` atau `kasir` / `kasir123` |
| Halaman kosong padahal baru dibuka | Belum ada contoh data | Hapus berkas `kasirku.db`, jalankan lagi `JALANKAN-APLIKASI.bat` |
| Port 8000 sudah dipakai | Aplikasi lain memakai jalur yang sama | Tutup aplikasi lain, atau minta bantuan teknis untuk memindahkan nomor port |

Kalau masalahnya tidak ada di daftar: tutup jendela hitam, jalankan ulang
sekali. Kalau tetap sama, kirim tangkapan layar jendela hitam itu beserta
tulisan terakhirnya.

## Istilah yang mungkin muncul

| Istilah | Arti sederhana |
|---|---|
| Jendela hitam / terminal | Layar tempat aplikasi berjalan; bukan bagian tampilan kasir |
| `127.0.0.1:8000` | Alamat aplikasi di komputer sendiri; bukan alamat internet |
| Venv / `.venv` | Folder berisi bahan-bahan aplikasi, dibuat otomatis |
| pytest | Alat pemeriksa otomatis; menjalankan 120 pemeriksaan |
| Database / `kasirku.db` | Berkas tempat semua data warung tersimpan |
| CSV | Berkas tabel sederhana yang bisa dibuka dengan Excel |
| Void | Membatalkan transaksi; stok dikembalikan, data tidak dihapus |

## Untuk yang paham pemrograman

Bagian ini boleh dilewati kalau tidak diperlukan.

Aplikasi ini dibuat dengan Python 3.11–3.14, FastAPI, SQLAlchemy, Jinja2, dan
SQLite. Tidak perlu memasang server database dan tidak perlu Node.js.

Perintah manual tanpa berkas `.bat`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m scripts.seed
python -m uvicorn app.main:app --reload
python -m pytest
```

Rincian teknis, struktur folder, dan batasan yang diketahui ada di `README.md`.