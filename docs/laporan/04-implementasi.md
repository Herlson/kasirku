# BAB 4 IMPLEMENTASI

## 4.1 Lingkungan Implementasi

| Komponen | Versi | Keterangan |
|---|---|---|
| Sistem operasi | Linux (WSL 2) / Windows 11 | dikembangkan di WSL, dapat dijalankan di Windows maupun Linux |
| Python | 3.13.18 | versi 3.14 belum didukung sebagian dependensi |
| FastAPI | 0.165.0 | kerangka web dan dependency injection |
| Starlette | 1.10.0 | lapisan ASGI di bawah FastAPI |
| Uvicorn | 0.54.0 | server ASGI |
| SQLAlchemy | 2.1.9 | ORM gaya 2.x |
| SQLite | bawaan Python | basis data satu berkas |
| Jinja2 | 3.1.6 | templating HTML sisi server |
| bcrypt | 5.0.0 | hash kata sandi |
| itsdangerous | 2.2.0 | cookie sesi bertanda tangan |
| pytest | 9.2.0 | pengujian otomatis |
| Bootstrap | 5.x via CDN | tata letak dan komponen antarmuka |

Versi lengkap dan terkunci berada di `requirements.txt`; dependensi langsung
beserta alasannya berada di `requirements.in`.

## 4.2 Struktur Berkas

```
kasirku/
├── app/
│   ├── main.py              # membuat aplikasi, memasang router, penanganan galat
│   ├── config.py            # konfigurasi dari environment/.env
│   ├── db.py                # engine, SessionLocal, PRAGMA foreign_keys
│   ├── models.py            # 6 tabel + constraint + properti turunan
│   ├── security.py          # bcrypt, sesi & keranjang bertanda tangan
│   ├── deps.py              # current_user, require_user, require_admin
│   ├── templating.py        # environment Jinja2 + filter rupiah
│   ├── utils.py             # parse tanggal, format
│   ├── services/
│   │   ├── pricing.py       # aritmetika uang murni (diskon, pajak, total)
│   │   ├── cart.py          # keranjang: tambah/ubah/hapus, resolusi produk
│   │   ├── checkout.py      # transaksi penjualan, nomor invoice
│   │   ├── void.py          # pembatalan + pengembalian stok
│   │   └── reports.py       # agregasi laporan harian + CSV
│   ├── routers/
│   │   ├── auth.py          # /login, /logout
│   │   ├── dashboard.py     # /dashboard
│   │   ├── pos.py           # /pos*, /pos/checkout
│   │   ├── products.py      # /products*, /categories, restock
│   │   ├── sales.py         # /sales, /sales/{id}/receipt, void
│   │   └── reports.py       # /reports/daily, /reports/daily.csv
│   ├── templates/           # 10 berkas Jinja2
│   └── static/app.css       # gaya aplikasi + aturan cetak struk
├── scripts/seed.py          # data demo: 2 user, 3 kategori, 15 produk, 5 transaksi
├── tests/                   # 10 berkas, 120 pengujian
├── docs/
│   ├── user-stories.md      # 7 user story + matriks keterlacakan
│   ├── uml/                 # 5 diagram Mermaid
│   └── laporan/             # laporan ini + images/
├── requirements.in          # dependensi langsung
├── requirements.txt         # versi terkunci
├── pyproject.toml           # konfigurasi pytest
├── .env.example             # contoh konfigurasi
└── README.md                # panduan instalasi dan pemakaian
```

## 4.3 Keterlacakan Kebutuhan ke Kode

Setiap kebutuhan fungsional dipetakan ke berkas dan nomor baris yang
mengimplementasikannya, sehingga klaim pada laporan dapat diperiksa langsung.

