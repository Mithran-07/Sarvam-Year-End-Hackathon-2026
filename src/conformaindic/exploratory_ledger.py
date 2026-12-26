"""Fail-closed persistent ledger for separate exploratory smoke runs (CP17-R4).

Strictly isolated from the scientific pilot ledger (`results/pilot_budget_ledger.json`
and `results/pilot_attempts.jsonl`). Never modifies `APPROVED_PLAN_SHA256` or scientific
calibration/certification state.

Key safety guarantees:
- Separate JSON ledger, `.anchor.json` monotonic sidecar, `.lock` (`fcntl.flock`), and
  append-only `.jsonl` attempt log.
- Explicit `initialize_ledger()` refuses overwrite and fails closed if the ledger is
  deleted/missing when anchor or JSONL artifacts already exist, or if counts drop below
  anchor/JSONL watermarks.
- Hard, non-overridable phase ceilings for jobs, outbound HTTP requests, and proposed
  hackathon-credit caps.
- Pre-send HTTP reservation for EVERY outbound request (including Document AI submit,
  EVERY status poll, and results fetch) with crash-safe `in_flight` state.
- Ambiguous interrupted `in_flight` requests remain CONSUMED and are NEVER auto-replayed
  on resume.
- Separate billing units: `estimated_inr_excl_gst` and observed 2dp `credits_consumed`
  are tracked completely independently with ZERO INR-vs-credit comparison or floor check.
- Mandatory per-job operator 2dp balance checkpoint state machine between product jobs,
  requiring explicit acknowledgement for `0.00` sub-resolution debits.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterator, Mapping

EXPLORATORY_LEDGER_SCHEMA_VERSION = "exploratory-smoke-ledger-v1"

PHASE_2_NAME = "phase2-6products"
PHASE_3_NAME = "phase3-10lang-exploratory"
PHASE_2_105B_RETEST_NAME = "phase2-105b-retest"
PHASE_2_105B_RETEST_V2_NAME = "phase2-105b-retest-v2"
VALID_PHASES: tuple[str, ...] = (PHASE_2_NAME, PHASE_3_NAME)
ALL_VALID_PHASES: tuple[str, ...] = (
    PHASE_2_NAME,
    PHASE_3_NAME,
    PHASE_2_105B_RETEST_NAME,
    PHASE_2_105B_RETEST_V2_NAME,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXPLORATORY_LEDGER_PATH = _REPO_ROOT / "results" / "exploratory_smoke_budget_ledger.json"
DEFAULT_EXPLORATORY_LOG_PATH = _REPO_ROOT / "results" / "exploratory_smoke_attempts.jsonl"
DEFAULT_RETEST_105B_LEDGER_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_ledger.json"
DEFAULT_RETEST_105B_LOG_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_attempts.jsonl"
DEFAULT_RETEST_105B_V2_LEDGER_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_v2_ledger.json"
DEFAULT_RETEST_105B_V2_LOG_PATH = _REPO_ROOT / "results" / "exploratory_smoke_105b_retest_v2_attempts.jsonl"

FORBIDDEN_PILOT_FILENAMES: frozenset[str] = frozenset(
    {
        "pilot_budget_ledger.json",
        "pilot_budget_ledger.json.anchor.json",
        "pilot_budget_ledger.json.lock",
        "pilot_attempts.jsonl",
    }
)

BALANCE_2DP_RE = re.compile(r"^\d+\.\d{2}$")

LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE = (
    "LOCAL FILESYSTEM TRUST BOUNDARY: This exploratory smoke ledger, its .anchor.json "
    "sidecar, .jsonl attempt log, and .lock file are unsigned local filesystem artifacts. "
    "They guard against accidental overuse, duplicate replay, and concurrent local runs, "
    "but cannot prevent deliberate local tampering by a privileged user, cannot cryptographically "
    "attest remote Sarvam billing state, and cannot detect or prevent concurrent external "
    "account activity outside this host."
)

DETECTION_ONLY_BUDGET_DISCLAIMER = (
    "DETECTION-ONLY CREDIT GATE: Sarvam credit debits are observed manually from the "
    "dashboard at 2-decimal-place resolution between jobs. This gate detects overruns "
    "after a job completes; it cannot hard-prevent an unexpected server-side debit during "
    "an in-flight HTTP call. Estimated INR (excl. GST) and observed hackathon credits are "
    "separate units and are NEVER compared or converted."
)


@dataclass(frozen=True)
class PhaseCeiling:
    """Hard, immutable ceilings for an exploratory smoke phase."""

    phase: str
    max_jobs: int
    max_http_requests: int
    max_credits: Decimal
    doc_ai_max_polls: int
    description: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "max_jobs": self.max_jobs,
            "max_http_requests": self.max_http_requests,
            "max_credits": f"{self.max_credits:.2f}",
            "credit_unit": "hackathon_credits",
            "doc_ai_max_polls": self.doc_ai_max_polls,
            "description": self.description,
        }


# Hard constants — never caller-overridable upward.
PHASE_CEILINGS: dict[str, PhaseCeiling] = {
    PHASE_2_NAME: PhaseCeiling(
        phase=PHASE_2_NAME,
        max_jobs=6,
        max_http_requests=13,  # 1+1+1+1+(1 submit + 6 polls + 1 results)+1 = 13
        max_credits=Decimal("3.00"),
        doc_ai_max_polls=6,
        description=(
            "Phase 2 (6 non-Prism products): sarvam-105b, saaras kn-IN, bulbul kn-IN, "
            "mayura hi->en, doc-ai en-IN (max_polls=6), dictate or-IN."
        ),
    ),
    PHASE_3_NAME: PhaseCeiling(
        phase=PHASE_3_NAME,
        max_jobs=14,
        max_http_requests=21,  # 7 Prism + 2 bn-IN split + 4 od-IN/or-IN + 8 doc-ai (max_polls=6) = 21
        max_credits=Decimal("2.00"),
        doc_ai_max_polls=6,
        description=(
            "Phase 3 (10-language exploratory smoke): 7 Indic Prism + 2 bn-IN split + "
            "5 od-IN/or-IN split (including 1 doc-ai od-IN at max_polls=6)."
        ),
    ),
}


RETEST_PHASE_CEILINGS: dict[str, PhaseCeiling] = {
    PHASE_2_105B_RETEST_NAME: PhaseCeiling(
        phase=PHASE_2_105B_RETEST_NAME,
        max_jobs=1,
        max_http_requests=1,
        max_credits=Decimal("0.50"),
        doc_ai_max_polls=0,
        description=(
            "Separately authorized single-call Sarvam 105B re-test "
            "(reasoning_effort='none', max_tokens=512, 0 retries)."
        ),
    ),
    PHASE_2_105B_RETEST_V2_NAME: PhaseCeiling(
        phase=PHASE_2_105B_RETEST_V2_NAME,
        max_jobs=1,
        max_http_requests=1,
        max_credits=Decimal("0.50"),
        doc_ai_max_polls=0,
        description=(
            "Final isolated single-call Sarvam 105B re-test v2 with corrected system prompt "
            "(reasoning_effort='none', max_tokens=512, 0 retries)."
        ),
    ),
}

ALL_PHASE_CEILINGS: dict[str, PhaseCeiling] = {**PHASE_CEILINGS, **RETEST_PHASE_CEILINGS}


class ExploratoryLedgerError(RuntimeError):
    """Base fail-closed error for the persistent exploratory smoke ledger."""


class ExploratoryBudgetCapError(ExploratoryLedgerError):
    """Raised when a job, HTTP request, or proposed credit ceiling would be exceeded."""


class ExploratoryLedgerLockError(ExploratoryLedgerError):
    """Raised when the exploratory ledger flock cannot be acquired without blocking."""


class ExploratoryCheckpointRequiredError(ExploratoryLedgerError):
    """Raised when a previous job awaits mandatory operator 2dp balance confirmation."""


class ExploratoryAmbiguousReplayError(ExploratoryLedgerError):
    """Raised when attempting to replay a job with a consumed/ambiguous prior HTTP request."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_balance_2dp(raw: str | None, *, field_name: str = "balance") -> Decimal:
    """Strictly require an exact 2-decimal-place non-negative balance string (e.g. '100.00')."""
    if not isinstance(raw, str):
        raise ValueError(f"{field_name} must be an exact 2dp string (e.g. '100.00').")
    cleaned = raw.strip()
    if not BALANCE_2DP_RE.fullmatch(cleaned):
        raise ValueError(
            f"{field_name}={raw!r} must match ^\\d+\\.\\d{{2}}$ (exact 2 decimal places)."
        )
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal for {field_name}={raw!r}: {exc}") from None
    if dec < Decimal("0.00"):
        raise ValueError(f"{field_name} must be non-negative; got {cleaned}.")
    return dec


