"""The seed is the demo fixture for the whole project — it must be coherent.

If these invariants break, every screenshot and every report in the laporan is
suspect, so they are asserted rather than eyeballed.
"""

import seed as seed_module
from app.db import SessionLocal
from app.models import Product, Sale, StockMovement, User


def test_seeded_database_is_internally_consistent():
    seed_module.seed(force=True)
    db = SessionLocal()
    try:
        sales = db.query(Sale).all()
        assert len(sales) == 5
        assert sum(1 for s in sales if s.status == "void") == 1

        for sale in sales:
            assert sum(i.line_total for i in sale.items) == sale.subtotal
            assert sale.subtotal - sale.discount_amount + sale.tax_amount == sale.total
            assert sale.paid_amount - sale.total == sale.change_amount
            assert sale.paid_amount >= sale.total

        initial = {sku: stock for sku, _n, _c, _p, _cp, stock, _u in seed_module.PRODUCTS}
        for product in db.query(Product).all():
            net = sum(
                m.change
                for m in db.query(StockMovement).filter_by(product_id=product.id)
            )
            assert product.stock == initial[product.sku] + net
            assert product.stock >= 0
    finally:
        db.close()


def test_voided_sale_has_compensating_movements():
    seed_module.seed(force=True)
    db = SessionLocal()
    try:
        void = db.query(Sale).filter(Sale.status == "void").one()
        for item in void.items:
            movements = (
                db.query(StockMovement)
                .filter_by(product_id=item.product_id, ref_sale_id=void.id)
                .all()
            )
            assert sorted(m.reason for m in movements) == ["sale", "void"]
            assert sum(m.change for m in movements) == 0
    finally:
        db.close()


def test_seed_refuses_to_duplicate_data():
    seed_module.seed(force=True)
    before = None
    db = SessionLocal()
    try:
        before = db.query(User).count()
    finally:
        db.close()

    seed_module.seed()  # no --force

    db = SessionLocal()
    try:
        assert db.query(User).count() == before
    finally:
        db.close()