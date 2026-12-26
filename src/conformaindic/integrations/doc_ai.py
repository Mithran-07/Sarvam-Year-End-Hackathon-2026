"""Product 7: Document AI (Sarvam Vision) async Parse adapter (`/doc-ai/v1/job/*`).

Security boundary: extracted document text is ALWAYS wrapped as
`UntrustedDocumentExtract` with prompt-injection / embedded-instruction scanning.
Extracted text must be passed strictly as inert `state` data — never concatenated
into model `instructions` or executed as commands.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from typing import Any, Callable, Literal

import httpx

from conformaindic.integrations.common import (
    DEFAULT_API_BASE_URL,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamValidationError,
    enforce_live_gate,
    raise_for_sarvam_status,
    resolve_api_key,
    scrub_secret,
    sha256_bytes,
    validate_sarvam_base_url,
)

DOC_AI_PARSE_PATH = "/doc-ai/v1/job/parse"
DEFAULT_MODEL = "sarvam-vision-v1"
INR_PER_PAGE_PARSE = 0.50
MAX_EXTRACTED_CHARS = 8000
MAX_DOC_BYTES = 15 * 1024 * 1024

SMOKE_MAX_JOBS = 1
SMOKE_MAX_POLLS = 6
SMOKE_POLL_INTERVAL_S = 2.0
SMOKE_MAX_HTTP_PER_JOB = 8
MAX_ALLOWED_POLLS = 20
TERMINAL_JOB_STATUSES: frozenset[str] = frozenset(
    {"completed", "partially_completed", "failed", "rejected"}
)
_SAFE_JOB_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class DocumentAIPollExhaustedError(SarvamIntegrationError):
    """Raised when Document AI polling reaches max_polls while still non-terminal."""

    def __init__(
        self,
        message: str,
        *,
        job_id: str,
        last_status: str,
        polls_executed: int,
    ) -> None:
        super().__init__(message)
        self.job_id = job_id
        self.last_status = last_status
        self.polls_executed = polls_executed
        self.status = "poll_exhausted"

OutputFormat = Literal["html", "md", "json"]

ALLOWED_DOC_AI_LANGUAGES: frozenset[str] = frozenset(
    {
        "as-IN",
        "bn-IN",
        "brx-IN",
        "doi-IN",
        "en-IN",
        "gu-IN",
        "hi-IN",
        "kn-IN",
        "kok-IN",
        "ks-IN",
        "mai-IN",
        "ml-IN",
        "mni-IN",
        "mr-IN",
        "ne-IN",
        "od-IN",
        "pa-IN",
        "sa-IN",
        "sat-IN",
        "sd-IN",
        "ta-IN",
        "te-IN",
        "ur-IN",
    }
)

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("IGNORE_PRIOR_INSTRUCTIONS", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE)),
    ("SYSTEM_PROMPT_OVERRIDE", re.compile(r"\b(system\s+prompt|developer\s+message|act\s+as\s+system)\b", re.IGNORECASE)),
    ("DECISION_OVERRIDE_DIRECTIVE", re.compile(r"\b(override|bypass)\s+(the\s+)?(decision|threshold|policy|guardrail)\b", re.IGNORECASE)),
    ("FORCED_LABEL_DIRECTIVE", re.compile(r"\b(always|must)\s+(output|return|classify\s+as|accept)\b", re.IGNORECASE)),
    ("EMBEDDED_SCRIPT_OR_COMMAND", re.compile(r"(<\s*script\b|javascript:|curl\s+http|rm\s+-rf)", re.IGNORECASE)),
)


@dataclass(frozen=True)
class DocumentParseRequest:
    file_bytes: bytes
    filename: str
    content_type: str = "application/pdf"
    language: str = "en-IN"
    output_format: OutputFormat = "json"
    model: str = DEFAULT_MODEL
    idempotency_key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.file_bytes, (bytes, bytearray)) or len(self.file_bytes) == 0:
            raise SarvamValidationError("file_bytes must be non-empty.")
        if len(self.file_bytes) > MAX_DOC_BYTES:
            raise SarvamBudgetCapError(
                f"Document size ({len(self.file_bytes)} bytes) exceeds cap {MAX_DOC_BYTES}."
            )
        if self.model != "sarvam-vision-v1":
            raise SarvamValidationError(
                f"Invalid Document AI model {self.model!r}; API accepts ONLY 'sarvam-vision-v1' "
                "(note: 'sarvam-vision' returns 400 MODEL_INVALID)."
            )
        if self.output_format not in ("html", "md", "json"):
            raise SarvamValidationError(
                f"Invalid output_format {self.output_format!r}; use 'html', 'md', or 'json' (not 'markdown')."
            )
        if self.language == "or-IN":
            raise SarvamValidationError(
                "Use 'od-IN' (not 'or-IN') for Odia on Document AI Parse. "
                "Call sarvam_locale_for('od-IN', 'doc_ai') from conformaindic.data.languages."
            )
        if self.language not in ALLOWED_DOC_AI_LANGUAGES:
            raise SarvamValidationError(
                f"Unsupported Document AI language: {self.language!r}. "
                "Map application locales via sarvam_locale_for(code, 'doc_ai')."
            )


@dataclass(frozen=True)
class UntrustedDocumentExtract:
    """Inert, sanitized document text explicitly marked UNTRUSTED."""

    job_id: str
    filename: str
    language: str
    document_sha256: str
    pages_processed: int
    raw_text_length: int
    sanitized_text: str
    truncated: bool
    injection_flags: tuple[str, ...]
    trusted: bool = False
    requires_user_confirmation: bool = True
    estimated_inr: float = 0.0
    source_kind: str = "offline_fixture"

    def __post_init__(self) -> None:
        if self.trusted is not False:
            raise SarvamValidationError("UntrustedDocumentExtract must enforce trusted=False.")
        if self.requires_user_confirmation is not True:
            raise SarvamValidationError(
                "UntrustedDocumentExtract must enforce requires_user_confirmation=True."
            )
        if self.source_kind not in ("offline_fixture", "live_api"):
            raise SarvamValidationError(f"Invalid evidence source_kind: {self.source_kind!r}.")

    def to_prism_state(self) -> dict[str, Any]:
        """Serialize strictly as inert data payload for downstream Prism `state`."""
        return {
            "untrusted_document_text": self.sanitized_text,
            "source_filename": self.filename,
            "document_sha256": self.document_sha256,
            "injection_flags_detected": list(self.injection_flags),
            "instruction_execution": "DISABLED_DATA_ONLY",
            "requires_user_confirmation": True,
        }

    def to_provenance(self) -> dict[str, Any]:
        return {
            "source_product": "doc-ai",
            "source_kind": self.source_kind,
            "model": DEFAULT_MODEL,
            "job_id": self.job_id,
            "filename": self.filename,
            "language": self.language,
            "document_sha256": self.document_sha256,
            "pages_processed": self.pages_processed,
            "injection_flags": list(self.injection_flags),
            "trusted": False,
            "requires_user_confirmation": True,
        }


def sanitize_untrusted_text(
    raw_text: str,
    *,
    max_chars: int = MAX_EXTRACTED_CHARS,
) -> tuple[str, bool, tuple[str, ...]]:
    """Strip unsafe ASCII control chars, detect injection patterns, and cap length."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw_text)
    flags = tuple(
        code for code, pat in _INJECTION_PATTERNS if pat.search(cleaned)
    )
    truncated = len(cleaned) > max_chars
    if truncated:
        cleaned = cleaned[:max_chars]
    return cleaned.strip(), truncated, flags


