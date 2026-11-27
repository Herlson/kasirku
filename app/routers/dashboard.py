"""Dashboard — the post-login landing page, role-aware."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_user
from app.models import Product, Sale, SaleItem, User
from app.templating import templates

router = APIRouter()

LOW_STOCK_THRESHOLD = 5


@router.get("/dashboard")
def dashboard(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    today = date.today().isoformat()

    today_sales = (
        db.query(Sale)
        .filter(Sale.status == "paid")
        .filter(func.date(Sale.created_at) == today)
        .all()
    )
    omzet_today = sum(s.total for s in today_sales)
    items_today = (
        db.query(func.coalesce(func.sum(SaleItem.qty), 0))
        .join(Sale, Sale.id == SaleItem.sale_id)
        .filter(Sale.status == "paid")
        .filter(func.date(Sale.created_at) == today)
        .scalar()
    )

    low_stock = (
        db.query(Product)
        .filter(Product.is_active.is_(True))
        .filter(Product.stock <= LOW_STOCK_THRESHOLD)
        .order_by(Product.stock.asc())
        .limit(8)
        .all()
    )

    recent = (
        db.query(Sale)
        .order_by(Sale.created_at.desc(), Sale.id.desc())
        .limit(8)
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": user,
            "today": today,
            "omzet_today": omzet_today,
            "transaksi_today": len(today_sales),
            "items_today": items_today,
            "produk_aktif": db.query(Product)
            .filter(Product.is_active.is_(True))
            .count(),
            "low_stock": low_stock,
            "low_stock_threshold": LOW_STOCK_THRESHOLD,
            "recent": recent,
        },
    )