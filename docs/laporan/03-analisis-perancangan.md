# BAB 3 ANALISIS DAN PERANCANGAN

## 3.1 Analisis Kebutuhan

### 3.1.1 Kebutuhan Fungsional

Kebutuhan fungsional diturunkan satu-satu dari user story pada
`docs/user-stories.md`, sehingga tidak ada kebutuhan yang tidak punya asal dan
tidak ada story yang tidak terimplementasi.

| Kode | Kebutuhan fungsional | Story | Aktor |
|---|---|---|---|
| FR-01 | Sistem mengautentikasi pengguna dengan username dan kata sandi, menyimpan kata sandi sebagai hash bcrypt, dan membedakan peran admin dan kasir | US-01 | Admin, Kasir |
| FR-02 | Sistem mengelola data produk (tambah, ubah, nonaktifkan, cari) dan kategori | US-02 | Admin |
| FR-03 | Sistem mencatat stok masuk beserta mutasi stok yang dihasilkan | US-03 | Admin |
| FR-04 | Sistem memproses transaksi penjualan: keranjang, ubah jumlah, diskon, pembayaran, kembalian, dan pengurangan stok | US-04 | Kasir |
| FR-05 | Sistem menampilkan struk yang dapat dicetak dan dicetak ulang berdasarkan nomor invoice | US-05 | Kasir, Admin |
| FR-06 | Sistem membatalkan (void) transaksi dan mengembalikan stok tanpa menghapus data | US-06 | Admin |
| FR-07 | Sistem menampilkan laporan harian (omzet, laba kotor, diskon, item terjual, produk terlaris, metode bayar) dan mengekspor CSV | US-07 | Admin |

### 3.1.2 Kebutuhan Nonfungsional

| Kode | Kebutuhan | Cara dipenuhi | Cara dibuktikan |
|---|---|---|---|
| NFR-01 | **Keterlacakan stok** — setiap perubahan stok punya jejak | tabel `stock_movements` (append-only) | `test_seed_invariants.py` menghitung ulang stok dari mutasi |
| NFR-02 | **Ketepatan uang** — tidak ada galat pembulatan | seluruh uang `Integer`, aritmetika di `services/pricing.py` | 14 pengujian di `test_pricing.py`, termasuk pembulatan setengah ke atas |
| NFR-03 | **Keamanan akses** — kasir tidak boleh menyentuh rute admin | `require_admin` → HTTP 403 | `test_auth.py::TestRoleSeparation` |
| NFR-04 | **Keamanan kata sandi** — tidak pernah tersimpan sebagai teks biasa | bcrypt + batas 72 byte | `test_security.py` |
| NFR-05 | **Kemudahan pasang** — berjalan di komputer baru tanpa server basis data | SQLite satu berkas, `requirements.txt` terkunci | panduan instalasi di `README.md` dijalankan dari nol |
| NFR-06 | **Keterbacaan kode** — aturan bisnis terpisah dari HTTP | lapisan `services/` | struktur berkas Bab 4 |
| NFR-07 | **Kinerja memadai untuk satu warung** — halaman kasir tampil < 1 detik pada data seed | indeks pada kolom pencarian dan tanggal | halaman `/pos` dirender dari 15 produk |

## 3.2 Use Case

### 3.2.1 Diagram Use Case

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
    Admin --- UC1
    Admin --- UC2
    Admin --- UC3
    Admin --- UC6
    Admin --- UC7
    Kasir --- UC1
    Kasir --- UC4
    Kasir --- UC5
    UC4 -.->|include| UC1
    UC5 -.->|include| UC4
    UC6 -.->|include| UC1
