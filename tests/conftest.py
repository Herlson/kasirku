"""Shared fixtures.

The database path is pinned to a temp directory *before* ``app.config`` is
imported anywhere, because config reads the environment at import time. That
keeps the real ``kasirku.db`` untouched by the test run.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "scripts"))

_TMP_DIR = tempfile.mkdtemp(prefix="kasirku-tests-")
os.environ["KASIRKU_DB"] = str(Path(_TMP_DIR) / "test.db")
os.environ["SECRET_KEY"] = "test-only-secret"

import pytest  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.models import Base, Category, Product, User  # noqa: E402
from app.security import hash_password  # noqa: E402


def _reset_schema() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture()
def db():
    """Empty schema, one session, torn down after the test."""
    _reset_schema()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def seeded(db):
    """Two users and one product — enough for auth and constraint tests."""
    admin = User(
        username="admin", password_hash=hash_password("admin123"),
        name="Admin", role="admin",
    )
    kasir = User(
        username="kasir", password_hash=hash_password("kasir123"),
        name="Kasir", role="kasir",
    )
    db.add_all([admin, kasir])
    db.flush()

    category = Category(name="Minuman")
    db.add(category)
    db.flush()
    db.add(
        Product(
            sku="MNM-001", name="Teh Botol", category_id=category.id,
            price=5000, cost_price=4000, stock=10, unit="botol",
        )
    )
    db.commit()
    return db


@pytest.fixture()
def client(seeded):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client