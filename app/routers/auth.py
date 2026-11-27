"""Login / logout."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import SESSION_COOKIE, SESSION_MAX_AGE
from app.db import get_db
from app.deps import current_user
from app.models import User
from app.security import encode_session, verify_password
from app.templating import templates

router = APIRouter()


def landing_for(user: User) -> str:
    """Both roles land on the dashboard for now; the POS screen arrives in a
    later step and the dashboard is role-aware."""
    return "/dashboard"


@router.get("/login")
def login_form(request: Request, user: User | None = Depends(current_user)):
    if user is not None:
        return RedirectResponse(url=landing_for(user), status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": request.query_params.get("error")},
    )


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == username.strip()).first()
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        # One message for both cases: never reveal whether a username exists.
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Username atau password salah.", "username": username},
            status_code=401,
        )

    token = encode_session({"user_id": user.id, "role": user.role})
    response = RedirectResponse(url=landing_for(user), status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response