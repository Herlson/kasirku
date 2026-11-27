"""Daily sales reporting.

Aggregates in Python rather than SQL: one day of a warung's sales is a few
hundred rows, the arithmetic stays the same integer math used at checkout, and
the profit formula has exactly one definition (see SaleItem.gross_profit).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.models import Sale


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """Half-open [start, end) so the query can use the created_at index
    instead of wrapping the column in a date() call."""
    start = datetime.combine(day, time.min)
    return start, start + timedelta(days=1)


def daily_report(db: Session, day: date) -> dict:
    start, end = day_bounds(day)

    sales = (
        db.query(Sale)
        .filter(Sale.created_at >= start, Sale.created_at < end)
        .filter(Sale.status == "paid")
        .order_by(Sale.created_at)
        .all()
    )
    voided = (
        db.query(Sale)
        .filter(Sale.created_at >= start, Sale.created_at < end)
        .filter(Sale.status == "void")
        .count()
    )

    omzet = sum(s.total for s in sales)
    discount_total = sum(s.discount_amount for s in sales)
    tax_total = sum(s.tax_amount for s in sales)
    items_sold = sum(i.qty for s in sales for i in s.items)
    gross_profit = sum(i.gross_profit for s in sales for i in s.items)

    products: dict[str, dict[str, int]] = {}
    for sale in sales:
        for item in sale.items:
            name = item.product.name if item.product else f"#{item.product_id}"
            bucket = products.setdefault(name, {"qty": 0, "revenue": 0})
            bucket["qty"] += item.qty
            bucket["revenue"] += item.line_total

    top_products = sorted(
        ({"name": name, **data} for name, data in products.items()),
        key=lambda row: (-row["qty"], -row["revenue"]),
    )[:5]

    payments: dict[str, int] = {}
    for sale in sales:
        payments[sale.payment_method] = (
            payments.get(sale.payment_method, 0) + sale.total
        )

    return {
        "date": day,
        "sales": sales,
        "count": len(sales),
        "voided_count": voided,
        "omzet": omzet,
        "discount_total": discount_total,
        "tax_total": tax_total,
        "items_sold": items_sold,
        "gross_profit": gross_profit,
        "avg_basket": omzet // len(sales) if sales else 0,
        "top_products": top_products,
        "payments": payments,
    }


def csv_rows(db: Session, day: date) -> list[list[str]]:
    """One row per sold line, for the CSV export."""
    start, end = day_bounds(day)
    sales = (
        db.query(Sale)
        .filter(Sale.created_at >= start, Sale.created_at < end)
        .filter(Sale.status == "paid")
        .order_by(Sale.created_at)
        .all()
    )

    rows = [[
        "invoice", "waktu", "kasir", "produk", "sku", "qty",
        "harga_satuan", "diskon_baris", "total_baris", "metode", "status",
    ]]
    for sale in sales:
        for item in sale.items:
            rows.append([
                sale.invoice_no,
                sale.created_at.strftime("%Y-%m-%d %H:%M"),
                sale.cashier.name if sale.cashier else "",
                item.product.name if item.product else f"#{item.product_id}",
                item.product.sku if item.product else "",
                str(item.qty),
                str(item.unit_price),
                str(item.line_discount),
                str(item.line_total),
                sale.payment_method,
                sale.status,
            ])
    return rows