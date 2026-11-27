"""Daily report and CSV export (admin only)."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin
from app.models import User
from app.services.reports import csv_rows, daily_report
from app.templating import templates
from app.utils import parse_date

router = APIRouter()


@router.get("/reports/daily")
def daily(
    request: Request,
    date_str: str = "",
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    day = parse_date(date_str)
    report = daily_report(db, day)
    return templates.TemplateResponse(
        request=request,
        name="reports/daily.html",
        context={"user": user, "report": report, "day": day.isoformat()},
    )


@router.get("/reports/daily.csv")
def daily_csv(
    date_str: str = "",
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    day = parse_date(date_str)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerows(csv_rows(db, day))

    # The BOM makes Excel (the tool actually used to open this) read UTF-8
    # correctly instead of mangling non-ASCII product names.
    payload = "\ufeff" + buffer.getvalue()

    return StreamingResponse(
        iter([payload]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="laporan-{day.isoformat()}.csv"'
        },
    )