from fastapi.testclient import TestClient

from backend.app.main import app


def test_root():
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "operational"


def test_liveness():
    with TestClient(app) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness():
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_metrics():
    with TestClient(app) as client:
        client.get("/")
        response = client.get("/metrics")

    assert response.status_code == 200
    assert "sentinel_http_requests_total" in response.text
    assert "sentinel_http_request_duration_seconds" in response.text
