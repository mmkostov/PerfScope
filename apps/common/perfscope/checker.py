from __future__ import annotations

import logging
import socket
import ssl
from dataclasses import dataclass
from time import perf_counter
from urllib.parse import urljoin, urlsplit

import httpx

from .security import URLValidationError, ensure_target_is_safe
from .settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class WebsiteCheckResult:
    final_url: str
    status_code: int
    response_time_ms: int
    content_length: int | None
    redirect_count: int
    tls_version: str | None
    server_header: str | None
    raw_headers: dict[str, str]


def _probe_tls_version(url: str, timeout: float) -> str | None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return None

    port = parsed.port or 443
    context = ssl.create_default_context()

    try:
        with socket.create_connection((parsed.hostname, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=parsed.hostname) as secure_sock:
                return secure_sock.version()
    except Exception as exc:  # pragma: no cover - depends on external hosts
        logger.info("TLS probe failed", extra={"url": url, "error": str(exc)})
        return None


def _parse_content_length(response: httpx.Response) -> int | None:
    header_value = response.headers.get("content-length")
    if header_value and header_value.isdigit():
        return int(header_value)

    try:
        return len(response.content)
    except Exception:
        return None


def perform_website_check(url: str, settings: Settings) -> WebsiteCheckResult:
    current_url = url
    redirect_count = 0
    final_response: httpx.Response | None = None

    timeout = httpx.Timeout(settings.request_timeout_seconds)
    headers = {"User-Agent": settings.user_agent, "Accept": "*/*"}

    start = perf_counter()
    with httpx.Client(timeout=timeout, headers=headers, verify=True, follow_redirects=False) as client:
        while True:
            ensure_target_is_safe(current_url, allow_private_targets=settings.allow_private_targets)

            response = client.get(current_url)
            if response.is_redirect and "location" in response.headers:
                if redirect_count >= settings.max_redirects:
                    raise URLValidationError(f"Exceeded max redirects ({settings.max_redirects})")
                redirect_count += 1
                current_url = urljoin(current_url, response.headers["location"])
                continue

            final_response = response
            break

    if final_response is None:
        raise RuntimeError("Website check did not produce a response")

    response_time_ms = int((perf_counter() - start) * 1000)
    tls_version = _probe_tls_version(current_url, timeout=settings.request_timeout_seconds) if settings.enable_tls_probe else None

    return WebsiteCheckResult(
        final_url=str(final_response.url),
        status_code=final_response.status_code,
        response_time_ms=response_time_ms,
        content_length=_parse_content_length(final_response),
        redirect_count=redirect_count,
        tls_version=tls_version,
        server_header=final_response.headers.get("server"),
        raw_headers={k: v for k, v in final_response.headers.items()},
    )


def is_transient_error(exc: Exception) -> bool:
    transient_types = (
        httpx.TimeoutException,
        httpx.NetworkError,
        httpx.ConnectError,
        httpx.ReadError,
        httpx.RemoteProtocolError,
    )
    if not isinstance(exc, transient_types):
        return False

    message = str(exc).lower()
    if "certificate verify failed" in message or "ssl" in message:
        return False
    return True
