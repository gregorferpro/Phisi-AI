import shutil

import pytest

from app.config import BACKEND_DIR
from app.main import create_app
from app.ml.model_store import MODEL_FILENAME, ModelIntegrityError, load_verified_model
from app.ml.predictor import PhishingPredictor, risk_level_for
from tests.conftest import LEGITIMATE, SUSPICIOUS, logged_in

REAL_MODEL_DIR = BACKEND_DIR / "trained_models"


def test_model_info_reports_loaded_model(client):
    data = client.get("/api/model/info").json()
    assert data["loaded"] is True
    assert data["metadata"]["sha256"]
    assert data["decision_threshold"] == 0.5


def test_model_metrics_endpoint_returns_saved_json(client):
    response = client.get("/api/model/metrics")
    assert response.status_code == 200
    assert "accuracy" in response.json()["evaluation"]


def test_tampered_model_is_rejected(tmp_path, test_model_dir, settings):
    tampered_dir = tmp_path / "tampered"
    shutil.copytree(test_model_dir, tampered_dir)
    with (tampered_dir / MODEL_FILENAME).open("ab") as file:
        file.write(b"modificado")

    with pytest.raises(ModelIntegrityError):
        load_verified_model(tampered_dir)

    app = create_app(settings.__class__(**{**settings.__dict__, "model_dir": tampered_dir}))
    with logged_in(app) as client:
        health = client.get("/api/health").json()
        assert health["model_loaded"] is False
        assert "SHA-256" in health["model_error"]
        assert client.post("/api/analyze", json=SUSPICIOUS).status_code == 503


def test_missing_model_returns_503_and_404(tmp_path, settings):
    app = create_app(settings.__class__(**{**settings.__dict__, "model_dir": tmp_path / "vacio"}))
    with logged_in(app) as client:
        assert client.get("/api/health").json()["model_loaded"] is False
        response = client.post("/api/analyze", json=SUSPICIOUS)
        assert response.status_code == 503
        assert "no está disponible" in response.json()["detail"]
        assert client.get("/api/model/metrics").status_code == 404


@pytest.mark.parametrize("probability, expected", [(0.0, "bajo"), (0.29, "bajo"), (0.3, "medio"),
                                                     (0.69, "medio"), (0.7, "alto"), (1.0, "alto")])
def test_risk_levels(probability, expected):
    assert risk_level_for(probability) == expected


@pytest.mark.skipif(not (REAL_MODEL_DIR / MODEL_FILENAME).exists(), reason="Modelo real no entrenado")
def test_real_trained_model_loads_and_predicts():
    predictor = PhishingPredictor.from_directory(REAL_MODEL_DIR)
    for email in (SUSPICIOUS, LEGITIMATE):
        prediction = predictor.predict(email["subject"], email["body"])
        assert 0.0 <= prediction.phishing_probability <= 1.0
        assert prediction.result in {"phishing", "legitimo"}
        assert prediction.explanation["recognized_terms"] > 0
