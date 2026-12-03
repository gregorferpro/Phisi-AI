"""Pruebas de «Continuar con Google» y de la sincronización con una Gmail API simulada (sin conectar con Google)."""

import base64
import dataclasses
import json
import urllib.parse

import pytest
from sqlalchemy import create_engine, inspect, select, text

from app.database import init_db
from app.main import create_app
from app.models.mailbox_account import GmailAccount
from app.services.google_client import GMAIL_SCOPE, GMAIL_SEND_SCOPE
from app.services.mailbox_service import mask_address
from tests.conftest import LEGITIMATE, SUSPICIOUS, logged_in

REFRESH_TOKEN = "1//refresh-token-secreto"
ACCESS_TOKEN = "ya29.access-token"


def raw_email(message_id: str, sender: str, subject: str, body: str) -> str:
    data = (
        f"Message-ID: <{message_id}>\r\nFrom: {sender}\r\nTo: yo@gmail.com\r\nSubject: {subject}\r\n"
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n{body}\r\n"
    ).encode()
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


class FakeGoogle:
    """Simula los endpoints de OAuth y de la Gmail API y registra cada llamada."""

    def __init__(self):
        self.calls = []
        self.sent = []
        self.labels = [{"id": "INBOX", "name": "INBOX"}]
        self.refresh_valid = True
        self.granted_scope = f"{GMAIL_SCOPE} {GMAIL_SEND_SCOPE}"
        self.client_secret = "secreto-del-cliente"
        self.messages = {
            "m1": raw_email("sospechoso@test", SUSPICIOUS["sender"], SUSPICIOUS["subject"], SUSPICIOUS["body"]),
            "m2": raw_email("legitimo@test", LEGITIMATE["sender"], LEGITIMATE["subject"], LEGITIMATE["body"]),
        }

    def __call__(self, method, url, headers, body):
        parsed = urllib.parse.urlparse(url)
        self.calls.append((method, parsed.path, body))
        if parsed.path == "/token":
            form = urllib.parse.parse_qs(body.decode())
            if form["client_secret"] != [self.client_secret]:
                return 401, b'{"error": "invalid_client"}'
            if form["grant_type"] == ["authorization_code"]:
                if form["code"] != ["codigo-valido"] or not form.get("code_verifier"):
                    return 400, b'{"error": "invalid_grant"}'
                return 200, json.dumps({
                    "access_token": ACCESS_TOKEN, "refresh_token": REFRESH_TOKEN, "scope": self.granted_scope,
                }).encode()
            if not self.refresh_valid:
                return 400, b'{"error": "invalid_grant"}'
            return 200, json.dumps({"access_token": ACCESS_TOKEN}).encode()
        if parsed.path == "/revoke":
            return 200, b"{}"
        if headers.get("Authorization") != f"Bearer {ACCESS_TOKEN}":
            return 401, b"{}"
        path = parsed.path.removeprefix("/gmail/v1/users/me")
        if path == "/profile":
            return 200, b'{"emailAddress": "estudiante@gmail.com"}'
        if path == "/messages":
            return 200, json.dumps({"messages": [{"id": i} for i in self.messages]}).encode()
        if path == "/messages/send":
            self.sent.append(base64.urlsafe_b64decode(json.loads(body)["raw"]))
            return 200, b'{"id": "enviado-1"}'
        if path.startswith("/messages/") and path.endswith("/modify"):
            return 200, b"{}"
        if path.startswith("/messages/"):
            return 200, json.dumps({"raw": self.messages[path.split("/")[2]]}).encode()
        if path == "/labels" and method == "GET":
            return 200, json.dumps({"labels": self.labels}).encode()
        if path == "/labels" and method == "POST":
            label = {"id": f"Label_{len(self.labels)}", "name": json.loads(body)["name"]}
            self.labels.append(label)
            return 200, json.dumps(label).encode()
        return 404, b"{}"


@pytest.fixture
def google_settings(settings):
    return dataclasses.replace(settings, google_client_id="cliente.apps.googleusercontent.com",
                               google_client_secret="secreto-del-cliente")


