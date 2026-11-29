# BAB 5 PENGUJIAN DAN KESIMPULAN

Pengujian dilakukan pada dua tingkat. **Pengujian black box** memeriksa perilaku
lewat HTTP sebagaimana dialami pengguna. **Pengujian unit** memeriksa aturan
bisnis secara langsung, termasuk kasus batas yang sulit dipicu lewat antarmuka.
Seluruh hasil di bab ini berasal dari eksekusi nyata, bukan perkiraan.

## 5.1 Pengujian Black Box

Pengujian black box dijalankan melalui `fastapi.testclient.TestClient`, yaitu
permintaan HTTP sungguhan terhadap aplikasi yang sama dengan yang dijalankan
pengguna. Kolom "Hasil aktual" adalah status dan isi respons yang benar-benar
diterima.

### 5.1.1 US-01 Login dan Hak Akses

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-01 | `GET /dashboard` tanpa sesi | Dialihkan ke login | `303`, `Location: /login` | Lulus |
| B-02 | `POST /login` username `admin`, kata sandi `salah` | Ditolak, tidak ada sesi | `401`, tidak ada cookie `kasirku_session` | Lulus |
| B-03 | `POST /login` username tidak terdaftar | Ditolak dengan pesan sama | `401`, pesan identik dengan B-02 | Lulus |
| B-04 | `POST /login` kredensial benar | Sesi dibuat, dialihkan | `303`, `Location: /dashboard` | Lulus |
| B-05 | Login sebagai kasir, buka `/dashboard` | Tidak melihat omzet dan menu produk | Teks "Omzet hari ini" dan tautan `/products` tidak ada | Lulus |
| B-06 | `GET /logout` lalu buka `/dashboard` | Sesi berakhir | `303` ke `/login` | Lulus |

### 5.1.2 US-02 dan US-03 Produk serta Stok Masuk

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-07 | Kasir membuka `/products` | Ditolak, bukan hanya disembunyikan | `403` "Halaman ini hanya untuk admin." | Lulus |
| B-08 | Admin menambah produk dengan SKU baru | Produk tersimpan, stok awal tercatat sebagai mutasi | `303`, produk tampil; satu baris `stock_movements` alasan `restock` | Lulus |
| B-09 | Admin menambah produk dengan SKU yang sudah ada | Ditolak dengan pesan, formulir dipertahankan | `400`, pesan galat, data isian tidak hilang | Lulus |
| B-10 | Admin mengisi harga `-1000` | Ditolak | `400`, pesan validasi | Lulus |
| B-11 | Admin mengisi harga `abc` | Ditolak | `400`, pesan "harus berupa angka" | Lulus |
| B-12 | Admin restock 5 unit | Stok bertambah 5, mutasi tercatat | Stok +5, baris mutasi `restock` dengan `stock_after` benar | Lulus |
| B-13 | Admin restock 0 atau negatif | Ditolak | `400`, stok tidak berubah | Lulus |
| B-14 | Admin menonaktifkan produk | Produk hilang dari grid kasir, tetap di struk lama | Produk tidak muncul di `/pos`, riwayat tetap utuh | Lulus |
| B-15 | Kasir memanggil `/products/1/restock` | Ditolak | `403` | Lulus |

### 5.1.3 US-04 Transaksi Penjualan

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-16 | Tambah produk yang sama dua kali | Satu baris, jumlah diakumulasi | Satu baris, `qty` bertambah | Lulus |
| B-17 | Ubah jumlah menjadi 0 | Baris keranjang dihapus | Baris hilang dari keranjang | Lulus |
| B-18 | Checkout dengan uang kurang | Ditolak, transaksi tidak tersimpan | `400` "Uang dibayar kurang…", jumlah `sales` tidak berubah | Lulus |
| B-19 | Checkout jumlah melebihi stok | Ditolak, stok tidak berubah | `400` "Stok … tidak cukup: diminta X, tersedia Y" | Lulus |
| B-20 | Checkout dengan uang pas | Diterima, kembalian 0 | `303` ke struk, `change_amount = 0` | Lulus |
| B-21 | Checkout berhasil | Stok berkurang, mutasi tercatat, struk tampil | Stok −qty, satu mutasi `sale` per item, `303` ke `/sales/{id}/receipt` | Lulus |
| B-22 | Checkout keranjang kosong | Ditolak | `303` ke `/pos` (tanpa penulisan data) | Lulus |
| B-23 | Diskon 10% atas subtotal Rp 45.000 | Diskon Rp 4.500, total Rp 40.500 | Sesuai | Lulus |
| B-24 | Diskon nominal lebih besar dari subtotal | Dibatasi sebesar subtotal | Total 0, tidak negatif | Lulus |

