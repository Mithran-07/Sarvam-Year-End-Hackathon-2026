#!/usr/bin/env python3
"""Separate exploratory smoke runner for ConformaIndic (CP17-R4).

Executes ONLY one explicitly selected exploratory phase per invocation:
  - `phase2-6products`: max 6 jobs, max 13 HTTP requests, proposed 3.00 credit cap
  - `phase3-10lang-exploratory`: max 14 jobs, max 21 HTTP requests, proposed 2.00 credit cap

Hard separation guarantees:
- Uses `PersistentExploratoryLedger` (`results/exploratory_smoke_budget_ledger.json`)
  and `results/exploratory_smoke_attempts.jsonl`. NEVER touches
  `results/pilot_budget_ledger.json` or `results/pilot_attempts.jsonl`.
- Acquires shared `AccountExecutionLock` across all non-dry-run executions so
  `src/pilot.py` and `src/exploratory_smoke.py` cannot execute concurrently locally.
- Reserves EVERY outbound HTTP request pre-send in the persistent ledger — including
  Document AI job create, EVERY status poll, and results fetch — with crash-safe
  `in_flight` state. Interrupted ambiguous requests remain CONSUMED and are NEVER
  auto-replayed on resume.
- Zero retries; fail-closed on any HTTP/auth/quota/validation/polling/redirect error.
- NO INR-vs-credit comparison or floor check. `estimated_inr_excl_gst` and observed
  2dp `credits_consumed` are tracked strictly separately.
- Strictly zero scientific benchmark contamination; never changes empirical
  certification status or `APPROVED_PLAN_SHA256`.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import os
import re
import struct
import sys
import time
import urllib.parse
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Mapping

import httpx

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from conformaindic.data.taxonomy import (
    MASSIVE_60_INTENT_CRITERIA,
    TAXONOMY_ID_INTENTS_60,
    get_taxonomy_sha256,
)
from conformaindic.execution_lock import (
    ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
    DEFAULT_ACCOUNT_LOCK_PATH,
    AccountExecutionLock,
    AccountExecutionLockError,
)
from conformaindic.exploratory_ledger import (
    ALL_PHASE_CEILINGS,
    ALL_VALID_PHASES,
    DEFAULT_EXPLORATORY_LEDGER_PATH,
    DEFAULT_EXPLORATORY_LOG_PATH,
    DEFAULT_RETEST_105B_LEDGER_PATH,
    DEFAULT_RETEST_105B_LOG_PATH,
    DEFAULT_RETEST_105B_V2_LEDGER_PATH,
    DEFAULT_RETEST_105B_V2_LOG_PATH,
    DETECTION_ONLY_BUDGET_DISCLAIMER,
    LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE,
    PHASE_2_105B_RETEST_NAME,
    PHASE_2_105B_RETEST_V2_NAME,
    PHASE_2_NAME,
    PHASE_3_NAME,
    PHASE_CEILINGS,
    VALID_PHASES,
    ExploratoryAmbiguousReplayError,
    ExploratoryBudgetCapError,
    ExploratoryCheckpointRequiredError,
    ExploratoryLedgerError,
    PersistentExploratoryLedger,
    validate_balance_2dp,
)
from conformaindic.governance.contracts import (
    DecisionOutcome,
    DecisionResult,
    ExecutionAuthorization,
    LanguagePolicyContract,
    StatisticalDecisionContract,
)
from conformaindic.integrations.bulbul import ApprovedSpeechScript, BulbulTTSAdapter
from conformaindic.integrations.common import (
    SarvamAPIError,
    SarvamAuthError,
    SarvamBudgetCapError,
    SarvamIntegrationError,
    SarvamQuotaError,
    SarvamValidationError,
    is_mock_http_client,
)
from conformaindic.integrations.dictate import DictateAdapter, DictateRequest
from conformaindic.integrations.doc_ai import (
    DocumentAIAdapter,
    DocumentAIPollExhaustedError,
    DocumentParseRequest,
)
from conformaindic.integrations.fixtures import (
    FIXTURE_UTTERANCES_11_LANGS,
    build_minimal_wav_base64,
)
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.integrations.saaras import (
    INR_PER_MINUTE_PAYG as SAARAS_INR_PER_MINUTE_PAYG,
    SaarasSTTAdapter,
    TranscriptionRequest,
)
from conformaindic.integrations.sarvam_105b import ExplanationRequest, Sarvam105BAdapter
from conformaindic.integrations.translate import TranslateAdapter, TranslationRequest
from conformaindic.prism_client import (
    PRISM_INR_PER_1M_INPUT_TOKENS,
    BudgetCapError,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismLiveBlockedError,
    PrismQuotaError,
    scrub_secret_value,
)
from conformaindic.validation import PrismValidationError

_REPO_ROOT = _SRC_DIR.parent
DEFAULT_REPORT_PATH = _REPO_ROOT / "results" / "exploratory_smoke_report.json"
DEFAULT_RETEST_105B_REPORT_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_report.json"
DEFAULT_RETEST_105B_V2_REPORT_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_v2_report.json"

MAX_FIXTURE_BYTES = 1_048_576  # 1 MiB
MAX_WAV_DURATION_S = 10.0
MIN_WAV_RMS_NORMALIZED = 0.002
DOC_AI_SMOKE_MAX_POLLS = 6
DOC_AI_SMOKE_POLL_INTERVAL_S = 2.0

BLOCKED_SPEECH_STATUS = "BLOCKED_PENDING_OWNER_SPEECH_FIXTURES"
BLOCKED_PDF_STATUS = "BLOCKED_MISSING_PDF_FIXTURE"
SUSPENDED_PHASE3_STATUS = "SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25"
SUSPENDED_OPTIONAL_PHASE3_JOB_IDS: frozenset[str] = frozenset(
    {
        "p3-dictate-bn",
        "p3-translate-bn",
        "p3-saaras-od",
        "p3-bulbul-od",
        "p3-translate-od",
        "p3-doc-ai-od",
        "p3-dictate-or",
    }
)

_KNOWN_CHIME_SHA256 = hashlib.sha256(base64.b64decode(build_minimal_wav_base64())).hexdigest()

_PDF_PAGE_OBJ_RE = re.compile(rb"/Type\s*/Page(?![sA-Za-z])")
_PDF_PAGES_COUNT_RE = re.compile(rb"/Type\s*/Pages\b[^>>]{0,256}?/Count\s+(\d+)", re.DOTALL)


@dataclass(frozen=True)
class ExploratoryJobSpec:
    """Explicit specification for one exploratory smoke job."""

    job_id: str
    phase: str
    product_id: str
    language: str
    endpoint: str
    max_http_requests: int
    fixture_kind: str | None = None  # None | "audio_kn" | "audio_or" | "audio_bn" | "pdf_en"
    target_language: str | None = None
    sample_text: str = ""
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "phase": self.phase,
            "product_id": self.product_id,
            "language": self.language,
            "target_language": self.target_language,
            "endpoint": self.endpoint,
            "max_http_requests": self.max_http_requests,
            "fixture_kind": self.fixture_kind,
            "note": self.note,
        }


def _build_phase_jobs() -> dict[str, tuple[ExploratoryJobSpec, ...]]:
    p2: tuple[ExploratoryJobSpec, ...] = (
        ExploratoryJobSpec(
            job_id="p2-sarvam-105b",
            phase=PHASE_2_NAME,
            product_id="sarvam-105b",
            language="en-IN",
            endpoint="/v2/chat/completions",
            max_http_requests=1,
            # Self-authored fixture aligned with `_build_exploratory_contract_and_decision` (alarm_set / calendar_set).
            sample_text="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
            note="Advisory explanation smoke check referencing exploratory non-certified REVIEW contract (alarm/calendar fixture).",
        ),
        ExploratoryJobSpec(
            job_id="p2-saaras-kn",
            phase=PHASE_2_NAME,
            product_id="saaras",
            language="kn-IN",
            endpoint="/speech-to-text",
            max_http_requests=1,
            fixture_kind="audio_kn",
            note="Saaras v4 REST STT Kannada smoke check (requires owner speech WAV <= 10s).",
        ),
        ExploratoryJobSpec(
            job_id="p2-bulbul-kn",
            phase=PHASE_2_NAME,
            product_id="bulbul",
            language="kn-IN",
            endpoint="/text-to-speech",
            max_http_requests=1,
            note="Bulbul v4 Flash Kannada TTS smoke check (non-publication rule applies).",
        ),
        ExploratoryJobSpec(
            job_id="p2-mayura-hi-en",
            phase=PHASE_2_NAME,
            product_id="translate",
            language="hi-IN",
            target_language="en-IN",
            endpoint="/translate",
            max_http_requests=1,
            sample_text=FIXTURE_UTTERANCES_11_LANGS["hi-IN"]["native"],
            note="Mayura v1 Hindi->English translation robustness path smoke check.",
        ),
        ExploratoryJobSpec(
            job_id="p2-doc-ai-en",
            phase=PHASE_2_NAME,
            product_id="doc-ai",
            language="en-IN",
            endpoint="/doc-ai/v1/job/parse",
            max_http_requests=8,  # 1 submit + 6 polls + 1 results
            fixture_kind="pdf_en",
            note="Document AI Parse en-IN (sarvam-vision-v1, max_polls=6, poll_interval_s=2.0; 8-day retention).",
        ),
        ExploratoryJobSpec(
            job_id="p2-dictate-or",
            phase=PHASE_2_NAME,
            product_id="dictate",
            language="or-IN",
            endpoint="/v2/dictate",
            max_http_requests=1,
            fixture_kind="audio_or",
            note="Dictate REST clip Odia smoke check using or-IN (requires owner speech WAV <= 10s).",
        ),
    )

    indic_prism_langs = (
        ("te", "te-IN"),
        ("ml", "ml-IN"),
        ("bn", "bn-IN"),
        ("mr", "mr-IN"),
        ("gu", "gu-IN"),
        ("pa", "pa-IN"),
        ("od", "od-IN"),
    )
    p3_list: list[ExploratoryJobSpec] = [
        ExploratoryJobSpec(
            job_id=f"p3-prism-{short}",
            phase=PHASE_3_NAME,
            product_id="sarvam-prism",
            language=lang,
            endpoint="/v2/systemone",
            max_http_requests=1,
            sample_text=FIXTURE_UTTERANCES_11_LANGS[lang]["native"],
            note=f"Exploratory Prism smoke check for {lang} (non-certified, benchmark-excluded).",
        )
        for short, lang in indic_prism_langs
    ]
    p3_list.extend(
        [
            # 2 bn-IN split checks
            ExploratoryJobSpec(
                job_id="p3-dictate-bn",
                phase=PHASE_3_NAME,
                product_id="dictate",
                language="bn-IN",
                endpoint="/v2/dictate",
                max_http_requests=1,
                fixture_kind="audio_bn",
                note="Bengali bn-IN Dictate split check (requires owner speech WAV <= 10s).",
            ),
            ExploratoryJobSpec(
                job_id="p3-translate-bn",
                phase=PHASE_3_NAME,
                product_id="translate",
                language="bn-IN",
                target_language="en-IN",
                endpoint="/translate",
                max_http_requests=1,
                sample_text=FIXTURE_UTTERANCES_11_LANGS["bn-IN"]["native"],
                note="Bengali bn-IN->en-IN Mayura split check (MASSIVE uses bn-BD).",
            ),
            # 5 od-IN / or-IN split checks
            ExploratoryJobSpec(
                job_id="p3-saaras-od",
                phase=PHASE_3_NAME,
                product_id="saaras",
                language="od-IN",
                endpoint="/speech-to-text",
                max_http_requests=1,
                fixture_kind="audio_or",
                note="Odia od-IN Saaras REST split check (requires owner speech WAV <= 10s).",
            ),
            ExploratoryJobSpec(
                job_id="p3-bulbul-od",
                phase=PHASE_3_NAME,
                product_id="bulbul",
                language="od-IN",
                endpoint="/text-to-speech",
                max_http_requests=1,
                note="Odia od-IN Bulbul v4 Flash split check (non-publication rule applies).",
            ),
            ExploratoryJobSpec(
                job_id="p3-translate-od",
                phase=PHASE_3_NAME,
                product_id="translate",
                language="od-IN",
                target_language="en-IN",
                endpoint="/translate",
                max_http_requests=1,
                sample_text=FIXTURE_UTTERANCES_11_LANGS["od-IN"]["native"],
                note="Odia od-IN->en-IN Mayura split check.",
            ),
            ExploratoryJobSpec(
                job_id="p3-doc-ai-od",
                phase=PHASE_3_NAME,
                product_id="doc-ai",
                language="od-IN",
                endpoint="/doc-ai/v1/job/parse",
                max_http_requests=8,  # 1 submit + 6 polls + 1 results
                fixture_kind="pdf_en",
                note="Odia od-IN Document AI Parse split check (max_polls=6, poll_interval_s=2.0).",
            ),
            ExploratoryJobSpec(
                job_id="p3-dictate-or",
                phase=PHASE_3_NAME,
                product_id="dictate",
                language="or-IN",
                endpoint="/v2/dictate",
                max_http_requests=1,
                fixture_kind="audio_or",
                note="Odia or-IN Dictate split check (Dictate requires or-IN, NOT od-IN).",
            ),
        ]
    )
    p2_retest: tuple[ExploratoryJobSpec, ...] = (
        ExploratoryJobSpec(
            job_id="p2-sarvam-105b-retest-v1",
            phase=PHASE_2_105B_RETEST_NAME,
            product_id="sarvam-105b",
            language="en-IN",
            endpoint="/v2/chat/completions",
            max_http_requests=1,
            sample_text="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
            note=(
                "Separately authorized single-call Sarvam 105B re-test "
                "(reasoning_effort='none', max_tokens=512, 0 retries, 0.50 detection-only credit cap)."
            ),
        ),
    )
    p2_retest_v2: tuple[ExploratoryJobSpec, ...] = (
        ExploratoryJobSpec(
            job_id="p2-sarvam-105b-retest-v2",
            phase=PHASE_2_105B_RETEST_V2_NAME,
            product_id="sarvam-105b",
            language="en-IN",
            endpoint="/v2/chat/completions",
            max_http_requests=1,
            sample_text="Set an alarm for 7 AM tomorrow morning and remind me about my meeting",
            note=(
                "Final isolated single-call Sarvam 105B re-test v2 with corrected system prompt "
                "(reasoning_effort='none', max_tokens=512, 0 retries, 0.50 detection-only credit cap)."
            ),
        ),
    )
    return {
        PHASE_2_NAME: tuple(p2),
        PHASE_3_NAME: tuple(p3_list),
        PHASE_2_105B_RETEST_NAME: p2_retest,
        PHASE_2_105B_RETEST_V2_NAME: p2_retest_v2,
    }


PHASE_JOBS: dict[str, tuple[ExploratoryJobSpec, ...]] = _build_phase_jobs()

# Verify job totals match hard ledger ceilings at import time.
for _ph_name, _ph_ceiling in ALL_PHASE_CEILINGS.items():
    assert len(PHASE_JOBS[_ph_name]) == _ph_ceiling.max_jobs
    assert sum(j.max_http_requests for j in PHASE_JOBS[_ph_name]) == _ph_ceiling.max_http_requests


def _build_exploratory_contract_and_decision(language_code: str) -> tuple[StatisticalDecisionContract, DecisionResult]:
    """Build a strictly non-certified exploratory contract & REVIEW decision for 105B/Bulbul smoke."""
    taxonomy_sha = get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60)
    prompt_sha = hashlib.sha256(b"conformaindic-exploratory-smoke-prompt-v1").hexdigest()
    proto_sha = hashlib.sha256(b"conformaindic-exploratory-smoke-unapproved-v1").hexdigest()
    cal_sha = hashlib.sha256(b"conformaindic-exploratory-smoke-uncalibrated-v1").hexdigest()
    policy = LanguagePolicyContract(
        language=language_code,
        tier="exploratory_application",
        threshold=None,
        screening_status="NOT_CERTIFIED",
        screening_upper_bound=1.0,
        screening_delta=0.05,
        screening_accepted_count=0,
        screening_error_count=0,
        conformal_quantile=None,
        conformal_n_cal=0,
        conformal_sufficient=False,
        temperature=None,
        evidence_tag="EXPLORATORY_SMOKE_ONLY",
    )
    contract = StatisticalDecisionContract(
        contract_version="sdc-exploratory-smoke-v1",
        protocol_manifest_sha256=proto_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id=TAXONOMY_ID_INTENTS_60,
        taxonomy_sha256=taxonomy_sha,
        dataset_version="exploratory-smoke-dataset-v1",
        algorithm_version="conformaindic-smoke-v1",
        calibration_version="uncalibrated-exploratory-v1",
        calibration_sha256=cal_sha,
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc=None,
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies={language_code: policy},
    )
    decision = DecisionResult(
        outcome=DecisionOutcome.REVIEW,
        recommended_label="alarm_set",
        top_probability=0.55,
        rescaled_confidence=None,
        prediction_set=("alarm_set", "calendar_set"),
        prediction_set_size=2,
        conformal_calibrated=False,
        reason_codes=("EXPLORATORY_SMOKE_NOT_CERTIFIED",),
        evidence_references={"mode": "exploratory_smoke"},
        execution_authorization=ExecutionAuthorization(),
        is_certified_accept=False,
        disclaimer="Exploratory smoke payload only; NOT empirical certification.",
    )
    return contract, decision


def validate_wav_fixture(path: Path) -> tuple[bytes, dict[str, Any]]:
    """Validate an owner-provided WAV speech fixture (size <= 1MB, duration <= 10s, non-silent PCM)."""
    if not path.is_file():
        raise FileNotFoundError(f"WAV fixture not found: {path}")
    data = path.read_bytes()
    if len(data) == 0:
        raise ValueError(f"WAV fixture is empty (0 bytes): {path}")
    if len(data) > MAX_FIXTURE_BYTES:
        raise ValueError(
            f"WAV fixture size ({len(data)} bytes) exceeds {MAX_FIXTURE_BYTES} byte (1 MiB) cap: {path}"
        )
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError(f"Invalid WAV header (missing RIFF/WAVE magic): {path}")

    digest = hashlib.sha256(data).hexdigest()
    if digest == _KNOWN_CHIME_SHA256:
        raise ValueError(
            f"WAV fixture matches built-in synthetic chime placeholder SHA-256 ({digest[:12]}...): {path}. "
            "Provide a real spoken WAV clip."
        )

    try:
        with wave.open(io.BytesIO(data), "rb") as wf:
            n_channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            n_frames = wf.getnframes()
            comptype = wf.getcomptype()
            raw_frames = wf.readframes(n_frames)
    except (wave.Error, EOFError, ValueError) as exc:
        raise ValueError(f"Failed to parse WAV PCM structure for {path}: {exc}") from None

    if comptype != "NONE":
        raise ValueError(f"WAV fixture must be uncompressed PCM (NONE), got {comptype!r}: {path}")
    if n_channels < 1 or framerate <= 0 or n_frames <= 0:
        raise ValueError(f"Invalid WAV audio parameters in {path}.")
    if sampwidth not in (1, 2, 4):
        raise ValueError(f"Unsupported PCM sample width ({sampwidth} bytes) in {path}; expected 1, 2, or 4.")

    duration_s = n_frames / float(framerate)
    if not math.isfinite(duration_s) or duration_s <= 0.0:
        raise ValueError(f"Invalid WAV duration ({duration_s}) in {path}.")
    if duration_s > MAX_WAV_DURATION_S:
        raise ValueError(
            f"WAV duration ({duration_s:.2f}s) exceeds {MAX_WAV_DURATION_S:.1f}s smoke cap: {path}"
        )

    # Compute normalized PCM RMS to reject silent/near-silent placeholders.
    expected_bytes = n_frames * n_channels * sampwidth
    if len(raw_frames) < expected_bytes:
        raise ValueError(f"Truncated PCM frame data in WAV fixture: {path}")

    if sampwidth == 1:
        # 8-bit unsigned PCM centered at 128
        samples = [(b - 128) / 128.0 for b in raw_frames[:expected_bytes]]
    elif sampwidth == 2:
        count = expected_bytes // 2
        samples = [s / 32768.0 for s in struct.unpack(f"<{count}h", raw_frames[: count * 2])]
    else:
        count = expected_bytes // 4
        samples = [s / 2147483648.0 for s in struct.unpack(f"<{count}i", raw_frames[: count * 4])]

    if not samples:
        raise ValueError(f"WAV fixture contains zero PCM samples: {path}")
    rms = math.sqrt(math.fsum(s * s for s in samples) / len(samples))
    if rms < MIN_WAV_RMS_NORMALIZED:
        raise ValueError(
            f"WAV fixture appears silent/near-silent (normalized RMS={rms:.6f} < {MIN_WAV_RMS_NORMALIZED}): {path}"
        )

    meta = {
        "path": str(path),
        "filename": path.name,
        "sha256": digest,
        "size_bytes": len(data),
        "channels": n_channels,
        "sample_width_bytes": sampwidth,
        "sample_rate_hz": framerate,
        "duration_s": round(duration_s, 4),
        "rms_normalized": round(rms, 6),
    }
    return data, meta


def validate_pdf_fixture(path: Path) -> tuple[bytes, dict[str, Any]]:
    """Validate a 1-page PDF fixture (`%PDF-` magic, size <= 1 MiB, page count == 1)."""
    if not path.is_file():
        raise FileNotFoundError(f"PDF fixture not found: {path}")
    data = path.read_bytes()
    if len(data) == 0:
        raise ValueError(f"PDF fixture is empty (0 bytes): {path}")
    if len(data) > MAX_FIXTURE_BYTES:
        raise ValueError(
            f"PDF fixture size ({len(data)} bytes) exceeds {MAX_FIXTURE_BYTES} byte (1 MiB) cap: {path}"
        )
    if not data.startswith(b"%PDF-"):
        raise ValueError(f"Invalid PDF header (missing %PDF- magic): {path}")

    count_matches = [int(m.group(1)) for m in _PDF_PAGES_COUNT_RE.finditer(data)]
    page_obj_count = len(_PDF_PAGE_OBJ_RE.findall(data))
    if count_matches:
        page_count = max(count_matches)
    else:
        page_count = page_obj_count
    if page_count != 1 or page_obj_count > 1:
        raise ValueError(
            f"PDF fixture must have exactly 1 page (detected /Count={count_matches}, "
            f"/Type /Page objects={page_obj_count}): {path}"
        )

    meta = {
        "path": str(path),
        "filename": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": len(data),
        "page_count": 1,
    }
    return data, meta


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.tmp")
    encoded = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    try:
        with tmp_path.open("w", encoding="utf-8") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def _scrub(text: str | None, api_key: str | None) -> str | None:
    if text is None:
        return None
    return scrub_secret_value(text, api_key)


def _reraise_scrubbed(exc: BaseException, safe_err: str) -> None:
    """Re-raise an exception with a scrubbed message while preserving metadata/args."""
    rejected_usage = getattr(exc, "rejected_usage", None)
    status_code = getattr(exc, "status_code", None)
    if isinstance(exc, SarvamAPIError):
        raise SarvamAPIError(
            safe_err,
            status_code=exc.status_code,
            code=exc.code,
            request_id=exc.request_id,
            param=exc.param,
        ) from None
    if isinstance(exc, PrismAPIError):
        raise PrismAPIError(
            safe_err,
            status_code=exc.status_code,
            code=exc.code,
            request_id=exc.request_id,
            param=exc.param,
        ) from None
    if isinstance(exc, DocumentAIPollExhaustedError):
        raise DocumentAIPollExhaustedError(
            safe_err,
            job_id=exc.job_id,
            last_status=exc.last_status,
            polls_executed=exc.polls_executed,
        ) from None
    try:
        new_exc: BaseException = type(exc)(safe_err)
    except TypeError:
        new_exc = RuntimeError(f"{type(exc).__name__}: {safe_err}")
    if status_code is not None:
        try:
            new_exc.status_code = status_code  # type: ignore[attr-defined]
        except Exception:
            pass
    if rejected_usage is not None:
        try:
            new_exc.rejected_usage = rejected_usage  # type: ignore[attr-defined]
        except Exception:
            pass
    raise new_exc from None


def _is_ambiguous_transport_error(exc: BaseException) -> bool:
    """Return True if an exception indicates a possibly-sent request without definitive HTTP response."""
    if isinstance(exc, (httpx.HTTPError, TimeoutError, ConnectionError, OSError)):
        return True
    if isinstance(exc, (SarvamAPIError, SarvamAuthError, SarvamQuotaError, SarvamValidationError)):
        return False
    if isinstance(exc, DocumentAIPollExhaustedError):
        return False
    if isinstance(exc, (PrismAPIError, PrismAuthError, PrismQuotaError, PrismValidationError)):
        return False
    if isinstance(exc, (PrismLiveBlockedError, BudgetCapError, SarvamBudgetCapError, ExploratoryBudgetCapError)):
        return False
    if isinstance(exc, (SarvamIntegrationError, PrismClientError)):
        msg = str(exc).lower()
        return any(tok in msg for tok in ("transport error", "timeout", "timed out", "connection", "network"))
    return True


def _resolve_fixture_path(
    fixture_kind: str | None,
    *,
    audio_kn: Path | None,
    audio_or: Path | None,
    audio_bn: Path | None,
    pdf_en: Path | None,
) -> Path | None:
    mapping = {
        "audio_kn": audio_kn,
        "audio_or": audio_or,
        "audio_bn": audio_bn,
        "pdf_en": pdf_en,
    }
    if fixture_kind is None:
        return None
    return mapping.get(fixture_kind)


def _execute_single_job(
    job: ExploratoryJobSpec,
    *,
    phase: str,
    ledger: PersistentExploratoryLedger,
    api_key: str | None,
    allow_live: bool,
    http_client: httpx.Client | None,
    fixture_bytes: bytes | None,
    fixture_filename: str | None,
    doc_ai_poll_interval_s: float,
    attempts_out: list[str] | None = None,
) -> tuple[dict[str, Any], int, Decimal | None]:
    """Execute exactly ONE job with complete pre-send HTTP reservation and zero retries.

    Returns `(sanitized_job_receipt, http_requests_reserved, estimated_inr_excl_gst)`.
    """
    attempts_for_job: list[str] = attempts_out if attempts_out is not None else []
    source_kind = "offline_fixture" if is_mock_http_client(http_client) else "live_api"
    est_inr: Decimal | None = Decimal("0.000000")

    def _reserve(method: str, endpoint: str) -> str:
        aid = ledger.reserve_http_request(phase, job.job_id, method=method, endpoint=endpoint)
        attempts_for_job.append(aid)
        return aid

    if job.product_id == "doc-ai":
        if fixture_bytes is None or fixture_filename is None:
            raise ValueError(f"Missing PDF fixture bytes for {job.job_id}.")

        def _before_docai_http(method: str, url: str) -> None:
            # Previous request clearly got a definitive response if DocumentAIAdapter moved forward.
            if attempts_for_job:
                ledger.finalize_http_request(
                    phase,
                    attempts_for_job[-1],
                    outcome="http_response_received",
                )
            parsed = urllib.parse.urlsplit(url)
            endpoint = parsed.path or url
            _reserve(method, endpoint)

        adapter = DocumentAIAdapter(
            api_key=api_key,
            max_jobs=1,
            max_polls=DOC_AI_SMOKE_MAX_POLLS,
            poll_interval_s=doc_ai_poll_interval_s,
            allow_live=allow_live,
            http_client=http_client,
            before_http_request=_before_docai_http,
        )
        req = DocumentParseRequest(
            file_bytes=fixture_bytes,
            filename=fixture_filename,
            language=job.language,
            output_format="json",
        )
        try:
            extract = adapter.parse_document(req)
        except BaseException as exc:
            if attempts_for_job and not isinstance(exc, ExploratoryBudgetCapError):
                ambiguous = _is_ambiguous_transport_error(exc)
                ledger.finalize_http_request(
                    phase,
                    attempts_for_job[-1],
                    outcome="ambiguous_consumed" if ambiguous else "error_response_received",
                    error_type=type(exc).__name__,
                )
            raise
        if attempts_for_job:
            ledger.finalize_http_request(phase, attempts_for_job[-1], outcome="ok", http_status=200)
        est_inr = Decimal(f"{extract.estimated_inr:.6f}")
        receipt = {
            "job_id": job.job_id,
            "product_id": job.product_id,
            "language": job.language,
            "status": "ok",
            "source_kind": extract.source_kind,
            "http_requests_reserved": len(attempts_for_job),
            "estimated_inr_excl_gst": f"{est_inr:.6f}",
            "pages_processed": extract.pages_processed,
            "document_sha256": extract.document_sha256,
            "injection_flags": list(extract.injection_flags),
            "doc_ai_job_id": _scrub(extract.job_id, api_key),
            "trusted": False,
        }
        return receipt, len(attempts_for_job), est_inr

    # All non-DocAI jobs issue at most 1 outbound HTTP request (zero retries).
    aid = _reserve("POST", job.endpoint)
    try:
        if job.product_id == "sarvam-105b":
            contract, decision = _build_exploratory_contract_and_decision(job.language)
            adapter_105b = Sarvam105BAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            res_105b = adapter_105b.explain(
                ExplanationRequest(
                    utterance_excerpt=job.sample_text,
                    language_code=job.language,
                    decision=decision,
                    contract=contract,
                    max_tokens=512,
                    reasoning_effort="none",
                )
            )
            est_inr = Decimal(f"{res_105b.estimated_inr:.6f}")
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "model": res_105b.model,
                "language": job.language,
                "status": "ok",
                "source_kind": res_105b.evidence_source_kind,
                "http_requests_reserved": 1,
                "estimated_inr_excl_gst": f"{est_inr:.6f}",
                "prompt_tokens": res_105b.prompt_tokens,
                "completion_tokens": res_105b.completion_tokens,
                "latency_s": round(res_105b.latency_s, 6),
                "request_id": _scrub(res_105b.request_id, api_key),
                "contract_version": res_105b.contract_version,
                "bound_outcome": res_105b.bound_outcome,
                "never_overrides_verdict": res_105b.never_overrides_verdict,
                "finish_reason": res_105b.finish_reason,
                "reasoning_content_present": res_105b.reasoning_content_present,
                "guardrail_flags": list(res_105b.guardrail_flags),
                "advisory_text": _scrub(res_105b.text, api_key),
            }
        elif job.product_id == "saaras":
            if fixture_bytes is None or fixture_filename is None:
                raise ValueError(f"Missing audio fixture bytes for {job.job_id}.")
            adapter_stt = SaarasSTTAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            res_stt = adapter_stt.transcribe(
                TranscriptionRequest(
                    audio_bytes=fixture_bytes,
                    filename=fixture_filename,
                    language_code=job.language,
                    mode="transcribe",
                )
            )
            audio_dur_s: float | None = None
            try:
                with wave.open(io.BytesIO(fixture_bytes), "rb") as _wf:
                    _fr = _wf.getframerate()
                    _nf = _wf.getnframes()
                    if _fr > 0 and _nf > 0:
                        audio_dur_s = _nf / float(_fr)
            except (wave.Error, EOFError, ValueError):
                audio_dur_s = None
            if audio_dur_s is not None and math.isfinite(audio_dur_s) and audio_dur_s > 0.0:
                est_inr = (
                    Decimal(f"{audio_dur_s:.6f}")
                    * Decimal(str(SAARAS_INR_PER_MINUTE_PAYG))
                    / Decimal("60")
                ).quantize(Decimal("0.000001"))
                saaras_usage_status = "ESTIMATED_FROM_AUDIO_DURATION"
                saaras_est_str = f"{est_inr:.6f}"
            else:
                est_inr = None
                saaras_usage_status = "UNKNOWN"
                saaras_est_str = "UNKNOWN"
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "language": job.language,
                "status": "ok",
                "source_kind": res_stt.source_kind,
                "http_requests_reserved": 1,
                "audio_duration_s": round(audio_dur_s, 6) if audio_dur_s is not None else None,
                "estimated_inr_excl_gst": saaras_est_str,
                "usage_accounting_status": saaras_usage_status,
                "detected_language_code": res_stt.language_code,
                "audio_sha256": res_stt.audio_sha256,
                "request_id": _scrub(res_stt.request_id, api_key),
                "transcript_length": len(res_stt.transcript),
            }
        elif job.product_id == "bulbul":
            _, decision = _build_exploratory_contract_and_decision(job.language)
            script = ApprovedSpeechScript.from_decision_result(decision, language_code=job.language)
            adapter_tts = BulbulTTSAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            res_tts = adapter_tts.synthesize(script)
            est_inr = Decimal(f"{res_tts.estimated_inr:.6f}")
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "language": job.language,
                "status": "ok",
                "source_kind": res_tts.evidence_source_kind,
                "http_requests_reserved": 1,
                "estimated_inr_excl_gst": f"{est_inr:.6f}",
                "char_count": res_tts.char_count,
                "audio_sha256": res_tts.audio_sha256,
                "request_id": _scrub(res_tts.request_id, api_key),
                "non_publication_notice": "Bulbul audio outputs are subject to Sarvam non-publication rules.",
            }
        elif job.product_id == "translate":
            adapter_tr = TranslateAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            res_tr = adapter_tr.translate(
                TranslationRequest(
                    text=job.sample_text,
                    source_language_code=job.language,
                    target_language_code=job.target_language or "en-IN",
                    model="mayura:v1",
                    mode="formal",
                )
            )
            est_inr = Decimal(f"{res_tr.estimated_inr:.6f}")
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "language": job.language,
                "target_language": job.target_language or "en-IN",
                "status": "ok",
                "source_kind": res_tr.source_kind,
                "http_requests_reserved": 1,
                "estimated_inr_excl_gst": f"{est_inr:.6f}",
                "path_tag": res_tr.path_tag,
                "request_id": _scrub(res_tr.request_id, api_key),
                "translated_length": len(res_tr.translated_text),
            }
        elif job.product_id == "dictate":
            if fixture_bytes is None or fixture_filename is None:
                raise ValueError(f"Missing audio fixture bytes for {job.job_id}.")
            adapter_dic = DictateAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            res_dic = adapter_dic.dictate(
                DictateRequest(
                    audio_bytes=fixture_bytes,
                    filename=fixture_filename,
                    language_code=job.language,
                )
            )
            est_inr = Decimal(f"{res_dic.estimated_inr:.6f}")
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "language": job.language,
                "status": "ok",
                "source_kind": res_dic.source_kind,
                "http_requests_reserved": 1,
                "estimated_inr_excl_gst": f"{est_inr:.6f}",
                "audio_duration_s": res_dic.audio_duration_s,
                "audio_sha256": res_dic.audio_sha256,
                "request_id": _scrub(res_dic.request_id, api_key),
                "transcript_length": len(res_dic.transcript),
            }
        elif job.product_id == "sarvam-prism":
            adapter_prism = PrismDecisionAdapter(
                api_key=api_key,
                max_calls=1,
                allow_live=allow_live,
                http_client=http_client,
            )
            rec = adapter_prism.classify(
                job.sample_text,
                record_id=f"exploratory-{job.job_id}",
                language=job.language,
                taxonomy_id=TAXONOMY_ID_INTENTS_60,
                question_id="intent",
                criteria=MASSIVE_60_INTENT_CRITERIA,
                instructions="Classify the user utterance into the single best matching assistant intent.",
                partition="exploratory_smoke",
            )
            in_tok = rec.provenance.input_tokens if rec.provenance else None
            out_tok = rec.provenance.output_tokens if rec.provenance else None
            if isinstance(in_tok, int) and not isinstance(in_tok, bool) and in_tok >= 0:
                est_inr = (
                    Decimal(in_tok)
                    * Decimal(str(PRISM_INR_PER_1M_INPUT_TOKENS))
                    / Decimal("1000000")
                ).quantize(Decimal("0.000001"))
                prism_usage_status = "MEASURED"
                prism_est_str = f"{est_inr:.6f}"
            else:
                est_inr = None
                prism_usage_status = "UNKNOWN"
                prism_est_str = "UNKNOWN"
            receipt = {
                "job_id": job.job_id,
                "product_id": job.product_id,
                "language": job.language,
                "status": "ok",
                "source_kind": rec.provenance.source_kind if rec.provenance else source_kind,
                "http_requests_reserved": 1,
                "estimated_inr_excl_gst": prism_est_str,
                "usage_accounting_status": prism_usage_status,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "request_id": _scrub(rec.provenance.request_id if rec.provenance else None, api_key),
                "full_probabilities_count": len(rec.probabilities),
                "empirical_certification": False,
            }
        else:
            raise ValueError(f"Unsupported exploratory product_id: {job.product_id!r}.")
    except BaseException as exc:
        ambiguous = _is_ambiguous_transport_error(exc)
        http_status = getattr(exc, "status_code", None)
        ledger.finalize_http_request(
            phase,
            aid,
            outcome="ambiguous_consumed" if ambiguous else "error_response_received",
            http_status=http_status if isinstance(http_status, int) else None,
            error_type=type(exc).__name__,
        )
        raise

    ledger.finalize_http_request(phase, aid, outcome="ok", http_status=200)
    return receipt, 1, est_inr


def _base_report(
    *,
    phase: str,
    mode: str,
    status: str,
    ledger_path: Path,
    log_path: Path,
    account_lock_path: Path,
) -> dict[str, Any]:
    ceiling = ALL_PHASE_CEILINGS[phase]
    return {
        "schema_version": "exploratory-smoke-report-v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": phase,
        "mode": mode,
        "status": status,
        "ceilings": ceiling.to_dict(),
        "ledger_path": str(ledger_path),
        "log_path": str(log_path),
        "account_lock_path": str(account_lock_path),
        "benchmark_contamination": False,
        "empirical_certification_status": "NOT_CERTIFIED_EXPLORATORY_ONLY",
        "approved_plan_sha256_modified": False,
        "inr_credit_equivalence_verified": False,
        "trust_boundary_note": LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE,
        "account_lock_trust_boundary_note": ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
        "detection_only_budget_disclaimer": DETECTION_ONLY_BUDGET_DISCLAIMER,
    }


def run_exploratory_smoke(
    *,
    phase: str,
    init_ledger: bool = False,
    dry_run: bool = False,
    allow_live: bool = False,
    confirm_2dp_balance: bool = False,
    balance_before: str | None = None,
    balance_after: str | None = None,
    ack_checkpoint: bool = False,
    ack_detection_only_budget: bool = False,
    ack_sub_resolution_debit: bool = False,
    expected_no_concurrent_activity: bool = False,
    allow_suspended_optional_phase3: bool = False,
    resume: bool = False,
    single_job_id: str | None = None,
    ledger_path: Path | str | None = None,
    log_path: Path | str | None = None,
    report_path: Path | str | None = None,
    account_lock_path: Path | str = DEFAULT_ACCOUNT_LOCK_PATH,
    sibling_ledgers: tuple[tuple[Path | str, Path | str, tuple[str, ...]], ...] | None = None,
    reconcile_from_siblings: bool = False,
    reconcile_target_balance: str | None = None,
    reconcile_links: tuple[tuple[Path | str, Path | str, tuple[str, ...], str], ...] | None = None,
    audio_kn: Path | str | None = None,
    audio_or: Path | str | None = None,
    audio_bn: Path | str | None = None,
    pdf_en: Path | str | None = None,
    api_key: str | None = None,
    http_client: httpx.Client | None = None,
    doc_ai_poll_interval_s: float = DOC_AI_SMOKE_POLL_INTERVAL_S,
) -> dict[str, Any]:
    """Run or dry-run one explicit exploratory smoke phase with fail-closed gates."""
    if phase not in ALL_VALID_PHASES:
        raise ValueError(f"Invalid --phase={phase!r}; expected one of {ALL_VALID_PHASES}.")

    is_retest_v1 = phase == PHASE_2_105B_RETEST_NAME
    is_retest_v2 = phase == PHASE_2_105B_RETEST_V2_NAME
    using_default_ledger = ledger_path is None
    default_ledger_p = (
        DEFAULT_RETEST_105B_V2_LEDGER_PATH
        if is_retest_v2
        else (DEFAULT_RETEST_105B_LEDGER_PATH if is_retest_v1 else DEFAULT_EXPLORATORY_LEDGER_PATH)
    )
    default_log_p = (
        DEFAULT_RETEST_105B_V2_LOG_PATH
        if is_retest_v2
        else (DEFAULT_RETEST_105B_LOG_PATH if is_retest_v1 else DEFAULT_EXPLORATORY_LOG_PATH)
    )
    default_report_p = (
        DEFAULT_RETEST_105B_V2_REPORT_PATH
        if is_retest_v2
        else (DEFAULT_RETEST_105B_REPORT_PATH if is_retest_v1 else DEFAULT_REPORT_PATH)
    )
    ledger_p = Path(ledger_path if ledger_path is not None else default_ledger_p)
    log_p = Path(log_path if log_path is not None else default_log_p)
    report_p = Path(report_path if report_path is not None else default_report_p)
    ledger_phase_names: tuple[str, ...] = (
        (PHASE_2_105B_RETEST_V2_NAME,)
        if is_retest_v2
        else ((PHASE_2_105B_RETEST_NAME,) if is_retest_v1 else VALID_PHASES)
    )
    lock_p = Path(account_lock_path)
    kn_p = Path(audio_kn) if audio_kn else None
    or_p = Path(audio_or) if audio_or else None
    bn_p = Path(audio_bn) if audio_bn else None
    pdf_p = Path(pdf_en) if pdf_en else None

    jobs = PHASE_JOBS[phase]
    jobs_by_id = {j.job_id: j for j in jobs}
    if single_job_id is not None and single_job_id not in jobs_by_id:
        raise ValueError(
            f"--single-job-id={single_job_id!r} is not part of phase {phase!r}. "
            f"Valid IDs: {list(jobs_by_id.keys())}."
        )

    ledger = PersistentExploratoryLedger(ledger_p, log_path=log_p, phase_names=ledger_phase_names)

    # Explicit initialization mode (never overwrites or recreates after deletion).
    if init_ledger:
        if dry_run:
            raise ValueError("Cannot combine --init-ledger with --dry-run.")
        state = ledger.initialize_ledger()
        report = _base_report(
            phase=phase,
            mode="init_ledger",
            status="LEDGER_INITIALIZED",
            ledger_path=ledger_p,
            log_path=log_p,
            account_lock_path=lock_p,
        )
        report["ledger_sequence"] = state["sequence"]
        report["phases"] = {p: dict(state["phases"][p]) for p in ledger_phase_names}
        if report_p is not None:
            _atomic_write_json(report_p, report)
        return report

    # Dry-run mode: zero network calls, zero ledger mutation, zero account lock contention.
    if dry_run:
        if balance_before is not None:
            validate_balance_2dp(balance_before, field_name="balance_before")
        selected = (jobs_by_id[single_job_id],) if single_job_id is not None else jobs
        planned_items: list[dict[str, Any]] = []
        blocked_speech_jobs: list[str] = []
        blocked_pdf_jobs: list[str] = []
        suspended_jobs: list[str] = []
        for j in selected:
            fx_path = _resolve_fixture_path(
                j.fixture_kind, audio_kn=kn_p, audio_or=or_p, audio_bn=bn_p, pdf_en=pdf_p
            )
            item = j.to_dict()
            if j.fixture_kind in ("audio_kn", "audio_or", "audio_bn"):
                if fx_path is None:
                    fixture_readiness = BLOCKED_SPEECH_STATUS
                    blocked_speech_jobs.append(j.job_id)
                else:
                    _, meta = validate_wav_fixture(fx_path)
                    fixture_readiness = "READY"
                    item["fixture_meta"] = meta
            elif j.fixture_kind == "pdf_en":
                if fx_path is None:
                    fixture_readiness = BLOCKED_PDF_STATUS
                    blocked_pdf_jobs.append(j.job_id)
                else:
                    _, meta = validate_pdf_fixture(fx_path)
                    fixture_readiness = "READY"
                    item["fixture_meta"] = meta
            else:
                fixture_readiness = "READY"
            if j.job_id in SUSPENDED_OPTIONAL_PHASE3_JOB_IDS:
                item["readiness"] = SUSPENDED_PHASE3_STATUS
                item["fixture_readiness"] = fixture_readiness
                item["suspension_note"] = (
                    "Suspended out of scope for CP25; requires explicit renewed owner authorization."
                )
                suspended_jobs.append(j.job_id)
            else:
                item["readiness"] = fixture_readiness
            planned_items.append(item)

        if selected and len(suspended_jobs) == len(selected):
            overall_status = SUSPENDED_PHASE3_STATUS
        elif blocked_speech_jobs:
            overall_status = BLOCKED_SPEECH_STATUS
        elif blocked_pdf_jobs:
            overall_status = BLOCKED_PDF_STATUS
        else:
            overall_status = "DRY_RUN_READY"
        report = _base_report(
            phase=phase,
            mode="dry_run",
            status=overall_status,
            ledger_path=ledger_p,
            log_path=log_p,
            account_lock_path=lock_p,
        )
        report.update(
            {
                "balance_before": balance_before.strip() if balance_before else None,
                "planned_job_count": len(selected),
                "planned_max_http_requests": sum(j.max_http_requests for j in selected),
                "blocked_speech_jobs": blocked_speech_jobs,
                "blocked_pdf_jobs": blocked_pdf_jobs,
                "suspended_jobs": suspended_jobs,
                "jobs": planned_items,
                "http_requests_sent": 0,
            }
        )
        if report_p is not None:
            _atomic_write_json(report_p, report)
        return report

    # Non-dry-run mode: acquire shared AccountExecutionLock across ALL operations!
    resolved_key = os.environ.get("SARVAM_API_KEY") if api_key is None else api_key
    resolved_key = resolved_key.strip() if isinstance(resolved_key, str) and resolved_key.strip() else None

    is_checkpoint_only = balance_after is not None and not resume and single_job_id is None
    if reconcile_from_siblings:
        if any((allow_live, init_ledger, dry_run, resume, single_job_id is not None, balance_after is not None)):
            raise ValueError(
                "--reconcile-from-siblings is offline-only and cannot be combined with "
                "--allow-live, --init-ledger, --dry-run, --resume, --single-job-id, or --balance-after."
            )
        if not reconcile_target_balance:
            raise ValueError("--reconcile-from-siblings requires --reconcile-target-balance <X.XX>.")
    if not is_checkpoint_only and not reconcile_from_siblings and not is_mock_http_client(http_client) and not allow_live:
        raise PrismLiveBlockedError(
            "Non-dry-run exploratory smoke execution requires --allow-live "
            "(or an injected httpx.MockTransport client for offline tests)."
        )

    lock = AccountExecutionLock(
        path=lock_p,
        runner="exploratory_smoke.py",
        metadata={"phase": phase, "single_job_id": single_job_id, "resume": resume},
    )
    with lock:
        # Ensure ledger is explicitly initialized and consistent (fails closed if deleted/reset).
        if not ledger.exists_and_consistent():
            raise ExploratoryLedgerError(
                f"Exploratory ledger {ledger_p} does not exist. "
                "Run with --init-ledger first."
            )

        # Crash recovery: any leftover in_flight HTTP requests become permanently CONSUMED.
        reconciled = ledger.reconcile_in_flight_as_consumed(phase)
        ps = ledger.get_phase_state(phase)

        # Offline cross-phase balance reconciliation (Option A, CP24-R).
        if reconcile_from_siblings:
            if reconcile_links is not None:
                links = reconcile_links
            elif using_default_ledger and phase == PHASE_2_NAME:
                links = (
                    (
                        DEFAULT_RETEST_105B_V2_LEDGER_PATH,
                        DEFAULT_RETEST_105B_V2_LOG_PATH,
                        (PHASE_2_105B_RETEST_V2_NAME,),
                        PHASE_2_105B_RETEST_V2_NAME,
                    ),
                    (
                        DEFAULT_EXPLORATORY_LEDGER_PATH,
                        DEFAULT_EXPLORATORY_LOG_PATH,
                        VALID_PHASES,
                        PHASE_3_NAME,
                    ),
                )
            else:
                raise ValueError(
                    f"No default sibling reconciliation chain configured for phase {phase!r}."
                )
            # Check ALL relevant account ledgers for unresolved checkpoints or in-flight requests under lock.
            if using_default_ledger and phase == PHASE_2_NAME:
                for sib_lp, sib_logp, sib_phs in (
                    (DEFAULT_RETEST_105B_LEDGER_PATH, DEFAULT_RETEST_105B_LOG_PATH, (PHASE_2_105B_RETEST_NAME,)),
                    (DEFAULT_RETEST_105B_V2_LEDGER_PATH, DEFAULT_RETEST_105B_V2_LOG_PATH, (PHASE_2_105B_RETEST_V2_NAME,)),
                    (DEFAULT_EXPLORATORY_LEDGER_PATH, DEFAULT_EXPLORATORY_LOG_PATH, VALID_PHASES),
                ):
                    PersistentExploratoryLedger(
                        sib_lp, log_path=sib_logp, phase_names=sib_phs
                    ).assert_no_unresolved_checkpoints()
            rec_result = ledger.reconcile_cross_phase_balance(
                phase,
                expected_new_balance=str(reconcile_target_balance),
                sibling_links=links,
            )
            ps_after = ledger.get_phase_state(phase)
            report = _base_report(
                phase=phase,
                mode="cross_phase_reconcile",
                status="BALANCE_RECONCILED",
                ledger_path=ledger_p,
                log_path=log_p,
                account_lock_path=lock_p,
            )
            report.update(
                {
                    "http_requests_sent": 0,
                    "reconciliation": rec_result,
                    "reconciled_in_flight_as_consumed": reconciled,
                    "phase_state": ps_after,
                }
            )
            if report_p is not None:
                _atomic_write_json(report_p, report)
            return report

        # Confirm pending checkpoint if operator supplied --balance-after.
        if balance_after is not None:
            ps = ledger.confirm_checkpoint(
                phase,
                balance_after=balance_after,
                ack_checkpoint=ack_checkpoint,
                ack_detection_only_budget=ack_detection_only_budget,
                ack_sub_resolution_debit=ack_sub_resolution_debit,
                job_id=single_job_id if (ps["pending_checkpoint"] and single_job_id == ps["pending_checkpoint"].get("job_id")) else None,
            )
            if not resume and single_job_id is None:
                report = _base_report(
                    phase=phase,
                    mode="checkpoint_confirm",
                    status="CHECKPOINT_CONFIRMED",
                    ledger_path=ledger_p,
                    log_path=log_p,
                    account_lock_path=lock_p,
                )
                report["reconciled_in_flight_as_consumed"] = reconciled
                report["phase_state"] = ps
                if report_p is not None:
                    _atomic_write_json(report_p, report)
                return report

        # Halt if a previous job still awaits mandatory operator 2dp balance checkpoint.
        if ps["pending_checkpoint"] is not None:
            raise ExploratoryCheckpointRequiredError(
                f"Phase {phase} has an unconfirmed 2dp balance checkpoint for job "
                f"{ps['pending_checkpoint']['job_id']!r}. Supply --balance-after <X.XX> "
                "--ack-checkpoint --ack-detection-only-budget before continuing."
            )

        # Cross-ledger unresolved checkpoint gate (Condition 8).
        resolved_siblings: tuple[tuple[Path | str, Path | str, tuple[str, ...]], ...]
        if sibling_ledgers is not None:
            resolved_siblings = sibling_ledgers
        elif using_default_ledger:
            if is_retest_v2:
                resolved_siblings = (
                    (DEFAULT_EXPLORATORY_LEDGER_PATH, DEFAULT_EXPLORATORY_LOG_PATH, VALID_PHASES),
                    (
                        DEFAULT_RETEST_105B_LEDGER_PATH,
                        DEFAULT_RETEST_105B_LOG_PATH,
                        (PHASE_2_105B_RETEST_NAME,),
                    ),
                )
            elif is_retest_v1:
                resolved_siblings = (
                    (DEFAULT_EXPLORATORY_LEDGER_PATH, DEFAULT_EXPLORATORY_LOG_PATH, VALID_PHASES),
                    (
                        DEFAULT_RETEST_105B_V2_LEDGER_PATH,
                        DEFAULT_RETEST_105B_V2_LOG_PATH,
                        (PHASE_2_105B_RETEST_V2_NAME,),
                    ),
                )
            else:
                resolved_siblings = (
                    (
                        DEFAULT_RETEST_105B_LEDGER_PATH,
                        DEFAULT_RETEST_105B_LOG_PATH,
                        (PHASE_2_105B_RETEST_NAME,),
                    ),
                    (
                        DEFAULT_RETEST_105B_V2_LEDGER_PATH,
                        DEFAULT_RETEST_105B_V2_LOG_PATH,
                        (PHASE_2_105B_RETEST_V2_NAME,),
                    ),
                )
        else:
            resolved_siblings = ()
        for sib_ledger_p, sib_log_p, sib_phases in resolved_siblings:
            PersistentExploratoryLedger(
                sib_ledger_p, log_path=sib_log_p, phase_names=sib_phases
            ).assert_no_unresolved_checkpoints()

        if ps["halted_reason"]:
            raise ExploratoryBudgetCapError(f"Phase {phase} is HALTED: {ps['halted_reason']}")

        # Select the SINGLE next job to execute (per-job checkpoint enforces 1 job per turn).
        if single_job_id is not None:
            target_job: ExploratoryJobSpec | None = jobs_by_id[single_job_id]
        else:
            completed = set(ps["completed_job_keys"])
            consumed = set(ps["consumed_job_ids"])
            remaining = [j for j in jobs if j.job_id not in completed and j.job_id not in consumed]
            target_job = remaining[0] if remaining else None

        # Fail closed at the execution boundary for suspended optional Phase 3 split jobs
        # BEFORE binding balance_before, validating fixtures, reserving any job/HTTP slot,
        # or mutating the ledger.
        if (
            target_job is not None
            and target_job.job_id in SUSPENDED_OPTIONAL_PHASE3_JOB_IDS
            and not allow_suspended_optional_phase3
        ):
            raise PrismLiveBlockedError(
                f"Job {target_job.job_id!r} is {SUSPENDED_PHASE3_STATUS}. "
                "Execution is blocked at the execution boundary before any ledger mutation or HTTP request; "
                "explicit renewed owner authorization is required "
                "(pass --ack-renewed-optional-phase3-authorization / allow_suspended_optional_phase3=True)."
            )

        if not confirm_2dp_balance:
            raise ValueError(
                "Non-dry-run exploratory execution requires --confirm-2dp-balance."
            )
        if not expected_no_concurrent_activity:
            raise ValueError(
                "Non-dry-run exploratory execution requires --expected-no-concurrent-activity."
            )
        if balance_before is None:
            raise ValueError("Non-dry-run exploratory execution requires --balance-before <X.XX>.")
        ps = ledger.bind_phase_balance_before(phase, balance_before)

        if target_job is None:
            report = _base_report(
                phase=phase,
                mode="execute",
                status="PHASE_COMPLETE_OR_EXHAUSTED",
                ledger_path=ledger_p,
                log_path=log_p,
                account_lock_path=lock_p,
            )
            report["reconciled_in_flight_as_consumed"] = reconciled
            report["phase_state"] = ps
            if report_p is not None:
                _atomic_write_json(report_p, report)
            return report

        # Reject duplicate/ambiguous replay BEFORE fixture/HTTP work.
        if target_job.job_id in ps["completed_job_keys"]:
            raise ExploratoryAmbiguousReplayError(
                f"Job {target_job.job_id!r} already completed in {phase}; refusing duplicate replay."
            )
        if target_job.job_id in ps["consumed_job_ids"]:
            raise ExploratoryAmbiguousReplayError(
                f"Job {target_job.job_id!r} already consumed/interrupted in {phase}; "
                "refusing automatic replay."
            )

        # Validate required fixture BEFORE reserving ANY job slot or HTTP attempt!
        fx_bytes: bytes | None = None
        fx_filename: str | None = None
        fx_meta: dict[str, Any] | None = None
        fx_path = _resolve_fixture_path(
            target_job.fixture_kind, audio_kn=kn_p, audio_or=or_p, audio_bn=bn_p, pdf_en=pdf_p
        )
        if target_job.fixture_kind in ("audio_kn", "audio_or", "audio_bn"):
            if fx_path is None:
                report = _base_report(
                    phase=phase,
                    mode="execute",
                    status=BLOCKED_SPEECH_STATUS,
                    ledger_path=ledger_p,
                    log_path=log_p,
                    account_lock_path=lock_p,
                )
                report.update(
                    {
                        "job_id": target_job.job_id,
                        "required_fixture": target_job.fixture_kind,
                        "http_requests_reserved": 0,
                        "http_requests_sent": 0,
                        "reconciled_in_flight_as_consumed": reconciled,
                        "phase_state": ps,
                    }
                )
                if report_p is not None:
                    _atomic_write_json(report_p, report)
                return report
            fx_bytes, fx_meta = validate_wav_fixture(fx_path)
            fx_filename = fx_path.name
        elif target_job.fixture_kind == "pdf_en":
            if fx_path is None:
                report = _base_report(
                    phase=phase,
                    mode="execute",
                    status=BLOCKED_PDF_STATUS,
                    ledger_path=ledger_p,
                    log_path=log_p,
                    account_lock_path=lock_p,
                )
                report.update(
                    {
                        "job_id": target_job.job_id,
                        "required_fixture": target_job.fixture_kind,
                        "http_requests_reserved": 0,
                        "http_requests_sent": 0,
                        "reconciled_in_flight_as_consumed": reconciled,
                        "phase_state": ps,
                    }
                )
                if report_p is not None:
                    _atomic_write_json(report_p, report)
                return report
            fx_bytes, fx_meta = validate_pdf_fixture(fx_path)
            fx_filename = fx_path.name

        # Reserve job slot in persistent ledger BEFORE any outbound request.
        ledger.reserve_job_start(
            phase,
            target_job.job_id,
            product_id=target_job.product_id,
            language=target_job.language,
        )

        # Execute the single job (zero retries; every HTTP call reserved pre-send).
        job_attempts: list[str] = []
        try:
            receipt, http_count, est_inr = _execute_single_job(
                target_job,
                phase=phase,
                ledger=ledger,
                api_key=resolved_key,
                allow_live=allow_live,
                http_client=http_client,
                fixture_bytes=fx_bytes,
                fixture_filename=fx_filename,
                doc_ai_poll_interval_s=doc_ai_poll_interval_s,
                attempts_out=job_attempts,
            )
            if fx_meta is not None:
                receipt["fixture_meta"] = fx_meta
            ps_after = ledger.mark_job_finished_and_require_checkpoint(
                phase,
                target_job.job_id,
                status="ok",
                product_id=target_job.product_id,
                http_requests_for_job=http_count,
                estimated_inr_excl_gst_delta=est_inr,
                usage_accounting_status=str(receipt.get("usage_accounting_status", "MEASURED")),
            )
            report = _base_report(
                phase=phase,
                mode="execute",
                status="CHECKPOINT_REQUIRED",
                ledger_path=ledger_p,
                log_path=log_p,
                account_lock_path=lock_p,
            )
            report.update(
                {
                    "job_result": receipt,
                    "reconciled_in_flight_as_consumed": reconciled,
                    "phase_state": ps_after,
                    "next_action": (
                        f"Check Sarvam dashboard balance (exact 2dp) and confirm checkpoint for "
                        f"{target_job.job_id!r} with --phase {phase} --balance-after <X.XX> "
                        "--ack-checkpoint --ack-detection-only-budget "
                        "(add --ack-sub-resolution-debit if debit is 0.00)."
                    ),
                }
            )
            if report_p is not None:
                _atomic_write_json(report_p, report)
            return report
        except Exception as exc:
            safe_err = _scrub(str(exc), resolved_key) or type(exc).__name__
            raw_rej = getattr(exc, "rejected_usage", None)
            sanitized_rej: dict[str, Any] | None = None
            usage_status = "UNKNOWN"
            rejected_est_inr: Decimal | None = None
            if isinstance(raw_rej, dict):
                sanitized_rej = dict(raw_rej)
                if isinstance(sanitized_rej.get("request_id"), str):
                    sanitized_rej["request_id"] = _scrub(sanitized_rej["request_id"], resolved_key)
                if (
                    sanitized_rej.get("usage_accounting_status") == "MEASURED"
                    and sanitized_rej.get("estimated_inr") is not None
                ):
                    usage_status = "MEASURED"
                    rejected_est_inr = Decimal(f"{float(sanitized_rej['estimated_inr']):.6f}")
                    sanitized_rej["estimated_inr_excl_gst"] = f"{rejected_est_inr:.6f}"
                else:
                    sanitized_rej["usage_accounting_status"] = "UNKNOWN"
                    sanitized_rej["estimated_inr"] = None
                    sanitized_rej["estimated_inr_excl_gst"] = "UNKNOWN"
            est_inr_str = f"{rejected_est_inr:.6f}" if rejected_est_inr is not None else "UNKNOWN"
            ps_after = ledger.mark_job_finished_and_require_checkpoint(
                phase,
                target_job.job_id,
                status="error",
                product_id=target_job.product_id,
                http_requests_for_job=len(job_attempts),
                estimated_inr_excl_gst_delta=rejected_est_inr,
                usage_accounting_status=usage_status,
                rejected_usage=sanitized_rej,
                error_summary=f"{type(exc).__name__}: {safe_err}",
            )
            report = _base_report(
                phase=phase,
                mode="execute",
                status="FAILED_CHECKPOINT_REQUIRED",
                ledger_path=ledger_p,
                log_path=log_p,
                account_lock_path=lock_p,
            )
            report.update(
                {
                    "job_id": target_job.job_id,
                    "http_requests_reserved": len(job_attempts),
                    "error_type": type(exc).__name__,
                    "error": safe_err,
                    "usage_accounting_status": usage_status,
                    "estimated_inr_excl_gst": est_inr_str,
                    "rejected_usage": sanitized_rej,
                    "reconciled_in_flight_as_consumed": reconciled,
                    "phase_state": ps_after,
                }
            )
            if report_p is not None:
                _atomic_write_json(report_p, report)
            _reraise_scrubbed(exc, safe_err)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="ConformaIndic separate exploratory smoke runner (CP17-R4)."
    )
    p.add_argument(
        "--phase",
        required=True,
        choices=list(ALL_VALID_PHASES),
        help="Explicit single exploratory phase (never runs multiple phases in one call).",
    )
    p.add_argument("--init-ledger", action="store_true", help="Explicitly initialize separate exploratory ledger.")
    p.add_argument("--dry-run", action="store_true", help="Print/write execution plan with zero HTTP or ledger mutation.")
    p.add_argument("--allow-live", action="store_true", help="Explicit live-call authorization gate.")
    p.add_argument("--confirm-2dp-balance", action="store_true", help="Confirm exact 2dp dashboard balance reading.")
    p.add_argument("--balance-before", type=str, default=None, help="Starting exact 2dp credit balance (e.g. 100.00).")
    p.add_argument("--balance-after", type=str, default=None, help="Post-job exact 2dp credit balance to confirm checkpoint.")
    p.add_argument("--ack-checkpoint", action="store_true", help="Acknowledge per-job operator checkpoint.")
    p.add_argument(
        "--ack-detection-only-budget",
        action="store_true",
        help="Acknowledge that 2dp dashboard credit gating is detection-only.",
    )
    p.add_argument(
        "--ack-sub-resolution-debit",
        action="store_true",
        help="Explicitly acknowledge a 0.00 hackathon-credit observed debit.",
    )
    p.add_argument(
        "--expected-no-concurrent-activity",
        action="store_true",
        help="Attest no concurrent external activity shares this Sarvam account.",
    )
    p.add_argument(
        "--ack-renewed-optional-phase3-authorization",
        action="store_true",
        help=(
            "Explicit renewed owner authorization override for the 7 optional Phase 3 "
            "split jobs suspended under SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25."
        ),
    )
    p.add_argument("--resume", action="store_true", help="Resume phase with next unexecuted job after checkpoint.")
    p.add_argument("--single-job-id", type=str, default=None, help="Execute only one explicit job ID in the phase.")
    p.add_argument("--ledger-path", type=str, default=None, help="Optional override (defaults per phase).")
    p.add_argument("--log-path", type=str, default=None, help="Optional override (defaults per phase).")
    p.add_argument("--report-path", type=str, default=None, help="Optional override (defaults per phase).")
    p.add_argument("--account-lock-path", type=str, default=str(DEFAULT_ACCOUNT_LOCK_PATH))
    p.add_argument("--audio-kn", type=str, default=None, help="Owner-recorded Kannada speech WAV (<= 10s, <= 1 MiB).")
    p.add_argument("--audio-or", type=str, default=None, help="Owner-recorded Odia speech WAV (<= 10s, <= 1 MiB).")
    p.add_argument("--audio-bn", type=str, default=None, help="Owner-recorded Bengali speech WAV (<= 10s, <= 1 MiB).")
    p.add_argument(
        "--reconcile-from-siblings",
        action="store_true",
        help="Offline-only: advance last_confirmed_balance from verified sibling checkpoint chain.",
    )
    p.add_argument(
        "--reconcile-target-balance",
        type=str,
        default=None,
        help="Exact 2dp expected balance after verified cross-phase reconciliation.",
    )
    p.add_argument("--pdf-en", type=str, default=None, help="1-page English PDF fixture (<= 1 MiB).")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        report = run_exploratory_smoke(
            phase=args.phase,
            init_ledger=args.init_ledger,
            dry_run=args.dry_run,
            allow_live=args.allow_live,
            confirm_2dp_balance=args.confirm_2dp_balance,
            balance_before=args.balance_before,
            balance_after=args.balance_after,
            ack_checkpoint=args.ack_checkpoint,
            ack_detection_only_budget=args.ack_detection_only_budget,
            ack_sub_resolution_debit=args.ack_sub_resolution_debit,
            expected_no_concurrent_activity=args.expected_no_concurrent_activity,
            allow_suspended_optional_phase3=args.ack_renewed_optional_phase3_authorization,
            resume=args.resume,
            single_job_id=args.single_job_id,
            ledger_path=args.ledger_path,
            log_path=args.log_path,
            report_path=args.report_path,
            account_lock_path=args.account_lock_path,
            audio_kn=args.audio_kn,
            audio_or=args.audio_or,
            audio_bn=args.audio_bn,
            pdf_en=args.pdf_en,
            reconcile_from_siblings=args.reconcile_from_siblings,
            reconcile_target_balance=args.reconcile_target_balance,
        )
    except (
        AccountExecutionLockError,
        ExploratoryLedgerError,
        PrismLiveBlockedError,
        PrismAuthError,
        PrismQuotaError,
        BudgetCapError,
        PrismAPIError,
        PrismClientError,
        PrismValidationError,
        SarvamIntegrationError,
        SarvamValidationError,
        ValueError,
        FileNotFoundError,
    ) as exc:
        safe_msg = _scrub(str(exc), os.environ.get("SARVAM_API_KEY")) or type(exc).__name__
        print(json.dumps({"status": "ERROR", "error_type": type(exc).__name__, "error": safe_msg}, indent=2))
        return 1

    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
