"""Schema-level guarantees: constraints, FK enforcement, price snapshotting."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Product, Sale, SaleItem


def make_sale(db, cashier_id, invoice="INV-TEST-0001"):
    sale = Sale(
        invoice_no=invoice, cashier_id=cashier_id,
        subtotal=5_000, total=5_000, paid_amount=5_000,
    )
    db.add(sale)
    db.flush()
    return sale


class TestConstraints:
    def test_qty_must_be_positive(self, seeded):
        sale = make_sale(seeded, 1)
        seeded.add(
            SaleItem(sale_id=sale.id, product_id=1, qty=0,
                     unit_price=5_000, line_total=0)
        )
        with pytest.raises(IntegrityError):
            seeded.commit()
        seeded.rollback()

    def test_negative_stock_rejected(self, seeded):
        seeded.add(Product(sku="NEG-1", name="Rusak", price=1, stock=-1))
        with pytest.raises(IntegrityError):
            seeded.commit()
        seeded.rollback()

    def test_foreign_key_to_missing_product_rejected(self, seeded):
        sale = make_sale(seeded, 1)
        seeded.add(
            SaleItem(sale_id=sale.id, product_id=99_999, qty=1,
                     unit_price=1_000, line_total=1_000)
        )
        with pytest.raises(IntegrityError):
            seeded.commit()
        seeded.rollback()

    def test_invalid_sale_status_rejected(self, seeded):
        seeded.add(
            Sale(invoice_no="INV-BAD-0001", cashier_id=1, status="refund",
                 subtotal=0, total=0, paid_amount=0)
        )
        with pytest.raises(IntegrityError):
            seeded.commit()
        seeded.rollback()

    def test_invalid_role_rejected(self, seeded):
        from app.models import User

        seeded.add(User(username="x", password_hash="h", name="X", role="owner"))
        with pytest.raises(IntegrityError):
            seeded.commit()
        seeded.rollback()


class TestPriceSnapshotting:
    """BR-2: a later price change must not rewrite history."""

    def test_line_price_survives_product_price_change(self, seeded):
        product = seeded.query(Product).first()
        sale = make_sale(seeded, 1)
        item = SaleItem(
            sale_id=sale.id, product_id=product.id, qty=2,
            unit_price=product.price, line_total=product.price * 2,
            cost_price_snapshot=product.cost_price,
        )
        seeded.add(item)
        seeded.commit()

        product.price = 99_999
        product.cost_price = 88_888
        seeded.commit()
        seeded.refresh(item)

        assert item.unit_price == 5_000
        assert item.cost_price_snapshot == 4_000
        assert item.gross_profit == (5_000 - 4_000) * 2