### 5.1.4 US-05 Struk

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-25 | Buka `/sales/{id}/receipt` | Struk memuat identitas toko, invoice, item, total, bayar, kembali | Semua elemen tampil (lihat gambar 08-struk) | Lulus |
| B-26 | Cetak ulang setelah harga produk diubah | Total sama dengan transaksi asli | `unit_price` baris transaksi tidak berubah | Lulus |
| B-27 | Buka struk dengan id tidak ada | Dialihkan, bukan galat server | `303` ke `/sales` | Lulus |

### 5.1.5 US-06 Void

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-28 | Admin void transaksi lunas | Status `void`, stok kembali | Status berubah, stok +qty, mutasi `void` tercatat | Lulus |
| B-29 | Void transaksi yang sama dua kali | Ditolak, stok tidak bertambah dua kali | Void kedua tidak menambah stok | Lulus |
| B-30 | Kasir memanggil `/sales/{id}/void` | Ditolak | `403` | Lulus |
| B-31 | Lihat transaksi void di daftar | Tetap ada dengan penanda | Baris tampil, bertanda VOID, tidak dihitung omzet | Lulus |
| B-32 | Void setelah transaksi | Baris penjualan tetap ada | `sales` tidak dihapus, item utuh | Lulus |

### 5.1.6 US-07 Laporan

| No | Input | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| B-33 | Laporan tanggal tanpa transaksi | Semua nol, pesan kosong | Omzet 0, laba 0, item 0, "Belum ada penjualan" | Lulus |
| B-34 | Laporan tanggal berisi 3 transaksi (1 void) | Hanya 2 transaksi lunas dihitung | Omzet Rp 76.500, 2 transaksi, 1 void dikecualikan | Lulus |
| B-35 | Laba kotor memakai harga pokok saat transaksi | Perubahan harga pokok tidak mengubah laba historis | Laba Rp 15.000, tetap setelah `cost_price` diubah | Lulus |
| B-36 | Unduh CSV | Header + satu baris per item, tanpa baris void | Header 11 kolom, baris sesuai item lunas | Lulus |
| B-37 | Kasir membuka `/reports/daily` | Ditolak | `403` | Lulus |

Ringkasan: **37 skenario black box, seluruhnya lulus.**

## 5.2 Pengujian Unit

### 5.2.1 Inventaris

| Berkas | Fokus | Jumlah |
|---|---|---|
| `tests/test_auth.py` | login, sesi, pemisahan peran, logout | 13 |
| `tests/test_security.py` | hash bcrypt, batas 72 byte, token sesi, token rusak/kadaluarsa | 11 |
| `tests/test_cart.py` | tambah/ubah/hapus baris, batas jumlah, hitung item | 13 |
| `tests/test_pricing.py` | diskon persen/nominal, pembulatan setengah ke atas, batas diskon, pajak, total | 14 |
| `tests/test_models.py` | constraint: `qty > 0`, stok negatif, FK, status/role tidak sah, snapshot harga | 6 |
| `tests/test_checkout.py` | jalur utama, aturan stok, uang kurang, nomor invoice, snapshot harga | 19 |
| `tests/test_products_router.py` | hak akses, CRUD produk, validasi input, restock | 20 |
| `tests/test_void.py` | status void, pengembalian stok, mutasi, void ganda, data tidak dihapus | 7 |
| `tests/test_reports.py` | agregasi omzet/laba/item, pengecualian void, batas hari, CSV | 14 |
| `tests/test_seed_invariants.py` | konsistensi data seed: stok = Σ mutasi, void punya mutasi lawan | 3 |
| **Total** | | **120** |

### 5.2.2 Keluaran Nyata

Perintah dan keluaran berikut disalin dari eksekusi terakhir pada repositori
yang diserahkan:

```
$ python -m pytest
........................................................................ [ 60%]
................................................                         [100%]
120 passed in 74.04s (0:01:14)
```

