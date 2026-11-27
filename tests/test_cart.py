"""Cart mechanics — pure functions, no database."""

from app.services.cart import (
    MAX_QTY_PER_LINE,
    add_item,
    item_count,
    remove_item,
    set_qty,
)


class TestAddItem:
    def test_adds_new_line(self):
        cart = add_item([], 5, 2)
        assert cart == [{"product_id": 5, "qty": 2}]

    def test_same_product_increments_existing_line(self):
        cart = add_item(add_item([], 5, 2), 5, 3)
        assert cart == [{"product_id": 5, "qty": 5}]

    def test_different_products_keep_separate_lines(self):
        cart = add_item(add_item([], 5, 1), 7, 1)
        assert len(cart) == 2

    def test_zero_or_negative_qty_becomes_one(self):
        assert add_item([], 5, 0)[0]["qty"] == 1
        assert add_item([], 5, -9)[0]["qty"] == 1

    def test_qty_is_capped(self):
        cart = add_item([], 5, MAX_QTY_PER_LINE + 50)
        assert cart[0]["qty"] == MAX_QTY_PER_LINE
        cart = add_item(cart, 5, 1)
        assert cart[0]["qty"] == MAX_QTY_PER_LINE


class TestSetQty:
    def test_sets_absolute_value(self):
        cart = set_qty(add_item([], 5, 2), 5, 9)
        assert cart[0]["qty"] == 9

    def test_zero_removes_line(self):
        assert set_qty(add_item([], 5, 2), 5, 0) == []

    def test_negative_removes_line(self):
        assert set_qty(add_item([], 5, 2), 5, -1) == []

    def test_missing_product_is_added(self):
        assert set_qty([], 4, 3) == [{"product_id": 4, "qty": 3}]


class TestRemoveAndCount:
    def test_remove_keeps_other_lines(self):
        cart = add_item(add_item([], 5, 1), 6, 2)
        assert remove_item(cart, 5) == [{"product_id": 6, "qty": 2}]

    def test_remove_unknown_is_noop(self):
        cart = [{"product_id": 5, "qty": 1}]
        assert remove_item(cart, 99) == cart

    def test_item_count_sums_quantities(self):
        cart = add_item(add_item([], 5, 2), 6, 3)
        assert item_count(cart) == 5

    def test_empty_cart_counts_zero(self):
        assert item_count([]) == 0