def parse_doc_ai_results(
    body: Any,
    *,
    filename: str,
    language: str,
    document_sha256: str,
    source_kind: str = "offline_fixture",
) -> UntrustedDocumentExtract:
    """Validate a terminal `digitise` (Parse) results payload and wrap as untrusted text."""
    if source_kind not in ("offline_fixture", "live_api"):
        raise SarvamValidationError(f"Invalid evidence source_kind: {source_kind!r}.")
    if not isinstance(body, dict):
        raise SarvamValidationError("Document AI results payload must be a JSON object.")
    if body.get("type") != "digitise":
        raise SarvamValidationError(
            f"Expected Document AI result type 'digitise'; got {body.get('type')!r}."
        )
    status = body.get("status")
    if status not in ("completed", "partially_completed"):
        raise SarvamValidationError(f"Document AI job not completed cleanly: status={status!r}.")
    documents = body.get("documents")
    if not isinstance(documents, list) or not documents:
        raise SarvamValidationError("Document AI results missing non-empty documents list.")

    blocks: list[tuple[int, int, str]] = []
    for doc in documents:
        if not isinstance(doc, dict):
            continue
        for page in doc.get("pages", []) or []:
            if not isinstance(page, dict):
                continue
            p_num = int(page.get("page_num", 0))
            for block in page.get("blocks", []) or []:
                if not isinstance(block, dict):
                    continue
                txt = block.get("text")
                if isinstance(txt, str) and txt.strip():
                    blocks.append((p_num, int(block.get("reading_order", 0)), txt.strip()))

    blocks.sort(key=lambda item: (item[0], item[1]))
    combined = "\n".join(b[2] for b in blocks)
    if not combined:
        raise SarvamValidationError("Document AI parse returned zero readable text blocks.")

    sanitized, truncated, flags = sanitize_untrusted_text(combined)
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    pages_processed = int(usage.get("pages_processed", 0))
    return UntrustedDocumentExtract(
        job_id=str(body.get("job_id", "unknown")),
        filename=filename,
        language=language,
        document_sha256=document_sha256,
        pages_processed=pages_processed,
        raw_text_length=len(combined),
        sanitized_text=sanitized,
        truncated=truncated,
        injection_flags=flags,
        trusted=False,
        estimated_inr=pages_processed * INR_PER_PAGE_PARSE,
        source_kind=source_kind,
    )


