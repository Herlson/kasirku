"""The POS cart.

Cart state lives in a signed cookie as ``[{"product_id": 1, "qty": 2}, ...]``.
Only ids and quantities are stored — never prices — so the price shown is
always the current catalogue price and the authoritative price is snapshotted
only when the sale is committed (BR-2).

Functions that take a ``cart`` are pure and testable without a database; only
``resolve`` touches the ORM.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Product

MAX_QTY_PER_LINE = 999


def add_item(cart: list[dict], product_id: int, qty: int = 1) -> list[dict]:
    qty = max(1, min(int(qty), MAX_QTY_PER_LINE))
    for line in cart:
        if line["product_id"] == product_id:
            line["qty"] = min(line["qty"] + qty, MAX_QTY_PER_LINE)
            return cart
    cart.append({"product_id": product_id, "qty": qty})
    return cart


def set_qty(cart: list[dict], product_id: int, qty: int) -> list[dict]:
    """Set an absolute quantity. ``qty <= 0`` removes the line."""
    if qty <= 0:
        return remove_item(cart, product_id)
    qty = min(int(qty), MAX_QTY_PER_LINE)
    for line in cart:
        if line["product_id"] == product_id:
            line["qty"] = qty
            return cart
    cart.append({"product_id": product_id, "qty": qty})
    return cart


def remove_item(cart: list[dict], product_id: int) -> list[dict]:
    return [line for line in cart if line["product_id"] != product_id]


def item_count(cart: list[dict]) -> int:
    return sum(line["qty"] for line in cart)


@dataclass
class CartLine:
    product: Product
    qty: int

    @property
    def unit_price(self) -> int:
        return self.product.price

    @property
    def line_total(self) -> int:
        return self.product.price * self.qty

    @property
    def stock_short(self) -> int:
        """How many units of this line exceed available stock (0 if fine)."""
        return max(0, self.qty - self.product.stock)

    @property
    def is_available(self) -> bool:
        return self.product.is_active and self.stock_short == 0


def resolve(cart: list[dict], db: Session) -> list[CartLine]:
    """Turn cart dicts into lines with live product data, preserving order."""
    lines: list[CartLine] = []
    for entry in cart:
        product = db.get(Product, entry["product_id"])
        if product is None or not product.is_active:
            continue
        lines.append(CartLine(product=product, qty=entry["qty"]))
    return lines


def subtotal(lines: list[CartLine]) -> int:
    return sum(line.line_total for line in lines)


def has_stock_problem(lines: list[CartLine]) -> bool:
    return any(line.stock_short > 0 for line in lines)