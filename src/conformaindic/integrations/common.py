"""Shared errors, HTTP safety gates, and status schema for Sarvam product adapters."""

from __future__ import annotations

import hashlib
import ipaddress
import os
import urllib.parse
from dataclasses import dataclass
from typing import Any, Literal

import httpx

DEFAULT_API_BASE_URL = "https://api.sarvam.ai"
ALLOWED_SARVAM_HOSTS: frozenset[str] = frozenset({"api.sarvam.ai"})
_MOCK_TEST_HOSTS: frozenset[str] = frozenset({"mock.sarvam.test"})
ALLOWED_SARVAM_PORTS: frozenset[int | None] = frozenset({None, 443})


class SarvamIntegrationError(RuntimeError):
    """Base error for all Sarvam product integration adapters."""


class SarvamSecurityError(SarvamIntegrationError):
    """Raised on unsafe endpoint URLs, redirects, or transport security violations."""


class LiveCallBlockedError(SarvamIntegrationError):
    """Raised when a live network call is attempted without explicit authorization."""


class SarvamAuthError(SarvamIntegrationError):
    """Raised on missing key or HTTP 401/403 authentication failure."""


class SarvamQuotaError(SarvamIntegrationError):
    """Raised on HTTP 402 insufficient quota. Never retry."""


class SarvamBudgetCapError(SarvamIntegrationError):
    """Raised when configured call or input-size caps would be exceeded."""


class SarvamValidationError(ValueError):
    """Raised when a request or response payload fails typed contract validation."""


