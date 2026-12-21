# Sentinel

**Verified Autonomous Incident Recovery for Kubernetes**

Sentinel is an engineering project exploring how AI-assisted
incident diagnosis can be combined with deterministic safety
checks and controlled recovery in Kubernetes environments.

> Status: Phase 1 in progress. AI diagnosis and autonomous
> recovery are planned, not implemented.

## Architecture

```text
Kubernetes Workloads
        |
        v
Prometheus Metrics (planned)
        |
        v
Incident Detection (planned)
        |
        v
AI Diagnosis / Hermes (planned)
        |
        v
Verified Recovery Protocol (planned)
        |
        v
Approval + Restricted Execution (planned)
        |
        v
Post-Recovery Verification (planned)
```

## Current Implementation

- Local Kubernetes cluster using kind
- Instrumented FastAPI demo service
- Prometheus-compatible HTTP metrics
- Kubernetes Deployment and ClusterIP Service
- Liveness and readiness probes
- CPU and memory resource limits
- Python automated tests and Ruff linting
- Docker image build
- GitHub Actions CI

## Requirements

- Docker
- kind
- kubectl
- Python 3.12
- Git

## Local Development

Create a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install development dependencies:

```bash
python -m pip install --require-hashes \
  -r backend/requirements-dev.lock
```

Start the API:

```bash
python -m uvicorn backend.app.main:app \
  --host 127.0.0.1 --port 8000
```

Useful endpoints:

- GET / : Service information
- GET /health/live : Liveness
- GET /health/ready : Readiness
- GET /metrics : Prometheus metrics

## Testing

```bash
python -m ruff check backend tests
python -m pytest tests/ -v
```

## Docker

Build:

```bash
docker build -f backend/Dockerfile \
  -t sentinel-demo-api:0.2.0 .
```

Run:

```bash
docker run --rm -p 127.0.0.1:8001:8000 \
  sentinel-demo-api:0.2.0
```

## Kubernetes

Create the local cluster:

```bash
kind create cluster \
  --config infrastructure/kind/cluster.yaml
```

Load the image:

```bash
kind load docker-image sentinel-demo-api:0.1.0 \
  --name sentinel-dev
```

Apply the current Kubernetes manifest:

```bash
kubectl apply -f infrastructure/kubernetes/demo-api.yaml
```

Verify:

```bash
kubectl rollout status deployment/sentinel-demo-api \
  -n sentinel
kubectl get pods -n sentinel
```

Access the API:

```bash
kubectl port-forward -n sentinel \
  service/sentinel-demo-api 8080:8000
```

The current Kubernetes manifest uses image version 0.1.0.
Version 0.2.0 is available locally for subsequent rollout.

## Roadmap

1. Observability with Prometheus and Grafana
2. Controlled fault injection and incident detection
3. Evidence-grounded AI diagnosis
4. Verified Recovery Protocol and policy checks
5. Restricted recovery execution and rollback
6. Reproducible incident benchmarks

## Safety

Sentinel is currently restricted to local development.
Production recovery is not implemented or enabled.

AI-generated diagnoses and recovery proposals will require
independent verification before execution.

## License

No license has been selected yet.
