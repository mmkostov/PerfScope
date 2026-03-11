from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit


class URLValidationError(ValueError):
    """Raised when submitted URL is invalid."""


class UnsafeTargetError(ValueError):
    """Raised when submitted URL points to unsafe/private targets."""


@dataclass
class NormalizedURL:
    submitted_url: str
    normalized_url: str


def _is_ip_unsafe(ip_string: str) -> bool:
    ip = ipaddress.ip_address(ip_string)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def resolve_hostname(hostname: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise URLValidationError(f"DNS resolution failed for host '{hostname}'") from exc

    addresses: set[str] = set()
    for info in infos:
        sockaddr = info[4]
        if isinstance(sockaddr, tuple) and len(sockaddr) >= 1:
            addresses.add(sockaddr[0])
    if not addresses:
        raise URLValidationError(f"No IP addresses resolved for host '{hostname}'")
    return sorted(addresses)


def ensure_target_is_safe(url: str, allow_private_targets: bool = False) -> None:
    parsed = urlsplit(url)
    hostname = parsed.hostname
    if not hostname:
        raise URLValidationError("URL host is missing")

    if not allow_private_targets:
        if hostname.lower() == "localhost" or hostname.lower().endswith(".local"):
            raise UnsafeTargetError("Localhost/internal hostnames are not allowed")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    addresses = resolve_hostname(hostname, port)

    if not allow_private_targets:
        for address in addresses:
            if _is_ip_unsafe(address):
                raise UnsafeTargetError(f"Target IP '{address}' is private or otherwise unsafe")


def normalize_and_validate_url(raw_url: str, allow_private_targets: bool = False) -> NormalizedURL:
    if not raw_url or not raw_url.strip():
        raise URLValidationError("URL is required")

    submitted = raw_url.strip()
    parsed = urlsplit(submitted)

    if parsed.scheme.lower() not in {"http", "https"}:
        raise URLValidationError("Only http and https URLs are allowed")

    if not parsed.netloc:
        raise URLValidationError("URL host is required")

    if parsed.username or parsed.password:
        raise URLValidationError("URLs with user credentials are not allowed")

    hostname = parsed.hostname
    if not hostname:
        raise URLValidationError("URL host is invalid")

    try:
        ascii_host = hostname.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise URLValidationError("URL host contains invalid characters") from exc

    port = parsed.port
    if port is not None and (port < 1 or port > 65535):
        raise URLValidationError("URL port is out of range")

    host_part = ascii_host.lower()
    if port:
        host_part = f"{host_part}:{port}"

    normalized = urlunsplit(
        (
            parsed.scheme.lower(),
            host_part,
            parsed.path or "/",
            parsed.query,
            "",  # strip fragment
        )
    )

    ensure_target_is_safe(normalized, allow_private_targets=allow_private_targets)
    return NormalizedURL(submitted_url=submitted, normalized_url=normalized)
