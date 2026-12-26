
# Experiment 02: Kubernetes Readiness Failure

## Objective

Simulate an application that remains alive but fails its Kubernetes readiness probe. Observe how Kubernetes updates pod readiness and Service endpoint eligibility.

## Environment

- Cluster: `kind-sentinel-dev`
- Namespace: `sentinel`
- Deployment: `sentinel-demo-api`
- Image: `sentinel-demo-api:0.2.1-readiness`
- Replicas: 1 desired
- Fault flag: `SENTINEL_READINESS_FAULT_ENABLED`

**Safety:** Execute only in the isolated local development cluster.

## Expected behavior

When the fault flag is enabled:

- `/health/ready` returns HTTP 503.
- `/health/live` continues returning HTTP 200.
- The replacement pod becomes NotReady.
- Kubernetes excludes the unready pod from normal Service routing.
- During a rolling update, Kubernetes may retain the previous healthy pod.

## Preconditions

```bash
kubectl config current-context
kubectl get pods -n sentinel
kubectl set env deployment/sentinel-demo-api -n sentinel --list
```

Confirm the context is `kind-sentinel-dev` and the deployment is healthy.

## Activate the fault

```bash
kubectl set env deployment/sentinel-demo-api \
  -n sentinel \
  SENTINEL_READINESS_FAULT_ENABLED=true
```

Allow readiness probes to execute.

## Observe Kubernetes behavior

```bash
kubectl get pods -n sentinel
```

Inspect readiness conditions:

```bash
kubectl get pods -n sentinel \
  -l app=sentinel-demo-api \
  -o jsonpath='{range .items[*]}{.metadata.name}{" ready="}{.status.conditions[?(@.type=="Ready")].status}{"\n"}{end}'
```

Inspect EndpointSlice conditions:

```bash
kubectl get endpointslices -n sentinel \
  -l kubernetes.io/service-name=sentinel-demo-api \
  -o jsonpath='{range .items[*].endpoints[*]}{.addresses}{" ready="}{.conditions.ready}{"\n"}{end}'
```

Inspect pod events:

```bash
kubectl describe pods -n sentinel \
  -l app=sentinel-demo-api
```

## Recover

Always disable the fault after collecting evidence:

```bash
kubectl set env deployment/sentinel-demo-api \
  -n sentinel \
  SENTINEL_READINESS_FAULT_ENABLED=false

kubectl rollout status deployment/sentinel-demo-api \
  -n sentinel --timeout=120s

kubectl get pods -n sentinel
```

If recovery fails, restore the last known healthy configuration and inspect the Deployment events.

## Observed results: December 25, 2026

| Observation | Result |
|---|---|
| New fault-enabled pod | `0/1 Running` |
| New pod Ready condition | `False` |
| Old pod | `1/1 Running` |
| Old pod Ready condition | `True` |
| New pod restarts | 0 |
| New pod EndpointSlice condition | `ready=false` |
| Old pod EndpointSlice condition | `ready=true` |
| Recovery rollout | Successful |
| Final pod | `1/1 Running`, 0 restarts |

## Interpretation

The readiness fault successfully made the replacement pod ineligible for normal Service traffic.

Kubernetes retained the existing healthy pod during the failed rolling update. Therefore, the experiment demonstrated readiness-based traffic protection, not a confirmed complete Service outage.

## Limitations

- Explicit HTTP 503 readiness-probe events were not captured in the supplied output.
- No Service-level outage was demonstrated.
- Recovery was manually initiated.
- The experiment does not test automatic incident detection or remediation.
- Changing the environment variable triggers a Deployment rollout rather than modifying an existing pod in place.
