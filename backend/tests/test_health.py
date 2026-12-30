from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analysis_endpoint_is_explicitly_a_placeholder() -> None:
    response = client.post("/api/v1/analyses")
    assert response.status_code == 202
    assert response.json()["status"] == "NOT_IMPLEMENTED"
