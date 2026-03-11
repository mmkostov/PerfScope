from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .models import CheckStatus


class CheckCreateRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)


class CheckResultResponse(BaseModel):
    id: int
    check_id: str
    final_url: str
    status_code: int | None = None
    response_time_ms: int | None = None
    content_length: int | None = None
    redirect_count: int
    tls_version: str | None = None
    server_header: str | None = None
    raw_headers: dict | None = None
    checked_at: datetime

    model_config = {"from_attributes": True}


class CheckResponse(BaseModel):
    id: str
    submitted_url: str
    normalized_url: str
    status: CheckStatus
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    result: CheckResultResponse | None = None

    model_config = {"from_attributes": True}


class ChecksListResponse(BaseModel):
    items: list[CheckResponse]
    total: int


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: datetime


class ReadyResponse(BaseModel):
    status: str
    database: str
    redis: str
    timestamp: datetime
