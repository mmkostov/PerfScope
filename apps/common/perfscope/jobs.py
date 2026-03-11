from __future__ import annotations

import logging
from datetime import datetime, timezone
from time import perf_counter

from prometheus_client import Counter, Gauge, Histogram
from rq import get_current_job
from sqlalchemy import select

from .checker import is_transient_error, perform_website_check
from .db import get_session_factory
from .models import Check, CheckResult, CheckStatus
from .queue import get_queue_depth
from .settings import get_settings

logger = logging.getLogger(__name__)

WORKER_JOBS_PROCESSED_TOTAL = Counter(
    "worker_jobs_processed_total",
    "Total number of jobs completed successfully",
)
WORKER_JOBS_FAILED_TOTAL = Counter(
    "worker_jobs_failed_total",
    "Total number of jobs that ended in failed state",
)
WORKER_JOB_DURATION_SECONDS = Histogram(
    "worker_job_duration_seconds",
    "Job execution duration in seconds",
    buckets=(0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 40, 60),
)
WORKER_QUEUE_DEPTH = Gauge(
    "worker_queue_depth",
    "Current Redis queue depth",
)
WORKER_JOBS_RUNNING = Gauge(
    "worker_jobs_running",
    "Jobs currently running",
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def process_check_job(check_id: str) -> None:
    settings = get_settings()
    session_factory = get_session_factory()
    started_perf = perf_counter()

    WORKER_JOBS_RUNNING.inc()
    try:
        with session_factory() as session:
            check = session.scalar(select(Check).where(Check.id == check_id))
            if check is None:
                logger.error("check-not-found", extra={"check_id": check_id})
                return

            check.status = CheckStatus.RUNNING
            check.started_at = _utcnow()
            check.error_message = None
            session.commit()

            try:
                result = perform_website_check(check.normalized_url, settings)

                if check.result is None:
                    check_result = CheckResult(
                        check_id=check.id,
                        final_url=result.final_url,
                        status_code=result.status_code,
                        response_time_ms=result.response_time_ms,
                        content_length=result.content_length,
                        redirect_count=result.redirect_count,
                        tls_version=result.tls_version,
                        server_header=result.server_header,
                        raw_headers=result.raw_headers,
                        checked_at=_utcnow(),
                    )
                    session.add(check_result)
                else:
                    check.result.final_url = result.final_url
                    check.result.status_code = result.status_code
                    check.result.response_time_ms = result.response_time_ms
                    check.result.content_length = result.content_length
                    check.result.redirect_count = result.redirect_count
                    check.result.tls_version = result.tls_version
                    check.result.server_header = result.server_header
                    check.result.raw_headers = result.raw_headers
                    check.result.checked_at = _utcnow()

                check.status = CheckStatus.DONE
                check.completed_at = _utcnow()
                check.error_message = None
                session.commit()
                WORKER_JOBS_PROCESSED_TOTAL.inc()
                logger.info("check-completed", extra={"check_id": check.id, "status_code": result.status_code})
            except Exception as exc:
                current_job = get_current_job()
                retries_left = current_job.retries_left if current_job else 0
                transient = is_transient_error(exc)

                if transient and retries_left and retries_left > 0:
                    check.status = CheckStatus.PENDING
                    check.error_message = f"Transient failure, retrying: {exc}"
                    check.completed_at = None
                    session.commit()
                    logger.warning(
                        "check-transient-failure",
                        extra={"check_id": check.id, "error": str(exc), "retries_left": retries_left},
                    )
                    raise

                check.status = CheckStatus.FAILED
                check.completed_at = _utcnow()
                check.error_message = str(exc)
                session.commit()
                WORKER_JOBS_FAILED_TOTAL.inc()
                logger.error("check-failed", extra={"check_id": check.id, "error": str(exc)})

    finally:
        WORKER_JOB_DURATION_SECONDS.observe(perf_counter() - started_perf)
        WORKER_QUEUE_DEPTH.set(get_queue_depth(settings))
        WORKER_JOBS_RUNNING.dec()
