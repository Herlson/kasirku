"""Product and category management (admin only) plus stock intake.

Stock is never editable through the edit form: it only moves through restock or
sales, which keeps the stock_movements audit trail complete (US-03).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin
from app.models import Category, Product, StockMovement, User
from app.templating import templates

router = APIRouter()


def _to_int(value: str, field: str) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        raise ValueError(f"{field} harus berupa angka.")


def _categories(db: Session) -> list[Category]:
    return db.query(Category).order_by(Category.name).all()


def _render_form(
    request: Request,
    user: User,
    db: Session,
    *,
    product: Product | None = None,
    error: str | None = None,
    form: dict | None = None,
    status_code: int = 200,
):
    return templates.TemplateResponse(
        request=request,
        name="products/form.html",
        context={
            "user": user,
            "product": product,
            "error": error,
            "categories": _categories(db),
            "form": form or {},
        },
        status_code=status_code,
    )


@router.get("/products")
def list_products(
    request: Request,
    q: str = "",
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Product)
    if q.strip():
        needle = f"%{q.strip()}%"
        query = query.filter(
            or_(Product.name.ilike(needle), Product.sku.ilike(needle))
        )
    products = query.order_by(Product.name).limit(200).all()
    return templates.TemplateResponse(
        request=request,
        name="products/list.html",
        context={"user": user, "products": products, "q": q},
    )


@router.get("/products/new")
def new_product_form(
    request: Request,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return _render_form(request, user, db)


@router.post("/products/new")
def create_product(
    request: Request,
    sku: str = Form(""),
    name: str = Form(""),
    category_id: str = Form(""),
    price: str = Form(""),
    cost_price: str = Form(""),
    stock: str = Form(""),
    unit: str = Form("pcs"),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    form = {
        "sku": sku, "name": name, "category_id": category_id,
        "price": price, "cost_price": cost_price, "stock": stock, "unit": unit,
    }
    try:
        if not sku.strip() or not name.strip():
            raise ValueError("SKU dan nama produk wajib diisi.")
        price_value = _to_int(price, "Harga jual")
        cost_value = _to_int(cost_price or "0", "Harga modal")
        stock_value = _to_int(stock or "0", "Stok awal")
        if min(price_value, cost_value, stock_value) < 0:
            raise ValueError("Harga dan stok tidak boleh negatif.")
    except ValueError as exc:
        return _render_form(request, user, db, error=str(exc), form=form, status_code=400)

    product = Product(
        sku=sku.strip().upper(),
        name=name.strip(),
        category_id=int(category_id) if category_id else None,
        price=price_value,
        cost_price=cost_value,
        stock=stock_value,
        unit=unit.strip() or "pcs",
    )
    db.add(product)
    try:
        db.flush()
        if stock_value > 0:
            db.add(
                StockMovement(
                    product_id=product.id,
                    change=stock_value,
                    reason="restock",
                    stock_after=stock_value,
                    created_by=user.id,
                )
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        return _render_form(
            request, user, db,
            error=f"SKU '{sku.strip().upper()}' sudah dipakai produk lain.",
            form=form, status_code=400,
        )
    return RedirectResponse(url="/products", status_code=303)


@router.get("/products/{product_id}/edit")
def edit_product_form(
    product_id: int,
    request: Request,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None:
        return RedirectResponse(url="/products", status_code=303)
    return _render_form(request, user, db, product=product)


@router.post("/products/{product_id}/edit")
def update_product(
    product_id: int,
    request: Request,
    sku: str = Form(""),
    name: str = Form(""),
    category_id: str = Form(""),
    price: str = Form(""),
    cost_price: str = Form(""),
    unit: str = Form("pcs"),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None:
        return RedirectResponse(url="/products", status_code=303)

    form = {
        "sku": sku, "name": name, "category_id": category_id,
        "price": price, "cost_price": cost_price, "unit": unit,
    }
    try:
        if not sku.strip() or not name.strip():
            raise ValueError("SKU dan nama produk wajib diisi.")
        price_value = _to_int(price, "Harga jual")
        cost_value = _to_int(cost_price or "0", "Harga modal")
        if min(price_value, cost_value) < 0:
            raise ValueError("Harga tidak boleh negatif.")
    except ValueError as exc:
        return _render_form(
            request, user, db, product=product, error=str(exc),
            form=form, status_code=400,
        )

    product.sku = sku.strip().upper()
    product.name = name.strip()
    product.category_id = int(category_id) if category_id else None
    product.price = price_value
    product.cost_price = cost_value
    product.unit = unit.strip() or "pcs"
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return _render_form(
            request, user, db, product=product,
            error=f"SKU '{sku.strip().upper()}' sudah dipakai produk lain.",
            form=form, status_code=400,
        )
    return RedirectResponse(url="/products", status_code=303)


@router.post("/products/{product_id}/toggle")
def toggle_product(
    product_id: int,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is not None:
        product.is_active = not product.is_active
        db.commit()
    return RedirectResponse(url="/products", status_code=303)


@router.post("/products/{product_id}/restock")
def restock(
    product_id: int,
    request: Request,
    qty: str = Form(""),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None:
        return RedirectResponse(url="/products", status_code=303)

    try:
        amount = _to_int(qty, "Jumlah stok")
        if amount <= 0:
            raise ValueError("Jumlah stok harus lebih dari 0.")
    except ValueError as exc:
        return templates.TemplateResponse(
            request=request,
            name="products/list.html",
            context={
                "user": user,
                "products": db.query(Product).order_by(Product.name).all(),
                "q": "",
                "error": str(exc),
            },
            status_code=400,
        )

    product.stock += amount
    db.add(
        StockMovement(
            product_id=product.id,
            change=amount,
            reason="restock",
            stock_after=product.stock,
            created_by=user.id,
        )
    )
    db.commit()
    return RedirectResponse(url="/products", status_code=303)


@router.post("/categories")
def create_category(
    name: str = Form(""),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cleaned = name.strip()
    if cleaned:
        db.add(Category(name=cleaned))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return RedirectResponse(url="/products", status_code=303)