| Kode | Implementasi | Pengujian |
|---|---|---|
| FR-01 | `app/routers/auth.py:25-62`, `app/security.py:29-56`, `app/deps.py:23-52` | `tests/test_auth.py` (13), `tests/test_security.py` (11) |
| FR-02 | `app/routers/products.py:58-268` | `tests/test_products_router.py` (20) |
| FR-03 | `app/routers/products.py:227-268`, `app/models.py:179-207` | `tests/test_products_router.py`, `tests/test_models.py` (6) |
| FR-04 | `app/routers/pos.py:45-227`, `app/services/cart.py:23-92`, `app/services/checkout.py:76-190`, `app/services/pricing.py:21-52` | `tests/test_cart.py` (13), `tests/test_checkout.py` (19), `tests/test_pricing.py` (14) |
| FR-05 | `app/routers/sales.py:26-69`, `app/templates/sales/receipt.html`, `app/static/app.css` (aturan `@media print`) | `tests/test_checkout.py` (snapshot harga) |
| FR-06 | `app/routers/sales.py:72-89`, `app/services/void.py:22-48` | `tests/test_void.py` (7) |
| FR-07 | `app/routers/reports.py:22-58`, `app/services/reports.py:24-111` | `tests/test_reports.py` (14) |
| Data demo | `scripts/seed.py` | `tests/test_seed_invariants.py` (3) |

Total pengujian: **120**.

## 4.4 Potongan Kode untuk Aturan Inti

### 4.4.1 BR-1 — Pemeriksaan dan Pengurangan Stok

Stok diperiksa di server, di dalam transaksi basis data yang sama dengan
penulisan penjualan. Kode di bawah adalah inti `services/checkout.py`; tidak ada
jalur lain yang boleh membuat baris `sales`.

```python
# app/services/checkout.py:117-131
resolved: list[tuple[Product, int]] = []
subtotal = 0
for entry in cart:
    product = db.get(Product, entry["product_id"])
    if product is None or not product.is_active:
        raise UnavailableProduct(
            "Ada produk di keranjang yang sudah tidak dijual."
        )
    qty = int(entry["qty"])
    if qty <= 0:
        continue
    if product.stock < qty:
        raise StockError(product.name, qty, product.stock)
    subtotal += product.price * qty
    resolved.append((product, qty))
```

Pengurangan stok baru terjadi setelah seluruh validasi lolos dan penjualan
tersimpan:

```python
# app/services/checkout.py:175-187
for product, qty in resolved:
    product.stock -= qty
    db.add(
        StockMovement(
            product_id=product.id,
            change=-qty,
            reason="sale",
            ref_sale_id=sale.id,
            stock_after=product.stock,
            created_by=cashier.id,
            created_at=when,
        )
    )
```

Jaminan terakhir berada di basis data: `CHECK (stock >= 0)` pada tabel
`products` (`app/models.py:94`). Bahkan bila ada kode yang lupa memeriksa,
penulisan stok negatif akan gagal.

### 4.4.2 BR-2 — Harga Disalin Saat Transaksi

```python
# app/services/checkout.py:160-170
for product, qty in resolved:
    sale.items.append(
        SaleItem(
            product_id=product.id,
            qty=qty,
            unit_price=product.price,
            line_discount=0,
            line_total=product.price * qty,
            cost_price_snapshot=product.cost_price,
        )
    )
```

`unit_price` dan `cost_price_snapshot` adalah **salinan**, bukan rujukan. Ketika
harga produk diubah besok, baris transaksi kemarin tidak berubah; struk cetak
ulang dan angka laba tetap sama. Perilaku ini diuji pada
`tests/test_checkout.py` dengan mengubah `product.price` setelah checkout lalu
memeriksa `sale.items[0].unit_price`.

### 4.4.3 BR-4, BR-5, BR-8 — Aritmetika Uang

Seluruh perhitungan uang berada di satu berkas murni tanpa basis data:

```python
# app/services/pricing.py:21-52
def calculate_discount(subtotal: int, discount: Discount) -> int:
    if not discount:
        return 0
    kind, value = discount
    if value <= 0:
        return 0
    if kind == "percent":
        amount = (subtotal * value + 50) // 100   # setengah ke atas
    elif kind == "nominal":
        amount = value
    else:
        raise ValueError(f"Tipe diskon tidak dikenal: {kind!r}")
    return max(0, min(amount, subtotal))           # tidak melebihi subtotal


def calculate_tax(taxed_base: int) -> int:
    if TAX_BASIS_POINTS <= 0:
        return 0
    return taxed_base * TAX_BASIS_POINTS // 10_000


def calculate_total(subtotal: int, discount: Discount) -> tuple[int, int, int]:
    discount_amount = calculate_discount(subtotal, discount)
    tax_amount = calculate_tax(subtotal - discount_amount)
    return discount_amount, tax_amount, subtotal - discount_amount + tax_amount
```

