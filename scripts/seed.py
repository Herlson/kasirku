"""Seed the database with demo data.

Usage:
    python -m scripts.seed          # abort if the database already has users
    python -m scripts.seed --force  # drop and recreate everything

The seed is designed so that every feature is demoable immediately: sales on
two different dates (for the daily report) and one already-voided sale (for the
void path and for proving that voided sales are excluded from omzet).
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import TAX_BASIS_POINTS  # noqa: E402
from app.db import SessionLocal, engine, init_db  # noqa: E402
from app.models import (  # noqa: E402
    Base,
    Category,
    Product,
    Sale,
    SaleItem,
    StockMovement,
    User,
)
from app.security import hash_password  # noqa: E402

# (sku, name, category, price, cost_price, stock, unit)
PRODUCTS = [
    ("MKN-001", "Indomie Goreng", "Makanan", 3500, 2800, 40, "bungkus"),
    ("MKN-002", "Indomie Soto", "Makanan", 3500, 2800, 35, "bungkus"),
    ("MKN-003", "Roti Sobek Coklat", "Makanan", 12000, 9000, 12, "pcs"),
    ("MKN-004", "Keripik Singkong", "Makanan", 8000, 6000, 20, "bungkus"),
    ("MKN-005", "Telur Ayam", "Makanan", 2500, 2000, 60, "butir"),
    ("MNM-001", "Air Mineral Galon", "Minuman", 20000, 16000, 15, "galon"),
    ("MNM-002", "Teh Botol Sosro", "Minuman", 5000, 4000, 24, "botol"),
    ("MNM-003", "Kopi Kapal Api Sachet", "Minuman", 2000, 1500, 80, "sachet"),
    ("MNM-004", "Milo Sachet", "Minuman", 2500, 1900, 50, "sachet"),
    ("MNM-005", "Es Teh Manis", "Minuman", 4000, 1500, 100, "gelas"),
    ("RMT-001", "Sabun Lifebuoy", "Kebutuhan Rumah", 4500, 3600, 30, "pcs"),
    ("RMT-002", "Sampo Sachet", "Kebutuhan Rumah", 1500, 1100, 90, "sachet"),
    ("RMT-003", "Rokok Sampoerna 12", "Kebutuhan Rumah", 25000, 23000, 25, "bungkus"),
    ("RMT-004", "Beras 1 kg", "Kebutuhan Rumah", 15000, 13000, 40, "kg"),
    ("RMT-005", "Gas LPG 3 kg", "Kebutuhan Rumah", 22000, 19000, 10, "tabung"),
]


def round_up_to(value: int, step: int = 5000) -> int:
    """Cash tendered is rounded up to a convenient note size."""
    return ((value + step - 1) // step) * step


def calculate_discount(
    subtotal: int, discount: tuple[str, int] | None
) -> int:
    """Return the discount amount in Rupiah (BR-4).

    Percentage discounts round half-up to the nearest Rupiah using integer
    arithmetic only.
    """
    if not discount:
        return 0
    kind, value = discount
    if kind == "percent":
        if value <= 0:
            return 0
        amount = (subtotal * value + 50) // 100  # half-up, no floats
    else:
        amount = value
    return max(0, min(amount, subtotal))  # clamp: never exceed the subtotal


def add_sale(
    db,
    cashier: User,
    when: datetime,
    lines: list[tuple[Product, int]],
    seq: int,
    payment_method: str = "cash",
    discount: tuple[str, int] | None = None,
    void: bool = False,
) -> Sale:
    sale = Sale(
        invoice_no=f"INV-{when:%Y%m%d}-{seq:04d}",
        cashier_id=cashier.id,
        created_at=when,
        payment_method=payment_method,
    )

    subtotal = 0
    for product, qty in lines:
        line_total = product.price * qty
        subtotal += line_total
        sale.items.append(
            SaleItem(
                product_id=product.id,
                qty=qty,
                unit_price=product.price,
                line_discount=0,
                line_total=line_total,
                cost_price_snapshot=product.cost_price,
            )
        )

    discount_amount = calculate_discount(subtotal, discount)
    taxed_base = subtotal - discount_amount
    tax_amount = taxed_base * TAX_BASIS_POINTS // 10_000
    total = taxed_base + tax_amount

    sale.subtotal = subtotal
    sale.discount_type = discount[0] if discount else None
    sale.discount_value = discount[1] if discount else 0
    sale.discount_amount = discount_amount
    sale.tax_amount = tax_amount
    sale.total = total
    sale.paid_amount = round_up_to(total)
    sale.change_amount = sale.paid_amount - total
    sale.status = "void" if void else "paid"

    db.add(sale)
    db.flush()  # assign sale.id so movements can reference it

    for product, qty in lines:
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

    if void:
        for product, qty in lines:
            product.stock += qty
            db.add(
                StockMovement(
                    product_id=product.id,
                    change=qty,
                    reason="void",
                    ref_sale_id=sale.id,
                    stock_after=product.stock,
                    created_by=cashier.id,
                    created_at=when + timedelta(minutes=5),
                )
            )

    return sale


def seed(force: bool = False) -> None:
    if force:
        Base.metadata.drop_all(bind=engine)
    init_db()

    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database sudah berisi data. Gunakan --force untuk mengulang.")
            return

        admin = User(
            username="admin",
            password_hash=hash_password("admin123"),
            name="Pemilik Warung",
            role="admin",
        )
        kasir = User(
            username="kasir",
            password_hash=hash_password("kasir123"),
            name="Siti (Kasir)",
            role="kasir",
        )
        db.add_all([admin, kasir])
        db.flush()

        categories = {
            name: Category(name=name)
            for name in ("Makanan", "Minuman", "Kebutuhan Rumah")
        }
        db.add_all(categories.values())
        db.flush()

        products: dict[str, Product] = {}
        for sku, name, category, price, cost, stock, unit in PRODUCTS:
            product = Product(
                sku=sku,
                name=name,
                category_id=categories[category].id,
                price=price,
                cost_price=cost,
                stock=stock,
                unit=unit,
            )
            db.add(product)
            products[sku] = product
        db.flush()

        day_before = date.today() - timedelta(days=2)
        yesterday = date.today() - timedelta(days=1)

        def at(day: date, hour: int, minute: int = 0) -> datetime:
            return datetime.combine(day, time(hour, minute))

        # Two days ago: two plain sales.
        add_sale(
            db, kasir, at(day_before, 10, 15),
            [(products["MKN-001"], 3), (products["MNM-003"], 2)],
            seq=1,
        )
        add_sale(
            db, kasir, at(day_before, 16, 40),
            [(products["RMT-003"], 1), (products["MNM-002"], 2)],
            seq=2, payment_method="qris",
        )

        # Yesterday: one sale with a 10% discount, one transfer, one voided.
        add_sale(
            db, kasir, at(yesterday, 9, 5),
            [(products["RMT-004"], 2), (products["MKN-005"], 6)],
            seq=1, discount=("percent", 10),
        )
        add_sale(
            db, kasir, at(yesterday, 12, 30),
            [(products["MNM-001"], 1), (products["MKN-004"], 2)],
            seq=2, payment_method="transfer",
        )
        add_sale(
            db, kasir, at(yesterday, 18, 10),
            [(products["RMT-005"], 1)],
            seq=3, void=True,
        )

        db.commit()

        print("Seed selesai.")
        print(f"  users     : {db.query(User).count()} (admin/admin123, kasir/kasir123)")
        print(f"  kategori  : {db.query(Category).count()}")
        print(f"  produk    : {db.query(Product).count()}")
        print(f"  penjualan : {db.query(Sale).count()} "
              f"({db.query(Sale).filter(Sale.status == 'void').count()} void)")
        print(f"  mutasi stok: {db.query(StockMovement).count()}")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed KASIRKU demo data")
    parser.add_argument("--force", action="store_true", help="drop and recreate")
    args = parser.parse_args()
    seed(force=args.force)


if __name__ == "__main__":
    main()