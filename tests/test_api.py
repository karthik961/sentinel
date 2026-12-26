import time

from fastapi.testclient import TestClient

from backend.app.main import app


def test_root():
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "operational"
    assert response.json()["version"] == "0.3.0"
    assert app.version == "0.3.0"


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


def test_readiness_fault_disabled_by_default(monkeypatch):
    monkeypatch.delenv("SENTINEL_READINESS_FAULT_ENABLED", raising=False)

    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200


def test_readiness_fault_enabled(monkeypatch):
    monkeypatch.setenv("SENTINEL_READINESS_FAULT_ENABLED", "true")

    with TestClient(app) as client:
        readiness_response = client.get("/health/ready")
        liveness_response = client.get("/health/live")
        metrics_response = client.get("/metrics")

    assert readiness_response.status_code == 503
    assert readiness_response.json()["detail"] == (
        "Controlled Sentinel readiness failure"
    )
    assert liveness_response.status_code == 200
    assert metrics_response.status_code == 200


def test_readiness_fault_is_measured(monkeypatch):
    monkeypatch.setenv("SENTINEL_READINESS_FAULT_ENABLED", "true")

    with TestClient(app) as client:
        client.get("/health/ready")
        response = client.get("/metrics")

    assert response.status_code == 200
    assert (
        'sentinel_http_requests_total{method="GET",path="/health/ready",status="503"}'
    ) in response.text


def test_latency_fault_disabled_by_default(monkeypatch):
    monkeypatch.delenv("SENTINEL_LATENCY_FAULT_ENABLED", raising=False)

    with TestClient(app) as client:
        response = client.get("/experiment/latency")

    assert response.status_code == 404


def test_latency_fault_enabled(monkeypatch):
    monkeypatch.setenv("SENTINEL_LATENCY_FAULT_ENABLED", "true")

    with TestClient(app) as client:
        start = time.perf_counter()
        response = client.get("/experiment/latency")
        duration = time.perf_counter() - start

        liveness_response = client.get("/health/live")
        readiness_response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "delayed",
        "delay_seconds": 1.5,
    }

    assert duration >= 1.4
    assert liveness_response.status_code == 200
    assert readiness_response.status_code == 200


def test_latency_fault_is_measured(monkeypatch):
    monkeypatch.setenv("SENTINEL_LATENCY_FAULT_ENABLED", "true")

    with TestClient(app) as client:
        client.get("/experiment/latency")
        response = client.get("/metrics")

    assert response.status_code == 200

    assert (
        "sentinel_http_request_duration_seconds_count{"
        'method="GET",path="/experiment/latency"}'
    ) in response.text

    assert (
        "sentinel_http_request_duration_seconds_sum{"
        'method="GET",path="/experiment/latency"}'
    ) in response.text
