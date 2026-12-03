"""Registro, inicio de sesión con correo o con Google, y aislamiento de los datos entre usuarios."""

import dataclasses
import json
import urllib.parse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import create_app
from app.models.user import User
from app.services.user_service import hash_password, verify_password
from tests.conftest import LEGITIMATE, SUSPICIOUS, login
from tests.test_mailbox import FakeGoogle

ANA = {"name": "Ana Pérez", "email": "Ana@Example.com", "password": "clave-segura-1"}
LUIS = {"name": "Luis Rojas", "email": "luis@example.com", "password": "otra-clave-22"}


class FakeGoogleLogin(FakeGoogle):
    """Añade el endpoint userinfo (openid) a la Google simulada."""

    def __init__(self, sub="google-sub-123", email="maria@gmail.com", name="María López"):
        super().__init__()
        self.profile = {"sub": sub, "email": email, "email_verified": True, "name": name}

    def __call__(self, method, url, headers, body):
        if url.startswith("https://openidconnect.googleapis.com/v1/userinfo"):
            return 200, json.dumps(self.profile).encode()
        if urllib.parse.urlparse(url).path == "/token":
            form = urllib.parse.parse_qs(body.decode())
            if form.get("code") == ["codigo-login"]:
                return 200, json.dumps({"access_token": "ya29.login", "scope": "openid email profile"}).encode()
        return super().__call__(method, url, headers, body)


@pytest.fixture
def app(settings):
    return create_app(dataclasses.replace(
        settings, google_client_id="cliente.apps.googleusercontent.com", google_client_secret="secreto-del-cliente",
    ))


def register(client, data):
    return client.post("/api/auth/register", json=data)


def as_user(client, token):
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_password_hashing():
    stored = hash_password("mi-clave-123")
    assert stored.startswith("scrypt$") and "mi-clave-123" not in stored
    assert verify_password("mi-clave-123", stored) and not verify_password("otra", stored)
    assert hash_password("mi-clave-123") != stored  # sal aleatoria


def test_register_and_login_with_email(app):
    with TestClient(app) as client:
        created = register(client, ANA)
        assert created.status_code == 201
        user = created.json()["user"]
        assert user["email"] == "ana@example.com" and user["name"] == "Ana Pérez" and user["is_admin"] is False

        response = client.post("/api/auth/login", json={"username": "ANA@example.com", "password": ANA["password"]})
        assert response.status_code == 200 and response.json()["user"]["id"] == user["id"]
        assert client.post("/api/auth/login", json={"username": ANA["email"], "password": "incorrecta"}).status_code == 401

        with client.app.state.session_factory() as db:
            stored = db.scalar(select(User).where(User.email == "ana@example.com"))
        assert ANA["password"] not in stored.password_hash


@pytest.mark.parametrize("data, status, message", [
    ({**ANA, "password": "corta"}, 422, "al menos 8 caracteres"),
    ({**ANA, "email": "no-es-correo"}, 422, "correo válido"),
    ({**ANA, "name": "   "}, 422, "nombre"),
    ({**ANA, "email": "admin"}, 422, "correo válido"),
])
def test_register_validation(app, data, status, message):
    with TestClient(app) as client:
        response = register(client, data)
        assert response.status_code == status and message in response.text


def test_register_duplicate_email(app):
    with TestClient(app) as client:
        register(client, ANA)
        response = register(client, {**ANA, "email": "ana@example.com"})
        assert response.status_code == 409 and "Ya existe una cuenta" in response.json()["detail"]


def test_users_only_see_their_own_data(app):
    with TestClient(app) as client:
        ana_token = register(client, ANA).json()["access_token"]
        luis_token = register(client, LUIS).json()["access_token"]

        as_user(client, ana_token)
        ana_analysis = client.post("/api/analyze", json=SUSPICIOUS).json()
        client.post("/api/analyze", json=LEGITIMATE)

        as_user(client, luis_token)
        assert client.get("/api/analyses").json()["total"] == 0
        assert client.get("/api/stats").json()["total"] == 0
        assert client.get(f"/api/analyses/{ana_analysis['id']}").status_code == 404
        assert client.delete(f"/api/analyses/{ana_analysis['id']}").status_code == 404
        client.post("/api/analyze", json=LEGITIMATE)

        as_user(client, ana_token)
        assert client.get("/api/analyses").json()["total"] == 2
        assert client.get("/api/stats").json()["total"] == 2
        assert client.get(f"/api/analyses/{ana_analysis['id']}").status_code == 200


