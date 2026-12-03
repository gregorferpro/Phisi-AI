import dataclasses
import time

import pytest

from app.main import create_app
from app.services.auth_service import MAX_FAILED_ATTEMPTS, create_token, verify_token
from tests.conftest import SUSPICIOUS, logged_in

PROTECTED = [
    ("post", "/api/analyze"),
    ("get", "/api/analyses"),
    ("get", "/api/analyses/1"),
    ("delete", "/api/analyses/1"),
    ("get", "/api/stats"),
    ("get", "/api/model/info"),
    ("get", "/api/model/metrics"),
    ("get", "/api/mailbox/status"),
    ("post", "/api/mailbox/sync"),
    ("get", "/api/auth/me"),
]


def test_login_with_default_admin_credentials(anonymous_client):
    response = anonymous_client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "admin" and data["user"]["is_admin"] is True and data["token_type"] == "bearer"
    assert data["expires_at"] > time.time()

    me = anonymous_client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"}).json()
    assert me["is_admin"] is True and me["default_credentials"] is True


def test_login_with_wrong_credentials(anonymous_client):
    response = anonymous_client.post("/api/auth/login", json={"username": "admin", "password": "otra"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Usuario o contraseña incorrectos."


@pytest.mark.parametrize("method, path", PROTECTED)
def test_protected_endpoints_require_token(anonymous_client, method, path):
    assert getattr(anonymous_client, method)(path).status_code == 401


def test_health_is_public(anonymous_client):
    assert anonymous_client.get("/api/health").status_code == 200


def test_invalid_and_expired_tokens_are_rejected(anonymous_client, settings):
    forged = anonymous_client.get("/api/stats", headers={"Authorization": "Bearer abc.def"})
    assert forged.status_code == 401

    token, _ = create_token("admin", settings.secret_key, hours=0)
    time.sleep(1.1)
    assert verify_token(token, settings.secret_key) is None

    other_key_token, _ = create_token("admin", b"otra-clave", hours=1)
    assert verify_token(other_key_token, settings.secret_key) is None


def test_login_is_blocked_after_repeated_failures(anonymous_client):
    for _ in range(MAX_FAILED_ATTEMPTS):
        anonymous_client.post("/api/auth/login", json={"username": "admin", "password": "mal"})
    blocked = anonymous_client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert blocked.status_code == 429


def test_custom_credentials_from_settings(settings):
    custom = dataclasses.replace(settings, admin_username="docente", admin_password="Clave-Segura-2026")
    app = create_app(custom)
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        assert client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).status_code == 401
        token = client.post(
            "/api/auth/login", json={"username": "docente", "password": "Clave-Segura-2026"}
        ).json()["access_token"]
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
        assert me["email"] == "docente" and me["is_admin"] is True and me["default_credentials"] is False


def test_authenticated_flow_still_analyzes(settings):
    with logged_in(create_app(settings)) as client:
        assert client.post("/api/analyze", json=SUSPICIOUS).status_code == 201
