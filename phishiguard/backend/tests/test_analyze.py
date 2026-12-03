import pytest

from app.ml.predictor import risk_level_for
from tests.conftest import LEGITIMATE, SUSPICIOUS


def test_analyze_returns_real_prediction(client):
    response = client.post("/api/analyze", json=SUSPICIOUS)
    assert response.status_code == 201
    data = response.json()
    assert data["result"] in {"phishing", "legitimo"}
    assert data["label"] in {"PHISHING", "LEGÍTIMO"}
    assert 0.0 <= data["phishing_probability"] <= 1.0
    assert data["risk_level"] == risk_level_for(data["phishing_probability"])
    assert data["created_at"].endswith("+00:00")
    assert data["explanation"]["disclaimer"]
    assert data["explanation"]["recognized_terms"] > 0


def test_model_separates_synthetic_examples(client):
    suspicious = client.post("/api/analyze", json=SUSPICIOUS).json()
    legitimate = client.post("/api/analyze", json=LEGITIMATE).json()
    assert suspicious["phishing_probability"] > legitimate["phishing_probability"]


@pytest.mark.parametrize("payload, message", [
    ({}, "Debe indicar el contenido"),
    ({"body": "   "}, "Debe indicar el contenido"),
    ({"body": "corto"}, "al menos 10 caracteres"),
    ({"body": "Contenido válido del correo", "sender": "no-es-un-correo"}, "formato de correo"),
    ({"body": "x" * 50_001}, "50000"),
    ({"body": "Contenido válido del correo", "subject": "a" * 501}, "500"),
])
def test_validation_errors(client, payload, message):
    response = client.post("/api/analyze", json=payload)
    assert response.status_code == 422
    assert message in response.text


def test_validation_does_not_echo_input(client):
    response = client.post("/api/analyze", json={"body": "texto valido", "sender": "SECRETO-123"})
    assert response.status_code == 422
    assert "SECRETO-123" not in response.text


def test_raw_email_is_parsed(client):
    raw = (
        "From: Soporte <alerts@secure-bank.example>\n"
        "To: user@example.com\n"
        "Subject: Urgent: verify your account\n"
        "Content-Type: multipart/alternative; boundary=XYZ\n\n"
        "--XYZ\nContent-Type: text/plain; charset=utf-8\n\n"
        "Your account has been suspended. Verify your password now.\n"
        "--XYZ\nContent-Type: text/html; charset=utf-8\n\n"
        "<p>Your account has been <b>suspended</b></p><script>alert(1)</script>\n"
        "--XYZ--\n"
    )
    data = client.post("/api/analyze", json={"raw_email": raw}).json()
    assert data["sender"] == "Soporte <alerts@secure-bank.example>"
    assert data["subject"] == "Urgent: verify your account"
    assert "Verify your password" in data["body"]


def test_raw_html_email_is_converted_to_text(client):
    raw = (
        "From: a@b.example\nSubject: Hola\nContent-Type: text/html; charset=utf-8\n\n"
        "<html><body><p>Your account is locked, please verify</p><script>alert('x')</script></body></html>"
    )
    data = client.post("/api/analyze", json={"raw_email": raw}).json()
    assert "<" not in data["body"]
    assert "alert" not in data["body"]


def test_raw_email_without_body_is_rejected(client):
    response = client.post("/api/analyze", json={"raw_email": "From: a@b.example\nSubject: Vacío\n\n"})
    assert response.status_code == 422


def test_privacy_option_does_not_store_body(client):
    data = client.post("/api/analyze", json={**SUSPICIOUS, "store_body": False}).json()
    assert data["body"] is None
    assert data["body_stored"] is False
    assert data["body_length"] == len(SUSPICIOUS["body"])

    detail = client.get(f"/api/analyses/{data['id']}").json()
    assert detail["body"] is None
    assert client.get("/api/analyses", params={"search": "password"}).json()["total"] == 0
