"""Configuración inicial de Google desde la interfaz y envío de correos con el Gmail vinculado (Google simulado)."""

import email
from email import policy

import pytest
from sqlalchemy import select

from app.main import create_app
from app.models.app_setting import AppSetting
from app.services.google_client import GMAIL_SCOPE
from tests.conftest import LEGITIMATE, SUSPICIOUS, logged_in
from tests.test_mailbox import FakeGoogle, link

CLIENT_ID = "123456789-abcdefghijk.apps.googleusercontent.com"
CLIENT_SECRET = "GOCSPX-secreto-de-prueba"


@pytest.fixture
def fake_google():
    fake = FakeGoogle()
    fake.client_secret = CLIENT_SECRET
    return fake


@pytest.fixture
def app_client(settings, fake_google):
    """App SIN credenciales en el entorno: se configuran desde la interfaz."""
    app = create_app(settings)
    with logged_in(app, follow_redirects=False) as client:
        app.state.google_transport = fake_google
        yield client


def configure(client, client_id=CLIENT_ID, client_secret=CLIENT_SECRET):
    return client.post("/api/setup/google", json={"client_id": client_id, "client_secret": client_secret})


# --- Configuración inicial ---------------------------------------------------------------------

def test_setup_status_first_time(app_client):
    data = app_client.get("/api/setup/status").json()
    assert data["google_configured"] is False and data["source"] is None and data["gmail_linked"] is False
    assert data["redirect_uri"] == "http://localhost:8000/api/mailbox/google/callback"
    assert data["javascript_origin"] == "http://localhost:5173"


def test_setup_saves_verified_credentials_encrypted(app_client):
    response = configure(app_client)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["google_configured"] is True and data["source"] == "interfaz"
    assert CLIENT_SECRET not in response.text and CLIENT_ID not in response.text  # ID enmascarado

    with app_client.app.state.session_factory() as db:
        values = {s.key: s.value for s in db.scalars(select(AppSetting))}
    assert values["google_client_id"] == CLIENT_ID
    assert CLIENT_SECRET not in values["google_client_secret"]

    # Sin reiniciar el backend, «Continuar con Google» ya funciona con estas credenciales.
    url = app_client.post("/api/mailbox/google/start").json()["authorization_url"]
    assert f"client_id={CLIENT_ID}" in url


def test_setup_rejects_wrong_secret_without_saving(app_client):
    response = configure(app_client, client_secret="GOCSPX-incorrecto")
    assert response.status_code == 400
    assert "secreto es incorrecto" in response.json()["detail"]
    assert app_client.get("/api/setup/status").json()["google_configured"] is False


@pytest.mark.parametrize("client_id, secret, message", [
    ("no-es-un-id", CLIENT_SECRET, ".apps.googleusercontent.com"),
    (CLIENT_ID, "corto", "GOCSPX-"),
])
def test_setup_validates_format(app_client, client_id, secret, message):
    response = configure(app_client, client_id, secret)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_setup_delete_credentials(app_client):
    configure(app_client)
    assert app_client.delete("/api/setup/google").status_code == 204
    assert app_client.get("/api/setup/status").json()["google_configured"] is False


def test_setup_requires_login(anonymous_client):
    assert anonymous_client.get("/api/setup/status").status_code == 401
    assert anonymous_client.post("/api/setup/google", json={"client_id": CLIENT_ID, "client_secret": CLIENT_SECRET}).status_code == 401


# --- Redactar y enviar -------------------------------------------------------------------------

@pytest.fixture
def sender_client(app_client):
    configure(app_client)
    link(app_client)
    return app_client


def payload(**changes):
    base = {"to": ["destino@example.com"], "subject": LEGITIMATE["subject"], "body": LEGITIMATE["body"]}
    return {**base, **changes}


