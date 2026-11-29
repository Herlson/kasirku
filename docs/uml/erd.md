# ERD — KASIRKU

Diagram hubungan entitas (Entity Relationship Diagram) dalam notasi Mermaid.
Enam tabel, semuanya di SQLite. Kolom uang bertipe `Integer` (Rupiah) — lihat
BR-8 pada laporan Bab 3.

```mermaid
erDiagram
    USERS ||--o{ SALES : "mencatat"
    USERS ||--o{ STOCK_MOVEMENTS : "melakukan"
    CATEGORIES ||--o{ PRODUCTS : "mengelompokkan"
    PRODUCTS ||--o{ SALE_ITEMS : "dijual sebagai"
    PRODUCTS ||--o{ STOCK_MOVEMENTS : "mengalami"
    SALES ||--|{ SALE_ITEMS : "berisi"
    SALES ||--o{ STOCK_MOVEMENTS : "menyebabkan"

    USERS {
        int id PK
        string username UK
        string password_hash
        string name
        string role "admin | kasir"
        bool is_active
        datetime created_at
    }

    CATEGORIES {
        int id PK
        string name UK
    }

    PRODUCTS {
        int id PK
        string sku UK
        string name
        int category_id FK
        int price "Rupiah"
        int cost_price "Rupiah"
        int stock
        string unit
        bool is_active
        datetime created_at
    }

    SALES {
        int id PK
        string invoice_no UK "INV-YYYYMMDD-NNNN"
        int cashier_id FK
        datetime created_at
        int subtotal
        string discount_type "percent | nominal | null"
        int discount_value
        int discount_amount
        int tax_amount
        int total
        int paid_amount
        int change_amount
        string payment_method "cash | qris | transfer"
        string status "paid | void"
    }

    SALE_ITEMS {
        int id PK
        int sale_id FK
        int product_id FK
        int qty
        int unit_price "snapshot"
        int line_discount
        int line_total
        int cost_price_snapshot "snapshot"
    }

    STOCK_MOVEMENTS {
        int id PK
        int product_id FK
        int change "negatif = keluar"
        string reason "sale | void | restock"
        int ref_sale_id FK
        int stock_after
        int created_by FK
        datetime created_at
    }
```

## Catatan desain

- **`sale_items.unit_price` dan `cost_price_snapshot`** disalin saat transaksi
  terjadi. Perubahan harga produk besok tidak boleh mengubah struk kemarin atau
  angka laba (BR-2).
- **`sales.status`** hanya bernilai `paid` atau `void`. Tidak ada operasi hapus;
  void adalah transisi status (BR-7).
- **`stock_movements`** bersifat append-only. Setiap penjualan, void, dan
  restock meninggalkan satu baris berisi `change` dan `stock_after`, sehingga
  stok akhir selalu bisa direkonstruksi dan diaudit.
- **Constraint** yang dijaga basis data: `products.stock >= 0`,
  `sale_items.qty > 0`, `sales.total >= 0`, serta `CHECK` untuk `role`,
  `status`, `payment_method`, `discount_type`, dan `reason`.
- **Indeks**: `sales(created_at)`, `sales(status)`, `sale_items(sale_id)`,
  `stock_movements(product_id, created_at)`, `products(name)`.
- `PRAGMA foreign_keys=ON` diaktifkan pada setiap koneksi (`app/db.py`), karena
  SQLite mematikannya secara default.

Diagram ini juga tersedia dalam bentuk gambar pada
`docs/laporan/images/` bila diperlukan untuk lampiran cetak.