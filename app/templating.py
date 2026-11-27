"""Shared Jinja2 environment.

Lives in its own module so routers can import it without importing
``app.main`` (which imports the routers — that would be a circular import).
"""

from __future__ import annotations

from fastapi.templating import Jinja2Templates

from app import config

templates = Jinja2Templates(directory=str(config.BASE_DIR / "app" / "templates"))


def rupiah(value: int | float | None) -> str:
    """Format an integer Rupiah amount as 'Rp 12.500'."""
    if value is None:
        return "Rp 0"
    return "Rp {:,}".format(int(value)).replace(",", ".")


def qty(value: object) -> str:
    return f"{value}"


templates.env.filters["rupiah"] = rupiah
templates.env.globals["STORE_NAME"] = config.STORE_NAME
templates.env.globals["STORE_ADDRESS"] = config.STORE_ADDRESS
templates.env.globals["STORE_PHONE"] = config.STORE_PHONE