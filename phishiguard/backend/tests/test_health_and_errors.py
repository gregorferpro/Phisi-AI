from fastapi.testclient import TestClient

from app.main import create_app

REQUIRED_ENDPOINTS = {
    ("get", "/api/health"),
    ("post", "/api/analyze"),
    ("get", "/api/analyses"),
    ("get", "/api/analyses/{analysis_id}"),
    ("delete", "/api/analyses/{analysis_id}"),
    ("get", "/api/stats"),
    ("get", "/api/model/info"),
    ("get", "/api/model/metrics"),
}


def test_backend_starts_and_reports_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["model_loaded"] is True


def test_swagger_documents_all_required_endpoints(client):
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    documented = {(method, path) for path, methods in paths.items() for method in methods}
    assert REQUIRED_ENDPOINTS <= documented


def test_unhandled_errors_return_generic_message(settings):
    app = create_app(settings)

    @app.get("/api/boom")
    def boom():
        raise RuntimeError("detalle-sensible-123")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/boom")
    assert response.status_code == 500
    assert response.json() == {"detail": "Error interno del servidor."}
    assert "detalle-sensible-123" not in response.text


def test_unknown_route_returns_404(client):
    assert client.get("/api/does-not-exist").status_code == 404


def test_cors_allows_configured_frontend_origin(client):
    response = client.options(
        "/api/analyze",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.get("/api/health", headers={"Origin": "http://malicioso.example"})
    assert "access-control-allow-origin" not in response.headers
