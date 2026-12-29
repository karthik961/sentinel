# Sentinel

**Kubernetes observability and controlled incident experimentation, with a roadmap toward verified AI-assisted recovery.**

Sentinel is a hands-on infrastructure engineering project built around a local [kind](https://kind.sigs.k8s.io/) Kubernetes cluster. It explores how to collect service telemetry, reproduce failures safely, and eventually combine evidence-grounded AI diagnosis with deterministic recovery guardrails.

> **Project status: Phases 1–3 and Phase 4.1–4.2 completed.** The demo API, Prometheus/Grafana observability stack, and four controlled incident experiments are implemented and documented. Prometheus-based HTTP 5xx and service-unavailability alerting are implemented and tested. AI diagnosis (Hermes) and autonomous remediation **are not implemented**.

## What works today

| Phase | Capability | Status |
| --- | --- | --- |
| 1 | Containerized FastAPI service, Kubernetes Deployment/Service, health probes, metrics, tests, GitHub Actions CI | Complete |
| 2 | Prometheus scraping and provisioned Grafana dashboard | Complete |
| 3 | Controlled HTTP 500, readiness failure, container restart, and latency experiments | Complete |
| 4 | Prometheus alerting for HTTP 5xx and service unavailability | Partially complete (4.1–4.2) |
| Later | AI-assisted diagnosis, verified recovery policies, approval-gated execution, post-recovery verification, rollback, and benchmarks | Planned |

## Architecture

```text
FastAPI demo API on kind / Kubernetes
  |  /metrics, health probes, controlled fault endpoints
  v
Prometheus (15-second scrape)
  |-- Metrics --> Grafana dashboards
  |
  +-- Alert rules --> HTTP 5xx and service-unavailability detection

Planned extension:
Prometheus evidence -> incident detection -> Hermes / AI diagnosis
-> deterministic verification & policy checks -> human approval
-> restricted remediation -> post-recovery verification / rollback
```

The dashboard provides observability, while Prometheus evaluates HTTP 5xx and service-unavailability alert rules. Automated remediation is not implemented. Health-probe requests contribute to HTTP request metrics; low traffic makes percentile estimates unreliable.

## Repository layout

```text
backend/app/main.py                         FastAPI endpoints and Prometheus metrics
backend/Dockerfile                          Non-root application image
backend/requirements*.lock                  Hash-pinned Python dependencies
infrastructure/kind/cluster.yaml            Local kind cluster
infrastructure/kubernetes/demo-api.yaml     Namespace, Deployment and Service
infrastructure/monitoring/                  Prometheus/Grafana Helm values and dashboard
scripts/render_grafana_values.py            Embed dashboard JSON into Helm values
docs/experiments/                           Four experiment reports
tests/                                      API and Grafana provisioning tests
.github/workflows/ci.yml                    Lint, tests, Docker build, Helm validation
```

## Prerequisites

- Docker Desktop, running
- `kind`, `kubectl`, `helm`, and Git
- Python 3.12 for local development

Commands below run from the repository root. The cluster name is `sentinel-dev`.

## Run the API locally

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --require-hashes -r backend/requirements-dev.lock
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a separate terminal:

```bash
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
curl http://127.0.0.1:8000/metrics
```

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Demo service metadata |
| `GET /health/live` | Liveness probe |
| `GET /health/ready` | Readiness probe; optionally returns 503 |
| `GET /metrics` | Prometheus exposition |
| `GET /experiment/failure` | Controlled HTTP 500 when enabled; otherwise 404 |
| `GET /experiment/latency` | Controlled ~1.5 s delay when enabled; otherwise 404 |

## Tests and quality checks

```bash
python -m ruff check backend tests scripts
python -m pytest tests/ -v
```

GitHub Actions also builds the Docker image and validates Helm rendering. The CI workflow currently checks Ruff **linting**, not repository-wide Ruff formatting.

## Docker and Kubernetes

Build an image using the versioned manifest's current tag:

```bash
docker build -f backend/Dockerfile -t sentinel-demo-api:0.3.0 .
```

Create the cluster if it does not already exist:

```bash
kind create cluster --name sentinel-dev --config infrastructure/kind/cluster.yaml
```

Load and deploy the image:

```bash
kind load docker-image sentinel-demo-api:0.3.0 --name sentinel-dev
kubectl apply -f infrastructure/kubernetes/demo-api.yaml
kubectl rollout status deployment/sentinel-demo-api -n sentinel
kubectl get pods -n sentinel
```

Access the API with a local port-forward:

```bash
kubectl port-forward -n sentinel service/sentinel-demo-api 8080:8000
```

Visit `http://127.0.0.1:8080/health/ready`. Restart the port-forward after Deployment rollouts if its connection drops.

**Version alignment:** The committed API metadata and local Kubernetes manifest use `0.3.0`, representing the Phase 1–3 codebase. Build the image from the checked-out commit before loading it into kind. The earlier `0.2.x` experiment images were temporary local builds, not published releases. `imagePullPolicy: Never` means Kubernetes expects the image to be present on the kind node; this setup is local-only.

## Observability: Prometheus and Grafana

The monitoring stack is installed with Helm using pinned chart versions and repository values. Follow the [monitoring setup and access guide](infrastructure/monitoring/README.md).

- Prometheus scrapes `sentinel-demo-api.sentinel.svc.cluster.local:8000/metrics` every 15 seconds.
- Grafana provisions the **Sentinel | Service Overview** dashboard from version-controlled JSON.
- Panels show scrape health, requests/second, HTTP 5xx errors/second, and P95 request latency.
- Prometheus and Grafana storage are ephemeral in this local setup.

Example PromQL:

```promql
up{job="sentinel-demo-api"}
```

An `up` value of 1 indicates a successful scrape, **not** proof that the application is healthy.

## Controlled incident experiments (Phase 3)

Experiments are intended for an isolated **local kind cluster**, never a production environment.

| Experiment | Injection and observed behavior | Report |
| --- | --- | --- |
| 01: HTTP 500 | Opt-in endpoint returns HTTP 500; request counter increases | [Runbook](docs/experiments/01-http-500.md) |
| 02: Readiness failure | Readiness returns 503; unready replacement pod is excluded from ready endpoints during rollout | [Runbook](docs/experiments/02-readiness-failure.md) |
| 03: Container restart | Forced runtime stop produces Kubernetes container restart; exit code 137 was observed, **not** established as OOM | [Runbook](docs/experiments/03-container-restart.md) |
| 04: Latency degradation | Opt-in endpoint delays ~1.5 s; histogram metrics collected by Prometheus | [Runbook](docs/experiments/04-latency-degradation.md) |

For the HTTP 500 and latency endpoints, the default behavior is HTTP 404. Faults are opt-in through Deployment environment variables:

```text
SENTINEL_FAULT_INJECTION_ENABLED
SENTINEL_READINESS_FAULT_ENABLED
SENTINEL_LATENCY_FAULT_ENABLED
```

For example, in the **local experiment cluster only**, enable latency injection:

```bash
kubectl set env deployment/sentinel-demo-api -n sentinel SENTINEL_LATENCY_FAULT_ENABLED=true
kubectl rollout status deployment/sentinel-demo-api -n sentinel
```

Disable it and verify recovery:

```bash
kubectl set env deployment/sentinel-demo-api -n sentinel SENTINEL_LATENCY_FAULT_ENABLED=false
kubectl rollout status deployment/sentinel-demo-api -n sentinel
kubectl get pods -n sentinel
```

These are **manual experiments and manual recovery steps**. No automated detection, diagnosis, or remediation is claimed. The feature flags are explicitly set to `false` in the checked-in Deployment manifest, and the application also defaults them to false when absent.

## Roadmap

1. **Done:** Reproducible engineering foundation and CI.
2. **Done:** Prometheus and Grafana observability.
3. **Done:** Four controlled Kubernetes/application incident experiments.
4. **In progress:** Prometheus-based incident detection. HTTP 5xx and service-unavailability alerts are implemented and tested; latency alerting is next.
5. **Planned:** Hermes-assisted diagnosis grounded in incident telemetry.
6. **Planned:** Verified Recovery Protocol with deterministic policy checks and human approval.
7. **Planned:** Restricted remediation, post-action verification, rollback, and reproducible benchmarks.

## Safety and limitations

- Local-development project only; no production deployment or autonomous production actions.
- Prometheus/Grafana storage is ephemeral. Prometheus evaluates alert rules, but Alertmanager is disabled, so automated alert notifications are not configured.
- Kubernetes health probes and Prometheus scrape health are not substitutes for end-to-end availability tests.
- The readiness experiment demonstrated traffic protection during a rolling update, **not** a full Service outage.
- A few latency samples cannot establish a reliable P95.
- Future AI-generated recommendations must be checked against independent evidence and explicit policies before execution.

## Copyright and Usage

Copyright © 2026 Prudhivi Karthik. All rights reserved.

This repository is publicly viewable, but no general software
reuse license is granted. Commercial use requires prior written
permission from the copyright holder.

See [NOTICE.md](NOTICE.md) for details.
