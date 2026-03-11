from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

API_HTTP_REQUESTS_TOTAL = Counter(
    "api_http_requests_total",
    "Total API HTTP requests",
    ["method", "path", "status"],
)

API_HTTP_REQUEST_LATENCY_SECONDS = Histogram(
    "api_http_request_duration_seconds",
    "API HTTP request latency",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)

API_HTTP_ERRORS_TOTAL = Counter(
    "api_http_errors_total",
    "Total API HTTP 5xx responses",
    ["method", "path"],
)

API_JOBS_CREATED_TOTAL = Counter(
    "api_jobs_created_total",
    "Number of check jobs created via API",
)

API_QUEUE_DEPTH = Gauge(
    "api_queue_depth",
    "Current queue depth as seen by API",
)