def test_only_admin_can_change_google_setup(app):
    with TestClient(app) as client:
        as_user(client, register(client, ANA).json()["access_token"])
        status = client.get("/api/setup/status").json()
        assert status["can_configure"] is False and status["google_configured"] is True
        payload = {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-12345678"}
        assert client.post("/api/setup/google", json=payload).status_code == 403
        assert client.delete("/api/setup/google").status_code == 403
        login(client)
        assert client.get("/api/setup/status").json()["can_configure"] is True


def test_providers_endpoint(app, settings):
    with TestClient(app) as client:
        assert client.get("/api/auth/providers").json() == {"google": True, "registration": True}
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/auth/providers").json()["google"] is False
        assert client.post("/api/auth/google/start").status_code == 400


def google_login(client, code="codigo-login"):
    url = client.post("/api/auth/google/start").json()["authorization_url"]
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert query["scope"] == ["openid email profile"]
    return client.get("/api/mailbox/google/callback", params={"code": code, "state": query["state"][0]})


def test_sign_in_with_google_creates_account_and_session(app):
    fake = FakeGoogleLogin()
    with TestClient(app, follow_redirects=False) as client:
        client.app.state.google_transport = fake
        response = google_login(client)
        assert response.status_code == 307
        location = response.headers["location"]
        assert location.startswith("http://localhost:5173/auth/google#")
        fragment = urllib.parse.parse_qs(location.split("#", 1)[1])

        me = as_user(client, fragment["token"][0]).get("/api/auth/me").json()
        assert me["email"] == "maria@gmail.com" and me["name"] == "María López"
        assert me["google_linked"] is True and me["has_password"] is False and me["is_admin"] is False

        # Segunda vez: la misma cuenta (no se duplica)
        client.headers.pop("Authorization")
        second = urllib.parse.parse_qs(google_login(client).headers["location"].split("#", 1)[1])
        assert as_user(client, second["token"][0]).get("/api/auth/me").json()["id"] == me["id"]


def test_google_login_links_existing_email_account(app):
    fake = FakeGoogleLogin(email="ana@example.com")
    with TestClient(app, follow_redirects=False) as client:
        client.app.state.google_transport = fake
        ana_id = register(client, ANA).json()["user"]["id"]
        fragment = urllib.parse.parse_qs(google_login(client).headers["location"].split("#", 1)[1])
        assert as_user(client, fragment["token"][0]).get("/api/auth/me").json()["id"] == ana_id


def test_google_login_errors_return_to_login_page(app):
    with TestClient(app, follow_redirects=False) as client:
        client.app.state.google_transport = FakeGoogleLogin()
        url = client.post("/api/auth/google/start").json()["authorization_url"]
        state = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["state"][0]
        cancelled = client.get("/api/mailbox/google/callback", params={"error": "access_denied", "state": state})
        assert cancelled.headers["location"].startswith("http://localhost:5173/login?error=")


def test_each_user_links_their_own_gmail(app):
    fake = FakeGoogle()
    with TestClient(app, follow_redirects=False) as client:
        client.app.state.google_transport = fake
        ana_token = register(client, ANA).json()["access_token"]
        luis_token = register(client, LUIS).json()["access_token"]

        as_user(client, ana_token)
        url = client.post("/api/mailbox/google/start").json()["authorization_url"]
        state = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["state"][0]
        assert client.get("/api/mailbox/google/callback", params={"code": "codigo-valido", "state": state}).headers[
            "location"].endswith("gmail=vinculado")
        assert client.get("/api/mailbox/status").json()["linked"] is True
        assert client.post("/api/mailbox/sync").json()["analyzed"] == 2

        as_user(client, luis_token)
        assert client.get("/api/mailbox/status").json()["linked"] is False
        assert client.post("/api/mailbox/sync").status_code == 400
        assert client.get("/api/analyses", params={"source": "gmail"}).json()["total"] == 0
