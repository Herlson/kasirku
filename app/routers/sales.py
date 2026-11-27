"""Sale history, receipt (with reprint), and admin void."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin, require_user
from app.models import Sale, User
from app.services.void import VoidError, void_sale
from app.templating import templates
from app.utils import parse_date

router = APIRouter()


def _day_range(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min)
    return start, start + timedelta(days=1)


@router.get("/sales")
def list_sales(
    request: Request,
    date_str: str = "",
    status: str = "",
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    day = parse_date(date_str)
    start, end = _day_range(day)

    query = db.query(Sale).filter(Sale.created_at >= start, Sale.created_at < end)
    if status in ("paid", "void"):
        query = query.filter(Sale.status == status)
    sales = query.order_by(Sale.created_at.desc()).all()

    return templates.TemplateResponse(
        request=request,
        name="sales/list.html",
        context={
            "user": user,
            "sales": sales,
            "day": day.isoformat(),
            "status": status,
            "omzet": sum(s.total for s in sales if s.status == "paid"),
        },
    )


@router.get("/sales/{sale_id}/receipt")
def receipt(
    sale_id: int,
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    sale = db.get(Sale, sale_id)
    if sale is None:
        return RedirectResponse(url="/sales", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="sales/receipt.html",
        context={"user": user, "sale": sale},
    )


@router.post("/sales/{sale_id}/void")
def void(
    sale_id: int,
    request: Request,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sale = db.get(Sale, sale_id)
    if sale is None:
        return RedirectResponse(url="/sales", status_code=303)

    target = request.query_params.get("back") or "/sales"
    try:
        void_sale(db, sale, user)
    except VoidError:
        # Nothing to do: the sale is already void, and the list already says so.
        return RedirectResponse(url=target, status_code=303)
    return RedirectResponse(url=target, status_code=303)