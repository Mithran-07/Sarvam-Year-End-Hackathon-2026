"""Dedicated offline-prepared entrypoint for one 15s Content Studio dubbing job.

Wraps the existing ``ContentStudioDubbingAdapter`` directly without modifying
``content_studio.py`` or ``content_studio_runner.py`` (preserving worker digest
``eaefb50a035074b1baa774423b3fb57ba61ed8538e689bb9e00866125cfcdf39``).

Truthfulness & safety invariants:
- Source pinned strictly to ``ConformaIndic-Checkpoint-2-Narrated.mp4`` (15.0s,
  1,962,103 bytes, ``h264 1920x1080`` + ``aac 48kHz 2ch``).
- ``rest_api_free_allowance_eligibility`` stays ``"UNVERIFIED"`` and
  ``free_allowance_conflict_resolved`` stays ``False`` — NEVER falsely marked resolved.
- Treats ``₹10.00`` excl. GST as conservative credit exposure against existing prepaid
  credits with ``no_payment_method_or_topup_required = True``.
- Hard bounds: ``max_jobs = 1``, ``max_http_requests = 23``, ``max_retries = 0``,
  ``editor_flow = False``, ``voice_cloning = False``, ``voice_id = "ishita"``.
- Outputs remain private (``0600``) with ``human_tamil_review = "pending"`` and
  ``publication = "blocked"``.
- Live dispatch is ALWAYS blocked unless BOTH ``APPROVED_DUBBING_15S_MANIFEST_SHA256``
  AND ``private_demo.approval_pins.DUBBING_RECORD_SHA256`` are explicitly pinned.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

import httpx

from conformaindic.content_studio_runner import ContentStudioDubbingLedger
from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.integrations.common import LiveCallBlockedError, is_mock_http_client
from conformaindic.integrations.content_studio import (
    MAX_DUBBING_JOBS,
    MAX_EXPORT_POLLS,
    MAX_HTTP_REQUESTS,
    MAX_LIVE_POLLS,
    MAX_RETRIES,
    ContentStudioDubbingAdapter,
    DubbingJobRequest,
    DubbingJobResult,
    validate_dubbed_output_media,
    validate_source_video,
)
from conformaindic.integrations.content_studio_workflow import (
    EDUCATIONAL_ASSETS,
    verify_dubbing_content_preservation,
)
from conformaindic.private_demo import approval
from conformaindic.science.probability import loads_strict_unique_json

# Hard fail-closed approval binding (remains None until explicit owner live authorization).
APPROVED_DUBBING_15S_MANIFEST_SHA256: str | None = None

JOB_SLOT_ID_15S = "cp35-dubbing-en-ta-15s-v1"
PRE_APPROVAL_MANIFEST_SHA256_15S = (
    "a5c3152c2e6ee3b6d650e823dc623929002d28328205f2d260b8e5072f02783a"
)
SOURCE_FILENAME_15S = "ConformaIndic-Checkpoint-2-Narrated.mp4"
SOURCE_SHA256_15S = "73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2"
SOURCE_BYTES_15S = 1_962_103
SOURCE_DURATION_S_15S = 15.0
BILLED_SECONDS_15S = 15
ESTIMATED_REST_EXPOSURE_INR_EXCL_GST = 10.0

_BALANCE_RE = re.compile(r"^[0-9]+\.[0-9]{2}$")
_ALLOWANCE_RE = re.compile(r"^[0-9]+:[0-5][0-9]$")


def worker_digest_15s() -> str:
    """Compute canonical digest of this dedicated 15s runner and its wrapped adapter."""
    root = Path(__file__).resolve().parent
    names = (
        "live_dubbing_15s.py",
        "integrations/content_studio.py",
        "integrations/content_studio_workflow.py",
        "integrations/common.py",
        "private_demo/approval.py",
    )
    return sha256_canonical({name: approval.digest((root / name).read_bytes()) for name in names})


@dataclass(frozen=True, slots=True)
class Dubbing15sManifest:
    """Immutable canonical manifest for the single 15s Content Studio dubbing run."""

    schema_version: Literal["cp35-dubbing-15s-manifest-v1"]
    job_slot_id: str
    pre_approval_manifest_sha256: str
    source_filename: str
    source_video_sha256: str
    source_video_bytes: int
    source_duration_s: float
    billed_whole_seconds: int
    wire_payload: dict[str, Any]
    max_jobs: int
    max_http_requests: int
    max_live_polls: int
    max_export_polls: int
    max_downloads: int
    max_retries: int
    fresh_balance_2dp: str
    web_dubbing_allowance_total: str
    web_dubbing_allowance_remaining: str
    rest_api_free_allowance_eligibility: Literal["UNVERIFIED"]
    free_allowance_conflict_resolved: Literal[False]
    conservative_rest_exposure_inr_excl_gst: float
    conservative_rest_exposure_accepted: bool
    no_payment_method_or_topup_required: bool
    worker_sha256: str
    output_privacy_policy: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "job_slot_id": self.job_slot_id,
            "pre_approval_manifest_sha256": self.pre_approval_manifest_sha256,
            "source_filename": self.source_filename,
            "source_video_sha256": self.source_video_sha256,
            "source_video_bytes": self.source_video_bytes,
            "source_duration_s": self.source_duration_s,
            "billed_whole_seconds": self.billed_whole_seconds,
            "wire_payload": self.wire_payload,
            "max_jobs": self.max_jobs,
            "max_http_requests": self.max_http_requests,
            "max_live_polls": self.max_live_polls,
            "max_export_polls": self.max_export_polls,
            "max_downloads": self.max_downloads,
            "max_retries": self.max_retries,
            "fresh_balance_2dp": self.fresh_balance_2dp,
            "web_dubbing_allowance_total": self.web_dubbing_allowance_total,
            "web_dubbing_allowance_remaining": self.web_dubbing_allowance_remaining,
            "rest_api_free_allowance_eligibility": self.rest_api_free_allowance_eligibility,
            "free_allowance_conflict_resolved": self.free_allowance_conflict_resolved,
            "conservative_rest_exposure_inr_excl_gst": self.conservative_rest_exposure_inr_excl_gst,
            "conservative_rest_exposure_accepted": self.conservative_rest_exposure_accepted,
            "no_payment_method_or_topup_required": self.no_payment_method_or_topup_required,
            "worker_sha256": self.worker_sha256,
            "output_privacy_policy": self.output_privacy_policy,
        }

    def canonical_sha256(self) -> str:
        return sha256_canonical(self.to_dict())


def build_15s_manifest(
    *,
    fresh_balance_2dp: str,
    web_dubbing_allowance_remaining: str = "29:42",
    web_dubbing_allowance_total: str = "30:00",
    conservative_rest_exposure_accepted: bool = True,
    no_payment_method_or_topup_required: bool = True,
) -> Dubbing15sManifest:
    """Build the canonical, unexecuted 15s dubbing manifest without faking allowance resolution."""
    req = DubbingJobRequest(
        job_name=JOB_SLOT_ID_15S,
        original_filename=SOURCE_FILENAME_15S,
        src_lang="en-IN",
        target_langs=("ta-IN",),
        num_speakers=1,
        voice_cloning=False,
        voice_id="ishita",
        pace_preset="normal",
        editor_flow=False,
        export_options=("video", "srt"),
    )
    return Dubbing15sManifest(
        schema_version="cp35-dubbing-15s-manifest-v1",
        job_slot_id=JOB_SLOT_ID_15S,
        pre_approval_manifest_sha256=PRE_APPROVAL_MANIFEST_SHA256_15S,
        source_filename=SOURCE_FILENAME_15S,
        source_video_sha256=SOURCE_SHA256_15S,
        source_video_bytes=SOURCE_BYTES_15S,
        source_duration_s=SOURCE_DURATION_S_15S,
        billed_whole_seconds=BILLED_SECONDS_15S,
        wire_payload=req.to_wire_payload(),
        max_jobs=MAX_DUBBING_JOBS,
        max_http_requests=MAX_HTTP_REQUESTS,
        max_live_polls=MAX_LIVE_POLLS,
        max_export_polls=MAX_EXPORT_POLLS,
        max_downloads=2,
        max_retries=MAX_RETRIES,
        fresh_balance_2dp=fresh_balance_2dp,
        web_dubbing_allowance_total=web_dubbing_allowance_total,
        web_dubbing_allowance_remaining=web_dubbing_allowance_remaining,
        rest_api_free_allowance_eligibility="UNVERIFIED",
        free_allowance_conflict_resolved=False,
        conservative_rest_exposure_inr_excl_gst=ESTIMATED_REST_EXPOSURE_INR_EXCL_GST,
        conservative_rest_exposure_accepted=conservative_rest_exposure_accepted,
        no_payment_method_or_topup_required=no_payment_method_or_topup_required,
        worker_sha256=worker_digest_15s(),
        output_privacy_policy=(
            "PRIVATE_UNTIL_TAMIL_LANGUAGE_TERMINOLOGY_SAFETY_AND_MEDIA_RIGHTS_REVIEW_COMPLETE"
        ),
    )


def verify_15s_manifest_authorization(
    manifest: Dubbing15sManifest,
    *,
    expected_sha256: str | None,
    approved_sha256: str | None = None,
    allow_offline_mock: bool = False,
) -> str:
    """Fail-closed verifier preserving truthful UNVERIFIED REST free-allowance status."""
    # Resolve pin dynamically at call time (avoid stale import-time default binding).
    effective_approved = (
        APPROVED_DUBBING_15S_MANIFEST_SHA256 if approved_sha256 is None else approved_sha256
    )
    if not allow_offline_mock and os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1":
        raise LiveCallBlockedError(
            "Live 15s dubbing blocked: CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 is active."
        )
    if manifest.schema_version != "cp35-dubbing-15s-manifest-v1":
        raise LiveCallBlockedError("Invalid 15s manifest schema version.")
    if manifest.pre_approval_manifest_sha256 != PRE_APPROVAL_MANIFEST_SHA256_15S:
        raise LiveCallBlockedError("Pre-approval 15s manifest digest mismatch.")
    if (
        manifest.source_filename != SOURCE_FILENAME_15S
        or manifest.source_video_sha256 != SOURCE_SHA256_15S
        or manifest.source_video_bytes != SOURCE_BYTES_15S
        or manifest.source_duration_s != SOURCE_DURATION_S_15S
        or manifest.billed_whole_seconds != BILLED_SECONDS_15S
    ):
        raise LiveCallBlockedError("Source video pin mismatch (only 15s clip allowed).")
    if (
        manifest.max_jobs != 1
        or manifest.max_http_requests < 1
        or manifest.max_http_requests > MAX_HTTP_REQUESTS
        or manifest.max_retries != 0
    ):
        raise LiveCallBlockedError("Hard bounds violated (max_jobs=1, max_http<=23, retries=0).")
    wp = manifest.wire_payload
    if (
        wp.get("src_lang") != "en-IN"
        or wp.get("target_langs") != ["ta-IN"]
        or wp.get("num_speakers") != 1
        or wp.get("voice_cloning") is not False
        or wp.get("voice_id") != "ishita"
        or wp.get("editor_flow") is not False
        or wp.get("export_options") != ["video", "srt"]
    ):
        raise LiveCallBlockedError("Wire payload deviates from locked 15s en-IN -> ta-IN config.")
    if not _BALANCE_RE.fullmatch(manifest.fresh_balance_2dp):
        raise LiveCallBlockedError("Fresh two-decimal credit balance required.")
    if not _ALLOWANCE_RE.fullmatch(manifest.web_dubbing_allowance_remaining):
        raise LiveCallBlockedError("Invalid web dubbing allowance format.")
    # Truthfulness invariant: do NOT allow falsely marking REST free-allowance resolved.
    if (
        manifest.rest_api_free_allowance_eligibility != "UNVERIFIED"
        or manifest.free_allowance_conflict_resolved is not False
    ):
        raise LiveCallBlockedError(
            "REST API free-allowance eligibility must remain UNVERIFIED (not falsely resolved)."
        )
    if manifest.conservative_rest_exposure_accepted is not True:
        raise LiveCallBlockedError(
            "Owner must accept conservative ₹10.00 excl. GST REST exposure against existing credits."
        )
    if manifest.no_payment_method_or_topup_required is not True:
        raise LiveCallBlockedError(
            "Verification blocked: no external payment method, purchase, or top-up is permitted."
        )
    if manifest.worker_sha256 != worker_digest_15s():
        raise LiveCallBlockedError("15s worker digest mismatch.")

    computed = manifest.canonical_sha256()
    if allow_offline_mock:
        return computed

    if not effective_approved:
        raise LiveCallBlockedError(
            "Live 15s dubbing blocked: APPROVED_DUBBING_15S_MANIFEST_SHA256 is None."
        )
    if (
        not expected_sha256
        or expected_sha256.strip().lower() != effective_approved.strip().lower()
        or computed != effective_approved.strip().lower()
    ):
        raise LiveCallBlockedError("15s manifest SHA-256 does not match approved pin.")
    return computed


def run_15s_with_client(
    *,
    manifest: Dubbing15sManifest,
    media_bytes: bytes,
    http_client: httpx.Client,
    ledger: ContentStudioDubbingLedger,
    api_key: str,
    allow_live: bool = False,
    allow_mock_test_host: bool = False,
    sleep_fn=time.sleep,
) -> tuple[DubbingJobResult, dict[str, Any]]:
    """Injected clients are reserved for offline mock tests, never live dispatch."""
    if allow_live or not is_mock_http_client(http_client):
        raise LiveCallBlockedError("Injected 15s clients must be mock-only.")
    return _run_15s_job(
        manifest=manifest, media_bytes=media_bytes, http_client=http_client,
        ledger=ledger, api_key=api_key, allow_mock_test_host=allow_mock_test_host,
        sleep_fn=sleep_fn, session=None,
    )


def _run_15s_job(
    *,
    manifest: Dubbing15sManifest,
    media_bytes: bytes,
    http_client: httpx.Client,
    ledger: ContentStudioDubbingLedger,
    api_key: str,
    allow_mock_test_host: bool,
    sleep_fn: Any,
    session: approval.Session | None,
) -> tuple[DubbingJobResult, dict[str, Any]]:
    """Validate the authorization boundary before touching a ledger or transport."""
    if type(manifest) is not Dubbing15sManifest:
        raise LiveCallBlockedError("Invalid 15s manifest.")
    if session is None:
        if not is_mock_http_client(http_client):
            raise LiveCallBlockedError("Live dispatch requires an approved private session.")
        verify_15s_manifest_authorization(manifest, expected_sha256=None, allow_offline_mock=True)
    else:
        if type(session) is not approval.Session or allow_mock_test_host or is_mock_http_client(http_client):
            raise LiveCallBlockedError("Invalid private 15s dispatch configuration.")
        digest = verify_15s_manifest_authorization(
            manifest, expected_sha256=manifest.canonical_sha256(),
        )
        session.verify()
        approval.check(
            session.operation == "dubbing"
            and session.record["manifest_sha256"] == digest
            and session.record["worker_sha256"] == worker_digest_15s()
            and session.key == api_key
            and ledger.ledger_path == session.state / "job.json"
            and ledger.log_path == session.state / "attempts.jsonl"
            and approval.read_private(session.root / "dubbing.pending", 64) == digest.encode("ascii")
        )
    approval.check(approval.digest(media_bytes) == SOURCE_SHA256_15S)
    approval.check(len(media_bytes) == SOURCE_BYTES_15S)
    req = DubbingJobRequest(
        job_name=JOB_SLOT_ID_15S,
        original_filename=SOURCE_FILENAME_15S,
        src_lang="en-IN",
        target_langs=("ta-IN",),
        num_speakers=1,
        voice_cloning=False,
        voice_id="ishita",
        pace_preset="normal",
        editor_flow=False,
        export_options=("video", "srt"),
    )
    approval.check(req.to_wire_payload() == manifest.wire_payload)

    ledger.initialize()
    ledger.reserve_job_slot(
        manifest.job_slot_id,
        estimated_inr_excl_gst=manifest.conservative_rest_exposure_inr_excl_gst,
    )

    def before_send(step: str, method: str, target: str) -> None:
        if session is not None:
            session.verify()
            verify_15s_manifest_authorization(manifest, expected_sha256=digest)
        elif not is_mock_http_client(http_client):
            raise LiveCallBlockedError("Offline transport changed.")
        prior = ledger.load()["in_flight_step"]
        if prior is not None:
            ledger.mark_http_completed(prior)
        approval.check(api_key not in target)
        ledger.reserve_http_request(step, method, target)

    adapter = ContentStudioDubbingAdapter(
        api_key=api_key,
        allow_live=session is not None,
        allow_mock_test_host=allow_mock_test_host,
        http_client=http_client,
        pre_send_hook=before_send,
        max_http_requests=manifest.max_http_requests,
        max_live_polls=manifest.max_live_polls,
        max_export_polls=manifest.max_export_polls,
        sleep_fn=sleep_fn,
    )
    result = adapter.run_dubbing_job(
        req,
        media_bytes,
        on_job_created=ledger.record_remote_job_id,
        estimated_provider_charge_inr=manifest.conservative_rest_exposure_inr_excl_gst,
    )
    prior = ledger.load()["in_flight_step"]
    if prior is not None:
        ledger.mark_http_completed(prior)

    srt_text = (result.srt_bytes or b"").decode("utf-8", errors="replace")
    preservation = verify_dubbing_content_preservation(
        source_transcript=EDUCATIONAL_ASSETS["briefing_15s"].sample_source_transcript,
        dubbed_text=srt_text,
        target_lang="ta-IN",
    )
    receipt: dict[str, Any] = {
        "manifest_sha256": manifest.canonical_sha256(),
        "job_id": result.job_id,
        "source_kind": result.source_kind,
        "http_requests_used": result.http_requests_used,
        "final_status": result.final_status,
        "exported_assets": list(result.exported_assets),
        "content_preservation": asdict(preservation),
        "rest_api_free_allowance_eligibility": "UNVERIFIED",
        "human_tamil_review": "pending",
        "terminology_safety_review": "pending",
        "media_rights_review": "pending",
        "publication": "blocked",
    }
    return result, receipt


def run_private_15s(video_path: Path, manifest: Dubbing15sManifest, expected_sha256: str) -> dict[str, Any]:
    """Execute one owner-authorized live 15s job through the shared private approval gate."""
    verify_15s_manifest_authorization(manifest, expected_sha256=expected_sha256)
    with approval.approved_session("dubbing", manifest.canonical_sha256(), worker_digest_15s()) as session:
        approval.check(not list(session.state.iterdir()))
        vid = validate_source_video(video_path, expected_sha256=SOURCE_SHA256_15S)
        approval.check(
            vid.filename == SOURCE_FILENAME_15S
            and vid.size_bytes == SOURCE_BYTES_15S
            and vid.duration_s == SOURCE_DURATION_S_15S
        )
        media_bytes = video_path.read_bytes()
        ledger = ContentStudioDubbingLedger(session.state / "job.json", session.state / "attempts.jsonl")
        with httpx.Client(
            transport=httpx.HTTPTransport(retries=0, trust_env=False),
            trust_env=False,
            follow_redirects=False,
            timeout=60.0,
        ) as client:
            result, receipt = _run_15s_job(
                manifest=manifest,
                media_bytes=media_bytes,
                http_client=client,
                ledger=ledger,
                api_key=session.key,
                session=session,
                allow_mock_test_host=False,
                sleep_fn=time.sleep,
            )
        approval.check(bool(result.video_bytes) and bool(result.srt_bytes))
        output_mp4 = session.state / "tamil_15s.mp4"
        approval.save(output_mp4, result.video_bytes)
        approval.save(session.state / "tamil_15s.srt", result.srt_bytes)
        media_check = validate_dubbed_output_media(
            output_mp4,
            source_duration_s=SOURCE_DURATION_S_15S,
            srt_bytes=result.srt_bytes,
        )
        receipt["media_checks"] = asdict(media_check)
        raw_receipt = canonical_json_bytes(receipt)
        approval.check(session.key.encode() not in raw_receipt)
        approval.save(session.state / "receipt_15s.json", raw_receipt)
        return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Dedicated CP35 15s Content Studio runner (live-blocked until approved)."
    )
    parser.add_argument("mode", choices=("prepare", "run"))
    parser.add_argument("--balance-2dp", default=None, help="Confirmed 2dp credit balance for prepare.")
    parser.add_argument("--allowance-remaining", default="29:42", help="Web dubbing allowance MM:SS.")
    parser.add_argument("--video", type=Path, default=None, help="Path to 15s source MP4 for run.")
    parser.add_argument("--manifest-file", type=Path, default=None, help="Canonical 15s manifest JSON.")
    parser.add_argument("--manifest-sha256", default=None, help="Owner-approved canonical SHA-256.")
    args = parser.parse_args(argv)

    try:
        if args.mode == "prepare":
            approval.check(args.balance_2dp is not None)
            manifest = build_15s_manifest(
                fresh_balance_2dp=args.balance_2dp,
                web_dubbing_allowance_remaining=args.allowance_remaining,
            )
            verify_15s_manifest_authorization(
                manifest, expected_sha256=None, allow_offline_mock=True
            )
            sys.stdout.buffer.write(canonical_json_bytes(manifest.to_dict()))
            return 0

        approval.check(
            args.video is not None and args.manifest_file is not None and args.manifest_sha256 is not None
        )
        raw = approval.read_private(args.manifest_file, 16384)
        data = loads_strict_unique_json(raw)
        manifest = Dubbing15sManifest(**data)
        approval.check(raw == canonical_json_bytes(manifest.to_dict()))
        run_private_15s(args.video, manifest, args.manifest_sha256)
        print("Private 15s outputs saved. Tamil, terminology, safety, and rights reviews pending.")
        return 0
    except Exception:
        print(
            "15s dubbing blocked or incomplete. Preserve the private ledger. Do not resubmit.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
