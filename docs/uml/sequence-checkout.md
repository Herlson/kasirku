# Sequence Diagram — Checkout

Urutan pesan antara aktor, router, service, dan basis data ketika kasir menekan
tombol pembayaran.

```mermaid
sequenceDiagram
    autonumber
    actor Kasir
    participant B as Browser
    participant R as routers/pos.py
    participant C as services/checkout.py
    participant P as services/pricing.py
    participant DB as SQLite
    Kasir->>B: Isi uang diterima, klik Bayar
    B->>R: POST /pos/checkout (form + cookie keranjang)
    R->>R: baca cookie keranjang (decode_cart)
    R->>C: checkout(db, cashier, cart, paid, method, discount)
    loop setiap baris keranjang
        C->>DB: SELECT products WHERE id = ?
        DB-->>C: product (price, cost_price, stock, is_active)
        alt produk tidak ada / nonaktif / stok kurang
            C-->>R: raise UnavailableProduct / StockError
            R-->>B: 400 + pesan, keranjang dipertahankan
        end
    end
    C->>P: calculate_total(subtotal, discount)
    P-->>C: (discount_amount, tax_amount, total)
    alt paid < total
        C-->>R: raise PaymentError
        R-->>B: 400 + pesan "uang dibayar kurang"
    end
    C->>DB: INSERT sales
    C->>DB: INSERT sale_items (unit_price, cost_price_snapshot)
    C->>DB: UPDATE products SET stock = stock - qty
    C->>DB: INSERT stock_movements (reason='sale')
    C->>DB: COMMIT
    DB-->>C: ok
    C-->>R: Sale
    R->>B: 303 redirect /sales/{id}/receipt + hapus cookie keranjang
    B->>Kasir: Struk tercetak (siap Ctrl+P)
```

## Kegagalan yang dijanjikan

| Kondisi | Exception | Efek basis data |
|---|---|---|
| Keranjang kosong | `EmptyCart` | tidak ada tulisan |
| Produk nonaktif/hilang | `UnavailableProduct` | tidak ada tulisan |
| Stok kurang | `StockError` | tidak ada tulisan |
| Uang kurang | `PaymentError` | tidak ada tulisan |
| Invoice bentrok | `IntegrityError` ditangkap `checkout()` | rollback, ulang maksimum 3 kali |

Karena semua penulisan berada setelah seluruh validasi dan di dalam satu
transaksi, tidak ada keadaan antara yang bisa terlihat oleh kasir lain.
