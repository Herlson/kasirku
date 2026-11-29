# Use Case Diagram — KASIRKU

Mermaid tidak memiliki tipe diagram use case, jadi diagram ini digambar dengan
`flowchart` yang memakai konvensi use case: aktor sebagai kotak, use case sebagai
elips, dan garis asosiasi tanpa panah. Semantiknya benar meskipun bentuknya bukan
notasi UML 2.x yang ketat.

```mermaid
flowchart LR
    Admin(["Admin / Pemilik"])
    Kasir(["Kasir"])

    UC1([US-01 Login])
    UC2([US-02 Kelola Produk & Kategori])
    UC3([US-03 Stok Masuk])
    UC4([US-04 Transaksi Penjualan])
    UC5([US-05 Cetak & Cetak Ulang Struk])
    UC6([US-06 Void Transaksi])
    UC7([US-07 Laporan Harian & Ekspor CSV])
    UC8([Logout])

    Admin --- UC1
    Admin --- UC2
    Admin --- UC3
    Admin --- UC6
    Admin --- UC7
    Admin --- UC8

    Kasir --- UC1
    Kasir --- UC4
    Kasir --- UC5
    Kasir --- UC8

    UC4 -.->|include| UC1
    UC6 -.->|include| UC1
    UC2 -.->|include| UC1
    UC3 -.->|include| UC1
    UC7 -.->|include| UC1
    UC5 -.->|include| UC4
```

## Aktor dan hak akses

| Use case | Admin | Kasir | Penjagaan di kode |
|---|---|---|---|
| US-01 Login | ya | ya | `current_user`, sesi cookie bertanda tangan |
| US-02 Kelola produk | ya | **tidak** | `require_admin` → HTTP 403 |
| US-03 Stok masuk | ya | **tidak** | `require_admin` |
| US-04 Transaksi | ya | ya | `require_user` |
| US-05 Struk | ya | ya | `require_user` |
| US-06 Void | ya | **tidak** | `require_admin` |
| US-07 Laporan | ya | **tidak** | `require_admin` |
| Logout | ya | ya | menghapus cookie sesi |

## Skenario use case utama

### UC-04 Transaksi Penjualan

| Bagian | Isi |
|---|---|
| Aktor | Kasir |
| Prakondisi | Kasir sudah login; produk aktif memiliki stok |
| Pemicu | Pelanggan membawa barang ke kasir |
| Alur utama | 1. Kasir membuka `/pos`. 2. Mencari produk (nama/SKU). 3. Menambahkan produk ke keranjang. 4. Menyesuaikan jumlah bila perlu. 5. Klik "Lanjut ke pembayaran". 6. Memilih metode bayar, mengisi uang diterima, memberi diskon bila ada. 7. Sistem memvalidasi stok, menghitung total, menyimpan transaksi, mengurangi stok. 8. Sistem menampilkan struk. |
| Alur alternatif | 4a. Jumlah melebihi stok → sistem menandai baris dan menolak checkout. 7a. Uang dibayar < total → transaksi ditolak dengan pesan nominal kurang. 7b. Nomor invoice bentrok → sistem mengulang hingga 3 kali lalu memberi pesan. |
| Pascakondisi | Satu baris `sales`, n baris `sale_items`, n baris `stock_movements` alasan `sale`, stok berkurang |

### UC-06 Void Transaksi

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Prakondisi | Sudah login sebagai admin; transaksi berstatus `paid` |
| Alur utama | 1. Admin membuka `/sales`. 2. Memilih transaksi. 3. Menekan "Void". 4. Sistem mengembalikan stok dari item transaksi, menulis mutasi `void`, mengubah status menjadi `void`. 5. Daftar transaksi menampilkan penanda void. |
| Alur alternatif | 3a. Transaksi sudah void → ditolak, tidak ada perubahan stok. 3b. Kasir menekan URL void → HTTP 403. |
| Pascakondisi | Stok kembali seperti sebelum transaksi; transaksi hilang dari omzet tetapi tetap tersimpan |

### UC-07 Laporan Harian

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Prakondisi | Sudah login sebagai admin |
| Alur utama | 1. Admin membuka `/reports/daily`. 2. Memilih tanggal. 3. Sistem menghitung omzet, laba kotor, diskon, item terjual, 5 produk terlaris, dan rincian metode bayar dari transaksi `paid` pada hari itu. 4. Admin dapat mengunduh CSV. |
| Alur alternatif | 3a. Tidak ada transaksi → kartu menampilkan nol dan pesan "Belum ada penjualan". |
| Pascakondisi | Tidak ada perubahan data (operasi baca) |