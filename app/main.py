"""FastAPI application entry point.

Kept intentionally small: routers are mounted here, and everything that is not
HTTP plumbing lives in ``app/services``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.db import init_db
from app.deps import AuthRequired
from app.routers import auth, dashboard, pos, products, reports, sales

config.load_dotenv_if_present()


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


@app.exception_handler(AuthRequired)
async def _auth_required_handler(_request: Request, _exc: AuthRequired) -> RedirectResponse:
    """Anonymous request to a protected route → login page, not a 500."""
    return RedirectResponse(url="/login", status_code=303)


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(pos.router)
app.include_router(products.router)
app.include_router(sales.router)
app.include_router(reports.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "kasirku"}


@app.get("/")
def index() -> RedirectResponse:
    return RedirectResponse(url="/login", status_code=303)