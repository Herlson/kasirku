"""Daily report and CSV: void exclusion, profit, aggregation."""

from datetime import date, timedelta

import pytest

from app.models import Product, User
from app.services.checkout import checkout
from app.services.reports import csv_rows, daily_report, day_bounds
from app.services.void import void_sale


@pytest.fixture()
def cashier(seeded):
    return seeded.query(User).filter(User.username == "kasir").one()


@pytest.fixture()
def admin(seeded):
    return seeded.query(User).filter(User.username == "admin").one()


@pytest.fixture()
def product(seeded):
    return seeded.query(Product).one()  # price 5000, cost 4000, stock 10


def sell(db, cashier, product, qty, paid=None):
    return checkout(
        db, cashier, [{"product_id": product.id, "qty": qty}],
        paid_amount=paid if paid is not None else product.price * qty,
    )


class TestEmptyDay:
    def test_report_on_empty_day_is_zeroed(self, seeded):
        report = daily_report(seeded, date.today() - timedelta(days=30))
        assert report["count"] == 0
        assert report["omzet"] == 0
        assert report["gross_profit"] == 0
        assert report["top_products"] == []

    def test_csv_has_header_only(self, seeded):
        rows = csv_rows(seeded, date.today() - timedelta(days=30))
        assert len(rows) == 1
        assert rows[0][0] == "invoice"


class TestAggregation:
    def test_omzet_sums_paid_sales(self, seeded, cashier, product):
        sell(seeded, cashier, product, 1)   # 5.000
        sell(seeded, cashier, product, 2)   # 10.000
        report = daily_report(seeded, date.today())
        assert report["count"] == 2
        assert report["omzet"] == 15_000

    def test_items_sold(self, seeded, cashier, product):
        sell(seeded, cashier, product, 3)
        assert daily_report(seeded, date.today())["items_sold"] == 3

    def test_gross_profit_uses_cost_snapshot(self, seeded, cashier, product):
        sell(seeded, cashier, product, 2)  # (5000-4000)*2 = 2.000
        assert daily_report(seeded, date.today())["gross_profit"] == 2_000

    def test_profit_survives_cost_price_change(self, seeded, cashier, product):
        sell(seeded, cashier, product, 2)
        product.cost_price = 1  # would explode profit if read live
        seeded.commit()
        assert daily_report(seeded, date.today())["gross_profit"] == 2_000

    def test_average_basket(self, seeded, cashier, product):
        sell(seeded, cashier, product, 1)   # 5.000
        sell(seeded, cashier, product, 3)   # 15.000
        assert daily_report(seeded, date.today())["avg_basket"] == 10_000

    def test_discount_total(self, seeded, cashier, product):
        checkout(
            seeded, cashier, [{"product_id": product.id, "qty": 2}],
            paid_amount=10_000, discount=("percent", 10),
        )
        assert daily_report(seeded, date.today())["discount_total"] == 1_000

    def test_top_products_ordered_by_qty(self, seeded, cashier, product):
        from app.models import Category

        other = Product(
            sku="MKN-9", name="Keripik", price=2_000, cost_price=1_500, stock=50,
            category_id=seeded.query(Category).one().id,
        )
        seeded.add(other)
        seeded.commit()

        sell(seeded, cashier, product, 1)
        sell(seeded, cashier, other, 5)

        top = daily_report(seeded, date.today())["top_products"]
        assert top[0]["name"] == "Keripik"
        assert top[0]["qty"] == 5

    def test_payment_breakdown(self, seeded, cashier, product):
        checkout(
            seeded, cashier, [{"product_id": product.id, "qty": 1}],
            paid_amount=5_000, payment_method="qris",
        )
        payments = daily_report(seeded, date.today())["payments"]
        assert payments == {"qris": 5_000}


class TestVoidExclusion:
    def test_voided_sale_leaves_omzet(self, seeded, cashier, admin, product):
        sell(seeded, cashier, product, 1)
        voided = sell(seeded, cashier, product, 2)
        void_sale(seeded, voided, admin)

        report = daily_report(seeded, date.today())
        assert report["count"] == 1
        assert report["omzet"] == 5_000
        assert report["voided_count"] == 1

    def test_voided_items_excluded_from_profit(self, seeded, cashier, admin, product):
        sell(seeded, cashier, product, 1)          # profit 1.000
        voided = sell(seeded, cashier, product, 4)  # profit 4.000, then voided
        void_sale(seeded, voided, admin)
        assert daily_report(seeded, date.today())["gross_profit"] == 1_000

    def test_csv_excludes_voided_rows(self, seeded, cashier, admin, product):
        sell(seeded, cashier, product, 1)
        voided = sell(seeded, cashier, product, 2)
        void_sale(seeded, voided, admin)

        rows = csv_rows(seeded, date.today())
        invoices = {row[0] for row in rows[1:]}
        assert voided.invoice_no not in invoices
        assert len(invoices) == 1


class TestDayBounds:
    def test_bounds_are_half_open(self):
        start, end = day_bounds(date(2026, 1, 31))
        assert start.isoformat() == "2026-01-31T00:00:00"
        assert end.isoformat() == "2026-02-01T00:00:00"