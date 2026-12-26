# Experiment 04: Controlled Latency Degradation

## Objective

Verify controlled endpoint latency degradation, Prometheus metric collection, and manual recovery.

## Environment

- Cluster: kind (sentinel-dev)
- Namespace: sentinel
- Deployment: sentinel-demo-api
- Image: sentinel-demo-api:0.2.2-latency
- Monitoring: Prometheus

## Fault mechanism

Endpoint: GET /experiment/latency

Feature flag: SENTINEL_LATENCY_FAULT_ENABLED

When disabled, the endpoint returns HTTP 404.

When enabled, the endpoint waits approximately 1.5 seconds using asynchronous sleep, then returns HTTP 200.

## Baseline

- Latency endpoint: HTTP 404, approximately 5-8 ms
- Liveness: HTTP 200
- Readiness: HTTP 200
- Pod: 1/1 Running
- Container restarts: 0

## Fault injection

The feature flag was enabled through a Kubernetes Deployment environment variable update, followed by a successful rollout.

### Observed requests

| Request | HTTP status | Duration |
|---|---|---|
| 1 | 200 | 1.510152 s |
| 2 | 200 | 1.506676 s |
| 3 | 200 | 1.507596 s |

Average client-observed latency: approximately 1.508 seconds.

## Application metrics

- Histogram request count: 3
- Histogram cumulative duration: 4.503866545001074 seconds
- Requests in the 1.0-second-or-less bucket: 0
- Requests in the 2.5-second-or-less bucket: 3

## Prometheus verification

Prometheus API queries confirmed:

- up for job sentinel-demo-api: 1
- Latency histogram count: 3
- Latency histogram sum: 4.503866545001074 seconds

This verified successful Prometheus scraping of the application metrics.

## Manual recovery

The latency feature flag was disabled through a Kubernetes Deployment update.

Recovery observations:

- Deployment rollout successful
- Replacement pod: 1/1 Running
- Container restarts: 0
- Latency endpoint: HTTP 404 in approximately 6.4 ms
- Liveness: HTTP 200
- Readiness: HTTP 200
- All three experiment flags: false

Some HTTP 000 responses occurred while the local port-forward was disrupted around the rollout. Subsequent requests succeeded.

## Limitations

1. Only endpoint-level degradation was tested.
2. Automated incident detection was not implemented.
3. Recovery was manual, not automatic.
4. Concurrent-request performance was not measured.
5. Three requests are insufficient for reliable percentile estimates.
6. Runtime feature flags are not yet declared in the version-controlled Kubernetes Deployment manifest.

## Conclusion

Sentinel successfully demonstrated controlled latency injection, histogram instrumentation, Prometheus collection, and manual recovery. Automated diagnosis and verified recovery remain future work.
