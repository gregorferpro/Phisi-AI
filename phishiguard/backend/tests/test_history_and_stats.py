from datetime import UTC, datetime

from app.main import create_app
from tests.conftest import LEGITIMATE, SUSPICIOUS, logged_in


def test_history_is_stored_and_listed(populated_client):
    data = populated_client.get("/api/analyses").json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["items"][0]["id"] > data["items"][-1]["id"]


def test_history_pagination(populated_client):
    first = populated_client.get("/api/analyses", params={"page": 1, "page_size": 2}).json()
    second = populated_client.get("/api/analyses", params={"page": 2, "page_size": 2}).json()
    assert first["pages"] == 2 and len(first["items"]) == 2 and len(second["items"]) == 1
    assert {i["id"] for i in first["items"]}.isdisjoint({i["id"] for i in second["items"]})


def test_history_search_and_filter(populated_client):
    by_subject = populated_client.get("/api/analyses", params={"search": "Project meeting"}).json()
    assert by_subject["total"] == 1
    assert by_subject["items"][0]["subject"] == LEGITIMATE["subject"]

    for result in ("phishing", "legitimo"):
        filtered = populated_client.get("/api/analyses", params={"result": result}).json()
        assert all(item["result"] == result for item in filtered["items"])


def test_history_invalid_parameters(client):
    assert client.get("/api/analyses", params={"page": 0}).status_code == 422
    assert client.get("/api/analyses", params={"page_size": 500}).status_code == 422
    assert client.get("/api/analyses", params={"result": "spam"}).status_code == 422


def test_detail_and_delete(populated_client):
    analysis_id = populated_client.get("/api/analyses").json()["items"][0]["id"]
    detail = populated_client.get(f"/api/analyses/{analysis_id}").json()
    assert detail["body"] == SUSPICIOUS["body"]
    assert detail["explanation"]["summary"]

    assert populated_client.delete(f"/api/analyses/{analysis_id}").status_code == 204
    assert populated_client.get(f"/api/analyses/{analysis_id}").status_code == 404
    assert populated_client.delete(f"/api/analyses/{analysis_id}").status_code == 404
    assert populated_client.get("/api/analyses").json()["total"] == 2


def test_history_persists_after_restart(settings):
    with logged_in(create_app(settings)) as client:
        created_id = client.post("/api/analyze", json=LEGITIMATE).json()["id"]
    with logged_in(create_app(settings)) as restarted:
        assert restarted.get(f"/api/analyses/{created_id}").status_code == 200


def test_stats_empty_state(client):
    data = client.get("/api/stats", params={"days": 7}).json()
    assert data["total"] == 0 and data["phishing_percentage"] == 0
    assert data["recent"] == [] and data["average_phishing_probability"] is None
    assert len(data["by_day"]) == 7 and all(day["total"] == 0 for day in data["by_day"])


def test_stats_are_computed_from_database(populated_client):
    history = populated_client.get("/api/analyses", params={"page_size": 100}).json()["items"]
    data = populated_client.get("/api/stats", params={"days": 30}).json()

    phishing = sum(1 for item in history if item["result"] == "phishing")
    high = sum(1 for item in history if item["risk_level"] == "alto")
    assert data["total"] == len(history) == 3
    assert data["phishing"] == phishing and data["legitimo"] == 3 - phishing
    assert data["phishing_percentage"] == round(phishing / 3 * 100, 2)
    assert data["high_risk"] == high == data["risk_distribution"]["alto"]
    assert sum(data["risk_distribution"].values()) == 3
    today = datetime.now(UTC).date().isoformat()
    assert data["by_day"][-1]["date"] == today and data["by_day"][-1]["total"] == 3
    assert len(data["recent"]) == 3


def test_stats_parameter_validation(client):
    assert client.get("/api/stats", params={"days": 0}).status_code == 422
    assert client.get("/api/stats", params={"tz_offset": 5000}).status_code == 422
