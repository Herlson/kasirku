"""Checkout — the one place that turns a cart into a paid sale.

All of BR-1 (stock), BR-2 (price snapshot), BR-4/5 (discount, tax, change) and
BR-6 (invoice numbering) are enforced here, in one transaction, so there is no
path to a sale that skips a rule. Route handlers only translate form input into
arguments and errors into messages.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PAYMENT_METHODS, Product, Sale, SaleItem, StockMovement, User
from app.services.pricing import calculate_total

INVOICE_PREFIX = "INV"
MAX_INVOICE_ATTEMPTS = 3


class CheckoutError(Exception):
    """Base class for expected, user-facing checkout failures."""


class EmptyCart(CheckoutError):
    pass


class UnavailableProduct(CheckoutError):
    pass


class StockError(CheckoutError):
    def __init__(self, product_name: str, requested: int, available: int):
        self.product_name = product_name
        self.requested = requested
        self.available = available
        super().__init__(
            f"Stok {product_name} tidak cukup: diminta {requested}, tersedia {available}."
        )


class PaymentError(CheckoutError):
    def __init__(self, paid: int, total: int):
        self.paid = paid
        self.total = total
        super().__init__(
            f"Uang dibayar kurang: dibayar {paid:,}, total {total:,}.".replace(",", ".")
        )


def next_invoice_no(db: Session, when: datetime) -> str:
    """Sequential per day, e.g. INV-20261127-0003.

    The DB unique index on invoice_no is the real guarantee; this just makes
    collisions rare. Callers retry if the index still fires.
    """
    prefix = f"{INVOICE_PREFIX}-{when:%Y%m%d}-"
    last = (
        db.query(func.max(Sale.invoice_no))
        .filter(Sale.invoice_no.like(f"{prefix}%"))
        .scalar()
    )
    sequence = 1
    if last:
        try:
            sequence = int(last.rsplit("-", 1)[1]) + 1
        except (IndexError, ValueError):
            sequence = 1
    return f"{prefix}{sequence:04d}"


def checkout(
    db: Session,
    cashier: User,
    cart: list[dict],
    paid_amount: int,
    payment_method: str = "cash",
    discount: tuple[str, int] | None = None,
) -> Sale:
    """Create a paid sale or raise a CheckoutError subclass.

    Stock is validated *and* decremented inside the same transaction as the
    insert, so two concurrent checkouts cannot both pass the stock check and
    oversell (BR-1). SQLite serialises writers, which is what makes the simple
    approach correct here.
    """
    if not cart:
        raise EmptyCart("Keranjang masih kosong.")
    if payment_method not in PAYMENT_METHODS:
        raise CheckoutError("Metode pembayaran tidak dikenal.")

    for _attempt in range(MAX_INVOICE_ATTEMPTS):
        try:
            return _attempt_checkout(
                db, cashier, cart, paid_amount, payment_method, discount
            )
        except IntegrityError:
            # Almost certainly an invoice_no collision from a concurrent till.
            # Roll back and recompute everything, including stock.
            db.rollback()
            continue
    raise CheckoutError("Gagal membuat nomor invoice, silakan coba lagi.")


def _attempt_checkout(
    db: Session,
    cashier: User,
    cart: list[dict],
    paid_amount: int,
    payment_method: str,
    discount: tuple[str, int] | None,
) -> Sale:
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

    if not resolved:
        raise EmptyCart("Keranjang masih kosong.")

    discount_amount, tax_amount, total = calculate_total(subtotal, discount)

    if paid_amount < total:
        raise PaymentError(paid_amount, total)
    if paid_amount < 0:
        raise CheckoutError("Jumlah pembayaran tidak valid.")

    when = datetime.now()
    sale = Sale(
        invoice_no=next_invoice_no(db, when),
        cashier_id=cashier.id,
        created_at=when,
        subtotal=subtotal,
        discount_type=discount[0] if discount else None,
        discount_value=discount[1] if discount else 0,
        discount_amount=discount_amount,
        tax_amount=tax_amount,
        total=total,
        paid_amount=paid_amount,
        change_amount=paid_amount - total,
        payment_method=payment_method,
        status="paid",
    )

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

    db.add(sale)
    db.flush()  # need sale.id for the stock movements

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

    db.commit()
    db.refresh(sale)
    return sale