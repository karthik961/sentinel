import asyncio
import os
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

app = FastAPI(
    title="Sentinel Demo API",
    version="0.3.0",
)

REQUEST_COUNT = Counter(
    "sentinel_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

REQUEST_LATENCY = Histogram(
    "sentinel_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)


@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start = time.perf_counter()

    try:
        response = await call_next(request)
        status = response.status_code
        return response
    except Exception:
        status = 500
        raise
    finally:
        duration = time.perf_counter() - start
        path = request.url.path

        # Avoid high-cardinality labels for arbitrary paths.
        if path not in {
            "/",
            "/health/live",
            "/health/ready",
            "/metrics",
            "/experiment/failure",
            "/experiment/latency",
        }:
            path = "/other"
        if path != "/metrics":
            REQUEST_COUNT.labels(
                request.method,
                path,
                str(status),
            ).inc()

            REQUEST_LATENCY.labels(
                request.method,
                path,
            ).observe(duration)


@app.get("/")
def root():
    return {
        "service": "sentinel-demo-api",
        "status": "operational",
        "version": "0.3.0",
    }


@app.get("/health/live")
def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
def readiness():
    readiness_fault = (
        os.getenv("SENTINEL_READINESS_FAULT_ENABLED", "false").lower() == "true"
    )

    if readiness_fault:
        raise HTTPException(
            status_code=503,
            detail="Controlled Sentinel readiness failure",
        )

    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@app.get("/experiment/failure")
def injected_failure():
    enabled = os.getenv("SENTINEL_FAULT_INJECTION_ENABLED", "false").lower() == "true"

    if not enabled:
        raise HTTPException(status_code=404, detail="Not found")

    raise HTTPException(
        status_code=500,
        detail="Controlled Sentinel failure experiment",
    )


@app.get("/experiment/latency")
async def injected_latency():
    enabled = os.getenv("SENTINEL_LATENCY_FAULT_ENABLED", "false").lower() == "true"

    if not enabled:
        raise HTTPException(status_code=404, detail="Not found")

    await asyncio.sleep(1.5)

    return {
        "status": "delayed",
        "delay_seconds": 1.5,
    }
