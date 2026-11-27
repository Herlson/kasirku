"""HTTP auth and role separation, exercised through Starlette's TestClient."""

import pytest

from app.config import SESSION_COOKIE


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


class TestAnonymous:
    def test_dashboard_redirects_to_login(self, client):
        r = client.get("/dashboard", follow_redirects=False)
        assert r.status_code == 303
        assert r.headers["location"] == "/login"

    def test_login_page_renders(self, client):
        assert client.get("/login").status_code == 200

    def test_root_redirects(self, client):
        assert client.get("/", follow_redirects=False).status_code == 303

    def test_health(self, client):
        assert client.get("/health").json()["status"] == "ok"


class TestLogin:
    def test_bad_password_rejected(self, client):
        r = login(client, "admin", "wrong")
        assert r.status_code == 401
        assert SESSION_COOKIE not in r.cookies

    def test_unknown_user_rejected(self, client):
        assert login(client, "nobody", "x").status_code == 401

    def test_admin_lands_on_dashboard(self, client):
        r = login(client, "admin", "admin123")
        assert r.status_code == 303
        assert r.headers["location"] == "/dashboard"
        assert client.get("/dashboard").status_code == 200

    def test_error_message_does_not_reveal_user_existence(self, client):
        unknown = login(client, "nobody", "x").text
        wrong = login(client, "admin", "x").text
        assert "Username atau password salah" in unknown
        assert "Username atau password salah" in wrong


class TestRoleSeparation:
    @pytest.fixture()
    def admin_html(self, client):
        login(client, "admin", "admin123")
        return client.get("/dashboard").text

    @pytest.fixture()
    def kasir_html(self, client):
        login(client, "kasir", "kasir123")
        return client.get("/dashboard").text

    def test_admin_sees_omzet(self, admin_html):
        assert "Omzet hari ini" in admin_html

    def test_admin_nav_shows_products(self, admin_html):
        assert 'href="/products"' in admin_html

    def test_kasir_cannot_see_omzet(self, kasir_html):
        assert "Omzet hari ini" not in kasir_html

    def test_kasir_nav_hides_products(self, kasir_html):
        assert 'href="/products"' not in kasir_html


class TestLogout:
    def test_logout_clears_session(self, client):
        login(client, "admin", "admin123")
        assert client.get("/dashboard").status_code == 200
        assert client.get("/logout", follow_redirects=False).status_code == 303
        assert client.get("/dashboard", follow_redirects=False).status_code == 303