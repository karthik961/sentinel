# Experiment 03: Container Termination and Kubernetes Restart

## Objective

Verify that Kubernetes restarts the Sentinel demo API container
after both graceful and abnormal termination.

## Environment

- Cluster: kind-sentinel-dev
- Namespace: sentinel
- Deployment: sentinel-demo-api
- Container: api
- Image: sentinel-demo-api:0.2.1-readiness
- Pod: sentinel-demo-api-79596ddd49-r44g9

This experiment was performed only in the local kind cluster.

## Baseline

- Pod status: Running
- Readiness: True
- Restart count: 0
- Fault-injection environment flags: false

## Test A: Graceful Process Termination

Command:

    kubectl exec -n sentinel \
      sentinel-demo-api-79596ddd49-r44g9 \
      -c api -- sh -c 'kill -TERM 1'

Observed:

- Kubernetes restarted the container.
- Restart count increased from 0 to 1.
- Last termination reason: Completed
- Last exit code: 0
- Pod returned to Ready=True.

Conclusion:

Kubernetes restarted the container after graceful application
termination. This was not an abnormal process crash.

## Test B: SIGKILL from Inside the Container

Command:

    kubectl exec -n sentinel \
      sentinel-demo-api-79596ddd49-r44g9 \
      -c api -- sh -c 'kill -KILL 1'

Observed:

- No additional restart.
- Container ID remained unchanged.
- Last recorded termination remained Completed, exit code 0.

Conclusion:

This attempt did not terminate the container. No successful
crash or recovery is claimed for this test.

## Test C: Forced Container Runtime Termination

The running container was identified using:

    docker exec sentinel-dev-control-plane crictl ps --name api

The target container ID was:

    be45414045e3a73ef81907faf1b58fd7835ccd8f94bdaaad9afebc43efb0402a

Command:

    docker exec sentinel-dev-control-plane \
      crictl stop --timeout 0 \
      be45414045e3a73ef81907faf1b58fd7835ccd8f94bdaaad9afebc43efb0402a

Observed:

- Restart count increased from 1 to 2.
- Last termination reason: Error
- Last exit code: 137
- New container ID:
  df720a8f8819ca4f9dac4490e781692a9758879d3e175171c35935661017195f
- Previous container finished: 18:46:19 EST
- Replacement container started: 18:46:20 EST
- Final pod status: Running
- Final readiness: True
- Pod name and IP remained unchanged.

Kubernetes events included:

- Container created and started again.
- A temporary liveness probe failure with connection refused.

## Conclusions

1. Kubernetes automatically restarted the terminated container.
2. The pod was not replaced.
3. Graceful and forced termination produced different exit codes.
4. The application returned to a healthy state without manual redeployment.

## Limitations

- Recovery was performed by Kubernetes, not Sentinel.
- This experiment did not test Sentinel incident detection or remediation.
- End-to-end API availability recovery time was not measured.
- Exit code 137 does not establish an out-of-memory condition.
- Runtime-level termination is for controlled local experimentation only.
- Container IDs are ephemeral and must be rediscovered before repeating
  the experiment.
