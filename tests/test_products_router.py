"""HTTP-level product management: role guards, validation, restock trail."""

import pytest

from app.models import Product, Sale, StockMovement, User


def login(client, username, password):
    return client.post(
        "/login", data={"username": username, "password": password},
        follow_redirects=False,
    )


@pytest.fixture()
def admin_client(client):
    login(client, "admin", "admin123")
    return client


@pytest.fixture()
def kasir_client(client):
    login(client, "kasir", "kasir123")
    return client


class TestRoleGuards:
    @pytest.mark.parametrize("path", [
        "/products", "/products/new", "/reports/daily", "/reports/daily.csv",
    ])
    def test_kasir_is_forbidden(self, kasir_client, path):
        assert kasir_client.get(path).status_code == 403

    @pytest.mark.parametrize("path", ["/products", "/reports/daily"])
    def test_anonymous_is_redirected(self, client, path):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 303
        assert r.headers["location"] == "/login"

    def test_kasir_cannot_restock(self, kasir_client):
        assert kasir_client.post("/products/1/restock", data={"qty": "5"}).status_code == 403

    def test_kasir_cannot_void(self, seeded, kasir_client):
        sale = Sale(invoice_no="INV-X-0001", cashier_id=2, subtotal=0, total=0,
                    paid_amount=0)
        seeded.add(sale)
        seeded.commit()
        assert kasir_client.post(f"/sales/{sale.id}/void").status_code == 403

    def test_kasir_can_use_pos(self, kasir_client):
        assert kasir_client.get("/pos").status_code == 200


class TestProductCrud:
    def test_list_renders_products(self, admin_client):
        body = admin_client.get("/products").text
        assert "Teh Botol" in body
        assert "MNM-001" in body

    def test_create_product(self, admin_client, seeded):
        r = admin_client.post("/products/new", data={
            "sku": "snack-01", "name": "Keripik", "category_id": "",
            "price": "8000", "cost_price": "6000", "stock": "7", "unit": "bungkus",
        }, follow_redirects=False)
        assert r.status_code == 303
        product = seeded.query(Product).filter(Product.sku == "SNACK-01").one()
        assert product.name == "Keripik"
        assert product.stock == 7

    def test_initial_stock_writes_a_movement(self, admin_client, seeded):
        admin_client.post("/products/new", data={
            "sku": "SNACK-02", "name": "Wafer", "category_id": "",
            "price": "3000", "cost_price": "2000", "stock": "4", "unit": "pcs",
        }, follow_redirects=False)
        product = seeded.query(Product).filter(Product.sku == "SNACK-02").one()
        movements = seeded.query(StockMovement).filter_by(product_id=product.id).all()
        assert len(movements) == 1
        assert movements[0].reason == "restock"
        assert movements[0].change == 4

    def test_duplicate_sku_is_rejected_with_a_message(self, admin_client):
        r = admin_client.post("/products/new", data={
            "sku": "MNM-001", "name": "Duplikat", "category_id": "",
            "price": "1000", "cost_price": "500", "stock": "0", "unit": "pcs",
        }, follow_redirects=False)
        assert r.status_code == 400
        assert "sudah dipakai" in r.text

    def test_negative_price_is_rejected(self, admin_client):
        r = admin_client.post("/products/new", data={
            "sku": "NEG-1", "name": "Minus", "category_id": "",
            "price": "-5", "cost_price": "0", "stock": "0", "unit": "pcs",
        }, follow_redirects=False)
        assert r.status_code == 400

    def test_non_numeric_price_is_rejected(self, admin_client):
        r = admin_client.post("/products/new", data={
            "sku": "ABC-1", "name": "Salah", "category_id": "",
            "price": "seribu", "cost_price": "0", "stock": "0", "unit": "pcs",
        }, follow_redirects=False)
        assert r.status_code == 400
        assert "harus berupa angka" in r.text

    def test_edit_updates_price(self, admin_client, seeded):
        product = seeded.query(Product).one()
        r = admin_client.post(f"/products/{product.id}/edit", data={
            "sku": product.sku, "name": "Teh Botol Besar", "category_id": "",
            "price": "7000", "cost_price": "4500", "unit": "botol",
        }, follow_redirects=False)
        assert r.status_code == 303
        seeded.refresh(product)
        assert product.price == 7_000
        assert product.name == "Teh Botol Besar"

    def test_toggle_deactivates(self, admin_client, seeded):
        product = seeded.query(Product).one()
        admin_client.post(f"/products/{product.id}/toggle", follow_redirects=False)
        seeded.refresh(product)
        assert product.is_active is False


class TestRestock:
    def test_restock_increases_stock_and_logs(self, admin_client, seeded):
        product = seeded.query(Product).one()
        before = product.stock
        r = admin_client.post(f"/products/{product.id}/restock",
                              data={"qty": "5"}, follow_redirects=False)
        assert r.status_code == 303
        seeded.refresh(product)
        assert product.stock == before + 5

        movement = (
            seeded.query(StockMovement)
            .filter_by(product_id=product.id, reason="restock")
            .order_by(StockMovement.id.desc())
            .first()
        )
        assert movement.change == 5
        assert movement.stock_after == product.stock

    def test_restock_rejects_zero_and_negative(self, admin_client, seeded):
        product = seeded.query(Product).one()
        before = product.stock
        for bad in ("0", "-3"):
            r = admin_client.post(f"/products/{product.id}/restock",
                                  data={"qty": bad}, follow_redirects=False)
            assert r.status_code == 400
        seeded.refresh(product)
        assert product.stock == before

    def test_restock_rejects_non_numeric(self, admin_client, seeded):
        product = seeded.query(Product).one()
        r = admin_client.post(f"/products/{product.id}/restock",
                              data={"qty": "banyak"}, follow_redirects=False)
        assert r.status_code == 400