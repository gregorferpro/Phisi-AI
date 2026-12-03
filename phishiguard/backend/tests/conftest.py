"""
Fixtures de pytest.

Las pruebas de la API usan una base SQLite temporal y un modelo pequeño entrenado con
los correos SINTÉTICOS de abajo, para que sean rápidas y no dependan del dataset real.
Este modelo de prueba no se usa para reportar métricas de rendimiento.
"""

from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.ml.evaluation import compute_metrics
from app.ml.model_store import METRICS_FILENAME, save_model, write_json
from app.ml.training import build_pipelines

SYNTHETIC_EMAILS = [
    ("Your account has been suspended, verify your password now at http://secure-login.example", 1),
    ("Urgent: confirm your bank details to avoid account closure", 1),
    ("You won a prize! Click here to claim your reward and enter your credit card", 1),
    ("Security alert: unusual sign in detected, verify your identity immediately", 1),
    ("Your mailbox is full, login here to keep receiving messages", 1),
    ("Update your billing information or your subscription will be cancelled", 1),
    ("Dear customer, your payment failed, confirm your card number at this link", 1),
    ("Final notice: verify your account within 24 hours or it will be locked", 1),
    ("Congratulations winner, send your bank account to receive the money transfer", 1),
    ("Reset your password immediately using this secure link", 1),
    ("Hi team, the project meeting is moved to Thursday at 10 in room 204", 0),
    ("Please find attached the minutes of yesterday's meeting", 0),
    ("Can you review the slides before the class presentation tomorrow?", 0),
    ("The seminar on machine learning starts at 9 in the main auditorium", 0),
    ("Thanks for your help with the report, see you at lunch", 0),
    ("Reminder: the deadline for the final assignment is next Monday", 0),
    ("The library will be open late during exam week", 0),
    ("Here are the notes from the lecture on linear regression", 0),
    ("Let's schedule a call to discuss the budget for next quarter", 0),
    ("The conference schedule has been updated, see the agenda for details", 0),
]

SUSPICIOUS = {
    "sender": "alerts@secure-bank.example",
    "subject": "Urgent: verify your account",
    "body": "Your account has been suspended. Verify your password now at http://secure-login.example",
}
LEGITIMATE = {
    "sender": "maria@university.edu",
    "subject": "Project meeting",
    "body": "Hi team, the project meeting is moved to Thursday at 10. Please bring the slides.",
}


@pytest.fixture(scope="session")
def test_model_dir(tmp_path_factory):
    model_dir = tmp_path_factory.mktemp("model")
    texts = [text for text, _ in SYNTHETIC_EMAILS]
    labels = [label for _, label in SYNTHETIC_EMAILS]
    pipeline = build_pipelines()["logistic_regression"]
    pipeline.set_params(tfidf__min_df=1, tfidf__max_df=1.0)
    pipeline.fit(texts, labels)
    save_model(pipeline, model_dir, {
        "model_key": "logistic_regression",
        "model_display_name": "Regresión Logística (modelo de prueba)",
        "trained_at": "fixture",
    })
    write_json(model_dir / METRICS_FILENAME, {
        "note": "Métricas sobre los datos sintéticos de prueba (solo para tests).",
        **compute_metrics(labels, pipeline.predict(texts)),
    })
    return model_dir


@pytest.fixture
def settings(tmp_path, test_model_dir):
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        model_dir=test_model_dir,
        cors_origins=["http://localhost:5173"],
        store_email_body_default=True,
        log_level="WARNING",
        mailbox_sync_interval_minutes=0,
        external_lookups=False,  # las pruebas no se conectan a servicios externos
    )


def login(client: TestClient, username: str = "admin", password: str = "admin") -> TestClient:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return client


@contextmanager
def logged_in(app, **kwargs):
    """TestClient con la sesión del administrador ya iniciada."""
    with TestClient(app, **kwargs) as test_client:
        yield login(test_client)


@pytest.fixture
def client(settings):
    with logged_in(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def anonymous_client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def populated_client(client):
    for payload in (SUSPICIOUS, LEGITIMATE, SUSPICIOUS):
        assert client.post("/api/analyze", json=payload).status_code == 201
    return client
