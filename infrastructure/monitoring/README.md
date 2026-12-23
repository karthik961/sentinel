
# Sentinel Monitoring

Local observability stack for the Sentinel Kubernetes demo application.

## Components

- Prometheus: collects application metrics from `/metrics`.
- Grafana: displays service availability, request throughput, HTTP 5xx errors, and P95 request latency.
- Dashboard: version-controlled at `dashboards/sentinel-overview.json`.

## Prerequisites

- Docker Desktop
- A running kind cluster named `sentinel-dev`
- kubectl configured for `kind-sentinel-dev`
- Helm
- Sentinel demo API deployed in namespace `sentinel`

Run all commands from the repository root.

## Configure Helm repositories

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana-community https://grafana-community.github.io/helm-charts
helm repo update
```

## Install Prometheus

```bash
helm upgrade --install sentinel-prometheus \
  prometheus-community/prometheus \
  --version 31.3.1 \
  --namespace monitoring \
  --create-namespace \
  -f infrastructure/monitoring/prometheus-values.yaml \
  --wait --timeout 5m
```

## Generate Grafana values

The Grafana Helm chart cannot directly read dashboard JSON from this repository using its `dashboards.*.file` option.

Generate values that embed the dashboard:

```bash
python3 scripts/render_grafana_values.py \
  --output /tmp/sentinel-grafana-values-rendered.yaml
```

## Install Grafana

```bash
helm upgrade --install sentinel-grafana \
  grafana-community/grafana \
  --version 15.5.2 \
  --namespace monitoring \
  -f /tmp/sentinel-grafana-values-rendered.yaml \
  --wait --timeout 5m
```

## Verify installation

```bash
kubectl get pods -n monitoring
helm list -n monitoring
```

## Access Prometheus

```bash
kubectl port-forward -n monitoring \
  service/sentinel-prometheus-server 9090:80
```

Open `http://localhost:9090`.

Verify:

```promql
up{job="sentinel-demo-api"}
```

Expected result: `1`.

## Access Grafana

Retrieve the admin password:

```bash
kubectl get secret sentinel-grafana \
  -n monitoring \
  -o jsonpath='{.data.admin-password}' | base64 --decode
echo
```

Keep the password private.

In another terminal:

```bash
kubectl port-forward -n monitoring \
  service/sentinel-grafana 3000:80
```

Open `http://localhost:3000` and sign in as `admin`.

Navigate to **Dashboards → Sentinel → Sentinel | Service Overview**.

## Dashboard panels

1. Scrape Health
2. HTTP Requests / Second
3. HTTP 5xx Errors / Second
4. P95 Request Latency

## Limitations

- Prometheus and Grafana use ephemeral storage.
- Grafana dashboards must be updated through the JSON source and regenerated Helm values.
- The current request metrics include Kubernetes health-probe traffic.
- A missing HTTP 5xx series is displayed as zero for visualization convenience. This must not be interpreted as proof of application health.
- This deployment is intended for a local development cluster, not production.
