"""Detección de idioma y tratamiento de los resultados poco fiables (correos que no están en inglés)."""

import dataclasses

import pytest
from sqlalchemy import create_engine, text

from app.database import init_db
from app.main import create_app
from app.ml.language import detect_language, is_supported
from tests.conftest import SUSPICIOUS, logged_in
from tests.test_mailbox import FakeGoogle, link, raw_email

SPANISH_BODY = (
    "Hola, se realizó una transferencia por QR desde tu cuenta. Este correo es una notificación automática "
    "para que puedas revisar el movimiento en la aplicación. Gracias por usar el servicio."
)


@pytest.mark.parametrize("text_value, expected", [
    ("Your account has been suspended, please verify your password now at the link", "en"),
    (SPANISH_BODY, "es"),
    ("Transferencia QR", "desconocido"),
    ("Ihr Konto wurde gesperrt bitte bestätigen Sie Ihre Daten sofort hier", "otro"),
    ("", "desconocido"),
])
def test_detect_language(text_value, expected):
    assert detect_language(text_value) == expected


def test_is_supported():
    assert is_supported("en") and is_supported("desconocido")
    assert not is_supported("es") and not is_supported("otro")


def test_manual_analysis_marks_spanish_as_unreliable(client):
    data = client.post("/api/analyze", json={"subject": "Transferencia QR - Yape", "body": SPANISH_BODY}).json()
    assert data["language"] == "es" and data["reliable"] is False
    assert data["explanation"]["reliable"] is False
    assert "poco fiable" in data["explanation"]["summary"]
    listed = client.get("/api/analyses").json()["items"][0]
    assert listed["reliable"] is False

    english = client.post("/api/analyze", json=SUSPICIOUS).json()
    assert english["language"] == "en" and english["reliable"] is True


@pytest.fixture
def spanish_gclient(gclient, fake_google):
    fake_google.messages = {
        "es1": raw_email("yape@test", "notificacionesyape@bcp.com.bo", "Transferencia QR - Yape", SPANISH_BODY),
        "en1": raw_email("en@test", SUSPICIOUS["sender"], SUSPICIOUS["subject"], SUSPICIOUS["body"]),
    }
    return gclient


def test_sync_does_not_label_unreliable_results(spanish_gclient, fake_google):
    link(spanish_gclient)
    result = spanish_gclient.post("/api/mailbox/sync").json()
    assert result["analyzed"] == 2 and result["unreliable"] == 1

    history = {item["subject"]: item for item in spanish_gclient.get("/api/analyses").json()["items"]}
    assert history["Transferencia QR - Yape"]["reliable"] is False
    modified = [call for call in fake_google.calls if call[1].endswith("/modify")]
    # Solo puede etiquetarse el correo en inglés (y solo si el modelo lo considera phishing).
    assert len(modified) == result["labeled"] <= 1
    assert all("/messages/es1/" not in call[1] for call in modified)


def test_compose_in_spanish_does_not_force_confirmation(app_client):
    from tests.test_setup_compose import configure

    configure(app_client)
    link(app_client)
    risky_spanish = {"subject": "Urgente: su cuenta será suspendida",
                     "body": "Estimado cliente, su cuenta será bloqueada. Ingrese su contraseña y su tarjeta en el enlace para verificar sus datos hoy."}
    check = app_client.post("/api/compose/check", json=risky_spanish).json()
    assert check["reliable"] is False and check["requires_confirmation"] is False
    sent = app_client.post("/api/compose/send", json={**risky_spanish, "to": ["destino@example.com"]})
    assert sent.status_code == 201 and sent.json()["risk_acknowledged"] is False


@pytest.fixture
def fake_google():
    return FakeGoogle()


@pytest.fixture
def gclient(settings, fake_google):
    google_settings = dataclasses.replace(
        settings, google_client_id="cliente.apps.googleusercontent.com", google_client_secret="secreto-del-cliente"
    )
    with logged_in(create_app(google_settings), follow_redirects=False) as client:
        client.app.state.google_transport = fake_google
        yield client


@pytest.fixture
def app_client(settings, fake_google):
    fake_google.client_secret = "GOCSPX-secreto-de-prueba"
    with logged_in(create_app(settings), follow_redirects=False) as client:
        client.app.state.google_transport = fake_google
        yield client


def test_backfill_language_for_old_rows(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'vieja.db').as_posix()}")
    init_db(engine)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE analyses DROP COLUMN language"))
        connection.execute(text(
            "INSERT INTO analyses (sender, subject, body, body_stored, body_length, result, phishing_probability, "
            "risk_level, model_name, source, created_at) VALUES (NULL, 'Transferencia QR - Yape', :b, 1, 10, "
            "'phishing', 0.94, 'alto', 'm', 'gmail', '2026-11-04 20:29:00')"
        ), {"b": SPANISH_BODY})
    init_db(engine)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT language FROM analyses")).scalar() == "es"
