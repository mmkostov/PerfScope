from __future__ import annotations

import logging
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from perfscope.logging_utils import setup_logging
from perfscope.settings import get_settings

from .metrics import API_HTTP_ERRORS_TOTAL, API_HTTP_REQUEST_LATENCY_SECONDS, API_HTTP_REQUESTS_TOTAL
from .routes import router

settings = get_settings()
setup_logging(settings.log_level, service="api")
logger = logging.getLogger(__name__)

app = FastAPI(title="PerfScope API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_metrics_middleware(request: Request, call_next):
    start = perf_counter()
    path = request.url.path
    method = request.method

    try:
        response = await call_next(request)
    except Exception as exc:
        duration = perf_counter() - start
        API_HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status="500").inc()
        API_HTTP_REQUEST_LATENCY_SECONDS.labels(method=method, path=path).observe(duration)
        API_HTTP_ERRORS_TOTAL.labels(method=method, path=path).inc()
        logger.exception("unhandled-request-error", extra={"path": path, "error": str(exc)})
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    duration = perf_counter() - start
    status_code = str(response.status_code)
    API_HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status=status_code).inc()
    API_HTTP_REQUEST_LATENCY_SECONDS.labels(method=method, path=path).observe(duration)
    if response.status_code >= 500:
        API_HTTP_ERRORS_TOTAL.labels(method=method, path=path).inc()

    return response


app.include_router(router)