```

### 3.2.2 Skenario Use Case

**UC-01 Login**

| Bagian | Isi |
|---|---|
| Aktor | Admin, Kasir |
| Prakondisi | Pengguna sudah terdaftar pada tabel `users` |
| Alur utama | 1. Pengguna membuka `/`. 2. Sistem mengalihkan ke `/login`. 3. Pengguna mengisi username dan kata sandi. 4. Sistem memverifikasi hash bcrypt. 5. Sistem membuat cookie sesi bertanda tangan dan mengalihkan ke `/dashboard`. |
| Alur alternatif | 4a. Username tidak ada **atau** kata sandi salah → pesan tunggal "Username atau password salah." dengan status 401, tanpa membocorkan mana yang salah. 4b. Akun nonaktif → diperlakukan sama seperti gagal login. |
| Pascakondisi | Sesi aktif selama 8 jam; tombol Keluar menghapus cookie |

**UC-02 Kelola Produk dan Kategori**

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Prakondisi | Login sebagai admin |
| Alur utama | 1. Buka `/products`. 2. Cari produk berdasarkan nama/SKU atau tambah produk baru. 3. Isi SKU, nama, kategori, harga jual, harga pokok, stok awal, satuan. 4. Simpan. 5. Sistem memvalidasi dan menyimpan. |
| Alur alternatif | 3a. SKU sudah dipakai → pesan galat, formulir dipertahankan. 3b. Harga/stok negatif → ditolak. 5a. Menonaktifkan produk → produk hilang dari grid kasir, tetap tampil di struk lama. |
| Pascakondisi | Data produk tersimpan; kasir yang membuka `/products` mendapat 403 |

**UC-03 Stok Masuk**

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Alur utama | 1. Buka `/products`. 2. Isi jumlah barang datang pada baris produk. 3. Simpan. 4. Sistem menambah stok dan menulis `stock_movements` dengan alasan `restock` dan `stock_after`. |
| Alur alternatif | 2a. Jumlah nol/negatif ditolak. |
| Pascakondisi | Stok bertambah, audit trail bertambah satu baris |

**UC-04 Transaksi Penjualan** — lihat `docs/uml/use-case.md` untuk tabel lengkap;
alurnya digambarkan pada activity diagram 3.3 dan sequence diagram 3.4.

**UC-05 Cetak dan Cetak Ulang Struk**

| Bagian | Isi |
|---|---|
| Aktor | Kasir, Admin |
| Alur utama | 1. Setelah checkout, sistem menampilkan `/sales/{id}/receipt`. 2. Pengguna menekan Cetak; CSS `@media print` menyembunyikan navigasi. 3. Untuk cetak ulang, buka `/sales?date_str=...`, pilih transaksi, tekan lihat struk. |
| Alur alternatif | 3a. Nomor invoice tidak ada → dialihkan ke daftar transaksi. |
| Pascakondisi | Tidak ada perubahan data; total struk lama identik dengan saat transaksi terjadi |

**UC-06 Void Transaksi**

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Prakondisi | Transaksi berstatus `paid` |
| Alur utama | 1. Buka `/sales`. 2. Tekan Void pada transaksi. 3. Sistem mengembalikan stok dari item transaksi, menulis mutasi `void`, mengubah status menjadi `void`. 4. Daftar menampilkan penanda "VOID". |
| Alur alternatif | 2a. Transaksi sudah void → ditolak tanpa mengubah stok (mencegah pengembalian ganda). 2b. Kasir memanggil URL void → 403. |
| Pascakondisi | Stok kembali; omzet hari itu berkurang; baris transaksi tetap ada |

**UC-07 Laporan Harian**

| Bagian | Isi |
|---|---|
| Aktor | Admin |
| Alur utama | 1. Buka `/reports/daily`. 2. Pilih tanggal. 3. Sistem menghitung dari transaksi `paid` pada hari itu: jumlah transaksi, omzet, laba kotor, diskon, item terjual, rata-rata keranjang, 5 produk terlaris, rincian metode bayar. 4. Tekan Unduh CSV untuk memperoleh satu baris per item. |
| Alur alternatif | 3a. Tidak ada transaksi → semua kartu bernilai nol dan muncul pesan kosong. |
| Pascakondisi | Tidak ada perubahan data |

## 3.3 Activity Diagram — Checkout

Diagram ini merangkum seluruh keputusan yang dilalui satu transaksi, dari tombol
pembayaran sampai struk tampil. Setiap cabang penolakan berakhir di titik yang
sama: kembali ke halaman pembayaran tanpa menulis apa pun ke basis data.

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

## 3.4 Sequence Diagram — Checkout

```mermaid
sequenceDiagram
    autonumber
    actor Kasir
    participant B as Browser
    participant R as Router pos.py
    participant C as Service checkout.py
    participant DB as SQLite
    Kasir->>B: Isi uang, klik Bayar
    B->>R: POST /pos/checkout
    R->>R: decode_cart(cookie)
    R->>C: checkout(db, kasir, cart, paid, method, discount)
    C->>DB: SELECT produk pada keranjang
    DB-->>C: harga, harga pokok, stok
    Note over C: stok kurang, produk nonaktif,<br/>atau uang kurang -> tolak (400)
    C->>DB: INSERT sales + sale_items + stock_movements,<br/>UPDATE products.stock, COMMIT
    DB-->>C: ok
    C-->>R: Sale
    R->>B: 303 redirect /sales/{id}/receipt
    B->>Kasir: Struk siap dicetak
