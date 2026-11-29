# User Story — KASIRKU

Dokumen ini adalah sumber kebutuhan utama proyek. Setiap user story punya
kriteria penerimaan (AC) yang bisa diuji, rute HTTP yang mengimplementasikannya,
dan berkas uji yang membuktikannya. Tabel di akhir Bab 3 dan Bab 4 laporan
merujuk balik ke penomoran di sini.

## Aktor

| Aktor | Deskripsi |
|---|---|
| **Admin / Pemilik** | Mengelola produk, kategori, stok masuk, melakukan void, dan membaca laporan. |
| **Kasir** | Menjalankan layar kasir, membuat transaksi, dan mencetak struk. |

Pemisahan hak akses diperiksa di server (`require_admin`), bukan hanya dengan
menyembunyikan menu. Kasir yang mengetik URL admin secara langsung mendapat
HTTP 403.

## US-01 — Login dengan peran

**Sebagai** kasir, **saya ingin** masuk dengan username dan password, **agar**
hanya staf yang boleh mencatat penjualan dan hanya pemilik yang boleh mengubah
data.

- Kredensial salah menghasilkan pesan galat dan tidak membuat sesi.
- Login berhasil mengarahkan ke `/dashboard`; menu yang tampil menyesuaikan peran.
- Setiap rute terlindungi mengarahkan pengguna anonim ke `/login`.
- Kata sandi disimpan sebagai hash bcrypt, tidak pernah sebagai teks biasa.

Rute: `GET/POST /login`, `GET /logout`
Uji: `tests/test_auth.py`, `tests/test_security.py`

## US-02 — Kelola produk & kategori

**Sebagai** admin, **saya ingin** menambah, mengubah, menonaktifkan, dan mencari
produk serta kategori, **agar** katalog dan harga tetap benar.

- Produk memiliki SKU (unik), nama, kategori, harga jual, harga pokok, stok,
  satuan, dan status aktif.
- Pencarian mencocokkan nama atau SKU.
- Produk nonaktif hilang dari grid kasir tetapi tetap muncul di struk lama.
- Stok tidak diubah lewat formulir produk; perubahan stok hanya lewat restock
  (US-03) supaya ada jejak audit.

Rute: `GET /products`, `GET/POST /products/new`, `GET/POST /products/{id}/edit`,
`POST /products/{id}/toggle`, `POST /categories`
Uji: `tests/test_products_router.py`, `tests/test_models.py`

## US-03 — Stok masuk (restock)

**Sebagai** admin, **saya ingin** mencatat barang datang, **agar** perubahan stok
bisa ditelusuri, bukan ditimpa diam-diam.

- Restock menambah baris `stock_movements` dengan alasan `restock` dan stok akhir.
- Stok produk tidak pernah boleh bernilai negatif (dijaga constraint basis data).

Rute: `POST /products/{id}/restock`
Uji: `tests/test_products_router.py`, `tests/test_models.py`

## US-04 — Transaksi penjualan

**Sebagai** kasir, **saya ingin** mencari produk, menyusun keranjang, mengatur
jumlah, memberi diskon, menerima pembayaran, dan melihat kembalian, **agar**
pelanggan terlayani dalam hitungan detik.

- Tidak bisa menambah melebihi stok tersedia; perubahan jumlah menghormati stok.
- Total baris = jumlah × harga satuan; subtotal = jumlah seluruh baris.
- Keranjang bertahan saat halaman dimuat ulang dalam satu sesi.
- Checkout ditolak bila uang dibayar kurang dari total.
- Checkout berhasil menulis penjualan, item, mutasi stok, dan mengurangi stok
  dalam satu transaksi basis data, lalu mengarahkan ke struk.

Rute: `GET /pos`, `POST /pos/add`, `POST /pos/update`, `POST /pos/remove`,
`POST /pos/clear`, `GET/POST /pos/checkout`
Uji: `tests/test_cart.py`, `tests/test_checkout.py`, `tests/test_pricing.py`

## US-05 — Struk & cetak ulang

**Sebagai** kasir, **saya ingin** struk yang bisa dicetak dan dicetak ulang
berdasarkan nomor invoice, **agar** pelanggan yang kehilangan struk tetap
terlayani.

- Struk memuat identitas toko, nomor invoice, tanggal, kasir, rincian barang,
  subtotal, diskon, total, dibayar, dan kembalian.
- Aturan cetak (CSS `@media print`) menyembunyikan navigasi.
- Cetak ulang berlaku untuk invoice lama dan totalnya tetap sama meskipun harga
  produk sudah berubah, karena harga disimpan saat transaksi terjadi.

Rute: `GET /sales`, `GET /sales/{id}/receipt`
Uji: `tests/test_checkout.py` (snapshot harga), `tests/test_reports.py`

## US-06 — Void transaksi

**Sebagai** admin, **saya ingin** membatalkan transaksi yang salah, **agar**
omzet dan stok hari itu kembali benar.

- Void hanya untuk admin.
- Status berubah menjadi `void`; baris transaksi tidak pernah dihapus.
- Stok dikembalikan sejumlah yang terjual, dibaca dari item transaksi itu
  sendiri, bukan dari stok produk saat ini.
- Setiap pengembalian menulis baris `stock_movements` dengan alasan `void`.
- Void dua kali ditolak.
- Transaksi void tidak dihitung dalam omzet tetapi tetap tampil dengan penanda.

Rute: `POST /sales/{id}/void`
Uji: `tests/test_void.py`

## US-07 — Laporan harian

**Sebagai** admin, **saya ingin** laporan harian, **agar** saya tahu omzet, laba
kotor, dan barang yang paling laku.

- Memilih tanggal; menampilkan jumlah transaksi, omzet, laba kotor
  (Σ (harga jual − harga pokok) × jumlah), total diskon, item terjual, 5 produk
  terlaris, dan rincian metode pembayaran.
- Transaksi void dikecualikan.
- Ekspor CSV berisi satu baris per item terjual pada tanggal tersebut.

Rute: `GET /reports/daily`, `GET /reports/daily.csv`
Uji: `tests/test_reports.py`

## Matriks keterlacakan

| Story | Rute utama | Service | Uji | Jumlah uji |
|---|---|---|---|---|
| US-01 | `/login`, `/logout` | `security.py`, `deps.py` | `test_auth.py`, `test_security.py` | 24 |
| US-02 | `/products*`, `/categories` | `routers/products.py` | `test_products_router.py`, `test_models.py` | 26 |
| US-03 | `/products/{id}/restock` | `routers/products.py` | `test_products_router.py` | — |
| US-04 | `/pos*` | `services/cart.py`, `services/checkout.py`, `services/pricing.py` | `test_cart.py`, `test_checkout.py`, `test_pricing.py` | 46 |
| US-05 | `/sales`, `/sales/{id}/receipt` | `routers/sales.py` | `test_checkout.py` | — |
| US-06 | `/sales/{id}/void` | `services/void.py` | `test_void.py` | 7 |
| US-07 | `/reports/daily`, `/reports/daily.csv` | `services/reports.py` | `test_reports.py` | 14 |
| — | data demo konsisten | `scripts/seed.py` | `test_seed_invariants.py` | 3 |

Total: **120 pengujian**, seluruhnya lulus (`python -m pytest`).