@pytest.fixture
def fake_google():
    return FakeGoogle()


@pytest.fixture
def gclient(google_settings, fake_google):
    app = create_app(google_settings)
    with logged_in(app, follow_redirects=False) as client:
        app.state.google_transport = fake_google
        yield client


def start_and_get_state(client) -> str:
    url = client.post("/api/mailbox/google/start").json()["authorization_url"]
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["state"][0]


def link(client, code="codigo-valido"):
    state = start_and_get_state(client)
    return client.get("/api/mailbox/google/callback", params={"code": code, "state": state})


def test_status_without_google_configuration(client):
    data = client.get("/api/mailbox/status").json()
    assert data["google_configured"] is False and data["linked"] is False
    response = client.post("/api/mailbox/google/start")
    assert response.status_code == 400
    assert "configuración inicial" in response.json()["detail"]


def test_start_returns_google_consent_url(gclient):
    url = gclient.post("/api/mailbox/google/start").json()["authorization_url"]
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    assert parsed.netloc == "accounts.google.com"
    assert query["client_id"] == ["cliente.apps.googleusercontent.com"]
    assert query["scope"] == [f"{GMAIL_SCOPE} {GMAIL_SEND_SCOPE}"]
    assert query["access_type"] == ["offline"]
    assert query["code_challenge_method"] == ["S256"] and query["code_challenge"][0]
    assert query["redirect_uri"] == ["http://localhost:8000/api/mailbox/google/callback"]


def test_callback_links_account_and_stores_token_encrypted(gclient):
    response = link(gclient)
    assert response.status_code == 307
    assert response.headers["location"] == "http://localhost:5173/configuracion?gmail=vinculado"

    status = gclient.get("/api/mailbox/status")
    assert status.json()["linked"] is True and status.json()["user"] == "es********@gmail.com"
    assert status.json()["can_send"] is True
    assert REFRESH_TOKEN not in status.text

    with gclient.app.state.session_factory() as db:
        account = db.scalar(select(GmailAccount))
    assert account.email == "estudiante@gmail.com"
    assert REFRESH_TOKEN not in account.encrypted_refresh_token


def test_callback_rejects_invalid_or_reused_state(gclient):
    state = start_and_get_state(gclient)
    forged = gclient.get("/api/mailbox/google/callback", params={"code": "codigo-valido", "state": "inventado"})
    assert "gmail=error" in forged.headers["location"]
    assert gclient.get("/api/mailbox/google/callback", params={"code": "codigo-valido", "state": state}).headers[
        "location"].endswith("gmail=vinculado")
    reused = gclient.get("/api/mailbox/google/callback", params={"code": "codigo-valido", "state": state})
    assert "gmail=error" in reused.headers["location"]


def test_callback_handles_cancel_and_missing_permission(gclient, fake_google):
    state = start_and_get_state(gclient)
    cancelled = gclient.get("/api/mailbox/google/callback", params={"error": "access_denied", "state": state})
    assert "gmail=error" in cancelled.headers["location"]

    fake_google.granted_scope = "openid"
    no_gmail = link(gclient)
    assert "gmail=error" in no_gmail.headers["location"]
    assert "permiso+de+Gmail" in no_gmail.headers["location"]
    assert gclient.get("/api/mailbox/status").json()["linked"] is False


def test_sync_reads_without_modifying_and_labels_only_phishing(gclient, fake_google):
    link(gclient)
    result = gclient.post("/api/mailbox/sync").json()
    assert result["fetched"] == 2 and result["analyzed"] == 2 and result["skipped"] == 0

    history = gclient.get("/api/analyses", params={"source": "gmail"}).json()
    assert history["total"] == 2 and all(item["source"] == "gmail" for item in history["items"])
    phishing = sum(1 for item in history["items"] if item["result"] == "phishing")

    modifies = [c for c in fake_google.calls if c[1].endswith("/modify")]
    assert result["phishing"] == phishing == result["labeled"] == len(modifies) >= 1
    for _method, _path, body in modifies:
        assert set(json.loads(body)) == {"addLabelIds"}  # nunca quita etiquetas (UNREAD, INBOX)
    forbidden = ("/trash", "/send", "/delete", "batchDelete", "batchModify")
    assert not any(any(word in c[1] for word in forbidden) or c[0] == "DELETE" for c in fake_google.calls)
    assert {"PhishiGuard", "PhishiGuard/Sospechoso"} <= {label["name"] for label in fake_google.labels}