Tidak ada pengujian yang dilewati (`skipped`) dan tidak ada `xfail`. Pengujian
memakai basis data sementara di direktori temp (`tests/conftest.py:19-21`),
sehingga `kasirku.db` milik pengguna tidak tersentuh.

### 5.2.3 Pengujian yang Paling Menentukan

Tiga pengujian berikut mewakili aturan yang paling mudah salah pada aplikasi
kasir, dan ketiganya lulus:

1. `test_checkout.py::TestPriceSnapshot::test_later_price_change_does_not_rewrite_history`
   — checkout pada harga Rp 5.000, lalu `product.price` diubah menjadi
   Rp 99.999. Total transaksi dibaca ulang dari `sale_items`, bukan dari produk,
   dan tetap Rp 5.000.
2. `test_void.py::TestVoid::test_double_void_does_not_double_restore_stock`
   — void kedua ditolak, sehingga stok tidak bertambah dua kali.
3. `test_pricing.py::TestDiscount::test_percent_rounds_half_up`
   — Rp 1.005 dengan diskon 10% menghasilkan Rp 101, bukan Rp 100; pembulatan
   "setengah ke atas" berlaku, bukan pembulatan *banker's*.

## 5.3 Kesimpulan

Kembali ke rumusan masalah pada Bab 1:

1. **Pencatatan penjualan yang mengendalikan stok.** Terpenuhi. Pemeriksaan dan
   pengurangan stok berada di `services/checkout.py` dalam satu transaksi basis
   data, dijaga kedua kalinya oleh constraint `CHECK (stock >= 0)`. Setiap
   perubahan stok meninggalkan baris `stock_movements`, dan
   `test_seed_invariants.py` membuktikan stok dapat dihitung ulang dari mutasi.
2. **Riwayat yang tidak berubah saat harga berubah.** Terpenuhi. Harga jual dan
   harga pokok disalin ke `sale_items` saat transaksi; pengujian mengubah harga
   produk setelah checkout dan memastikan struk serta laba tidak berubah.
3. **Pemisahan hak akses.** Terpenuhi. Rute admin dijaga `require_admin` dengan
   respons `403`, bukan sekadar menyembunyikan menu; kasir yang mengetik URL
   admin langsung tetap ditolak.
4. **Laporan harian yang dapat dipakai dan diekspor.** Terpenuhi. Laporan
   menampilkan omzet, laba kotor, diskon, item terjual, produk terlaris, dan
   rincian metode bayar; transaksi void dikecualikan; CSV berisi satu baris per
   item terjual.

Secara keseluruhan, aplikasi berjalan sesuai rancangan: 7 user story
terimplementasi, 120 pengujian otomatis lulus, dan 37 skenario black box lulus.
Yang **belum** dilakukan dan perlu dinyatakan terbuka: repositori belum
diunggah ke GitHub karena kredensial akun belum tersedia, dan identitas penulis
pada halaman judul belum diisi. Kedua hal itu bersifat administratif, bukan
teknis.

## 5.4 Saran Pengembangan

Ditulis menurut urutan manfaat bila proyek dilanjutkan:

1. **Migrasi skema dengan Alembic.** Saat ini `create_all` dipakai; perubahan
   skema pada data nyata akan menghapus data. Alembic adalah langkah pertama
   sebelum aplikasi dipakai warung sungguhan.
2. **PostgreSQL bila ada lebih dari satu kasir.** SQLite mengunci penulisan;
   dua kasir bersamaan akan saling menunggu.
3. **Proteksi CSRF.** Formulir saat ini hanya mengandalkan cookie `SameSite=Lax`.
4. **Peran tambahan dan jejak audit pengguna.** Misalnya supervisor yang boleh
   void tetapi tidak boleh mengubah harga.
5. **Integrasi printer thermal ESC/POS** dan pemindai barcode, agar struk tidak
   lagi bergantung pada dialog cetak peramban.
6. **Retur sebagian** (bukan hanya void penuh), untuk kasus pelanggan
   mengembalikan satu dari beberapa barang.
7. **Ekspor laporan bulanan** dan perbandingan antarperiode, sebagai lanjutan
   alami dari laporan harian yang sudah ada.
8. **Integrasi pembayaran QRIS** melalui penyedia pembayaran, menggantikan
   pencatatan metode bayar manual.