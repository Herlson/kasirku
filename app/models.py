"""SQLAlchemy models for KASIRKU.

Design notes that matter for the report (see docs/laporan Bab 3/4):

* All money columns are ``Integer`` Rupiah. IDR has no circulating subunit, so
  integers are exact and floats are never involved (BR-8).
* ``SaleItem`` snapshots ``unit_price`` and ``cost_price_snapshot`` so that
  changing a product's price tomorrow cannot rewrite yesterday's receipt or
  corrupt the profit figure (BR-2).
* ``StockMovement`` is an append-only audit trail: every sale, void, and
  restock leaves a row with the resulting stock (BR-1/BR-7).
* A sale is never deleted. Voiding is a status transition (BR-7).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

ROLES = ("admin", "kasir")
SALE_STATUSES = ("paid", "void")
PAYMENT_METHODS = ("cash", "qris", "transfer")
MOVEMENT_REASONS = ("sale", "void", "restock")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False, default="kasir")
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    sales: Mapped[list["Sale"]] = relationship(back_populates="cashier")

    __table_args__ = (
        CheckConstraint("role IN ('admin', 'kasir')", name="ck_users_role"),
    )

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id"), nullable=True
    )
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_price: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="pcs")
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    category: Mapped["Category | None"] = relationship(back_populates="products")
    sale_items: Mapped[list["SaleItem"]] = relationship(back_populates="product")
    movements: Mapped[list["StockMovement"]] = relationship(back_populates="product")

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("cost_price >= 0", name="ck_products_cost_non_negative"),
        CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
        Index("ix_products_name", "name"),
    )


class Sale(Base):
    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_no: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    cashier_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    subtotal: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discount_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    discount_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discount_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tax_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    paid_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    change_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    payment_method: Mapped[str] = mapped_column(
        String(10), nullable=False, default="cash"
    )
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="paid")

    cashier: Mapped["User"] = relationship(back_populates="sales")
    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("status IN ('paid', 'void')", name="ck_sales_status"),
        CheckConstraint(
            "payment_method IN ('cash', 'qris', 'transfer')",
            name="ck_sales_payment_method",
        ),
        CheckConstraint(
            "discount_type IS NULL OR discount_type IN ('percent', 'nominal')",
            name="ck_sales_discount_type",
        ),
        CheckConstraint("total >= 0", name="ck_sales_total_non_negative"),
        CheckConstraint("paid_amount >= 0", name="ck_sales_paid_non_negative"),
        Index("ix_sales_created_at", "created_at"),
        Index("ix_sales_status", "status"),
    )

    @property
    def is_void(self) -> bool:
        return self.status == "void"


class SaleItem(Base):
    __tablename__ = "sale_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    sale_id: Mapped[int] = mapped_column(
        ForeignKey("sales.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)

    # Snapshotted at sale time — see BR-2. Never read live from Product.
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)
    line_discount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    line_total: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_price_snapshot: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    sale: Mapped["Sale"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="sale_items")

    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_sale_items_qty_positive"),
        CheckConstraint("line_total >= 0", name="ck_sale_items_total_non_negative"),
        Index("ix_sale_items_sale_id", "sale_id"),
    )

    @property
    def gross_profit(self) -> int:
        return (self.unit_price - self.cost_price_snapshot) * self.qty - self.line_discount


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    change: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(10), nullable=False)
    ref_sale_id: Mapped[int | None] = mapped_column(
        ForeignKey("sales.id"), nullable=True
    )
    stock_after: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="movements")

    __table_args__ = (
        CheckConstraint(
            "reason IN ('sale', 'void', 'restock')", name="ck_movements_reason"
        ),
        CheckConstraint("stock_after >= 0", name="ck_movements_stock_after"),
        Index(
            "ix_stock_movements_product_created", "product_id", "created_at"
        ),
    )