def test_second_sync_skips_already_analyzed(gclient):
    link(gclient)
    gclient.post("/api/mailbox/sync")
    second = gclient.post("/api/mailbox/sync").json()
    assert second["analyzed"] == 0 and second["skipped"] == 2


def test_expired_permission_asks_to_reconnect(gclient, fake_google):
    link(gclient)
    fake_google.refresh_valid = False
    response = gclient.post("/api/mailbox/sync")
    assert response.status_code == 502
    assert "Continuar con Google" in response.json()["detail"]
    assert gclient.get("/api/mailbox/status").json()["needs_reauth"] is True

    fake_google.refresh_valid = True
    link(gclient)
    assert gclient.get("/api/mailbox/status").json()["needs_reauth"] is False


def test_sync_without_linked_account(gclient):
    response = gclient.post("/api/mailbox/sync")
    assert response.status_code == 400
    assert "Continuar con Google" in response.json()["detail"]


def test_unlink_revokes_token(gclient, fake_google):
    link(gclient)
    assert gclient.delete("/api/mailbox/account").status_code == 204
    revoke = [c for c in fake_google.calls if c[1] == "/revoke"]
    assert revoke and REFRESH_TOKEN in urllib.parse.unquote(revoke[0][2].decode())
    assert gclient.get("/api/mailbox/status").json()["linked"] is False
    assert gclient.delete("/api/mailbox/account").status_code == 404


def test_mailbox_endpoints_require_login(anonymous_client):
    assert anonymous_client.get("/api/mailbox/status").status_code == 401
    assert anonymous_client.post("/api/mailbox/google/start").status_code == 401
    assert anonymous_client.post("/api/mailbox/sync").status_code == 401
    assert anonymous_client.delete("/api/mailbox/account").status_code == 401


def test_manual_analyses_keep_manual_source(client):
    created = client.post("/api/analyze", json=SUSPICIOUS).json()
    assert created["source"] == "manual"
    assert client.get("/api/analyses", params={"source": "manual"}).json()["total"] == 1


def test_init_db_migrates_old_database(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'antigua.db').as_posix()}")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE analyses (id INTEGER PRIMARY KEY, sender VARCHAR(320), subject VARCHAR(500), body TEXT, "
            "body_stored BOOLEAN, body_length INTEGER, result VARCHAR(20), phishing_probability FLOAT, "
            "risk_level VARCHAR(10), model_name VARCHAR(100), explanation TEXT, created_at DATETIME)"
        ))
        connection.execute(text("CREATE TABLE mailbox_accounts (id INTEGER PRIMARY KEY, encrypted_password TEXT)"))
    init_db(engine)
    tables = set(inspect(engine).get_table_names())
    assert "mailbox_accounts" not in tables and "gmail_accounts" in tables
    assert {"source", "message_id"} <= {c["name"] for c in inspect(engine).get_columns("analyses")}


def test_gmail_api_disabled_shows_how_to_enable_it(gclient, fake_google):
    disabled = {"error": {"code": 403, "message": "Gmail API has not been used in project 1081479399181 before or it is disabled.",
                          "errors": [{"reason": "accessNotConfigured"}]}}
    original = fake_google.__call__

    def transport(method, url, headers, body):
        if "/gmail/v1/" in url:
            return 403, json.dumps(disabled).encode()
        return original(method, url, headers, body)

    gclient.app.state.google_transport = transport
    location = urllib.parse.unquote_plus(link(gclient).headers["location"])
    assert "gmail=error" in location
    assert "Gmail API no está habilitada" in location
    assert "gmail.googleapis.com?project=1081479399181" in location


def test_mask_address():
    assert mask_address("ab@gmail.com") == "ab*@gmail.com"
    assert mask_address("estudiante@gmail.com") == "es********@gmail.com"