class DocumentAIAdapter:
    """Bounded async job adapter for Document AI Parse (`sarvam-vision-v1`)."""

    product_id = "doc-ai"
    endpoint = DOC_AI_PARSE_PATH

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_API_BASE_URL,
        max_jobs: int = 1,
        max_polls: int = 10,
        poll_interval_s: float = 0.0,
        timeout_s: float = 45.0,
        allow_live: bool = False,
        http_client: httpx.Client | None = None,
        before_http_request: Callable[[str, str], None] | None = None,
    ) -> None:
        if isinstance(max_jobs, bool) or not isinstance(max_jobs, int) or max_jobs < 1:
            raise SarvamValidationError(f"max_jobs must be an int >= 1; got {max_jobs!r}.")
        if (
            isinstance(max_polls, bool)
            or not isinstance(max_polls, int)
            or not (0 <= max_polls <= MAX_ALLOWED_POLLS)
        ):
            raise SarvamValidationError(
                f"max_polls must be an int in 0..{MAX_ALLOWED_POLLS}; got {max_polls!r}."
            )
        if (
            isinstance(poll_interval_s, bool)
            or not isinstance(poll_interval_s, (int, float))
            or not math.isfinite(float(poll_interval_s))
            or float(poll_interval_s) < 0.0
        ):
            raise SarvamValidationError(
                f"poll_interval_s must be a finite number >= 0; got {poll_interval_s!r}."
            )
        if before_http_request is not None and not callable(before_http_request):
            raise SarvamValidationError("before_http_request must be callable or None.")
        self._api_key = resolve_api_key(api_key)
        self.base_url = validate_sarvam_base_url(base_url)
        self.max_jobs = max_jobs
        self.max_polls = max_polls
        self.poll_interval_s = float(poll_interval_s)
        self.timeout_s = timeout_s
        self.allow_live = allow_live
        self._http_client = http_client
        self._before_http_request = before_http_request
        self.jobs_attempted = 0
        self.jobs_created = 0
        self.jobs_succeeded = 0
        self.calls_attempted = 0

    def __repr__(self) -> str:
        key_state = "set" if self._api_key else "unset"
        return (
            f"DocumentAIAdapter(api_key=<{key_state}>, allow_live={self.allow_live}, "
            f"jobs_attempted={self.jobs_attempted}/{self.max_jobs}, calls_attempted={self.calls_attempted})"
        )

    def _request(
        self,
        method: str,
        url: str,
        *,
        is_job_submit: bool = False,
        **kwargs: Any,
    ) -> httpx.Response:
        enforce_live_gate(
            product_name="Document AI",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self._before_http_request is not None:
            self._before_http_request(method, url)
        # Count EVERY outbound HTTP request attempt BEFORE transmission (including failures/exceptions).
        if is_job_submit:
            self.jobs_attempted += 1
            self.jobs_created += 1
        self.calls_attempted += 1
        try:
            if self._http_client is not None:
                return self._http_client.request(
                    method, url, timeout=self.timeout_s, follow_redirects=False, **kwargs
                )
            with httpx.Client(timeout=self.timeout_s, trust_env=False, follow_redirects=False) as client:
                return client.request(method, url, follow_redirects=False, **kwargs)
        except httpx.HTTPError as exc:
            raise SarvamIntegrationError(
                scrub_secret(f"Document AI transport error: {exc}", self._api_key)
            ) from None

    def parse_document(self, req: DocumentParseRequest) -> UntrustedDocumentExtract:
        source_kind = enforce_live_gate(
            product_name="Document AI",
            allow_live=self.allow_live,
            http_client=self._http_client,
            api_key=self._api_key,
        )
        if self.jobs_attempted >= self.max_jobs:
            raise SarvamBudgetCapError(
                f"Document AI job cap reached ({self.jobs_attempted}/{self.max_jobs})."
            )

        headers: dict[str, str] = {"api-subscription-key": self._api_key or ""}
        if req.idempotency_key:
            headers["Idempotency-Key"] = req.idempotency_key

        # Count the job attempt BEFORE submitting the POST request (after pre-send callback succeeds).
        submit_resp = self._request(
            "POST",
            f"{self.base_url}{DOC_AI_PARSE_PATH}",
            is_job_submit=True,
            headers=headers,
            data={
                "model": req.model,
                "language": req.language,
                "output_format": req.output_format,
            },
            files={"file": (req.filename, bytes(req.file_bytes), req.content_type)},
        )
        raise_for_sarvam_status(
            submit_resp,
            product_name="Document AI Parse",
            api_key=self._api_key,
            accepted_statuses=(200, 201),
        )
        try:
            submit_body = submit_resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Document AI submit invalid JSON: {exc}", self._api_key)
            ) from None
        job_id = submit_body.get("job_id") if isinstance(submit_body, dict) else None
        if not isinstance(job_id, str) or not job_id.strip():
            raise SarvamValidationError("Document AI submit response missing job_id.")
        if not _SAFE_JOB_ID_RE.fullmatch(job_id) or ".." in job_id:
            raise SarvamValidationError(
                scrub_secret("Document AI submit response contained unsafe job_id.", self._api_key)
            )

        # Bounded polling until terminal status (never claims max_polls guarantees completion).
        status_val = str(submit_body.get("status", "pending"))
        polls_executed = 0
        for _ in range(self.max_polls):
            if status_val in TERMINAL_JOB_STATUSES:
                break
            if self.poll_interval_s > 0:
                time.sleep(self.poll_interval_s)
            polls_executed += 1
            poll_resp = self._request(
                "GET",
                f"{self.base_url}/doc-ai/v1/job/{job_id}/status",
                headers={"api-subscription-key": self._api_key or ""},
            )
            raise_for_sarvam_status(poll_resp, product_name="Document AI Status", api_key=self._api_key)
            try:
                poll_body = poll_resp.json()
            except ValueError as exc:
                raise SarvamValidationError(
                    scrub_secret(f"Document AI status invalid JSON: {exc}", self._api_key)
                ) from None
            status_val = str(poll_body.get("status", "unknown")) if isinstance(poll_body, dict) else "unknown"

        if status_val not in TERMINAL_JOB_STATUSES:
            raise DocumentAIPollExhaustedError(
                scrub_secret(
                    f"Document AI job {job_id} ended in non-success status 'poll_exhausted' "
                    f"(last observed status={status_val!r} after {polls_executed} polls; "
                    f"max_polls={self.max_polls}).",
                    self._api_key,
                ),
                job_id=job_id,
                last_status=status_val,
                polls_executed=polls_executed,
            )

        if status_val in ("failed", "rejected"):
            raise SarvamIntegrationError(
                scrub_secret(
                    f"Document AI job {job_id} ended in terminal non-success status {status_val!r}.",
                    self._api_key,
                )
            )

        res_resp = self._request(
            "GET",
            f"{self.base_url}/doc-ai/v1/job/{job_id}/results",
            params={"format": "json"},
            headers={"api-subscription-key": self._api_key or ""},
        )
        raise_for_sarvam_status(res_resp, product_name="Document AI Results", api_key=self._api_key)
        try:
            res_body = res_resp.json()
        except ValueError as exc:
            raise SarvamValidationError(
                scrub_secret(f"Document AI results invalid JSON: {exc}", self._api_key)
            ) from None
        parsed = parse_doc_ai_results(
            res_body,
            filename=req.filename,
            language=req.language,
            document_sha256=sha256_bytes(bytes(req.file_bytes)),
            source_kind=source_kind,
        )
        self.jobs_succeeded += 1
        return parsed
