"""Void = status transition + compensating stock (BR-7)."""

import pytest

from app.models import Product, Sale, StockMovement, User
from app.services.checkout import checkout
from app.services.void import VoidError, void_sale


@pytest.fixture()
def admin(seeded):
    return seeded.query(User).filter(User.username == "admin").one()


@pytest.fixture()
def paid_sale(seeded):
    cashier = seeded.query(User).filter(User.username == "kasir").one()
    product = seeded.query(Product).one()
    return checkout(
        seeded, cashier, [{"product_id": product.id, "qty": 3}], paid_amount=20_000
    )


class TestVoid:
    def test_status_becomes_void(self, seeded, admin, paid_sale):
        void_sale(seeded, paid_sale, admin)
        assert paid_sale.status == "void"

    def test_stock_is_restored(self, seeded, admin, paid_sale):
        product = seeded.query(Product).one()
        stock_after_sale = product.stock
        void_sale(seeded, paid_sale, admin)
        assert product.stock == stock_after_sale + 3

    def test_compensating_movement_recorded(self, seeded, admin, paid_sale):
        product = seeded.query(Product).one()
        void_sale(seeded, paid_sale, admin)
        movements = (
            seeded.query(StockMovement)
            .filter_by(product_id=product.id, ref_sale_id=paid_sale.id)
            .all()
        )
        assert sorted(m.reason for m in movements) == ["sale", "void"]
        assert sum(m.change for m in movements) == 0
        void_movement = next(m for m in movements if m.reason == "void")
        assert void_movement.created_by == admin.id
        assert void_movement.stock_after == product.stock

    def test_sale_is_not_deleted(self, seeded, admin, paid_sale):
        sale_id = paid_sale.id
        void_sale(seeded, paid_sale, admin)
        assert seeded.get(Sale, sale_id) is not None
        assert len(seeded.get(Sale, sale_id).items) == 1

    def test_totals_are_preserved_for_audit(self, seeded, admin, paid_sale):
        total_before = paid_sale.total
        void_sale(seeded, paid_sale, admin)
        assert paid_sale.total == total_before

    def test_double_void_rejected(self, seeded, admin, paid_sale):
        void_sale(seeded, paid_sale, admin)
        with pytest.raises(VoidError):
            void_sale(seeded, paid_sale, admin)

    def test_double_void_does_not_double_restore_stock(self, seeded, admin, paid_sale):
        product = seeded.query(Product).one()
        void_sale(seeded, paid_sale, admin)
        stock_once = product.stock
        with pytest.raises(VoidError):
            void_sale(seeded, paid_sale, admin)
        assert product.stock == stock_once