```

## 3.5 Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +str username
        +str password_hash
        +str role
        +is_admin() bool
    }
    class Product {
        +int id
        +str sku
        +str name
        +int price
        +int cost_price
        +int stock
        +bool is_active
    }
    class Sale {
        +int id
        +str invoice_no
        +int subtotal
        +int discount_amount
        +int total
        +int paid_amount
        +int change_amount
        +str status
        +is_void() bool
    }
    class SaleItem {
        +int id
        +int qty
        +int unit_price
        +int line_discount
        +int line_total
        +int cost_price_snapshot
        +gross_profit() int
    }
    class StockMovement {
        +int id
        +int change
        +str reason
        +int stock_after
    }
    class Category {
        +int id
        +str name
    }
    class Pricing {
        <<service>>
        +calculate_discount()
        +calculate_tax()
        +calculate_total()
    }
    class CheckoutService {
        <<service>>
        +next_invoice_no()
        +checkout()
    }
    class VoidService {
        <<service>>
        +void_sale()
    }
    class ReportService {
        <<service>>
        +daily_report()
        +csv_rows()
    }
    User "1" --> "0..*" Sale
    Category "1" --> "0..*" Product
    Product "1" --> "0..*" SaleItem
    Sale "1" --> "1..*" SaleItem
    Product "1" --> "0..*" StockMovement
    Sale "1" --> "0..*" StockMovement
    CheckoutService ..> Pricing
    CheckoutService ..> Sale
    VoidService ..> StockMovement
    ReportService ..> Sale
```

## 3.6 Entity Relationship Diagram

Relasi antarentitas digambarkan lebih dulu, lalu atribut lengkap setiap tabel
dijelaskan pada kamus data di bawahnya. Atribut ditulis terpisah agar diagram
tetap terbaca saat dicetak.

```mermaid
erDiagram
    USERS ||--o{ SALES : mencatat
    USERS ||--o{ STOCK_MOVEMENTS : melakukan
    CATEGORIES ||--o{ PRODUCTS : mengelompokkan
    PRODUCTS ||--o{ SALE_ITEMS : dijual
    PRODUCTS ||--o{ STOCK_MOVEMENTS : mengalami
    SALES ||--|{ SALE_ITEMS : berisi
    SALES ||--o{ STOCK_MOVEMENTS : menyebabkan

    USERS {
        int id PK
        string username UK
        string role
    }
    CATEGORIES {
        int id PK
        string name UK
    }
    PRODUCTS {
        int id PK
        string sku UK
        int category_id FK
        int price
        int stock
    }
    SALES {
        int id PK
        string invoice_no UK
        int cashier_id FK
        int total
        string status
    }
    SALE_ITEMS {
        int id PK
        int sale_id FK
        int product_id FK
        int qty
        int unit_price
    }
    STOCK_MOVEMENTS {
        int id PK
        int product_id FK
        int ref_sale_id FK
        int change
        string reason
    }
```

### 3.6.1 Kamus Data

| Tabel | Kolom | Keterangan |
|---|---|---|
| `users` | `id` (PK), `username` (unik), `password_hash`, `name`, `role`, `is_active`, `created_at` | `role` hanya `admin` atau `kasir`, dijaga `CHECK` |
| `categories` | `id` (PK), `name` (unik) | pengelompokan produk |
| `products` | `id` (PK), `sku` (unik), `name`, `category_id` (FK), `price`, `cost_price`, `stock`, `unit`, `is_active`, `created_at` | `price`, `cost_price`, `stock` bertipe integer Rupiah/unit; `CHECK stock >= 0` |
| `sales` | `id` (PK), `invoice_no` (unik), `cashier_id` (FK), `created_at`, `subtotal`, `discount_type`, `discount_value`, `discount_amount`, `tax_amount`, `total`, `paid_amount`, `change_amount`, `payment_method`, `status` | `status` hanya `paid`/`void`; `payment_method` hanya `cash`/`qris`/`transfer` |
| `sale_items` | `id` (PK), `sale_id` (FK), `product_id` (FK), `qty`, `unit_price`, `line_discount`, `line_total`, `cost_price_snapshot` | `unit_price` dan `cost_price_snapshot` adalah salinan saat transaksi (BR-2) |
| `stock_movements` | `id` (PK), `product_id` (FK), `change`, `reason`, `ref_sale_id` (FK), `stock_after`, `created_by` (FK), `created_at` | `reason` hanya `sale`/`void`/`restock`; tabel append-only |

