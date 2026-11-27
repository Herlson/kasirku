"""Money arithmetic — the rules most likely to be wrong in a POS."""

import pytest

from app.services.pricing import (
    calculate_discount,
    calculate_tax,
    calculate_total,
    round_up_to,
)


class TestDiscount:
    def test_no_discount(self):
        assert calculate_discount(10_000, None) == 0

    def test_percent(self):
        assert calculate_discount(10_000, ("percent", 10)) == 1_000

    def test_percent_rounds_half_up(self):
        # 1005 × 10% = 100.5 → 101, not 100 (banker's rounding would differ)
        assert calculate_discount(1_005, ("percent", 10)) == 101

    def test_percent_rounds_down_below_half(self):
        # 1004 × 10% = 100.4 → 100
        assert calculate_discount(1_004, ("percent", 10)) == 100

    def test_nominal(self):
        assert calculate_discount(10_000, ("nominal", 2_500)) == 2_500

    def test_nominal_clamped_to_subtotal(self):
        assert calculate_discount(3_000, ("nominal", 99_999)) == 3_000

    def test_non_positive_value_is_no_discount(self):
        assert calculate_discount(10_000, ("percent", 0)) == 0
        assert calculate_discount(10_000, ("nominal", -500)) == 0

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError):
            calculate_discount(10_000, ("buy-one-get-one", 1))


class TestTaxAndTotal:
    def test_tax_is_off_by_default(self):
        assert calculate_tax(10_000) == 0

    def test_total_composition(self):
        discount, tax, total = calculate_total(10_000, ("percent", 10))
        assert (discount, tax, total) == (1_000, 0, 9_000)

    def test_total_without_discount(self):
        assert calculate_total(7_500, None) == (0, 0, 7_500)

    def test_total_never_negative_after_clamped_discount(self):
        _, _, total = calculate_total(1_000, ("nominal", 5_000))
        assert total == 0


class TestCashRounding:
    def test_rounds_up_to_note(self):
        assert round_up_to(12_300) == 15_000
        assert round_up_to(15_000) == 15_000
        assert round_up_to(1) == 5_000

    def test_zero_step_is_identity(self):
        assert round_up_to(12_300, step=0) == 12_300