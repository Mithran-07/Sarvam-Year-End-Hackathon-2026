#!/usr/bin/env python3
"""Standalone runner & dedicated persistent ledger for CP29-A Content Studio Dubbing.

Strictly separated from:
- Frozen scientific pilot ledger (`results/pilot_budget_ledger.json`, HARD_MAX_CALLS=48)
- Exploratory smoke ledgers (`results/exploratory_smoke_*.json`)

Phase A status: ``OFFLINE_PREPARED_NOT_LIVE_VERIFIED``.
Because ``APPROVED_DUBBING_MANIFEST_SHA256`` is ``None``, CLI flags alone can NEVER
authorize live execution. Only ``--dry-run`` succeeds until an immutable owner-approved
manifest digest is explicitly bound.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from dataclasses import asdict
import httpx
from conformaindic.private_demo import approval
from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.science.probability import loads_strict_unique_json
from conformaindic.exploratory_ledger import (
    DEFAULT_EXPLORATORY_LEDGER_PATH,
    DEFAULT_RETEST_105B_LEDGER_PATH,
    DEFAULT_RETEST_105B_V2_LEDGER_PATH,
    FORBIDDEN_PILOT_FILENAMES,
    ExploratoryLedgerError,
)
from conformaindic.integrations.common import (
    LiveCallBlockedError,
    SarvamValidationError,
)
from conformaindic.integrations.content_studio import (
    APPROVED_DUBBING_MANIFEST_SHA256,
    DUBBING_STATUS_LABEL,
    FREE_ALLOWANCE_STATUS_NOTE,
    MAX_DOWNLOADS,
    MAX_DUBBING_JOBS,
    MAX_EXPORT_POLLS,
    MAX_HTTP_REQUESTS,
    MAX_LIVE_POLLS,
    MAX_RETRIES,
    PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD,
    ContentStudioDubbingAdapter,
    DubbingExecutionManifest,
    DubbingJobRequest,
    DubbingResumeManifest,
    build_proposed_execution_manifest,
    validate_source_video,
    validate_dubbed_output_media,
    verify_live_manifest_authorization,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DUBBING_LEDGER_PATH = _REPO_ROOT / "results" / "content_studio_dubbing_ledger.json"
DEFAULT_DUBBING_LOG_PATH = _REPO_ROOT / "results" / "content_studio_dubbing_attempts.jsonl"
DUBBING_LEDGER_SCHEMA_VERSION = "content-studio-dubbing-ledger-v1"

FORBIDDEN_SHARED_FILENAMES: frozenset[str] = FORBIDDEN_PILOT_FILENAMES | frozenset(
    {
        DEFAULT_EXPLORATORY_LEDGER_PATH.name,
        DEFAULT_RETEST_105B_LEDGER_PATH.name,
        DEFAULT_RETEST_105B_V2_LEDGER_PATH.name,
    }
)


class DubbingLedgerError(RuntimeError):
    """Base error for the dedicated Content Studio dubbing ledger."""


class DubbingDuplicateJobBlockedError(DubbingLedgerError):
    """Raised when attempting to create a second job while a slot is already consumed/interrupted."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_bytes(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "utf-8"
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _guard_dedicated_path(path: Path) -> None:
    if path.name in FORBIDDEN_SHARED_FILENAMES:
        raise DubbingLedgerError(
            f"Refusing to share pilot or exploratory ledger file {path.name!r} with Content Studio Dubbing."
        )


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    raw = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _append_jsonl_fsync(path: Path, record: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def check_cross_ledger_clear(ledger_paths: tuple[Path, ...] | None = None) -> None:
    """Fail closed if any existing account ledger has an unresolved checkpoint or in-flight attempt."""
    paths = (
        ledger_paths
        if ledger_paths is not None
        else (
            _REPO_ROOT / "results" / "pilot_budget_ledger.json",
            DEFAULT_EXPLORATORY_LEDGER_PATH,
            DEFAULT_RETEST_105B_LEDGER_PATH,
            DEFAULT_RETEST_105B_V2_LEDGER_PATH,
        )
    )
    for lp in paths:
        if not lp.exists():
            continue
        try:
            data = loads_strict_unique_json(lp.read_bytes())
        except (OSError, ValueError) as exc:
            raise DubbingLedgerError(
                f"Existing account ledger {lp.name!r} is unreadable/malformed; blocking dispatch."
            ) from exc
        if not isinstance(data, dict):
            raise DubbingLedgerError(f"Existing account ledger {lp.name!r} is malformed.")
        if data.get("in_flight") or data.get("in_flight_requests") or data.get("in_flight_step"):
            raise DubbingLedgerError(
                f"Existing account ledger {lp.name!r} has an in-flight request; blocking dispatch."
            )
        phases = data.get("phases")
        if "phases" in data and (not isinstance(phases, dict) or not phases):
            raise DubbingLedgerError("Malformed phase inventory.")
        if isinstance(phases, dict):
            for phase_name, ps in phases.items():
                if not isinstance(ps, dict):
                    raise DubbingLedgerError("Malformed phase ledger.")
                if ps.get("pending_checkpoint") is not None:
                    raise DubbingLedgerError(
                        f"Existing ledger {lp.name!r} phase {phase_name!r} has an unresolved checkpoint."
                    )
                if (ps.get("in_flight_request") is not None or ps.get("in_flight")
                        or ps.get("in_flight_requests") or ps.get("ambiguous_consumed_requests")
                        or ps.get("halted_reason")):
                    raise DubbingLedgerError(
                        f"Existing ledger {lp.name!r} phase {phase_name!r} has an in-flight request."
                    )
                if ("in_flight_requests" not in ps or type(ps["in_flight_requests"]) is not dict
                        or "pending_checkpoint" not in ps):
                    raise DubbingLedgerError("Incomplete phase ledger.")
        elif not isinstance(data.get("in_flight_requests"), dict):
            raise DubbingLedgerError("Incomplete account ledger.")


class ContentStudioDubbingLedger:
    """Dedicated fail-closed persistent ledger for one optional Content Studio dubbing job."""

    def __init__(
        self,
        ledger_path: Path | str = DEFAULT_DUBBING_LEDGER_PATH,
        log_path: Path | str = DEFAULT_DUBBING_LOG_PATH,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.log_path = Path(log_path)
        self.anchor_path = self.ledger_path.with_suffix(self.ledger_path.suffix + ".anchor.json")
        _guard_dedicated_path(self.ledger_path)
        _guard_dedicated_path(self.log_path)

    def initialize(self) -> dict[str, Any]:
        if self.ledger_path.exists() or self.anchor_path.exists() or self.log_path.exists():
            raise DubbingLedgerError(
                "Content Studio dubbing ledger artifacts already exist; refusing overwrite."
            )
        state: dict[str, Any] = {
            "schema_version": DUBBING_LEDGER_SCHEMA_VERSION,
            "status_label": DUBBING_STATUS_LABEL,
            "created_utc": _utc_now(),
            "max_jobs": MAX_DUBBING_JOBS,
            "max_http_requests": MAX_HTTP_REQUESTS,
            "max_retries": MAX_RETRIES,
            "jobs_reserved": 0,
            "http_requests_consumed": 0,
            "in_flight_step": None,
            "remote_job_id": None,
            "job_slot_id": None,
            "estimated_inr_excl_gst": 0.0,
            "credits_observed_2dp": None,
            "proposed_detection_only_credit_threshold": PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD,
            "separate_from_pilot_48_cap": True,
        }
        self._persist(state, event="ledger_initialized")
        return state

    def load(self) -> dict[str, Any]:
        if not self.ledger_path.exists():
            raise DubbingLedgerError(
                f"Content Studio dubbing ledger missing at {self.ledger_path.name!r}."
            )
        state = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        if self.anchor_path.exists():
            anchor = json.loads(self.anchor_path.read_text(encoding="utf-8"))
            if int(state["http_requests_consumed"]) < int(anchor.get("http_requests_consumed", 0)):
                raise DubbingLedgerError("Ledger rollback detected: http_requests_consumed shrunk.")
            if int(state["jobs_reserved"]) < int(anchor.get("jobs_reserved", 0)):
                raise DubbingLedgerError("Ledger rollback detected: jobs_reserved shrunk.")
        return state

    def _persist(self, state: dict[str, Any], *, event: str, extra: dict[str, Any] | None = None) -> None:
        log_rec: dict[str, Any] = {
            "ts_utc": _utc_now(),
            "event": event,
            "jobs_reserved": state["jobs_reserved"],
            "http_requests_consumed": state["http_requests_consumed"],
            "remote_job_id": state["remote_job_id"],
            "in_flight_step": state["in_flight_step"],
        }
        if extra:
            log_rec.update(extra)
        _append_jsonl_fsync(self.log_path, log_rec)
        _atomic_write_json(self.ledger_path, state)
        anchor = {
            "jobs_reserved": state["jobs_reserved"],
            "http_requests_consumed": state["http_requests_consumed"],
            "ledger_sha256": _sha256_bytes(_canonical_bytes(state)),
        }
        _atomic_write_json(self.anchor_path, anchor)

    def reserve_job_slot(self, job_slot_id: str, *, estimated_inr_excl_gst: float) -> None:
        state = self.load()
        if state["jobs_reserved"] >= MAX_DUBBING_JOBS or state["remote_job_id"] is not None:
            raise DubbingDuplicateJobBlockedError(
                f"Job slot already consumed/interrupted (remote_job_id={state['remote_job_id']!r}). "
                "Duplicate POST /dubbing/jobs creation is blocked; use explicit resume polling instead."
            )
        state["jobs_reserved"] += 1
        state["job_slot_id"] = job_slot_id
        state["estimated_inr_excl_gst"] = round(float(estimated_inr_excl_gst), 2)
        self._persist(state, event="job_reserved", extra={"job_slot_id": job_slot_id})

    def record_remote_job_id(self, remote_job_id: str) -> None:
        state = self.load()
        state["remote_job_id"] = remote_job_id
        self._persist(state, event="remote_job_id_recorded", extra={"remote_job_id": remote_job_id})

    def reserve_http_request(self, step_name: str, method: str, safe_target: str) -> None:
        state = self.load()
        if state["in_flight_step"] is not None:
            raise DubbingLedgerError("Prior HTTP attempt remains unresolved.")
        if int(state["http_requests_consumed"]) >= MAX_HTTP_REQUESTS:
            raise DubbingLedgerError(
                f"Hard CP29-A HTTP request ceiling ({MAX_HTTP_REQUESTS}) exhausted before {step_name}."
            )
        state["http_requests_consumed"] += 1
        state["in_flight_step"] = step_name
        self._persist(
            state,
            event="http_reserved_in_flight",
            extra={"step_name": step_name, "method": method, "safe_target": safe_target},
        )

    def mark_http_completed(self, step_name: str) -> None:
        state = self.load()
        if state["in_flight_step"] != step_name:
            raise DubbingLedgerError("Inconsistent HTTP receipt.")
        state["in_flight_step"] = None
        self._persist(state, event="http_completed", extra={"step_name": step_name})

    def authorize_resume_poll(self, resume_manifest: DubbingResumeManifest) -> int:
        """Validate explicit remaining-budget authorization for an interrupted/unfinished job."""
        state = self.load()
        if state["remote_job_id"] is None:
            raise DubbingLedgerError("No interrupted remote_job_id exists to resume.")
        if state["remote_job_id"] != resume_manifest.remote_job_id:
            raise DubbingLedgerError(
                f"Resume manifest remote_job_id mismatch: ledger has {state['remote_job_id']!r}."
            )
        remaining = MAX_HTTP_REQUESTS - int(state["http_requests_consumed"])
        if remaining <= 0 or resume_manifest.remaining_http_budget > remaining:
            raise DubbingLedgerError(
                f"Requested resume budget ({resume_manifest.remaining_http_budget}) exceeds "
                f"remaining request budget ({remaining})."
            )
        self._persist(
            state,
            event="resume_poll_authorized",
            extra={"remaining_http_budget": resume_manifest.remaining_http_budget},
        )
        return resume_manifest.remaining_http_budget


def build_dry_run_summary(
    video_path: Path | str,
    *,
    expected_sha256: str | None = None,
    voice_id: str = "ishita",
    export_options: tuple[str, ...] = ("video", "srt"),
    probe_media: bool = True,
    fallback_duration_s: float | None = None,
) -> dict[str, Any]:
    """Validate source video and build a zero-network pre-live manifest preview."""
    video = validate_source_video(
        video_path,
        expected_sha256=expected_sha256,
        probe_media=probe_media,
        fallback_duration_s=fallback_duration_s,
    )
    req = DubbingJobRequest(
        job_name="conformaindic-demo-en-ta",
        original_filename=video.filename,
        src_lang="en-IN",
        target_langs=("ta-IN",),
        num_speakers=1,
        voice_cloning=False,
        voice_id=voice_id,
        pace_preset="normal",
        editor_flow=False,
        export_options=export_options,
    )
    manifest = build_proposed_execution_manifest(video, req)
    return {
        "mode": "DRY_RUN_OFFLINE_ONLY",
        "status_label": DUBBING_STATUS_LABEL,
        "http_requests_sent": 0,
        "source_video": {
            "filename": video.filename,
            "size_bytes": video.size_bytes,
            "sha256": video.sha256,
            "duration_s": video.duration_s,
            "billed_whole_seconds": video.billed_whole_seconds,
            "video_codec": video.video_codec,
            "resolution": f"{video.width}x{video.height}" if video.width and video.height else None,
            "audio_codec": video.audio_codec,
            "audio_sample_rate": video.audio_sample_rate,
            "audio_channels": video.audio_channels,
        },
        "request_breakdown": {
            "create_job": 1,
            "upload_media": 1,
            "start_job": 1,
            "live_status_polls_max": MAX_LIVE_POLLS,
            "export_status_polls_max": MAX_EXPORT_POLLS,
            "downloads_max": MAX_DOWNLOADS,
            "total_max_http_requests": MAX_HTTP_REQUESTS,
            "retries": MAX_RETRIES,
        },
        "estimated_provider_charge_inr_excl_gst": video.estimated_provider_charge_inr,
        "estimated_charge_note": "Estimate only — NOT a guaranteed spending ceiling.",
        "proposed_detection_only_credit_threshold": PROPOSED_DETECTION_ONLY_CREDIT_THRESHOLD,
        "credit_threshold_note": "Detection-only threshold — NOT a preventive spending control.",
        "free_allowance_note": FREE_ALLOWANCE_STATUS_NOTE,
        "approved_manifest_sha256": APPROVED_DUBBING_MANIFEST_SHA256,
        "proposed_manifest_sha256": manifest.canonical_sha256(),
        "wire_payload": req.to_wire_payload(),
    }


SOURCE_SHA256 = "80b0530b18a3cf62b61e9652c3f1fb7d3f98ace50ad3e7b445ba0bb130006d81"


def worker_digest() -> str:
    root = Path(__file__).resolve().parent
    names = ("content_studio_runner.py", "integrations/content_studio.py",
             "integrations/common.py", "private_demo/approval.py")
    return sha256_canonical({name: approval.digest((root / name).read_bytes()) for name in names})


def _proposal(video_path: Path, fields: dict) -> DubbingExecutionManifest:
    video = validate_source_video(video_path, expected_sha256=SOURCE_SHA256)
    approval.check(video.filename == "ConformaIndic-7Product-Demo.mp4" and video.duration_s == 98.8
                   and video.size_bytes == 9216171 and video.billed_whole_seconds == 99)
    request = DubbingJobRequest(job_name="conformaindic-demo-en-ta", original_filename=video.filename)
    approval.check(set(fields) == {"fresh_balance_2dp", "free_allowance_conflict_resolved",
                                   "owner_approval_statement"})
    approval.check(bool(re.fullmatch(r"[0-9]+\.[0-9]{2}", fields["fresh_balance_2dp"])))
    approval.check(fields["free_allowance_conflict_resolved"] is True
                   and bool(fields["owner_approval_statement"].strip()))
    return build_proposed_execution_manifest(video, request, **fields)


def run_private(video_path: Path, manifest: DubbingExecutionManifest, expected: str) -> None:
    """One authorized job, with no resume, retry or direct client supplied by a caller."""
    with approval.approved_session("dubbing", manifest.canonical_sha256(), worker_digest()) as session:
        verify_live_manifest_authorization(manifest, expected_sha256=expected,
                                           approved_sha256=session.record["manifest_sha256"])
        approval.check(not list(session.state.iterdir()))
        check_cross_ledger_clear()
        media = video_path.read_bytes()
        approval.check(approval.digest(media) == SOURCE_SHA256 and len(media) == manifest.source_video_bytes)
        req = DubbingJobRequest(job_name="conformaindic-demo-en-ta", original_filename=video_path.name)
        approval.check(req.to_wire_payload() == manifest.wire_payload)
        ledger = ContentStudioDubbingLedger(session.state / "job.json", session.state / "attempts.jsonl")
        ledger.initialize()
        ledger.reserve_job_slot(manifest.job_slot_id, estimated_inr_excl_gst=manifest.estimated_provider_charge_inr)

        def before_send(step: str, method: str, target: str) -> None:
            session.verify()
            approval.check(manifest.canonical_sha256() == session.record["manifest_sha256"])
            # A subsequent stage is reached only after the previous response was parsed.
            prior = ledger.load()["in_flight_step"]
            if prior is not None:
                ledger.mark_http_completed(prior)
            approval.check(session.key not in target)
            ledger.reserve_http_request(step, method, target)

        with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False), trust_env=False,
                          follow_redirects=False, timeout=60.0) as client:
            adapter = ContentStudioDubbingAdapter(
                api_key=session.key, allow_live=True, http_client=client, pre_send_hook=before_send,
                max_http_requests=MAX_HTTP_REQUESTS, max_live_polls=MAX_LIVE_POLLS,
                max_export_polls=MAX_EXPORT_POLLS, sleep_fn=time.sleep,
            )
            result = adapter.run_dubbing_job(req, media, on_job_created=ledger.record_remote_job_id,
                                             estimated_provider_charge_inr=manifest.estimated_provider_charge_inr)
        state = ledger.load()
        approval.check(result.source_kind == "live_api" and result.final_status == "completed"
                       and result.job_id == state["remote_job_id"] and result.downloads_completed == 2
                       and result.http_requests_used == state["http_requests_consumed"]
                       and bool(result.video_bytes) and bool(result.srt_bytes))
        output = session.state / "tamil.mp4"
        approval.save(output, result.video_bytes)
        approval.save(session.state / "tamil.srt", result.srt_bytes)
        validation = validate_dubbed_output_media(output, source_duration_s=manifest.source_duration_s,
                                                  srt_bytes=result.srt_bytes)
        approval.check(not validation.warnings and validation.valid_container and validation.srt_valid
                       and validation.srt_contains_tamil and validation.audio_analysis is not None)
        receipt = canonical_json_bytes({
            "manifest_sha256": manifest.canonical_sha256(), "job_id": result.job_id,
            "source_kind": result.source_kind, "attempts": result.http_requests_used,
            "outputs": result.exported_assets, "media_checks": asdict(validation),
            "human_tamil_review": "pending", "publication": "blocked",
        })
        approval.check(session.key.encode() not in receipt)
        approval.save(session.state / "receipt.json", receipt)
        ledger.mark_http_completed("download_srt")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CP29-A Content Studio Dubbing runner (offline-prepared; zero live calls in Phase A)."
    )
    parser.add_argument("--video", required=True, help="Path to source MP4 video.")
    parser.add_argument("--expected-sha256", default=None, help="Optional expected source SHA-256.")
    parser.add_argument("--voice-id", default="ishita", help="Official single-speaker preset voice.")
    parser.add_argument("--dry-run", action="store_true", help="Run offline validation & manifest preview.")
    parser.add_argument(
        "--live-authorized",
        action="store_true",
        help="Attempt live dispatch (ALWAYS blocked unless APPROVED_DUBBING_MANIFEST_SHA256 matches).",
    )
    parser.add_argument("--manifest-sha256", default=None, help="Owner-approved manifest digest.")
    parser.add_argument("--manifest-file", type=Path, help="Private canonical manifest for an approved run.")
    parser.add_argument("--prepare-from", type=Path, help="Offline owner fields for a revised proposal.")
    args = parser.parse_args(argv)

    if args.live_authorized or args.prepare_from:
        try:
            approval.check(not args.dry_run and args.voice_id == "ishita" and
                           args.expected_sha256 in (None, SOURCE_SHA256))
            if args.live_authorized:
                approval.check(args.manifest_file is not None and not args.prepare_from)
                raw = approval.read_private(args.manifest_file, 16384)
                data = loads_strict_unique_json(raw)
                fields = {key: data[key] for key in ("fresh_balance_2dp", "free_allowance_conflict_resolved",
                                                     "owner_approval_statement")}
                manifest = _proposal(Path(args.video), fields)
                approval.check(raw == canonical_json_bytes(manifest.to_dict()) and
                               args.manifest_sha256 == manifest.canonical_sha256())
                run_private(Path(args.video), manifest, args.manifest_sha256)
                print("Private outputs saved. Tamil review pending.")
            else:
                approval.check(args.manifest_file is None and args.manifest_sha256 is None)
                fields = loads_strict_unique_json(approval.read_private(args.prepare_from, 4096))
                sys.stdout.buffer.write(canonical_json_bytes(_proposal(Path(args.video), fields).to_dict()))
            return 0
        except Exception:
            print("Dubbing blocked or incomplete. Preserve the private ledger. Do not resubmit.", file=sys.stderr)
            return 2

    try:
        summary = build_dry_run_summary(
            args.video,
            expected_sha256=args.expected_sha256,
            voice_id=args.voice_id,
        )
    except (SarvamValidationError, ExploratoryLedgerError, LiveCallBlockedError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
