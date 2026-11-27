"""Request-scoped dependencies: who is logged in, and may they be here."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import SESSION_COOKIE
from app.db import get_db
from app.models import User
from app.security import decode_session


class AuthRequired(Exception):
    """Raised when an anonymous request hits a protected route.

    Handled globally in ``app.main`` by redirecting to /login, which keeps the
    guard out of every route body. Raising (rather than returning a redirect
    per-route) means forgetting a check fails closed and loudly.
    """


def current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    payload = decode_session(token)
    if not payload:
        return None
    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    return user


def require_user(user: User | None = Depends(current_user)) -> User:
    if user is None:
        raise AuthRequired()
    return user


def require_admin(user: User = Depends(require_user)) -> User:
    """Role guard. 403, not a redirect: the user is authenticated but not
    allowed, and silently bouncing them would hide the bug during testing."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Halaman ini hanya untuk admin.",
        )
    return user