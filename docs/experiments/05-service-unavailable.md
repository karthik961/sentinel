# Experiment 05: Service Availability Detection

## Objective

Validate that Prometheus detects a sustained outage of the Sentinel API
and clears the alert after service recovery.

## Environment

- Kubernetes: local kind cluster (`kind-sentinel-dev`)
- Application: `sentinel-demo-api`
- Namespace: `sentinel`
- Monitoring: Prometheus in namespace `monitoring`
- Scrape interval: 15 seconds
- Alert evaluation interval: 60 seconds

## Alert Configuration

- Name: `SentinelServiceUnavailable`
- Expression: `up{job="sentinel-demo-api"} == 0`
- Duration: `1m`
- Severity: `critical`

The alert detects failed Prometheus scrapes. It does not necessarily
detect application readiness failures when `/metrics` remains accessible.

## Procedure

1. Confirm the deployment is healthy and Prometheus reports `up = 1`.
2. Scale the API deployment to zero replicas:

   ```bash
   kubectl scale deployment/sentinel-demo-api -n sentinel --replicas=0
   ```

3. Observe the `up` metric and alert state through the Prometheus API.
4. Wait for the alert to transition from `inactive` to `pending` to `firing`.
5. Restore the deployment:

   ```bash
   kubectl scale deployment/sentinel-demo-api -n sentinel --replicas=1
   kubectl rollout status deployment/sentinel-demo-api -n sentinel --timeout=120s
   ```

6. Confirm Prometheus reports `up = 1` and the alert returns to `inactive`.

## Observed Results

| Stage | Observation |
|---|---|
| Baseline | `up = 1`, alert inactive |
| Service outage | `up = 0` |
| Alert pending | `up = 0`, alert pending |
| Alert firing | `up = 0`, alert firing |
| Deployment recovery | Kubernetes rollout successful |
| Monitoring recovery | `up = 1`, alert inactive, health OK |

The alert fired after approximately three minutes of monitoring.
Actual detection time depends on scrape and evaluation timing.

## Outcome

**PASS:** Prometheus detected a sustained Sentinel API outage,
transitioned the availability alert to firing, and cleared the
alert after service restoration.

## Limitations

- The experiment was performed in a local kind cluster.
- The alert detects scrape failures, not every possible application failure.
- No Alertmanager notification was configured.
- Recovery was performed by the test script, not automatically by Prometheus.
- Prometheus persistence is disabled in this environment.
