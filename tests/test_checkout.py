"""Checkout rules: BR-1 stock, BR-2 snapshot, BR-4/5 money, BR-6 invoice."""

import re
from datetime import date

import pytest

from app.models import Product, Sale, StockMovement, User
from app.services.checkout import (
    CheckoutError,
    EmptyCart,
    PaymentError,
    StockError,
    UnavailableProduct,
    checkout,
)


@pytest.fixture()
def cashier(seeded):
    return seeded.query(User).filter(User.username == "kasir").one()


@pytest.fixture()
def product(seeded):
    return seeded.query(Product).one()


def cart_for(product_id, qty):
    return [{"product_id": product_id, "qty": qty}]


class TestHappyPath:
    def test_sale_is_paid_and_totals_close(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 2), paid_amount=10_000)

        assert sale.status == "paid"
        assert sale.subtotal == 10_000
        assert sale.total == 10_000
        assert sale.change_amount == 0
        assert sum(i.line_total for i in sale.items) == sale.subtotal

    def test_stock_is_decremented(self, seeded, cashier, product):
        before = product.stock
        checkout(seeded, cashier, cart_for(product.id, 3), paid_amount=15_000)
        assert product.stock == before - 3

    def test_stock_movement_is_recorded(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 2), paid_amount=10_000)
        movement = (
            seeded.query(StockMovement)
            .filter_by(product_id=product.id, ref_sale_id=sale.id)
            .one()
        )
        assert movement.change == -2
        assert movement.reason == "sale"
        assert movement.stock_after == product.stock
        assert movement.created_by == cashier.id

    def test_change_is_returned(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=20_000)
        assert sale.total == 5_000
        assert sale.change_amount == 15_000

    def test_paying_exactly_the_total_is_allowed(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 2), paid_amount=10_000)
        assert sale.change_amount == 0


class TestStockRule:
    def test_cannot_sell_more_than_stock(self, seeded, cashier, product):
        before = product.stock
        with pytest.raises(StockError):
            checkout(seeded, cashier, cart_for(product.id, before + 1), paid_amount=999_999)
        assert product.stock == before
        assert seeded.query(Sale).count() == 0

    def test_stock_error_reports_numbers(self, seeded, cashier, product):
        with pytest.raises(StockError) as excinfo:
            checkout(seeded, cashier, cart_for(product.id, 999), paid_amount=999_999)
        assert excinfo.value.requested == 999
        assert excinfo.value.available == product.stock

    def test_inactive_product_is_rejected(self, seeded, cashier, product):
        product.is_active = False
        seeded.commit()
        with pytest.raises(UnavailableProduct):
            checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=10_000)

    def test_stock_never_goes_negative_on_failure(self, seeded, cashier, product):
        with pytest.raises(StockError):
            checkout(seeded, cashier, cart_for(product.id, 50), paid_amount=999_999)
        assert product.stock >= 0


class TestMoneyRules:
    def test_underpayment_rejected(self, seeded, cashier, product):
        before = product.stock
        with pytest.raises(PaymentError):
            checkout(seeded, cashier, cart_for(product.id, 2), paid_amount=9_999)
        assert product.stock == before
        assert seeded.query(Sale).count() == 0

    def test_percent_discount_applied(self, seeded, cashier, product):
        sale = checkout(
            seeded, cashier, cart_for(product.id, 2), paid_amount=10_000,
            discount=("percent", 10),
        )
        assert sale.discount_amount == 1_000
        assert sale.total == 9_000

    def test_nominal_discount_applied(self, seeded, cashier, product):
        sale = checkout(
            seeded, cashier, cart_for(product.id, 2), paid_amount=10_000,
            discount=("nominal", 2_500),
        )
        assert sale.total == 7_500

    def test_discount_cannot_exceed_subtotal(self, seeded, cashier, product):
        sale = checkout(
            seeded, cashier, cart_for(product.id, 1), paid_amount=10_000,
            discount=("nominal", 99_999),
        )
        assert sale.total == 0
        assert sale.change_amount == 10_000

    def test_empty_cart_rejected(self, seeded, cashier):
        with pytest.raises(EmptyCart):
            checkout(seeded, cashier, [], paid_amount=0)

    def test_unknown_payment_method_rejected(self, seeded, cashier, product):
        with pytest.raises(CheckoutError):
            checkout(
                seeded, cashier, cart_for(product.id, 1), paid_amount=10_000,
                payment_method="bitcoin",
            )


class TestInvoiceNumbering:
    def test_format(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=5_000)
        assert re.fullmatch(r"INV-\d{8}-\d{4}", sale.invoice_no)

    def test_sequences_increment_within_a_day(self, seeded, cashier, product):
        first = checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=5_000)
        second = checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=5_000)
        assert first.invoice_no.endswith("0001")
        assert second.invoice_no.endswith("0002")

    def test_prefix_uses_sale_date(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 1), paid_amount=5_000)
        assert sale.invoice_no.startswith(f"INV-{date.today():%Y%m%d}-")


class TestPriceSnapshot:
    def test_later_price_change_does_not_rewrite_history(self, seeded, cashier, product):
        sale = checkout(seeded, cashier, cart_for(product.id, 2), paid_amount=10_000)
        recorded_unit_price = sale.items[0].unit_price
        recorded_total = sale.total

        product.price = 99_999
        seeded.commit()

        seeded.refresh(sale.items[0])
        assert sale.items[0].unit_price == recorded_unit_price == 5_000
        assert sale.total == recorded_total
        # Recomputing from the snapshot, not from the live product price.
        assert sum(i.unit_price * i.qty for i in sale.items) == recorded_total