Contoh yang diuji: subtotal Rp 1.005 dengan diskon 10% menghasilkan diskon
Rp 101 (0,5 dibulatkan ke atas), sedangkan subtotal Rp 1.004 menghasilkan
Rp 100 (0,4 dibulatkan ke bawah). Diskon nominal Rp 99.999 pada subtotal
Rp 3.000 dibatasi menjadi Rp 3.000, sehingga total tidak pernah negatif.

### 4.4.4 BR-7 — Void Mengembalikan Stok dari Item Transaksi

```python
# app/services/void.py:22-48
def void_sale(db: Session, sale: Sale, actor: User) -> Sale:
    if sale.status == "void":
        raise VoidError("Transaksi ini sudah dibatalkan.")

    when = datetime.now()
    for item in sale.items:
        product = db.get(Product, item.product_id)
        if product is None:
            raise VoidError("Produk pada transaksi ini tidak ditemukan.")
        product.stock += item.qty
        db.add(
            StockMovement(
                product_id=product.id,
                change=item.qty,
                reason="void",
                ref_sale_id=sale.id,
                stock_after=product.stock,
                created_by=actor.id,
                created_at=when,
            )
        )

    sale.status = "void"
    db.commit()
    db.refresh(sale)
    return sale
```

Yang dikembalikan adalah `item.qty` dari transaksi itu sendiri, bukan selisih
stok saat ini. Penjualan tidak pernah dihapus; statusnya berubah, sehingga
riwayat dan mutasi stok tetap lengkap dan void ganda tertolak.

## 4.5 Penjagaan Hak Akses

Hak akses tidak disebar ke setiap rute, melainkan dinyatakan sekali sebagai
dependensi:

```python
# app/deps.py:45-52
def require_admin(user: User = Depends(require_user)) -> User:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Halaman ini hanya untuk admin.",
        )
    return user
```

Rute admin (`/products*`, `/sales/{id}/void`, `/reports/*`, `/categories`)
meminta `require_admin`; rute kasir meminta `require_user`. Karena pemeriksaan
dilakukan di server, menyembunyikan menu di tampilan tidak cukup untuk
memberi akses — dan menyembunyikan menu juga tidak diperlukan untuk keamanan.

## 4.6 Tampilan Aplikasi

Tabel produk dan restock (admin).

![Halaman produk](images/03-produk.png)

Daftar transaksi dengan penanda status dan tombol void untuk admin.

![Daftar transaksi](images/04-transaksi.png)

Laporan harian: omzet Rp 76.500, laba kotor Rp 15.000, diskon Rp 4.500, dan
satu transaksi void yang dikecualikan dari omzet.

![Laporan harian](images/05-laporan-harian.png)

Struk yang dicetak melalui peramban; tata letak mengikuti lebar kertas struk.

![Struk](images/08-struk.png)

## 4.7 Cara Menjalankan

```bash
# 1. siapkan lingkungan
uv venv .venv --python 3.13
source .venv/bin/activate
pip install -r requirements.txt

# 2. konfigurasi
cp .env.example .env      # isi SECRET_KEY

# 3. data demo
python -m scripts.seed

# 4. jalankan
python -m uvicorn app.main:app --reload
```

Akun demo: `admin` / `admin123` (pemilik) dan `kasir` / `kasir123` (kasir).
Panduan lengkap, termasuk cara membuat `SECRET_KEY`, berada di `README.md`
bagian Instalasi. Langkah-langkah tersebut telah dijalankan dari keadaan kosong
untuk memastikan tidak ada langkah yang terlewat.

## 4.8 Ringkasan Bab

Implementasi mengikuti rancangan Bab 3 tanpa penyimpangan struktur: enam tabel
sesuai ERD, lima service sesuai class diagram, dan tujuh kebutuhan fungsional
yang masing-masing dapat ditunjuk berkas serta nomor barisnya. Aturan yang paling
berisiko (stok, salinan harga, uang, void) ditegakkan di satu tempat dan dijaga
lapisan kedua berupa constraint basis data.