def test_check_analyzes_without_saving(sender_client):
    data = sender_client.post("/api/compose/check", json={"subject": SUSPICIOUS["subject"], "body": SUSPICIOUS["body"]}).json()
    assert data["result"] in {"phishing", "legitimo"}
    assert data["requires_confirmation"] == (data["result"] == "phishing")
    assert sender_client.get("/api/analyses").json()["total"] == 0


def test_send_legitimate_message(sender_client, fake_google):
    check = sender_client.post("/api/compose/check", json={"subject": LEGITIMATE["subject"], "body": LEGITIMATE["body"]}).json()
    assert check["result"] == "legitimo"

    response = sender_client.post("/api/compose/send", json=payload(cc="copia@example.com"))
    assert response.status_code == 201, response.text
    assert response.json()["gmail_message_id"] == "enviado-1"

    sent = email.message_from_bytes(fake_google.sent[0], policy=policy.default)
    assert sent["From"] == "estudiante@gmail.com"
    assert sent["To"] == "destino@example.com" and sent["Cc"] == "copia@example.com"
    assert sent["Subject"] == LEGITIMATE["subject"]
    assert LEGITIMATE["body"] in sent.get_content()

    listed = sender_client.get("/api/compose/sent").json()
    assert len(listed) == 1 and listed[0]["risk_acknowledged"] is False


def test_duplicate_recipients_are_sent_once(sender_client, fake_google):
    response = sender_client.post("/api/compose/send", json=payload(
        to="destino@example.com, DESTINO@example.com", cc="destino@example.com, copia@example.com"))
    assert response.status_code == 201
    assert response.json()["to_addresses"] == "destino@example.com, copia@example.com"
    sent = email.message_from_bytes(fake_google.sent[0], policy=policy.default)
    assert sent["To"] == "destino@example.com" and sent["Cc"] == "copia@example.com"


def test_phishing_like_message_requires_confirmation(sender_client, fake_google):
    risky = payload(subject=SUSPICIOUS["subject"], body=SUSPICIOUS["body"])
    check = sender_client.post("/api/compose/check", json=risky).json()
    assert check["result"] == "phishing"

    blocked = sender_client.post("/api/compose/send", json=risky)
    assert blocked.status_code == 409
    assert blocked.json()["check"]["result"] == "phishing"
    assert fake_google.sent == []

    confirmed = sender_client.post("/api/compose/send", json={**risky, "acknowledge_risk": True})
    assert confirmed.status_code == 201
    assert confirmed.json()["risk_acknowledged"] is True and len(fake_google.sent) == 1


@pytest.mark.parametrize("changes, message", [
    ({"to": []}, "al menos un destinatario"),
    ({"to": ["no-es-correo"]}, "no es una dirección de correo válida"),
    ({"subject": "Hola\r\nBcc: victima@example.com"}, "saltos de línea"),
    ({"body": "   "}, "Escriba el mensaje"),
])
def test_send_validation(sender_client, changes, message):
    response = sender_client.post("/api/compose/send", json=payload(**changes))
    assert response.status_code == 422
    assert message in response.text


def test_send_requires_linked_gmail(app_client):
    configure(app_client)
    response = app_client.post("/api/compose/send", json=payload())
    assert response.status_code == 400
    assert "Continuar con Google" in response.json()["detail"]


def test_send_requires_send_permission(app_client, fake_google):
    configure(app_client)
    fake_google.granted_scope = GMAIL_SCOPE  # el usuario desmarcó el permiso de envío
    assert link(app_client).headers["location"].endswith("gmail=vinculado_sin_envio")
    assert app_client.get("/api/mailbox/status").json()["can_send"] is False
    response = app_client.post("/api/compose/send", json=payload())
    assert response.status_code == 400
    assert "permiso para enviar" in response.json()["detail"]


def test_compose_requires_login(anonymous_client):
    assert anonymous_client.post("/api/compose/check", json={"body": "hola"}).status_code == 401
    assert anonymous_client.post("/api/compose/send", json=payload()).status_code == 401
    assert anonymous_client.get("/api/compose/sent").status_code == 401
