"""Voiding a sale (BR-7).

A void is a status transition plus compensating stock movements. The sale row,
its items, and the original movements all stay — the audit trail is the point.
Stock is restored from the sale's own line items, never from current product
state, because the product's stock may have moved for unrelated reasons since.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Product, Sale, StockMovement, User


class VoidError(Exception):
    """Expected, user-facing void failure."""


def void_sale(db: Session, sale: Sale, actor: User) -> Sale:
    if sale.status == "void":
        raise VoidError("Transaksi ini sudah dibatalkan.")

    when = datetime.now()
    for item in sale.items:
        product = db.get(Product, item.product_id)
        if product is None:
            # FK guarantees this exists; if it somehow does not, restoring
            # nothing silently would corrupt stock, so fail loudly.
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