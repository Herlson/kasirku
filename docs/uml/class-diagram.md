# Class Diagram — KASIRKU

Struktur kelas mengikuti pembagian berlapis yang benar-benar dipakai di kode:
**router** (HTTP) → **service** (aturan bisnis) → **model** (SQLAlchemy).
Aturan uang tidak boleh bocor ke router; router hanya menerjemahkan formulir
menjadi argumen dan galat menjadi pesan.

```mermaid
classDiagram
    class User {
        +int id
        +str username
        +str password_hash
        +str name
        +str role
        +bool is_active
        +datetime created_at
        +is_admin() bool
    }

    class Category {
        +int id
        +str name
    }

    class Product {
        +int id
        +str sku
        +str name
        +int category_id
        +int price
        +int cost_price
        +int stock
        +str unit
        +bool is_active
        +datetime created_at
    }

    class Sale {
        +int id
        +str invoice_no
        +int cashier_id
        +datetime created_at
        +int subtotal
        +str discount_type
        +int discount_value
        +int discount_amount
        +int tax_amount
        +int total
        +int paid_amount
        +int change_amount
        +str payment_method
        +str status
        +is_void() bool
    }

    class SaleItem {
        +int id
        +int sale_id
        +int product_id
        +int qty
        +int unit_price
        +int line_discount
        +int line_total
        +int cost_price_snapshot
        +gross_profit() int
    }

    class StockMovement {
        +int id
        +int product_id
        +int change
        +str reason
        +int ref_sale_id
        +int stock_after
        +int created_by
        +datetime created_at
    }

    class Pricing {
        <<service>>
        +calculate_discount(subtotal, discount) int
        +calculate_tax(base) int
        +calculate_total(subtotal, discount) tuple
        +round_up_to(value, step) int
    }

    class CartService {
        <<service>>
        +add_item(cart, product_id, qty) list
        +set_qty(cart, product_id, qty) list
        +remove_item(cart, product_id) list
        +resolve(cart, db) list~CartLine~
        +subtotal(lines) int
        +has_stock_problem(lines) bool
    }

    class CheckoutService {
        <<service>>
        +next_invoice_no(db, when) str
        +checkout(db, cashier, cart, paid, method, discount) Sale
    }

    class VoidService {
        <<service>>
        +void_sale(db, sale, actor) Sale
    }

    class ReportService {
        <<service>>
        +daily_report(db, day) dict
        +csv_rows(db, day) list
    }

    class CheckoutError
    class StockError
    class PaymentError
    class VoidError

    User "1" --> "0..*" Sale : mencatat
    User "1" --> "0..*" StockMovement : melakukan
    Category "1" --> "0..*" Product : mengelompokkan
    Product "1" --> "0..*" SaleItem : dijual sebagai
    Product "1" --> "0..*" StockMovement : mengalami
    Sale "1" --> "1..*" SaleItem : berisi
    Sale "1" --> "0..*" StockMovement : menyebabkan

    CheckoutService ..> Pricing : memakai
    CheckoutService ..> Sale : membuat
    CheckoutService ..> SaleItem : membuat
    CheckoutService ..> StockMovement : mencatat
    CheckoutService ..> CartService : membaca keranjang
    VoidService ..> Sale : mengubah status
    VoidService ..> StockMovement : mencatat
    ReportService ..> Sale : mengagregasi
    CheckoutError <|-- StockError
    CheckoutError <|-- PaymentError
```

## Keterangan

- **Model** adalah kelas SQLAlchemy 2.x (`DeclarativeBase`, `Mapped`), bukan
  kelas domain terpisah. Properti turunan (`is_admin`, `is_void`,
  `gross_profit`) diletakkan di model karena dipakai lintas lapisan.
- **Pricing** murni: tanpa basis data, tanpa HTTP, sehingga bisa diuji tanpa
  fixture. Inilah alasan aturan pembulatan diskon hanya punya satu definisi.
- **CartService** menyimpan keranjang sebagai `list[dict]` di cookie
  bertanda tangan; yang disimpan hanya `product_id` dan `qty`, tidak pernah
  harga, agar harga yang tampil selalu harga katalog terkini.
- **Exception** (`CheckoutError` dan turunannya) membedakan kegagalan yang bisa
  dijelaskan ke pengguna dari bug pemrograman; router menangkapnya dan
  menampilkan pesan, bukan HTTP 500.
- Router (`auth`, `dashboard`, `pos`, `products`, `sales`, `reports`) tidak
  digambarkan sebagai kelas karena fungsinya berupa fungsi modul, bukan objek
  dengan keadaan.