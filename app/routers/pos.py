"""The POS screen: cart manipulation and checkout.

Cart mutations always answer with a redirect and a refreshed cart cookie, so a
browser refresh can never re-submit a sale (POST/redirect/GET).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import SESSION_MAX_AGE
from app.db import get_db
from app.deps import require_user
from app.models import Product, User
from app.security import CART_COOKIE, decode_cart, encode_cart
from app.services import cart as cart_service
from app.services.checkout import CheckoutError, checkout
from app.templating import templates

router = APIRouter()


def load_cart(request: Request) -> list[dict]:
    return decode_cart(request.cookies.get(CART_COOKIE, ""))


def cart_response(cart: list[dict], url: str = "/pos") -> RedirectResponse:
    response = RedirectResponse(url=url, status_code=303)
    if cart:
        response.set_cookie(
            CART_COOKIE,
            encode_cart(cart),
            max_age=SESSION_MAX_AGE,
            httponly=True,
            samesite="lax",
        )
    else:
        response.delete_cookie(CART_COOKIE)
    return response


@router.get("/pos")
def pos_screen(
    request: Request,
    q: str = "",
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.is_active.is_(True))
    if q.strip():
        needle = f"%{q.strip()}%"
        query = query.filter(
            or_(Product.name.ilike(needle), Product.sku.ilike(needle))
        )
    products = query.order_by(Product.name).limit(60).all()

    cart = load_cart(request)
    lines = cart_service.resolve(cart, db)

    return templates.TemplateResponse(
        request=request,
        name="pos/index.html",
        context={
            "user": user,
            "products": products,
            "q": q,
            "cart": cart,
            "lines": lines,
            "subtotal": cart_service.subtotal(lines),
            "item_count": cart_service.item_count(cart),
            "has_problem": cart_service.has_stock_problem(lines),
        },
    )


@router.post("/pos/add")
def add_to_cart(
    request: Request,
    product_id: str = Form(""),
    qty: str = Form("1"),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    cart = load_cart(request)
    try:
        product_key = int(product_id)
        quantity = max(1, int(qty or "1"))
    except ValueError:
        return cart_response(cart)

    product = db.get(Product, product_key)
    if product is None or not product.is_active:
        return cart_response(cart)

    return cart_response(cart_service.add_item(cart, product_key, quantity))


@router.post("/pos/update")
def update_cart_line(
    request: Request,
    product_id: str = Form(""),
    qty: str = Form("1"),
    user: User = Depends(require_user),
):
    cart = load_cart(request)
    try:
        product_key = int(product_id)
        quantity = int(qty)
    except ValueError:
        return cart_response(cart)
    return cart_response(cart_service.set_qty(cart, product_key, quantity))


@router.post("/pos/remove")
def remove_cart_line(
    request: Request,
    product_id: str = Form(""),
    user: User = Depends(require_user),
):
    cart = load_cart(request)
    try:
        product_key = int(product_id)
    except ValueError:
        return cart_response(cart)
    return cart_response(cart_service.remove_item(cart, product_key))


@router.post("/pos/clear")
def clear_cart(
    request: Request,
    user: User = Depends(require_user),
):
    return cart_response([])


@router.get("/pos/checkout")
def checkout_screen(
    request: Request,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    cart = load_cart(request)
    lines = cart_service.resolve(cart, db)
    if not lines:
        return RedirectResponse(url="/pos", status_code=303)

    subtotal = cart_service.subtotal(lines)
    return templates.TemplateResponse(
        request=request,
        name="pos/checkout.html",
        context={
            "user": user,
            "lines": lines,
            "subtotal": subtotal,
            "has_problem": cart_service.has_stock_problem(lines),
            "suggested_paid": subtotal,
            "error": None,
            "form": {},
        },
    )


@router.post("/pos/checkout")
def do_checkout(
    request: Request,
    paid: str = Form(""),
    payment_method: str = Form("cash"),
    discount_type: str = Form(""),
    discount_value: str = Form("0"),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    cart = load_cart(request)
    lines = cart_service.resolve(cart, db)
    if not lines:
        return RedirectResponse(url="/pos", status_code=303)

    subtotal = cart_service.subtotal(lines)
    form = {
        "paid": paid,
        "payment_method": payment_method,
        "discount_type": discount_type,
        "discount_value": discount_value,
    }

    def render_error(message: str):
        return templates.TemplateResponse(
            request=request,
            name="pos/checkout.html",
            context={
                "user": user,
                "lines": lines,
                "subtotal": subtotal,
                "has_problem": cart_service.has_stock_problem(lines),
                "suggested_paid": subtotal,
                "error": message,
                "form": form,
            },
            status_code=400,
        )

    try:
        paid_amount = int(paid or "0")
        discount_number = int(discount_value or "0")
    except ValueError:
        return render_error("Jumlah pembayaran dan diskon harus berupa angka.")

    discount = None
    if discount_type in ("percent", "nominal") and discount_number > 0:
        discount = (discount_type, discount_number)

    try:
        sale = checkout(
            db,
            cashier=user,
            cart=cart,
            paid_amount=paid_amount,
            payment_method=payment_method,
            discount=discount,
        )
    except CheckoutError as exc:
        return render_error(str(exc))

    response = RedirectResponse(url=f"/sales/{sale.id}/receipt", status_code=303)
    response.delete_cookie(CART_COOKIE)
    return response