Indeks: `sales(created_at)`, `sales(status)`, `sale_items(sale_id)`,
`stock_movements(product_id, created_at)`, `products(name)`. Kunci asing
ditegakkan dengan `PRAGMA foreign_keys=ON` pada setiap koneksi.

## 3.7 Aturan Bisnis

Aturan berikut ditulis sekali di sini, ditegakkan di `app/services/`, dan
masing-masing memiliki pengujian.

| Kode | Aturan | Ditegakkan di |
|---|---|---|
| BR-1 | Stok diperiksa dan dikurangi di server saat checkout; stok tidak boleh negatif | `services/checkout.py` + `CHECK (stock >= 0)` |
| BR-2 | Harga dan harga pokok **disalin** ke `sale_items` saat transaksi | `services/checkout.py` |
| BR-3 | Total baris = jumlah × harga satuan − diskon baris; subtotal = Σ total baris | `services/pricing.py`, `services/cart.py` |
| BR-4 | Diskon nominal atau persen (tidak keduanya), dibatasi maksimum sebesar subtotal; pajak dihitung dari subtotal setelah diskon | `services/pricing.py` |
| BR-5 | Total = subtotal − diskon + pajak; uang dibayar ≥ total; kembalian = dibayar − total | `services/pricing.py`, `services/checkout.py` |
| BR-6 | Nomor invoice `INV-YYYYMMDD-NNNN`, berurutan per hari, unik di tingkat basis data | `services/checkout.py` + indeks unik |
| BR-7 | Void adalah perubahan status, bukan penghapusan; stok dikembalikan dari item transaksi itu sendiri | `services/void.py` |
| BR-8 | Uang adalah bilangan bulat Rupiah; tidak ada pecahan; pembulatan persen setengah ke atas di satu tempat | `models.py` (tipe kolom), `services/pricing.py` |

## 3.8 Perancangan Antarmuka

### 3.8.1 Daftar Halaman

| Halaman | Rute | Aktor | Isi utama |
|---|---|---|---|
| Login | `/login` | Semua | Formulir username, kata sandi, pesan galat |
| Dashboard | `/dashboard` | Semua | Ringkasan hari ini dan pintasan sesuai peran |
| Kasir (POS) | `/pos` | Kasir, Admin | Pencarian produk, grid produk, keranjang, subtotal |
| Pembayaran | `/pos/checkout` | Kasir, Admin | Rincian belanja, diskon, metode bayar, uang diterima |
| Struk | `/sales/{id}/receipt` | Kasir, Admin | Struk siap cetak, tombol cetak |
| Transaksi | `/sales` | Kasir, Admin | Daftar transaksi per tanggal, tombol void (admin) |
| Produk | `/products` | Admin | Tabel produk, pencarian, restock cepat |
| Form Produk | `/products/new`, `/products/{id}/edit` | Admin | Formulir tambah/ubah produk |
| Laporan Harian | `/reports/daily` | Admin | Kartu omzet/laba/diskon, produk terlaris, metode bayar |

### 3.8.2 Tangkapan Layar Rancangan

Halaman login — satu-satunya halaman yang dapat diakses tanpa sesi.

![Halaman login](images/01-login.png)

Dashboard setelah login sebagai admin.

![Dashboard admin](images/02-dashboard.png)

Halaman kasir dengan tiga produk di keranjang.

![Layar kasir](images/06-pos.png)

Halaman pembayaran: diskon, metode bayar, uang diterima, dan kembalian.

![Halaman pembayaran](images/07-checkout.png)

Struk transaksi yang masih berlaku.

![Struk](images/08-struk.png)

Struk transaksi yang sudah di-void — baris transaksi tetap ada dan diberi
penanda, bukan dihapus.

![Struk void](images/09-struk-void.png)

## 3.9 Ringkasan Bab

Tujuh kebutuhan fungsional diturunkan langsung dari tujuh user story, tujuh
kebutuhan nonfungsional masing-masing punya cara pembuktian, dan rancangan
digambarkan dalam lima diagram UML serta rancangan antarmuka berbasis tangkapan
layar aplikasi yang berjalan. Bab 4 menunjukkan bagaimana rancangan ini menjadi
kode.