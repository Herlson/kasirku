"""Pure money arithmetic. No DB, no HTTP — trivially unit-testable.

Every function takes and returns integer Rupiah. There is deliberately no
``Decimal`` and no ``float`` anywhere: IDR has no circulating subunit, so
integers are exact and the rounding rule is explicit (BR-8).

Order of operations at checkout (BR-4/BR-5):
    subtotal = Σ line_total
    discount = clamp(percent | nominal, 0, subtotal)
    tax      = (subtotal − discount) × TAX_BASIS_POINTS / 10 000
    total    = subtotal − discount + tax
"""

from __future__ import annotations

from app.config import TAX_BASIS_POINTS

Discount = tuple[str, int] | None


def calculate_discount(subtotal: int, discount: Discount) -> int:
    """Discount in Rupiah, clamped so it can never exceed the subtotal.

    Percentage discounts round **half up** to the nearest Rupiah using integer
    arithmetic: 1005 × 10% = 100.5 → 101.
    """
    if not discount:
        return 0
    kind, value = discount
    if value <= 0:
        return 0
    if kind == "percent":
        amount = (subtotal * value + 50) // 100
    elif kind == "nominal":
        amount = value
    else:
        raise ValueError(f"Tipe diskon tidak dikenal: {kind!r}")
    return max(0, min(amount, subtotal))


def calculate_tax(taxed_base: int) -> int:
    """Tax on the post-discount base, in basis points (0 bp = no tax)."""
    if TAX_BASIS_POINTS <= 0:
        return 0
    return taxed_base * TAX_BASIS_POINTS // 10_000


def calculate_total(subtotal: int, discount: Discount) -> tuple[int, int, int]:
    """Return (discount_amount, tax_amount, total)."""
    discount_amount = calculate_discount(subtotal, discount)
    tax_amount = calculate_tax(subtotal - discount_amount)
    return discount_amount, tax_amount, subtotal - discount_amount + tax_amount


def round_up_to(value: int, step: int = 5_000) -> int:
    """Round cash tendered up to a convenient note size (demo/seed convenience)."""
    if step <= 0:
        return value
    return ((value + step - 1) // step) * step