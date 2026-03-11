from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis import Redis
from rq import Retry
from sqlalchemy import desc, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from perfscope.models import Check, CheckStatus
from perfscope.queue import get_queue, get_queue_depth, get_redis_connection
from perfscope.schemas import CheckCreateRequest, CheckResponse, ChecksListResponse, HealthResponse, ReadyResponse
from perfscope.security import UnsafeTargetError, URLValidationError, normalize_and_validate_url
from perfscope.settings import get_settings

from .deps import db_session
from .metrics import API_JOBS_CREATED_TOTAL, API_QUEUE_DEPTH

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["checks"])


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _client_identifier(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _enforce_submission_rate_limit(request: Request) -> None:
    settings = get_settings()
    client = _client_identifier(request)

    redis_conn: Redis = get_redis_connection(settings)
    key = f"ratelimit:submit:{client}"
    try:
        current = redis_conn.incr(key)
        if current == 1:
            redis_conn.expire(key, 60)
    except Exception as exc:  # pragma: no cover - infrastructure path
        logger.error("rate-limit-backend-unavailable", extra={"error": str(exc)})
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Rate limiter unavailable") from exc

    if current > settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Max {settings.rate_limit_per_minute} submissions per minute.",
        )


@router.post("/checks", response_model=CheckResponse, status_code=status.HTTP_201_CREATED)
def create_check(payload: CheckCreateRequest, request: Request, db: Session = Depends(db_session)) -> CheckResponse:
    _enforce_submission_rate_limit(request)
    settings = get_settings()

    try:
        normalized = normalize_and_validate_url(payload.url, allow_private_targets=settings.allow_private_targets)
    except URLValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except UnsafeTargetError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    check = Check(
        submitted_url=normalized.submitted_url,
        normalized_url=normalized.normalized_url,
        status=CheckStatus.PENDING,
        error_message=None,
    )

    db.add(check)
    db.commit()
    db.refresh(check)

    try:
        queue = get_queue(settings)
        queue.enqueue(
            "perfscope.jobs.process_check_job",
            check.id,
            retry=Retry(max=2, interval=[10, 30]),
            result_ttl=3600,
            failure_ttl=86400,
            job_timeout=180,
        )
    except Exception as exc:  # pragma: no cover - infrastructure failure path
        logger.error("enqueue-failed", extra={"check_id": check.id, "error": str(exc)})
        check.status = CheckStatus.FAILED
        check.error_message = f"Could not enqueue job: {exc}"
        check.completed_at = _utcnow()
        db.commit()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Queue unavailable") from exc

    API_JOBS_CREATED_TOTAL.inc()
    API_QUEUE_DEPTH.set(get_queue_depth(settings))
    db.refresh(check)
    return CheckResponse.model_validate(check)


@router.get("/checks", response_model=ChecksListResponse)
def list_checks(limit: int = 25, offset: int = 0, db: Session = Depends(db_session)) -> ChecksListResponse:
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
    if offset < 0:
        raise HTTPException(status_code=400, detail="offset must be >= 0")

    total = db.scalar(select(func.count(Check.id))) or 0
    checks = list(
        db.scalars(
            select(Check)
            .options(joinedload(Check.result))
            .order_by(desc(Check.created_at))
            .limit(limit)
            .offset(offset)
        )
    )

    return ChecksListResponse(items=[CheckResponse.model_validate(c) for c in checks], total=total)


@router.get("/checks/{check_id}", response_model=CheckResponse)
def get_check(check_id: str, db: Session = Depends(db_session)) -> CheckResponse:
    check = db.scalar(select(Check).options(joinedload(Check.result)).where(Check.id == check_id))
    if check is None:
        raise HTTPException(status_code=404, detail="Check not found")
    return CheckResponse.model_validate(check)


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="api", timestamp=_utcnow())


@router.get("/ready", response_model=ReadyResponse)
def ready(db: Session = Depends(db_session)) -> ReadyResponse:
    database_state = "ok"
    redis_state = "ok"

    try:
        db.execute(select(1))
    except SQLAlchemyError:
        database_state = "down"

    try:
        get_redis_connection().ping()
    except Exception:
        redis_state = "down"

    status_value = "ok" if database_state == "ok" and redis_state == "ok" else "degraded"
    return ReadyResponse(
        status=status_value,
        database=database_state,
        redis=redis_state,
        timestamp=_utcnow(),
    )


@router.get("/metrics")
def metrics() -> Response:
    API_QUEUE_DEPTH.set(get_queue_depth())

    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
