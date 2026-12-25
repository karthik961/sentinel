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


def test_fault_injection_disabled_by_default(monkeypatch):
    monkeypatch.delenv("SENTINEL_FAULT_INJECTION_ENABLED", raising=False)

    with TestClient(app) as client:
        response = client.get("/experiment/failure")

    assert response.status_code == 404


def test_fault_injection_enabled(monkeypatch):
    monkeypatch.setenv("SENTINEL_FAULT_INJECTION_ENABLED", "true")

    with TestClient(app) as client:
        response = client.get("/experiment/failure")
        liveness_response = client.get("/health/live")
        readiness_response = client.get("/health/ready")

    assert response.status_code == 500
    assert response.json()["detail"] == ("Controlled Sentinel failure experiment")
    assert liveness_response.status_code == 200
    assert readiness_response.status_code == 200


def test_fault_injection_is_measured(monkeypatch):
    monkeypatch.setenv("SENTINEL_FAULT_INJECTION_ENABLED", "true")

    with TestClient(app) as client:
        client.get("/experiment/failure")
        response = client.get("/metrics")

    assert response.status_code == 200
    assert (
        'sentinel_http_requests_total{method="GET",'
        'path="/experiment/failure",status="500"}'
    ) in response.text
