# Activity Diagram — Checkout

Alur aktivitas `POST /pos/checkout`, titik tempat seluruh aturan uang dan stok
bertemu. Digambar dengan `flowchart` Mermaid: belah ketupat untuk keputusan,
dan semua cabang penolakan bermuara pada satu titik kembali tanpa menulis apa
pun ke basis data.

```mermaid
flowchart TD
    A([Kasir menekan Bayar dan cetak struk]) --> B{Keranjang berisi<br/>produk aktif?}
    B -->|tidak| Z[/Tolak dengan pesan galat/]
    B -->|ya| C{Stok mencukupi<br/>setiap baris?}
    C -->|tidak| Z
    C -->|ya| D{Uang dibayar<br/>mencukupi total?}
    D -->|tidak| Z
    D -->|ya| E[(Simpan sales, sale_items,<br/>stock_movements<br/>UPDATE products.stock<br/>lalu COMMIT)]
    E --> F([Tampilkan struk])
    Z --> G([Kembali ke halaman pembayaran])
```

## Catatan

- Seluruh penulisan (penjualan, item, stok, mutasi) berada dalam **satu
  transaksi basis data**. Bila salah satu langkah gagal, rollback menghapus
  semuanya sehingga tidak ada penjualan separuh jadi.
- Pemeriksaan stok dan pengurangan stok terjadi di server (BR-1). JavaScript
  hanya membantu tampilan, bukan penentu.
- Nomor invoice dijamin unik oleh indeks unik di basis data; perhitungan urutan
  di aplikasi hanya membuat bentrokan menjadi jarang (BR-6).
- Harga dan harga pokok **disalin** ke `sale_items`, sehingga struk dan laba
  tidak berubah bila harga produk diubah kemudian (BR-2).
