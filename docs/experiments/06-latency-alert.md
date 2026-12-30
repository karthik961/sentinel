# Experiment 06: P95 Latency Alert Validation

## Objective

Validate that Prometheus detects sustained API latency degradation,
transitions an alert from inactive to pending to firing, and clears
the alert after recovery.

## Environment

- Kubernetes: kind-sentinel-dev
- Namespace: sentinel
- Application: sentinel-demo-api
- Monitoring: Prometheus v3.17.0
- Prometheus Helm chart: 31.3.1
- Alert: SentinelHighP95Latency

## Alert Configuration

- Metric: sentinel_http_request_duration_seconds_bucket
- Aggregation: histogram_quantile(0.95, ...)
- Latency threshold: P95 > 1 second
- Evaluation window: 5 minutes
- Minimum traffic: 20 requests per 5 minutes
- Firing duration: 1 minute
- Severity: warning
- Health-check paths excluded

## Procedure

1. Verified that the alert was loaded and initially inactive.
2. Enabled SENTINEL_LATENCY_FAULT_ENABLED=true.
3. Confirmed successful Kubernetes deployment rollout.
4. Sent 100 HTTP requests to /experiment/latency using five concurrent workers.
5. Queried Prometheus for P95 latency, request volume, and alert state.
6. Observed the alert transition to pending and then firing.
7. Disabled latency injection and restored normal application behavior.
8. Confirmed the experiment endpoint returned HTTP 404.
9. Observed the alert return to inactive.

## Results

| Measurement | Observed result |
|---|---|
| Successful requests | 100/100 |
| Minimum request latency | 1.51 seconds |
| Maximum request latency | 1.53 seconds |
| Average request latency | 1.51 seconds |
| Prometheus P95 estimate | 2.425 seconds |
| Five-minute request estimate | 107.44 |
| Alert health | OK |
| Alert state during degradation | Pending, then Firing |
| Alert state after recovery | Inactive |

## Interpretation

Prometheus successfully detected sustained latency degradation and
fired SentinelHighP95Latency.

The histogram-derived P95 value is an estimate based on bucket
boundaries, not the exact percentile of observed HTTP durations.

The fractional request count results from Prometheus increase()
extrapolation over the selected time window.

After the fault was disabled, the alert cleared as the slow observations
aged out of the rolling evaluation window.

## Outcome

PASS: Latency degradation detection, alert firing, and recovery
were verified against the live Kubernetes deployment.

## Limitations

- Testing was performed in a local kind Kubernetes cluster.
- The experiment used synthetic, controlled HTTP traffic.
- The alert aggregates latency across application endpoints.
- The 20-request minimum is a basic low-traffic safeguard, not
  a guarantee of statistically reliable percentile estimation.
- Alertmanager notifications and automated remediation are not
  implemented in this phase.
