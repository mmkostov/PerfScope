from __future__ import annotations

import pytest

from perfscope.security import UnsafeTargetError, URLValidationError, normalize_and_validate_url


def test_normalizes_valid_url_when_private_targets_allowed() -> None:
    result = normalize_and_validate_url("HTTP://127.0.0.1:8080", allow_private_targets=True)
    assert result.normalized_url == "http://127.0.0.1:8080/"


def test_rejects_unsupported_scheme() -> None:
    with pytest.raises(URLValidationError):
        normalize_and_validate_url("ftp://example.com")


def test_rejects_localhost_when_private_targets_not_allowed() -> None:
    with pytest.raises(UnsafeTargetError):
        normalize_and_validate_url("http://localhost:8000", allow_private_targets=False)


def test_rejects_urls_with_credentials() -> None:
    with pytest.raises(URLValidationError):
        normalize_and_validate_url("http://user:pass@example.com")
