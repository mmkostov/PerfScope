from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
from sqlalchemy import select

from perfscope.checker import WebsiteCheckResult
from perfscope.db import get_session_factory
from perfscope.jobs import process_check_job
from perfscope.models import Check, CheckStatus


def test_process_check_job_success(monkeypatch):
    session_factory = get_session_factory()

    with session_factory() as session:
        check = Check(submitted_url="http://127.0.0.1", normalized_url="http://127.0.0.1/", status=CheckStatus.PENDING)
        session.add(check)
        session.commit()
        check_id = check.id

    monkeypatch.setattr(
        "perfscope.jobs.perform_website_check",
        lambda url, settings: WebsiteCheckResult(
            final_url=url,
            status_code=200,
            response_time_ms=123,
            content_length=1000,
            redirect_count=0,
            tls_version=None,
            server_header="test",
            raw_headers={"server": "test"},
        ),
    )
    monkeypatch.setattr("perfscope.jobs.get_queue_depth", lambda settings=None: 0)

    process_check_job(check_id)

    with session_factory() as session:
        updated = session.scalar(select(Check).where(Check.id == check_id))
        assert updated is not None
        assert updated.status == CheckStatus.DONE
        assert updated.result is not None
        assert updated.result.status_code == 200


def test_process_check_job_failed(monkeypatch):
    session_factory = get_session_factory()

    with session_factory() as session:
        check = Check(submitted_url="http://127.0.0.1", normalized_url="http://127.0.0.1/", status=CheckStatus.PENDING)
        session.add(check)
        session.commit()
        check_id = check.id

    def raise_error(url, settings):  # noqa: ANN001
        raise ValueError("hard-failure")

    monkeypatch.setattr("perfscope.jobs.perform_website_check", raise_error)
    monkeypatch.setattr("perfscope.jobs.get_queue_depth", lambda settings=None: 0)

    process_check_job(check_id)

    with session_factory() as session:
        updated = session.scalar(select(Check).where(Check.id == check_id))
        assert updated is not None
        assert updated.status == CheckStatus.FAILED
        assert "hard-failure" in (updated.error_message or "")


def test_process_check_job_transient_retries(monkeypatch):
    session_factory = get_session_factory()

    with session_factory() as session:
        check = Check(submitted_url="http://127.0.0.1", normalized_url="http://127.0.0.1/", status=CheckStatus.PENDING)
        session.add(check)
        session.commit()
        check_id = check.id

    def transient_error(url, settings):  # noqa: ANN001
        raise httpx.ConnectTimeout("temporary-timeout")

    monkeypatch.setattr("perfscope.jobs.perform_website_check", transient_error)
    monkeypatch.setattr("perfscope.jobs.get_queue_depth", lambda settings=None: 0)
    monkeypatch.setattr("perfscope.jobs.get_current_job", lambda: SimpleNamespace(retries_left=1))

    try:
        process_check_job(check_id)
        raised = False
    except httpx.ConnectTimeout:
        raised = True

    assert raised

    with session_factory() as session:
        updated = session.scalar(select(Check).where(Check.id == check_id))
        assert updated is not None
        assert updated.status == CheckStatus.PENDING
        assert "Transient failure" in (updated.error_message or "")
