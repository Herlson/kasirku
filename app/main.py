"""FastAPI application entry point.

Kept intentionally small: routers are mounted here, and everything that is not
HTTP plumbing lives in ``app/services``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import config
from app.db import init_db

config.load_dotenv_if_present()

templates = Jinja2Templates(directory=str(config.BASE_DIR / "app" / "templates"))


def rupiah(value: int | float | None) -> str:
    """Format an integer Rupiah amount as 'Rp 12.500'."""
    if value is None:
        return "Rp 0"
    return "Rp {:,}".format(int(value)).replace(",", ".")


templates.env.filters["rupiah"] = rupiah
templates.env.globals["STORE_NAME"] = config.STORE_NAME
templates.env.globals["STORE_ADDRESS"] = config.STORE_ADDRESS
templates.env.globals["STORE_PHONE"] = config.STORE_PHONE


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="KASIRKU", lifespan=lifespan)
app.mount(
    "/static",
    StaticFiles(directory=str(config.BASE_DIR / "app" / "static")),
    name="static",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "kasirku"}


@app.get("/")
def index() -> RedirectResponse:
    return RedirectResponse(url="/login", status_code=303)