def _validate_phase_name(phase: str, allowed_phases: tuple[str, ...] | None = None) -> PhaseCeiling:
    valid = ALL_VALID_PHASES if allowed_phases is None else allowed_phases
    if phase not in ALL_PHASE_CEILINGS or phase not in valid:
        raise ValueError(f"Unknown exploratory phase {phase!r}; expected one of {valid}.")
    return ALL_PHASE_CEILINGS[phase]


def _guard_not_pilot_path(path: Path, *, label: str) -> None:
    if path.name in FORBIDDEN_PILOT_FILENAMES:
        raise ExploratoryLedgerError(
            f"Refusing to use scientific pilot artifact path for exploratory {label}: {path}. "
            "Exploratory smoke runs MUST use a separate ledger and log."
        )


def _canonical_json_bytes(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
        try:
            dir_fd = os.open(str(path.parent), os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def _append_jsonl_fsync(path: Path, record: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def _empty_phase_state(ceiling: PhaseCeiling) -> dict[str, Any]:
    return {
        "phase": ceiling.phase,
        "max_jobs": ceiling.max_jobs,
        "max_http_requests": ceiling.max_http_requests,
        "max_credits": f"{ceiling.max_credits:.2f}",
        "credit_unit": "hackathon_credits",
        "doc_ai_max_polls": ceiling.doc_ai_max_polls,
        "jobs_attempted": 0,
        "http_requests_attempted": 0,
        "completed_job_keys": [],
        "consumed_job_ids": [],
        "checkpointed_job_keys": [],
        "in_flight_requests": {},
        "ambiguous_consumed_requests": [],
        "credits_consumed": "0.00",
        "estimated_inr_excl_gst": "0.000000",
        "inr_credit_equivalence_verified": False,
        "balance_before": None,
        "last_confirmed_balance": None,
        "pending_checkpoint": None,
        "zero_debit_acks": [],
        "cross_phase_reconciliations": [],
        "halted_reason": None,
        "updated_utc": _utc_now(),
    }


def _compute_anchor_payload(
    state: Mapping[str, Any],
    *,
    sequence: int,
    phase_names: tuple[str, ...] = VALID_PHASES,
) -> dict[str, Any]:
    phases_wm: dict[str, dict[str, Any]] = {}
    for phase_name in phase_names:
        ps = state["phases"][phase_name]
        phases_wm[phase_name] = {
            "jobs_attempted": ps["jobs_attempted"],
            "http_requests_attempted": ps["http_requests_attempted"],
            "credits_consumed": ps["credits_consumed"],
            "completed_job_count": len(ps["completed_job_keys"]),
            "consumed_job_count": len(ps["consumed_job_ids"]),
            "checkpointed_job_count": len(ps["checkpointed_job_keys"]),
            "reconciliation_count": len(ps.get("cross_phase_reconciliations", [])),
        }
    return {
        "schema_version": EXPLORATORY_LEDGER_SCHEMA_VERSION,
        "ledger_sha256": _sha256_bytes(_canonical_json_bytes(state)),
        "sequence": sequence,
        "phases": phases_wm,
        "updated_utc": _utc_now(),
    }


class PersistentExploratoryLedger:
    """Separate, fail-closed persistent ledger for Phase 2, Phase 3 & 105B re-test runs."""

    def __init__(
        self,
        ledger_path: Path | str = DEFAULT_EXPLORATORY_LEDGER_PATH,
        *,
        log_path: Path | str = DEFAULT_EXPLORATORY_LOG_PATH,
        phase_names: tuple[str, ...] = VALID_PHASES,
    ) -> None:
        self.path = Path(ledger_path)
        self.log_path = Path(log_path)
        self.anchor_path = Path(f"{self.path}.anchor.json")
        self.lock_path = Path(f"{self.path}.lock")
        if not phase_names or any(p not in ALL_PHASE_CEILINGS for p in phase_names):
            raise ValueError(f"Invalid phase_names for ledger: {phase_names!r}.")
        self.phase_names: tuple[str, ...] = tuple(phase_names)
        _guard_not_pilot_path(self.path, label="ledger")
        _guard_not_pilot_path(self.log_path, label="log")
        _guard_not_pilot_path(self.anchor_path, label="anchor")
        _guard_not_pilot_path(self.lock_path, label="lock")

    @contextmanager
    def _file_lock(self) -> Iterator[None]:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ExploratoryLedgerLockError(
                    f"Exploratory ledger lock is currently held by another process: {self.lock_path}"
                ) from None
            try:
                yield
            finally:
                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
        finally:
            os.close(fd)

    def _read_jsonl_watermarks(self) -> dict[str, dict[str, Any]]:
        watermarks: dict[str, dict[str, Any]] = {
            p: {
                "job_starts": 0,
                "http_reserves": 0,
                "job_ids": set(),
                "http_attempt_ids": set(),
                "http_attempt_to_job": {},
                "http_resolved_ids": set(),
                "completed_job_ids": set(),
                "checkpointed_job_ids": set(),
                "credits_consumed_max": Decimal("0.00"),
                "reconciliation_events": 0,
                "event_count": 0,
            }
            for p in self.phase_names
        }
        if not self.log_path.is_file():
            return watermarks
        with self.log_path.open("r", encoding="utf-8") as fh:
            for lineno, raw in enumerate(fh, 1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError as exc:
                    raise ExploratoryLedgerError(
                        f"Corrupted exploratory JSONL at {self.log_path}:{lineno}: {exc}"
                    ) from None
                if not isinstance(rec, dict):
                    raise ExploratoryLedgerError(
                        f"Exploratory JSONL line {self.log_path}:{lineno} must be a JSON object."
                    )
                phase = rec.get("phase")
                if phase not in watermarks:
                    continue
                wm = watermarks[phase]
                wm["event_count"] += 1
                event = rec.get("event")
                if event == "job_reserved":
                    wm["job_starts"] += 1
                    if isinstance(rec.get("job_id"), str):
                        wm["job_ids"].add(rec["job_id"])
                elif event == "http_reserved":
                    wm["http_reserves"] += 1
                    aid = rec.get("attempt_id")
                    jid = rec.get("job_id")
                    if isinstance(aid, str):
                        wm["http_attempt_ids"].add(aid)
                        if isinstance(jid, str):
                            wm["http_attempt_to_job"][aid] = jid
                elif event in ("http_resolved", "http_ambiguous_consumed"):
                    aid = rec.get("attempt_id")
                    if isinstance(aid, str):
                        wm["http_resolved_ids"].add(aid)
                elif event == "job_completed":
                    if isinstance(rec.get("job_id"), str):
                        wm["completed_job_ids"].add(rec["job_id"])
                elif event == "checkpoint_confirmed":
                    if isinstance(rec.get("job_id"), str):
                        wm["checkpointed_job_ids"].add(rec["job_id"])
                elif event == "cross_phase_balance_reconciled":
                    wm["reconciliation_events"] += 1
                    if isinstance(rec.get("credits_consumed_total"), str):
                        try:
                            val = validate_balance_2dp(
                                rec["credits_consumed_total"],
                                field_name="jsonl.credits_consumed_total",
                            )
                            if val > wm["credits_consumed_max"]:
                                wm["credits_consumed_max"] = val
                        except ValueError:
                            raise ExploratoryLedgerError(
                                f"Invalid credits_consumed_total in JSONL line {lineno}."
                            ) from None
        return watermarks

    def _read_anchor(self) -> dict[str, Any] | None:
        if not self.anchor_path.is_file():
            return None
        try:
            data = json.loads(self.anchor_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ExploratoryLedgerError(
                f"Corrupted exploratory ledger anchor at {self.anchor_path}: {exc}"
            ) from None
        if not isinstance(data, dict) or data.get("schema_version") != EXPLORATORY_LEDGER_SCHEMA_VERSION:
            raise ExploratoryLedgerError(
                f"Invalid exploratory anchor schema at {self.anchor_path}."
            )
        if not isinstance(data.get("phases"), dict):
            raise ExploratoryLedgerError(f"Exploratory anchor missing 'phases': {self.anchor_path}.")
        if not _is_strict_int(data.get("sequence")) or data["sequence"] < 0:
            raise ExploratoryLedgerError(f"Exploratory anchor invalid sequence: {self.anchor_path}.")
        return data

    def _validate_state_locked(self, state: Any) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise ExploratoryLedgerError("Exploratory ledger must be a JSON object.")
        if state.get("schema_version") != EXPLORATORY_LEDGER_SCHEMA_VERSION:
            raise ExploratoryLedgerError(
                f"Exploratory ledger schema mismatch: expected {EXPLORATORY_LEDGER_SCHEMA_VERSION!r}, "
                f"got {state.get('schema_version')!r}."
            )
        if not _is_strict_int(state.get("sequence")) or state["sequence"] < 0:
            raise ExploratoryLedgerError("Exploratory ledger missing valid non-negative integer sequence.")
        phases = state.get("phases")
        if not isinstance(phases, dict) or set(phases.keys()) != set(self.phase_names):
            raise ExploratoryLedgerError(
                f"Exploratory ledger must contain exact phases {list(self.phase_names)}."
            )

        for phase_name in self.phase_names:
            ceiling = ALL_PHASE_CEILINGS[phase_name]
            ps = phases[phase_name]
            if not isinstance(ps, dict):
                raise ExploratoryLedgerError(f"Ledger phase {phase_name!r} must be a JSON object.")
            # Ceilings can never be tampered upward.
            if ps.get("max_jobs") != ceiling.max_jobs:
                raise ExploratoryLedgerError(
                    f"Tampered max_jobs for {phase_name}: {ps.get('max_jobs')!r} != {ceiling.max_jobs}."
                )
            if ps.get("max_http_requests") != ceiling.max_http_requests:
                raise ExploratoryLedgerError(
                    f"Tampered max_http_requests for {phase_name}: "
                    f"{ps.get('max_http_requests')!r} != {ceiling.max_http_requests}."
                )
            if ps.get("max_credits") != f"{ceiling.max_credits:.2f}":
                raise ExploratoryLedgerError(
                    f"Tampered max_credits for {phase_name}: "
                    f"{ps.get('max_credits')!r} != {ceiling.max_credits:.2f}."
                )
            if ps.get("credit_unit") != "hackathon_credits":
                raise ExploratoryLedgerError(
                    f"Invalid credit_unit for {phase_name}: {ps.get('credit_unit')!r}."
                )
            if ps.get("inr_credit_equivalence_verified") is not False:
                raise ExploratoryLedgerError(
                    f"Invalid inr_credit_equivalence_verified for {phase_name}: must be False."
                )
            jobs_attempted = ps.get("jobs_attempted")
            http_attempted = ps.get("http_requests_attempted")
            if not _is_strict_int(jobs_attempted) or not (0 <= jobs_attempted <= ceiling.max_jobs):
                raise ExploratoryLedgerError(
                    f"Invalid jobs_attempted for {phase_name}: {jobs_attempted!r}."
                )
            if not _is_strict_int(http_attempted) or not (0 <= http_attempted <= ceiling.max_http_requests):
                raise ExploratoryLedgerError(
                    f"Invalid http_requests_attempted for {phase_name}: {http_attempted!r}."
                )
            try:
                consumed = validate_balance_2dp(
                    ps.get("credits_consumed"), field_name=f"{phase_name}.credits_consumed"
                )
            except ValueError as exc:
                raise ExploratoryLedgerError(str(exc)) from None
            if consumed < Decimal("0.00"):
                raise ExploratoryLedgerError(f"Negative credits_consumed in {phase_name}.")
            if ps.get("balance_before") is not None:
                validate_balance_2dp(ps["balance_before"], field_name=f"{phase_name}.balance_before")
            if ps.get("last_confirmed_balance") is not None:
                validate_balance_2dp(
                    ps["last_confirmed_balance"], field_name=f"{phase_name}.last_confirmed_balance"
                )
            for list_key in (
                "completed_job_keys",
                "consumed_job_ids",
                "checkpointed_job_keys",
                "ambiguous_consumed_requests",
                "zero_debit_acks",
            ):
                if not isinstance(ps.get(list_key), list):
                    raise ExploratoryLedgerError(f"Ledger {phase_name}.{list_key} must be a list.")
            if not isinstance(ps.get("in_flight_requests"), dict):
                raise ExploratoryLedgerError(f"Ledger {phase_name}.in_flight_requests must be an object.")
            # Backward-compatible: historical ledgers may omit cross_phase_reconciliations.
            if "cross_phase_reconciliations" in ps and not isinstance(ps["cross_phase_reconciliations"], list):
                raise ExploratoryLedgerError(
                    f"Ledger {phase_name}.cross_phase_reconciliations must be a list."
                )

        # Cross-check against .anchor.json sidecar (anti-rollback / anti-reset).
        anchor = self._read_anchor()
        if anchor is not None:
            if state["sequence"] < anchor["sequence"]:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger rollback detected: sequence {state['sequence']} < "
                    f"anchor sequence {anchor['sequence']}."
                )
            for phase_name in self.phase_names:
                ps = phases[phase_name]
                ap = anchor["phases"].get(phase_name)
                if not isinstance(ap, dict):
                    raise ExploratoryLedgerError(f"Anchor missing phase {phase_name!r}.")
                if ps["jobs_attempted"] < int(ap.get("jobs_attempted", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: jobs_attempted "
                        f"{ps['jobs_attempted']} < anchor {ap.get('jobs_attempted')}."
                    )
                if ps["http_requests_attempted"] < int(ap.get("http_requests_attempted", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: http_requests_attempted "
                        f"{ps['http_requests_attempted']} < anchor {ap.get('http_requests_attempted')}."
                    )
                anchor_credits = validate_balance_2dp(
                    ap.get("credits_consumed", "0.00"),
                    field_name=f"anchor.{phase_name}.credits_consumed",
                )
                ledger_credits = validate_balance_2dp(
                    ps["credits_consumed"], field_name=f"{phase_name}.credits_consumed"
                )
                if ledger_credits < anchor_credits:
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: credits_consumed "
                        f"{ledger_credits:.2f} < anchor {anchor_credits:.2f}."
                    )
                if len(ps["completed_job_keys"]) < int(ap.get("completed_job_count", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: completed_job_keys shrunk."
                    )
                if len(ps["consumed_job_ids"]) < int(ap.get("consumed_job_count", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: consumed_job_ids shrunk."
                    )
                if len(ps["checkpointed_job_keys"]) < int(ap.get("checkpointed_job_count", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: checkpointed_job_keys shrunk."
                    )
                if len(ps.get("cross_phase_reconciliations", [])) < int(ap.get("reconciliation_count", 0)):
                    raise ExploratoryLedgerError(
                        f"Exploratory ledger rollback for {phase_name}: cross_phase_reconciliations shrunk."
                    )

        # Cross-check against append-only JSONL watermarks.
        watermarks = self._read_jsonl_watermarks()
        for phase_name in self.phase_names:
            ps = phases[phase_name]
            wm = watermarks[phase_name]
            if len(ps.get("cross_phase_reconciliations", [])) < wm["reconciliation_events"]:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger reconciliation drift/partial crash for {phase_name}: "
                    f"ledger has {len(ps.get('cross_phase_reconciliations', []))} records < "
                    f"JSONL cross_phase_balance_reconciled count {wm['reconciliation_events']}."
                )
            if ps["jobs_attempted"] < wm["job_starts"]:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger count drop for {phase_name}: jobs_attempted "
                    f"{ps['jobs_attempted']} < JSONL job_reserved count {wm['job_starts']}."
                )
            if ps["http_requests_attempted"] < wm["http_reserves"]:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger count drop for {phase_name}: http_requests_attempted "
                    f"{ps['http_requests_attempted']} < JSONL http_reserved count {wm['http_reserves']}."
                )
            ledger_credits = validate_balance_2dp(
                ps["credits_consumed"], field_name=f"{phase_name}.credits_consumed"
            )
            if ledger_credits < wm["credits_consumed_max"]:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger credit drop for {phase_name}: credits_consumed "
                    f"{ledger_credits:.2f} < JSONL watermark {wm['credits_consumed_max']:.2f}."
                )
            consumed_set = set(ps["consumed_job_ids"])
            missing_jobs = wm["job_ids"] - consumed_set
            if missing_jobs:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger missing consumed job IDs recorded in JSONL for "
                    f"{phase_name}: {sorted(missing_jobs)}."
                )
        return state

    def _load_locked(self) -> dict[str, Any]:
        has_ledger = self.path.is_file()
        has_anchor = self.anchor_path.is_file()
        has_jsonl = self.log_path.is_file() and self.log_path.stat().st_size > 0
        if not has_ledger:
            if has_anchor or has_jsonl:
                raise ExploratoryLedgerError(
                    f"Exploratory ledger {self.path} is MISSING/DELETED while sidecar artifacts exist "
                    f"(anchor={has_anchor}, jsonl={has_jsonl}). Fail-closed: refusing to recreate."
                )
            raise ExploratoryLedgerError(
                f"Exploratory ledger {self.path} is not initialized. "
                "Run explicitly with --init-ledger before any live run."
            )
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ExploratoryLedgerError(
                f"Corrupted exploratory ledger at {self.path}: {exc}"
            ) from None
        return self._validate_state_locked(raw)

    def _persist_locked(self, state: dict[str, Any], *, jsonl_event: dict[str, Any] | None = None) -> None:
        state["sequence"] = int(state["sequence"]) + 1
        state["updated_utc"] = _utc_now()
        if jsonl_event is not None:
            event_row = {
                "sequence": state["sequence"],
                "utc_timestamp": state["updated_utc"],
                **jsonl_event,
            }
            _append_jsonl_fsync(self.log_path, event_row)
        _atomic_write_json(self.path, state)
        anchor = _compute_anchor_payload(state, sequence=state["sequence"], phase_names=self.phase_names)
        _atomic_write_json(self.anchor_path, anchor)

    def initialize_ledger(self) -> dict[str, Any]:
        """Explicitly initialize a brand-new exploratory ledger. Refuses overwrite/recreation."""
        with self._file_lock():
            if self.path.exists():
                raise ExploratoryLedgerError(
                    f"Refusing to overwrite existing exploratory ledger: {self.path}."
                )
            if self.anchor_path.exists():
                raise ExploratoryLedgerError(
                    f"Refusing to initialize exploratory ledger {self.path}: "
                    f"anchor sidecar already exists at {self.anchor_path} (possible deletion/reset)."
                )
            if self.log_path.is_file() and self.log_path.stat().st_size > 0:
                raise ExploratoryLedgerError(
                    f"Refusing to initialize exploratory ledger {self.path}: "
                    f"non-empty JSONL log already exists at {self.log_path} (possible deletion/reset)."
                )
            now = _utc_now()
            state: dict[str, Any] = {
                "schema_version": EXPLORATORY_LEDGER_SCHEMA_VERSION,
                "sequence": 0,
                "created_utc": now,
                "updated_utc": now,
                "trust_boundary_note": LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE,
                "detection_only_budget_disclaimer": DETECTION_ONLY_BUDGET_DISCLAIMER,
                "inr_credit_equivalence_verified": False,
                "phases": {
                    p: _empty_phase_state(ALL_PHASE_CEILINGS[p]) for p in self.phase_names
                },
            }
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": "system",
                    "event": "ledger_initialized",
                    "schema_version": EXPLORATORY_LEDGER_SCHEMA_VERSION,
                },
            )
            return state

    def load_state(self) -> dict[str, Any]:
        """Load and strictly validate ledger state under exclusive lock."""
        with self._file_lock():
            return self._load_locked()

    def get_phase_state(self, phase: str) -> dict[str, Any]:
        _validate_phase_name(phase, self.phase_names)
        return self.load_state()["phases"][phase]

    def assert_no_unresolved_checkpoints(self) -> None:
        """Block execution across ledgers when ANY phase here has pending/in-flight state."""
        if not self.exists_and_consistent():
            return
        state = self.load_state()
        for phase_name in self.phase_names:
            ps = state["phases"][phase_name]
            if ps["in_flight_requests"]:
                raise ExploratoryCheckpointRequiredError(
                    f"Cross-ledger guard blocked execution: ledger {self.path} phase {phase_name!r} "
                    f"has unresolved in_flight HTTP requests {sorted(ps['in_flight_requests'].keys())}."
                )
            if ps["pending_checkpoint"] is not None:
                pending_job = ps["pending_checkpoint"].get("job_id")
                raise ExploratoryCheckpointRequiredError(
                    f"Cross-ledger guard blocked execution: ledger {self.path} phase {phase_name!r} "
                    f"has an unresolved 2dp balance checkpoint for job {pending_job!r}. "
                    "Close it with --balance-after <X.XX> --ack-checkpoint --ack-detection-only-budget first."
                )

    def exists_and_consistent(self) -> bool:
        if not self.path.is_file():
            if self.anchor_path.exists() or (self.log_path.is_file() and self.log_path.stat().st_size > 0):
                raise ExploratoryLedgerError(
                    f"Exploratory ledger {self.path} missing while anchor/JSONL exists (fail-closed)."
                )
            return False
        self.load_state()
        return True

    def reconcile_in_flight_as_consumed(self, phase: str) -> list[dict[str, Any]]:
        """Mark any leftover `in_flight` HTTP requests as ambiguous/CONSUMED (never auto-replayed)."""
        _validate_phase_name(phase, self.phase_names)
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            if not ps["in_flight_requests"]:
                return []
            consumed_records: list[dict[str, Any]] = []
            for attempt_id, info in list(ps["in_flight_requests"].items()):
                rec = {
                    **info,
                    "attempt_id": attempt_id,
                    "outcome": "ambiguous_consumed_on_recovery",
                    "reconciled_utc": _utc_now(),
                    "auto_replay_allowed": False,
                }
                ps["ambiguous_consumed_requests"].append(rec)
                jid = info.get("job_id")
                if isinstance(jid, str) and jid not in ps["consumed_job_ids"]:
                    ps["consumed_job_ids"].append(jid)
                del ps["in_flight_requests"][attempt_id]
                consumed_records.append(rec)
                self._persist_locked(
                    state,
                    jsonl_event={
                        "phase": phase,
                        "event": "http_ambiguous_consumed",
                        "attempt_id": attempt_id,
                        "job_id": info.get("job_id"),
                        "method": info.get("method"),
                        "endpoint": info.get("endpoint"),
                        "reason": "interrupted_in_flight_never_auto_replayed",
                    },
                )
            return consumed_records

    def bind_phase_balance_before(self, phase: str, balance_before: str) -> dict[str, Any]:
        """Bind or verify the starting 2dp balance for a phase."""
        ceiling = _validate_phase_name(phase, self.phase_names)
        bal = validate_balance_2dp(balance_before, field_name="balance_before")
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            if ps["halted_reason"]:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} is HALTED: {ps['halted_reason']}"
                )
            credits_consumed = validate_balance_2dp(ps["credits_consumed"], field_name="credits_consumed")
            if credits_consumed > ceiling.max_credits:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} credits_consumed ({credits_consumed:.2f}) exceeds ceiling "
                    f"({ceiling.max_credits:.2f})."
                )
            if ps["balance_before"] is None:
                ps["balance_before"] = f"{bal:.2f}"
                ps["last_confirmed_balance"] = f"{bal:.2f}"
                self._persist_locked(
                    state,
                    jsonl_event={
                        "phase": phase,
                        "event": "balance_before_recorded",
                        "balance_before": f"{bal:.2f}",
                        "credit_unit": "hackathon_credits",
                    },
                )
            else:
                expected = ps["last_confirmed_balance"] or ps["balance_before"]
                if f"{bal:.2f}" != expected:
                    raise ExploratoryLedgerError(
                        f"Provided --balance-before={bal:.2f} does not match last confirmed "
                        f"balance {expected} for phase {phase}."
                    )
            return dict(ps)

    def reserve_job_start(
        self,
        phase: str,
        job_id: str,
        *,
        product_id: str,
        language: str,
        estimated_inr_excl_gst: Decimal = Decimal("0.00"),
    ) -> dict[str, Any]:
        """Reserve one job slot pre-execution, enforcing checkpoint, cap, and anti-replay gates."""
        ceiling = _validate_phase_name(phase, self.phase_names)
        if not isinstance(job_id, str) or not job_id.strip():
            raise ValueError("job_id must be a non-empty string.")
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            if ps["halted_reason"]:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} is HALTED: {ps['halted_reason']}"
                )
            if ps["pending_checkpoint"] is not None:
                pending_job = ps["pending_checkpoint"].get("job_id")
                raise ExploratoryCheckpointRequiredError(
                    f"Mandatory 2dp balance checkpoint pending for job {pending_job!r} in {phase}. "
                    "Record --balance-after <X.XX> --ack-checkpoint --ack-detection-only-budget "
                    "before starting another job."
                )
            if ps["in_flight_requests"]:
                raise ExploratoryAmbiguousReplayError(
                    f"Phase {phase} has unresolved in_flight HTTP requests "
                    f"{sorted(ps['in_flight_requests'].keys())}. Reconcile them as consumed; "
                    "never auto-replay."
                )
            if job_id in ps["completed_job_keys"]:
                raise ExploratoryAmbiguousReplayError(
                    f"Job {job_id!r} in {phase} is already completed; refusing duplicate execution."
                )
            if job_id in ps["consumed_job_ids"]:
                raise ExploratoryAmbiguousReplayError(
                    f"Job {job_id!r} in {phase} was already reserved/consumed (possibly interrupted); "
                    "refusing automatic replay."
                )
            credits_consumed = validate_balance_2dp(ps["credits_consumed"], field_name="credits_consumed")
            if credits_consumed > ceiling.max_credits:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} credit cap exceeded ({credits_consumed:.2f} > {ceiling.max_credits:.2f})."
                )
            if ps["jobs_attempted"] >= ceiling.max_jobs:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} job ceiling reached ({ps['jobs_attempted']}/{ceiling.max_jobs})."
                )
            ps["jobs_attempted"] += 1
            ps["consumed_job_ids"].append(job_id)
            prev_inr = Decimal(str(ps.get("estimated_inr_excl_gst", "0.000000")))
            ps["estimated_inr_excl_gst"] = f"{(prev_inr + estimated_inr_excl_gst):.6f}"
            ps["updated_utc"] = _utc_now()
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": phase,
                    "event": "job_reserved",
                    "job_id": job_id,
                    "product_id": product_id,
                    "language": language,
                    "jobs_attempted": ps["jobs_attempted"],
                    "max_jobs": ceiling.max_jobs,
                    "estimated_inr_excl_gst": f"{estimated_inr_excl_gst:.6f}",
                },
            )
            return dict(ps)

    def reserve_http_request(
        self,
        phase: str,
        job_id: str,
        *,
        method: str,
        endpoint: str,
    ) -> str:
        """Reserve ONE outbound HTTP request pre-send and mark it `in_flight`."""
        ceiling = _validate_phase_name(phase, self.phase_names)
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            if ps["halted_reason"]:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} is HALTED: {ps['halted_reason']}"
                )
            if ps["http_requests_attempted"] >= ceiling.max_http_requests:
                raise ExploratoryBudgetCapError(
                    f"Phase {phase} global HTTP ceiling reached "
                    f"({ps['http_requests_attempted']}/{ceiling.max_http_requests}) pre-send for "
                    f"{method} {endpoint} (job={job_id})."
                )
            ps["http_requests_attempted"] += 1
            attempt_id = f"{phase}:{job_id}:http-{ps['http_requests_attempted']:03d}"
            ps["in_flight_requests"][attempt_id] = {
                "job_id": job_id,
                "method": method.upper(),
                "endpoint": endpoint,
                "started_utc": _utc_now(),
                "status": "in_flight",
            }
            if job_id not in ps["consumed_job_ids"]:
                ps["consumed_job_ids"].append(job_id)
            ps["updated_utc"] = _utc_now()
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": phase,
                    "event": "http_reserved",
                    "attempt_id": attempt_id,
                    "job_id": job_id,
                    "method": method.upper(),
                    "endpoint": endpoint,
                    "http_requests_attempted": ps["http_requests_attempted"],
                    "max_http_requests": ceiling.max_http_requests,
                },
            )
            return attempt_id

    def finalize_http_request(
        self,
        phase: str,
        attempt_id: str,
        *,
        outcome: str,
        http_status: int | None = None,
        error_type: str | None = None,
    ) -> None:
        """Clear an `in_flight` HTTP entry after a definitive response or local failure."""
        _validate_phase_name(phase, self.phase_names)
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            in_flight = ps["in_flight_requests"].pop(attempt_id, None)
            if outcome == "ambiguous_consumed" and in_flight is not None:
                ps["ambiguous_consumed_requests"].append(
                    {
                        **in_flight,
                        "attempt_id": attempt_id,
                        "outcome": outcome,
                        "error_type": error_type,
                        "resolved_utc": _utc_now(),
                        "auto_replay_allowed": False,
                    }
                )
            ps["updated_utc"] = _utc_now()
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": phase,
                    "event": "http_ambiguous_consumed" if outcome == "ambiguous_consumed" else "http_resolved",
                    "attempt_id": attempt_id,
                    "job_id": in_flight.get("job_id") if isinstance(in_flight, dict) else None,
                    "outcome": outcome,
                    "http_status": http_status,
                    "error_type": error_type,
                },
            )

    def mark_job_finished_and_require_checkpoint(
        self,
        phase: str,
        job_id: str,
        *,
        status: str,
        product_id: str,
        http_requests_for_job: int,
        estimated_inr_excl_gst_delta: Decimal | None = None,
        usage_accounting_status: str = "MEASURED",
        rejected_usage: Mapping[str, Any] | None = None,
        error_summary: str | None = None,
    ) -> dict[str, Any]:
        """Record job outcome and enforce mandatory operator 2dp balance checkpoint before next job."""
        _validate_phase_name(phase, self.phase_names)
        if usage_accounting_status not in ("MEASURED", "ESTIMATED_FROM_AUDIO_DURATION", "UNKNOWN"):
            raise ValueError(f"Invalid usage_accounting_status: {usage_accounting_status!r}.")
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            if status == "ok" and job_id not in ps["completed_job_keys"]:
                ps["completed_job_keys"].append(job_id)
            job_est_str = "UNKNOWN"
            if (
                usage_accounting_status in ("MEASURED", "ESTIMATED_FROM_AUDIO_DURATION")
                and estimated_inr_excl_gst_delta is not None
            ):
                job_est_str = f"{estimated_inr_excl_gst_delta:.6f}"
                if estimated_inr_excl_gst_delta > Decimal("0"):
                    prev_inr = Decimal(str(ps.get("estimated_inr_excl_gst", "0.000000")))
                    ps["estimated_inr_excl_gst"] = f"{(prev_inr + estimated_inr_excl_gst_delta):.6f}"
            pending: dict[str, Any] = {
                "job_id": job_id,
                "product_id": product_id,
                "job_status": status,
                "http_requests_for_job": http_requests_for_job,
                "usage_accounting_status": usage_accounting_status,
                "estimated_inr_excl_gst_for_job": job_est_str,
                "balance_before_job": ps["last_confirmed_balance"],
                "created_utc": _utc_now(),
                "error_summary": error_summary,
                "detection_only_disclaimer": DETECTION_ONLY_BUDGET_DISCLAIMER,
            }
            if rejected_usage is not None:
                pending["rejected_usage"] = dict(rejected_usage)
            ps["pending_checkpoint"] = pending
            ps["updated_utc"] = _utc_now()
            jsonl_event: dict[str, Any] = {
                "phase": phase,
                "event": "job_completed" if status == "ok" else "job_failed",
                "job_id": job_id,
                "product_id": product_id,
                "status": status,
                "http_requests_for_job": http_requests_for_job,
                "usage_accounting_status": usage_accounting_status,
                "estimated_inr_excl_gst_for_job": job_est_str,
                "checkpoint_required": True,
            }
            if rejected_usage is not None:
                jsonl_event["rejected_usage"] = dict(rejected_usage)
            self._persist_locked(state, jsonl_event=jsonl_event)
            return dict(ps)

    def confirm_checkpoint(
        self,
        phase: str,
        *,
        balance_after: str,
        ack_checkpoint: bool,
        ack_detection_only_budget: bool,
        ack_sub_resolution_debit: bool = False,
        job_id: str | None = None,
    ) -> dict[str, Any]:
        """Confirm a pending per-job 2dp dashboard balance checkpoint.

        Tracks observed 2dp hackathon-credit debits strictly separately from INR estimates
        (ZERO INR-vs-credit comparison). Halts the phase fail-closed if cumulative phase
        credits exceed the phase ceiling (`3.00` for Phase 2, `2.00` for Phase 3).
        """
        ceiling = _validate_phase_name(phase, self.phase_names)
        after_dec = validate_balance_2dp(balance_after, field_name="balance_after")
        if not ack_checkpoint:
            raise ExploratoryCheckpointRequiredError(
                "Confirming a per-job checkpoint requires --ack-checkpoint."
            )
        if not ack_detection_only_budget:
            raise ExploratoryCheckpointRequiredError(
                "Confirming a per-job checkpoint requires --ack-detection-only-budget "
                f"({DETECTION_ONLY_BUDGET_DISCLAIMER})"
            )

        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            pending = ps["pending_checkpoint"]
            if pending is None:
                raise ExploratoryLedgerError(f"No pending checkpoint exists for phase {phase}.")
            pending_job_id = str(pending["job_id"])
            if job_id is not None and job_id != pending_job_id:
                raise ExploratoryLedgerError(
                    f"Checkpoint job mismatch for {phase}: expected {pending_job_id!r}, got {job_id!r}."
                )
            prev_raw = ps["last_confirmed_balance"]
            if prev_raw is None:
                raise ExploratoryLedgerError(
                    f"Cannot compute checkpoint debit for {phase}: balance_before not recorded."
                )
            prev_dec = validate_balance_2dp(prev_raw, field_name="last_confirmed_balance")
            debit = prev_dec - after_dec
            if debit < Decimal("0.00"):
                raise ExploratoryLedgerError(
                    f"Invalid balance reading: balance_after ({after_dec:.2f}) exceeds "
                    f"previous confirmed balance ({prev_dec:.2f}). Refusing negative debit."
                )
            if debit == Decimal("0.00") and not ack_sub_resolution_debit:
                raise ExploratoryCheckpointRequiredError(
                    f"Observed debit for job {pending_job_id!r} is 0.00 hackathon credits "
                    "(possible sub-resolution rounding or delayed billing). Pass "
                    "--ack-sub-resolution-debit to explicitly acknowledge."
                )

            prev_total = validate_balance_2dp(ps["credits_consumed"], field_name="credits_consumed")
            new_total = prev_total + debit
            ps["credits_consumed"] = f"{new_total:.2f}"
            ps["last_confirmed_balance"] = f"{after_dec:.2f}"
            if debit == Decimal("0.00"):
                ps["zero_debit_acks"].append(
                    {
                        "job_id": pending_job_id,
                        "balance": f"{after_dec:.2f}",
                        "acknowledged_utc": _utc_now(),
                    }
                )
            if pending_job_id not in ps["checkpointed_job_keys"]:
                ps["checkpointed_job_keys"].append(pending_job_id)
            ps["pending_checkpoint"] = None

            cap_exceeded = new_total > ceiling.max_credits
            if cap_exceeded:
                ps["halted_reason"] = (
                    f"Observed credits_consumed ({new_total:.2f}) exceeded phase ceiling "
                    f"({ceiling.max_credits:.2f} hackathon credits) after job {pending_job_id!r}."
                )

            self._persist_locked(
                state,
                jsonl_event={
                    "phase": phase,
                    "event": "checkpoint_confirmed",
                    "job_id": pending_job_id,
                    "balance_before_job": f"{prev_dec:.2f}",
                    "balance_after_job": f"{after_dec:.2f}",
                    "debit_credits": f"{debit:.2f}",
                    "credits_consumed_total": f"{new_total:.2f}",
                    "max_credits": f"{ceiling.max_credits:.2f}",
                    "credit_unit": "hackathon_credits",
                    "sub_resolution_zero_debit_acked": debit == Decimal("0.00"),
                    "inr_credit_equivalence_verified": False,
                    "cap_exceeded": cap_exceeded,
                },
            )
            if cap_exceeded:
                raise ExploratoryBudgetCapError(str(ps["halted_reason"]))
            return dict(ps)

    def halt_phase(self, phase: str, *, reason: str) -> None:
        _validate_phase_name(phase, self.phase_names)
        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][phase]
            ps["halted_reason"] = reason
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": phase,
                    "event": "phase_halted",
                    "reason": reason,
                },
            )

    def _read_phase_checkpoints(self, log_path: Path, phase_name: str) -> list[dict[str, Any]]:
        """Read all `checkpoint_confirmed` events for one phase in exact log order."""
        if not log_path.is_file():
            raise ExploratoryLedgerError(f"Source JSONL log missing: {log_path}")
        events: list[dict[str, Any]] = []
        with log_path.open("r", encoding="utf-8") as fh:
            for lineno, raw in enumerate(fh, 1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError as exc:
                    raise ExploratoryLedgerError(
                        f"Corrupted source JSONL at {log_path}:{lineno}: {exc}"
                    ) from None
                if not isinstance(rec, dict):
                    raise ExploratoryLedgerError(
                        f"Source JSONL line {log_path}:{lineno} must be a JSON object."
                    )
                if rec.get("phase") == phase_name and rec.get("event") == "checkpoint_confirmed":
                    events.append(rec)
        return events

    @staticmethod
    def _parse_aware_utc(ts: Any, *, label: str) -> datetime:
        if not isinstance(ts, str) or not ts.strip():
            raise ExploratoryLedgerError(f"Missing UTC timestamp for {label}.")
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ExploratoryLedgerError(f"Invalid UTC timestamp for {label}: {exc}") from None
        if dt.tzinfo is None:
            raise ExploratoryLedgerError(f"Timestamp must be timezone-aware UTC for {label}.")
        return dt.astimezone(timezone.utc)

    def reconcile_cross_phase_balance(
        self,
        target_phase: str,
        *,
        expected_new_balance: str,
        sibling_links: tuple[tuple[Path | str, Path | str, tuple[str, ...], str], ...],
        reconciliation_id: str | None = None,
    ) -> dict[str, Any]:
        """Advance `last_confirmed_balance` strictly from a verified sibling checkpoint chain.

        Never modifies `credits_consumed`, `balance_before`, job/HTTP counters, ceilings,
        or historical receipts. Caller must hold the shared `AccountExecutionLock`.
        """
        _validate_phase_name(target_phase, self.phase_names)
        target_dec = validate_balance_2dp(expected_new_balance, field_name="expected_new_balance")
        if not sibling_links:
            raise ExploratoryLedgerError("Cross-phase reconciliation requires at least one sibling link.")

        seen_sources: set[tuple[Path, str]] = set()
        self_resolved = self.path.resolve()

        with self._file_lock():
            state = self._load_locked()
            ps = state["phases"][target_phase]
            if ps["in_flight_requests"]:
                raise ExploratoryCheckpointRequiredError(
                    f"Target phase {target_phase!r} has unresolved in_flight requests."
                )
            if ps["pending_checkpoint"] is not None:
                raise ExploratoryCheckpointRequiredError(
                    f"Target phase {target_phase!r} has unresolved pending_checkpoint."
                )
            if ps["halted_reason"]:
                raise ExploratoryBudgetCapError(
                    f"Target phase {target_phase!r} is HALTED: {ps['halted_reason']}"
                )
            if ps["last_confirmed_balance"] is None:
                raise ExploratoryLedgerError(
                    f"Target phase {target_phase!r} has no recorded last_confirmed_balance."
                )

            target_ckpts = self._read_phase_checkpoints(self.log_path, target_phase)
            if not target_ckpts:
                raise ExploratoryLedgerError(
                    f"Target phase {target_phase!r} has no confirmed checkpoint events."
                )
            last_target_ckpt = target_ckpts[-1]
            running_bal = validate_balance_2dp(
                ps["last_confirmed_balance"], field_name=f"{target_phase}.last_confirmed_balance"
            )
            last_target_after = validate_balance_2dp(
                last_target_ckpt.get("balance_after_job"),
                field_name=f"{target_phase}.last_checkpoint.balance_after_job",
            )
            if last_target_after != running_bal:
                raise ExploratoryLedgerError(
                    f"Target phase {target_phase!r} last_confirmed_balance ({running_bal:.2f}) "
                    f"does not match its last checkpoint balance_after_job ({last_target_after:.2f})."
                )
            prev_boundary_utc = self._parse_aware_utc(
                last_target_ckpt.get("utc_timestamp"), label=f"{target_phase}.last_checkpoint"
            )
            start_bal = running_bal
            credits_consumed_unchanged = ps["credits_consumed"]

            existing_recs: list[dict[str, Any]] = list(ps.get("cross_phase_reconciliations", []))
            existing_ids: set[str] = {
                str(r.get("reconciliation_id")) for r in existing_recs if isinstance(r, dict)
            }
            existing_digests: set[str] = {
                str(r.get("chain_digest")) for r in existing_recs if isinstance(r, dict)
            }
            existing_ckpt_ids: set[str] = set()
            existing_ev_hashes: set[str] = set()
            for r in existing_recs:
                if not isinstance(r, dict):
                    continue
                for lk in r.get("source_links", []):
                    if isinstance(lk, dict):
                        if isinstance(lk.get("checkpoint_event_sha256"), str):
                            existing_ev_hashes.add(lk["checkpoint_event_sha256"])
                        for cid in lk.get("stable_checkpoint_ids", []):
                            if isinstance(cid, str):
                                existing_ckpt_ids.add(cid)

            link_records: list[dict[str, Any]] = []
            canonical_chain_inputs: list[dict[str, Any]] = []
            total_sibling_debit = Decimal("0.00")

            for raw_lp, raw_logp, sib_phases, src_phase in sibling_links:
                lp = Path(raw_lp)
                logp = Path(raw_logp)
                resolved_pair = (lp.resolve(), src_phase)
                if resolved_pair in seen_sources:
                    raise ExploratoryLedgerError(
                        f"Duplicate sibling source in reconciliation chain: {lp}:{src_phase}."
                    )
                seen_sources.add(resolved_pair)
                if resolved_pair == (self_resolved, target_phase):
                    raise ExploratoryLedgerError("Target phase cannot reconcile against itself.")

                # Load & validate sibling without self-deadlocking flock on shared ledger file.
                if lp.resolve() == self_resolved:
                    if set(sib_phases) != set(self.phase_names):
                        raise ExploratoryLedgerError(
                            f"Shared-ledger sibling phases {list(sib_phases)} do not match "
                            f"{list(self.phase_names)}."
                        )
                    src_state = state
                else:
                    sib_ledger = PersistentExploratoryLedger(
                        lp, log_path=logp, phase_names=sib_phases
                    )
                    if not sib_ledger.exists_and_consistent():
                        raise ExploratoryLedgerError(f"Sibling ledger missing: {lp}")
                    src_state = sib_ledger.load_state()

                if src_phase not in src_state["phases"]:
                    raise ExploratoryLedgerError(f"Sibling phase {src_phase!r} missing in {lp}.")
                # Verify ALL phases in this sibling ledger have no unresolved checkpoints or in-flight calls.
                for sp_name in sib_phases:
                    sp_obj = src_state["phases"][sp_name]
                    if sp_obj["in_flight_requests"]:
                        raise ExploratoryCheckpointRequiredError(
                            f"Sibling ledger {lp} phase {sp_name!r} has unresolved in_flight requests."
                        )
                    if sp_obj["pending_checkpoint"] is not None:
                        raise ExploratoryCheckpointRequiredError(
                            f"Sibling ledger {lp} phase {sp_name!r} has unresolved pending_checkpoint."
                        )

                src_ps = src_state["phases"][src_phase]
                if src_ps["halted_reason"]:
                    raise ExploratoryBudgetCapError(
                        f"Sibling phase {src_phase!r} is HALTED: {src_ps['halted_reason']}"
                    )
                if src_ps["balance_before"] is None or src_ps["last_confirmed_balance"] is None:
                    raise ExploratoryLedgerError(
                        f"Sibling phase {src_phase!r} lacks recorded before/after balances."
                    )

                src_before = validate_balance_2dp(
                    src_ps["balance_before"], field_name=f"{src_phase}.balance_before"
                )
                src_after = validate_balance_2dp(
                    src_ps["last_confirmed_balance"], field_name=f"{src_phase}.last_confirmed_balance"
                )
                src_consumed = validate_balance_2dp(
                    src_ps["credits_consumed"], field_name=f"{src_phase}.credits_consumed"
                )
                if src_before != running_bal:
                    raise ExploratoryLedgerError(
                        f"Broken balance continuity at sibling {src_phase!r}: "
                        f"balance_before ({src_before:.2f}) != expected ({running_bal:.2f})."
                    )

                src_events = self._read_phase_checkpoints(logp, src_phase)
                if not src_events:
                    raise ExploratoryLedgerError(
                        f"Sibling phase {src_phase!r} has zero confirmed checkpoint events."
                    )

                canonical_events: list[dict[str, Any]] = []
                stable_ids: list[str] = []
                seen_src_jobs: set[str] = set()
                ckpt_debit_sum = Decimal("0.00")
                chain_bal = src_before

                for idx, ev in enumerate(src_events):
                    jid = ev.get("job_id")
                    if not isinstance(jid, str) or not jid.strip():
                        raise ExploratoryLedgerError(
                            f"Sibling {src_phase!r} checkpoint #{idx} missing valid job_id."
                        )
                    if jid in seen_src_jobs:
                        raise ExploratoryLedgerError(
                            f"Duplicate checkpoint job_id {jid!r} in sibling {src_phase!r}."
                        )
                    seen_src_jobs.add(jid)

                    ev_before = validate_balance_2dp(
                        ev.get("balance_before_job"), field_name=f"{src_phase}:{jid}.balance_before_job"
                    )
                    ev_after = validate_balance_2dp(
                        ev.get("balance_after_job"), field_name=f"{src_phase}:{jid}.balance_after_job"
                    )
                    ev_debit = validate_balance_2dp(
                        ev.get("debit_credits"), field_name=f"{src_phase}:{jid}.debit_credits"
                    )
                    ev_total = validate_balance_2dp(
                        ev.get("credits_consumed_total"),
                        field_name=f"{src_phase}:{jid}.credits_consumed_total",
                    )
                    if ev_before != chain_bal:
                        raise ExploratoryLedgerError(
                            f"Broken checkpoint balance continuity in {src_phase}:{jid}: "
                            f"before ({ev_before:.2f}) != expected ({chain_bal:.2f})."
                        )
                    if ev_debit < Decimal("0.00") or (ev_before - ev_debit) != ev_after:
                        raise ExploratoryLedgerError(
                            f"Inconsistent debit math in {src_phase}:{jid}: "
                            f"{ev_before:.2f} - {ev_debit:.2f} != {ev_after:.2f}."
                        )
                    ckpt_debit_sum += ev_debit
                    if ev_total != ckpt_debit_sum:
                        raise ExploratoryLedgerError(
                            f"Inconsistent cumulative credits in {src_phase}:{jid}: "
                            f"{ev_total:.2f} != {ckpt_debit_sum:.2f}."
                        )
                    ev_dt = self._parse_aware_utc(ev.get("utc_timestamp"), label=f"{src_phase}:{jid}")
                    if ev_dt < prev_boundary_utc:
                        raise ExploratoryLedgerError(
                            f"Chronological violation in {src_phase}:{jid}: "
                            f"{ev_dt.isoformat()} < {prev_boundary_utc.isoformat()}."
                        )
                    prev_boundary_utc = ev_dt
                    chain_bal = ev_after

                    stable_id = f"{src_phase}:{jid}:{ev_before:.2f}->{ev_after:.2f}"
                    if stable_id in existing_ckpt_ids:
                        raise ExploratoryLedgerError(
                            f"Duplicate/replayed source checkpoint identity detected: {stable_id}."
                        )
                    stable_ids.append(stable_id)
                    canonical_events.append(
                        {
                            "phase": src_phase,
                            "job_id": jid,
                            "balance_before_job": f"{ev_before:.2f}",
                            "balance_after_job": f"{ev_after:.2f}",
                            "debit_credits": f"{ev_debit:.2f}",
                            "credits_consumed_total": f"{ev_total:.2f}",
                            "utc_timestamp": ev_dt.isoformat(),
                        }
                    )

                if seen_src_jobs != set(src_ps["checkpointed_job_keys"]):
                    raise ExploratoryLedgerError(
                        f"Sibling {src_phase!r} checkpointed_job_keys mismatch vs JSONL events."
                    )
                if chain_bal != src_after:
                    raise ExploratoryLedgerError(
                        f"Sibling {src_phase!r} checkpoint end ({chain_bal:.2f}) != "
                        f"last_confirmed_balance ({src_after:.2f})."
                    )
                if ckpt_debit_sum != src_consumed:
                    raise ExploratoryLedgerError(
                        f"Sibling {src_phase!r} debit sum ({ckpt_debit_sum:.2f}) != "
                        f"credits_consumed ({src_consumed:.2f})."
                    )

                ev_sha = _sha256_bytes(_canonical_json_bytes(canonical_events))
                if ev_sha in existing_ev_hashes:
                    raise ExploratoryLedgerError(
                        f"Duplicate/replayed checkpoint_event_sha256 detected for {src_phase!r}."
                    )
                anchor_file = lp.with_name(lp.name + ".anchor.json")
                src_ledger_sha = _sha256_bytes(lp.read_bytes()) if lp.is_file() else None
                src_anchor_sha = _sha256_bytes(anchor_file.read_bytes()) if anchor_file.is_file() else None

                link_rec = {
                    "source_phase": src_phase,
                    "source_ledger_path": str(lp),
                    "source_log_path": str(logp),
                    "source_ledger_sha256": src_ledger_sha,
                    "source_anchor_sha256": src_anchor_sha,
                    "checkpoint_event_sha256": ev_sha,
                    "checkpoint_count": len(canonical_events),
                    "stable_checkpoint_ids": stable_ids,
                    "balance_before": f"{src_before:.2f}",
                    "balance_after": f"{src_after:.2f}",
                    "debit_credits": f"{ckpt_debit_sum:.2f}",
                    "first_checkpoint_utc": canonical_events[0]["utc_timestamp"],
                    "last_checkpoint_utc": canonical_events[-1]["utc_timestamp"],
                }
                link_records.append(link_rec)
                canonical_chain_inputs.append(
                    {
                        "source_phase": src_phase,
                        "checkpoint_event_sha256": ev_sha,
                        "stable_checkpoint_ids": stable_ids,
                        "balance_before": f"{src_before:.2f}",
                        "balance_after": f"{src_after:.2f}",
                        "debit_credits": f"{ckpt_debit_sum:.2f}",
                    }
                )
                total_sibling_debit += ckpt_debit_sum
                running_bal = src_after

            if running_bal != target_dec:
                raise ExploratoryLedgerError(
                    f"Unexplained balance difference: verified chain ends at {running_bal:.2f}, "
                    f"not requested target balance {target_dec:.2f}."
                )

            chain_digest = _sha256_bytes(_canonical_json_bytes(canonical_chain_inputs))
            rec_id = reconciliation_id or f"xpr-{chain_digest[:16]}"
            if rec_id in existing_ids or chain_digest in existing_digests:
                raise ExploratoryLedgerError(
                    f"Duplicate/replayed cross-phase reconciliation rejected: {rec_id}."
                )

            reconciliation_record: dict[str, Any] = {
                "reconciliation_id": rec_id,
                "chain_digest": chain_digest,
                "target_phase": target_phase,
                "balance_before_reconciliation": f"{start_bal:.2f}",
                "balance_after_reconciliation": f"{target_dec:.2f}",
                "total_sibling_debits": f"{total_sibling_debit:.2f}",
                "credits_consumed_unchanged": credits_consumed_unchanged,
                "credit_unit": "hackathon_credits",
                "inr_credit_equivalence_verified": False,
                "multi_file_transactional_atomicity": False,
                "reconciled_utc": _utc_now(),
                "source_links": link_records,
            }

            ps.setdefault("cross_phase_reconciliations", []).append(reconciliation_record)
            ps["last_confirmed_balance"] = f"{target_dec:.2f}"
            self._persist_locked(
                state,
                jsonl_event={
                    "phase": target_phase,
                    "event": "cross_phase_balance_reconciled",
                    **reconciliation_record,
                },
            )
            return reconciliation_record