class SarvamAPIError(SarvamIntegrationError):
    """Raised on non-2xx HTTP error responses from Sarvam APIs."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: str | None = None,
        request_id: str | None = None,
        param: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.request_id = request_id
        self.param = param


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def scrub_secret(message: str, secret: str | None) -> str:
    """Redact raw and URL-encoded forms of a secret from error strings."""
    if not secret:
        return message
    out = message.replace(secret, "[REDACTED]")
    quoted = urllib.parse.quote(secret, safe="")
    if quoted and quoted != secret:
        out = out.replace(quoted, "[REDACTED]")
    return out


def validate_sarvam_base_url(base_url: str, *, allow_mock_test_host: bool = False) -> str:
    """Validate and normalize a Sarvam API base URL strictly (HTTPS + host allowlist).

    Rules:
    - Scheme MUST be ``https`` (with explicit ``https://`` prefix).
    - Host MUST exactly match ``ALLOWED_SARVAM_HOSTS`` (case-insensitive);
      when ``allow_mock_test_host=True``, ``mock.sarvam.test`` is additionally allowed.
      Subdomain spoofs (e.g., ``api.sarvam.ai.evil.com``), ``localhost``, trailing-dot
      hostnames, and IPv4/IPv6 literals are always rejected.
    - Port MUST be ``None`` or ``443`` (explicit empty port like ``:`` is rejected).
    - User-info (``@``), query strings (``?``), fragments (``#``), backslashes,
      whitespace, control characters, and non-empty paths are always rejected.
    """
    if not isinstance(base_url, str) or not base_url:
        raise SarvamSecurityError("Invalid Sarvam base URL: must be a non-empty string.")
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in base_url):
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: whitespace and control characters are forbidden."
        )
    if "\\" in base_url:
        raise SarvamSecurityError("Invalid Sarvam base URL: backslashes are forbidden.")
    if "@" in base_url:
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: user-info credentials are forbidden."
        )
    if "?" in base_url or "#" in base_url:
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: query strings and fragments are forbidden."
        )
    if not base_url.lower().startswith("https://"):
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: only HTTPS ('https://') is allowed."
        )

    try:
        parsed = urllib.parse.urlsplit(base_url)
        port = parsed.port
    except ValueError:
        raise SarvamSecurityError("Invalid Sarvam base URL: malformed URL or port.") from None

    if parsed.scheme.lower() != "https":
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: only HTTPS ('https://') is allowed."
        )
    if parsed.username is not None or parsed.password is not None:
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: user-info credentials are forbidden."
        )
    if parsed.query or parsed.fragment:
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: query strings and fragments are forbidden."
        )
    if parsed.path not in ("", "/"):
        raise SarvamSecurityError(
            "Invalid Sarvam base URL: custom base paths are forbidden."
        )
    if ":" in parsed.netloc:
        # Reject empty ports (e.g. "api.sarvam.ai:") and IPv6 literals.
        host_part, sep, port_part = parsed.netloc.rpartition(":")
        if not sep or not port_part.isdigit() or not host_part or "[" in host_part or "]" in host_part:
            raise SarvamSecurityError("Invalid Sarvam base URL: malformed host or port.")
    if port not in ALLOWED_SARVAM_PORTS:
        raise SarvamSecurityError(
            f"Invalid Sarvam base URL: port {port!r} is forbidden (only 443 allowed)."
        )

    raw_host = parsed.hostname
    if not isinstance(raw_host, str) or not raw_host:
        raise SarvamSecurityError("Invalid Sarvam base URL: missing hostname.")
    if raw_host.endswith("."):
        raise SarvamSecurityError("Invalid Sarvam base URL: trailing dot in hostname is forbidden.")

    try:
        ipaddress.ip_address(raw_host)
    except ValueError:
        pass
    else:
        raise SarvamSecurityError("Invalid Sarvam base URL: IP literals are forbidden.")

    host = raw_host.lower()
    allowed_hosts = (
        ALLOWED_SARVAM_HOSTS | _MOCK_TEST_HOSTS
        if allow_mock_test_host
        else ALLOWED_SARVAM_HOSTS
    )
    if host not in allowed_hosts:
        raise SarvamSecurityError(
            f"Invalid Sarvam base URL: host {host!r} is not in the allowed Sarvam host allowlist."
        )
    return f"https://{host}"


def is_mock_http_client(http_client: httpx.Client | None) -> bool:
    """Return True strictly when `http_client` is an `httpx.Client` backed only by `httpx.MockTransport`.

    Any real `httpx.Client`, custom non-MockTransport transport, URL-mounted real
    transport, or duck-typed client returns False and CANNOT bypass `allow_live=False`.
    """
    if http_client is None or not isinstance(http_client, httpx.Client):
        return False
    transport = getattr(http_client, "_transport", None)
    if not isinstance(transport, httpx.MockTransport):
        return False
    mounts = getattr(http_client, "_mounts", None)
    if isinstance(mounts, dict):
        for mounted in mounts.values():
            if mounted is not None and not isinstance(mounted, httpx.MockTransport):
                return False
    return True


def resolve_api_key(explicit_key: str | None) -> str | None:
    raw = os.environ.get("SARVAM_API_KEY") if explicit_key is None else explicit_key
    return raw.strip() if isinstance(raw, str) and raw.strip() else None


def enforce_live_gate(
    *,
    product_name: str,
    allow_live: bool,
    http_client: httpx.Client | None,
    api_key: str | None,
) -> Literal["live_api", "offline_fixture"]:
    """Enforce the live-call authorization gate and return trusted evidence provenance.

    Rules (F9):
    - When `http_client` is an `httpx.Client` backed strictly by `httpx.MockTransport`
      (including any URL mounts), offline testing is permitted and provenance is
      ALWAYS `"offline_fixture"` (never `"live_api"`).
    - Otherwise (no client, or ANY real/non-`MockTransport` injected client),
      `allow_live=True` is strictly required; when `allow_live=False`, raise
      `LiveCallBlockedError`. Provenance for allowed real-transport calls is
      ALWAYS `"live_api"` (never mislabeled as `"offline_fixture"`).
    """
    mock_only = is_mock_http_client(http_client)
    if not mock_only and not allow_live:
        if http_client is not None:
            raise LiveCallBlockedError(
                f"Live API call to {product_name} is BLOCKED: injected HTTP client does not use "
                "httpx.MockTransport and allow_live=False. Real transports cannot bypass the live gate."
            )
        raise LiveCallBlockedError(
            f"Live API call to {product_name} is BLOCKED by Day 2 no-spend policy. "
            "Use offline fixtures or pass allow_live=True only after owner approval."
        )
    if not mock_only and os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "").strip() == "1":
        raise LiveCallBlockedError(
            f"Live API call to {product_name} is BLOCKED by CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1."
        )
    if not api_key:
        raise SarvamAuthError(
            f"SARVAM_API_KEY is missing or empty for {product_name}. Zero calls sent."
        )
    return "offline_fixture" if mock_only else "live_api"


def parse_error_response(response: httpx.Response) -> tuple[str | None, str | None, str | None, str]:
    """Parse both V2ErrorObject (`error.{code,message}`) and DocAI RFC-7807 errors."""
    try:
        body = response.json()
    except ValueError:
        snippet = response.text.strip()[:240]
        return None, None, None, snippet or f"HTTP {response.status_code}"

    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return (
                err.get("code") if isinstance(err.get("code"), str) else None,
                err.get("request_id") if isinstance(err.get("request_id"), str) else None,
                err.get("param") if isinstance(err.get("param"), str) else None,
                str(err.get("message") or f"HTTP {response.status_code}"),
            )
        # Document AI RFC-7807 / flat error format
        code = body.get("code") if isinstance(body.get("code"), str) else None
        req_id = body.get("request_id") if isinstance(body.get("request_id"), str) else None
        msg = body.get("detail") or body.get("message") or body.get("title") or f"HTTP {response.status_code}"
        return code, req_id, None, str(msg)
    return None, None, None, f"HTTP {response.status_code}"


def raise_for_sarvam_status(
    response: httpx.Response,
    *,
    product_name: str,
    api_key: str | None,
    accepted_statuses: tuple[int, ...] = (200,),
) -> None:
    if response.status_code in accepted_statuses:
        return
    if 300 <= response.status_code < 400:
        raise SarvamSecurityError(
            scrub_secret(
                f"{product_name} HTTP {response.status_code}: "
                "Redirect responses are forbidden for credential-bearing requests.",
                api_key,
            )
        )
    code, req_id, param, msg = parse_error_response(response)
    safe_code = scrub_secret(code, api_key) if code is not None else None
    safe_req_id = scrub_secret(req_id, api_key) if req_id is not None else None
    safe_param = scrub_secret(param, api_key) if param is not None else None
    safe = scrub_secret(
        f"{product_name} HTTP {response.status_code} ({safe_code or 'error'}): {msg}",
        api_key,
    )
    if response.status_code == 402:
        raise SarvamQuotaError(safe)
    if response.status_code in (401, 403):
        raise SarvamAuthError(safe)
    raise SarvamAPIError(
        safe,
        status_code=response.status_code,
        code=safe_code,
        request_id=safe_req_id,
        param=safe_param,
    )


@dataclass(frozen=True)
class ProductStatus:
    """Separates offline adapter readiness from actual live verification status."""

    product_id: str
    display_name: str
    role: str
    endpoint: str
    model_id: str
    auth_error_statuses: str
    pricing_summary: str
    supported_languages: str
    adapter_status: Literal[
        "OFFLINE_ADAPTER_VERIFIED",
        "OFFLINE_ADAPTER_ONLY",
        "NOT_IMPLEMENTED",
        "DESIGNED",
        "PLANNED",
    ]
    live_verification_status: Literal[
        "LIVE_SMOKE_VERIFIED",
        "LIVE_SINGLE_CALL_VERIFIED",
        "LIVE_PENDING_APPROVAL",
        "APPROVAL_PENDING",
        "NOT_STARTED",
    ]
    live_calls_executed: int
    eligibility_note: str
    docs_url: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id,
            "display_name": self.display_name,
            "role": self.role,
            "endpoint": self.endpoint,
            "model_id": self.model_id,
            "auth_error_statuses": self.auth_error_statuses,
            "pricing_summary": self.pricing_summary,
            "supported_languages": self.supported_languages,
            "adapter_status": self.adapter_status,
            "live_verification_status": self.live_verification_status,
            "live_calls_executed": self.live_calls_executed,
            "eligibility_note": self.eligibility_note,
            "docs_url": self.docs_url,
        }
