"""Offline MockTransport tests for CP17-R4 exploratory smoke ledger & runner.

Zero network calls, zero live credits, zero writes to scientific pilot ledger/log.
"""

from __future__ import annotations

import base64
import io
import json
import math
import struct
import sys
import urllib.parse
import wave
from pathlib import Path

import httpx
import pytest

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from conformaindic.data.taxonomy import MASSIVE_60_INTENTS
from conformaindic.execution_lock import (
    ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
    AccountExecutionLock,
    AccountExecutionLockError,
)
from conformaindic.exploratory_ledger import (
    EXPLORATORY_LEDGER_SCHEMA_VERSION,
    LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE,
    PHASE_2_NAME,
    PHASE_3_NAME,
    PHASE_CEILINGS,
    ExploratoryAmbiguousReplayError,
    ExploratoryBudgetCapError,
    ExploratoryCheckpointRequiredError,
    ExploratoryLedgerError,
    ExploratoryLedgerLockError,
    PersistentExploratoryLedger,
)
from conformaindic.integrations.common import SarvamAPIError
from conformaindic.integrations.doc_ai import DocumentAIPollExhaustedError
from conformaindic.integrations.fixtures import (
    build_minimal_wav_base64,
    fixture_bulbul_response,
    fixture_doc_ai_results,
    fixture_prism_response,
    fixture_saaras_response,
    fixture_sarvam_105b_response,
    fixture_translate_response,
)
from conformaindic.prism_client import PrismLiveBlockedError
from exploratory_smoke import (
    BLOCKED_PDF_STATUS,
    BLOCKED_SPEECH_STATUS,
    PHASE_JOBS,
    SUSPENDED_OPTIONAL_PHASE3_JOB_IDS,
    SUSPENDED_PHASE3_STATUS,
    main as exploratory_main,
    run_exploratory_smoke,
    validate_pdf_fixture,
    validate_wav_fixture,
)


def _make_speech_like_wav(
    path: Path,
    *,
    duration_s: float = 0.5,
    sample_rate: int = 8000,
    amplitude: int = 9000,
) -> Path:
    """Create a valid multi-harmonic PCM WAV distinct from built-in chime SHA-256."""
    buf = io.BytesIO()
    n_frames = int(duration_s * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_frames):
            t = i / sample_rate
            val = (
                0.55 * math.sin(2.0 * math.pi * 220.0 * t)
                + 0.30 * math.sin(2.0 * math.pi * 510.0 * t)
                + 0.15 * math.sin(2.0 * math.pi * 930.0 * t)
            )
            env = 0.5 + 0.5 * math.sin(2.0 * math.pi * 3.0 * t)
            sample = max(-32767, min(32767, int(amplitude * env * val)))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    path.write_bytes(buf.getvalue())
    return path


def _make_minimal_pdf(path: Path, *, page_count: int = 1) -> Path:
    """Write a minimal valid PDF byte payload with the requested page count."""
    kids = " ".join(f"{3 + i} 0 R" for i in range(page_count))
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        f"2 0 obj << /Type /Pages /Kids [{kids}] /Count {page_count} >> endobj\n".encode("ascii"),
    ]
    for i in range(page_count):
        objs.append(
            f"{3 + i} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >> endobj\n".encode(
                "ascii"
            )
        )
    data = b"%PDF-1.4\n" + b"".join(objs) + b"%%EOF\n"
    path.write_bytes(data)
    return path


def _make_exploratory_mock_client(
    *,
    recorded: list[httpx.Request],
    doc_ai_pending_polls: int = 2,
    doc_ai_never_completes: bool = False,
    status_override: dict[str, int] | None = None,
    body_override: dict[str, object] | None = None,
    raise_transport_on_path: str | None = None,
) -> httpx.Client:
    poll_counts: dict[str, int] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        recorded.append(request)
        path = request.url.path
        if raise_transport_on_path and raise_transport_on_path in path:
            raise httpx.ConnectTimeout("simulated connection timeout")
        if status_override and path in status_override:
            code = status_override[path]
            payload = (
                body_override.get(path)
                if body_override and path in body_override
                else {"error": {"code": "forced_error", "message": f"forced HTTP {code}"}}
            )
            return httpx.Response(code, json=payload)

        if path == "/v2/chat/completions":
            return httpx.Response(
                200,
                json=fixture_sarvam_105b_response(
                    contract_version="sdc-exploratory-smoke-v1",
                    outcome="REVIEW",
                    recommended_label="alarm_set",
                    top_probability=0.55,
                    reason_codes=("EXPLORATORY_SMOKE_NOT_CERTIFIED",),
                    language_code="en-IN",
                ),
            )
        if path == "/speech-to-text":
            return httpx.Response(200, json=fixture_saaras_response("ನಮಸ್ಕಾರ ಪರೀಕ್ಷೆ", "kn-IN"))
        if path == "/text-to-speech":
            return httpx.Response(200, json=fixture_bulbul_response())
        if path == "/translate":
            return httpx.Response(200, json=fixture_translate_response("Set an alarm", "hi-IN"))
        if path == "/v2/dictate":
            return httpx.Response(
                200,
                json={
                    "transcript": "reviewed note",
                    "text": "reviewed note",
                    "language_code": "or-IN",
                    "model": "dictate-v1-2026-11-05",
                    "usage": {"audio_duration_s": 0.5},
                    "request_id": "mock-dictate-001",
                },
            )
        if path == "/v2/systemone":
            return httpx.Response(
                200,
                json=fixture_prism_response(
                    question_id="intent",
                    options=list(MASSIVE_60_INTENTS),
                    winner="alarm_set",
                    p_top=0.62,
                    runner_up="calendar_set",
                    p_second=0.18,
                ),
            )
        if path == "/doc-ai/v1/job/parse":
            poll_counts["job-mock-01"] = 0
            return httpx.Response(201, json={"job_id": "job-mock-01", "status": "pending"})
        if path.endswith("/status"):
            job_id = path.split("/")[-2]
            cnt = poll_counts.get(job_id, 0) + 1
            poll_counts[job_id] = cnt
            if doc_ai_never_completes or cnt <= doc_ai_pending_polls:
                return httpx.Response(200, json={"job_id": job_id, "status": "processing"})
            return httpx.Response(200, json={"job_id": job_id, "status": "completed"})
        if path.endswith("/results"):
            return httpx.Response(200, json=fixture_doc_ai_results())
        return httpx.Response(404, json={"error": {"code": "not_found", "message": path}})

    return httpx.Client(transport=httpx.MockTransport(handler), trust_env=False)


def _paths(tmp_path: Path) -> dict[str, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    return {
        "ledger": tmp_path / "exploratory_smoke_budget_ledger.json",
        "log": tmp_path / "exploratory_smoke_attempts.jsonl",
        "report": tmp_path / "exploratory_smoke_report.json",
        "lock": tmp_path / ".sarvam_account_live.lock",
        "audio_kn": _make_speech_like_wav(tmp_path / "kn.wav"),
        "audio_or": _make_speech_like_wav(tmp_path / "or.wav"),
        "audio_bn": _make_speech_like_wav(tmp_path / "bn.wav"),
        "pdf_en": _make_minimal_pdf(tmp_path / "doc_en.pdf", page_count=1),
    }


def test_dry_runs_phase2_and_phase3_cli_and_ceilings(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    p = _paths(tmp_path)

    rc2 = exploratory_main(
        [
            "--phase",
            PHASE_2_NAME,
            "--dry-run",
            "--balance-before",
            "100.00",
            "--ledger-path",
            str(p["ledger"]),
            "--log-path",
            str(p["log"]),
            "--report-path",
            str(p["report"]),
            "--account-lock-path",
            str(p["lock"]),
        ]
    )
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["phase"] == PHASE_2_NAME
    assert out2["planned_job_count"] == 6
    assert out2["planned_max_http_requests"] == 13
    assert out2["ceilings"]["max_credits"] == "3.00"
    assert out2["status"] == BLOCKED_SPEECH_STATUS
    assert out2["http_requests_sent"] == 0
    assert out2["inr_credit_equivalence_verified"] is False
    assert out2["benchmark_contamination"] is False
    assert not p["ledger"].exists()

    rc3 = exploratory_main(
        [
            "--phase",
            PHASE_3_NAME,
            "--dry-run",
            "--balance-before",
            "100.00",
            "--ledger-path",
            str(p["ledger"]),
            "--log-path",
            str(p["log"]),
            "--report-path",
            str(p["report"]),
            "--account-lock-path",
            str(p["lock"]),
        ]
    )
    assert rc3 == 0
    out3 = json.loads(capsys.readouterr().out)
    assert out3["phase"] == PHASE_3_NAME
    assert out3["planned_job_count"] == 14
    assert out3["planned_max_http_requests"] == 21
    assert out3["ceilings"]["max_credits"] == "2.00"
    assert out3["status"] == BLOCKED_SPEECH_STATUS
    assert out3["http_requests_sent"] == 0
    assert "p3-dictate-bn" in out3["blocked_speech_jobs"]
    assert "p3-dictate-or" in out3["blocked_speech_jobs"]
    assert "p3-saaras-od" in out3["blocked_speech_jobs"]


def test_phase2_full_mocked_run_with_checkpoints_and_docai_accounting(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded, doc_ai_pending_polls=6)

    init_rep = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    assert init_rep["status"] == "LEDGER_INITIALIZED"
    assert init_rep["phases"][PHASE_2_NAME]["max_jobs"] == 6
    assert init_rep["phases"][PHASE_2_NAME]["max_http_requests"] == 13

    # DocAI with 6 pending polls -> 1 submit + 6 polls + 1 results?
    # Note: 6 pending polls means poll 1..6 return "processing", so DocumentAIAdapter raises
    # DocumentAIPollExhaustedError after 1+6 = 7 HTTP calls. Here use 5 pending polls ->
    # 1 submit + 6 polls (6th returns completed) + 1 results = 8 HTTP calls, total 13!
    recorded_full: list[httpx.Request] = []
    client_full = _make_exploratory_mock_client(recorded=recorded_full, doc_ai_pending_polls=5)

    balance = 100.00
    for idx, job in enumerate(PHASE_JOBS[PHASE_2_NAME]):
        before_str = f"{balance:.2f}"
        rep = run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before=before_str,
            single_job_id=job.job_id,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            audio_kn=p["audio_kn"],
            audio_or=p["audio_or"],
            audio_bn=p["audio_bn"],
            pdf_en=p["pdf_en"],
            api_key="test-secret-key-xyz",
            http_client=client_full,
            doc_ai_poll_interval_s=0.0,
        )
        assert rep["status"] == "CHECKPOINT_REQUIRED"
        assert rep["job_result"]["job_id"] == job.job_id
        assert rep["job_result"]["source_kind"] == "offline_fixture"

        # Attempting to start next job before confirming checkpoint MUST fail closed.
        if idx < len(PHASE_JOBS[PHASE_2_NAME]) - 1:
            next_job = PHASE_JOBS[PHASE_2_NAME][idx + 1]
            with pytest.raises(ExploratoryCheckpointRequiredError):
                run_exploratory_smoke(
                    phase=PHASE_2_NAME,
                    confirm_2dp_balance=True,
                    expected_no_concurrent_activity=True,
                    balance_before=before_str,
                    single_job_id=next_job.job_id,
                    ledger_path=p["ledger"],
                    log_path=p["log"],
                    report_path=p["report"],
                    account_lock_path=p["lock"],
                    audio_kn=p["audio_kn"],
                    audio_or=p["audio_or"],
                    audio_bn=p["audio_bn"],
                    pdf_en=p["pdf_en"],
                    api_key="test-secret-key-xyz",
                    http_client=client_full,
                    doc_ai_poll_interval_s=0.0,
                )

        debit = 0.00 if idx == 0 else 0.10
        balance = round(balance - debit, 2)
        after_str = f"{balance:.2f}"
        if debit == 0.00:
            # Zero debit without explicit --ack-sub-resolution-debit MUST fail closed.
            with pytest.raises(ExploratoryCheckpointRequiredError, match="sub-resolution"):
                run_exploratory_smoke(
                    phase=PHASE_2_NAME,
                    balance_after=after_str,
                    ack_checkpoint=True,
                    ack_detection_only_budget=True,
                    ledger_path=p["ledger"],
                    log_path=p["log"],
                    report_path=p["report"],
                    account_lock_path=p["lock"],
                )
        conf = run_exploratory_smoke(
            phase=PHASE_2_NAME,
            balance_after=after_str,
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ack_sub_resolution_debit=(debit == 0.00),
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )
        assert conf["status"] == "CHECKPOINT_CONFIRMED"

    ps = PersistentExploratoryLedger(p["ledger"], log_path=p["log"]).get_phase_state(PHASE_2_NAME)
    assert ps["jobs_attempted"] == 6
    assert ps["http_requests_attempted"] == 13
    assert len(recorded_full) == 13
    assert ps["credits_consumed"] == "0.50"
    assert ps["inr_credit_equivalence_verified"] is False
    assert ps["in_flight_requests"] == {}
    assert len(ps["zero_debit_acks"]) == 1

    # Verify Dictate used exact Odia code `or-IN`.
    dictate_reqs = [r for r in recorded_full if r.url.path == "/v2/dictate"]
    assert len(dictate_reqs) == 1
    assert b"or-IN" in dictate_reqs[0].content
    client.close()
    client_full.close()


def test_phase3_full_mocked_run_all_14_jobs_21_http_cap(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded, doc_ai_pending_polls=5)

    run_exploratory_smoke(
        phase=PHASE_3_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )

    balance = 50.00
    for job in PHASE_JOBS[PHASE_3_NAME]:
        rep = run_exploratory_smoke(
            phase=PHASE_3_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            allow_suspended_optional_phase3=True,
            balance_before=f"{balance:.2f}",
            single_job_id=job.job_id,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            audio_kn=p["audio_kn"],
            audio_or=p["audio_or"],
            audio_bn=p["audio_bn"],
            pdf_en=p["pdf_en"],
            api_key="test-secret-key-xyz",
            http_client=client,
            doc_ai_poll_interval_s=0.0,
        )
        assert rep["status"] == "CHECKPOINT_REQUIRED"
        balance = round(balance - 0.05, 2)
        run_exploratory_smoke(
            phase=PHASE_3_NAME,
            balance_after=f"{balance:.2f}",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )

    ps = PersistentExploratoryLedger(p["ledger"], log_path=p["log"]).get_phase_state(PHASE_3_NAME)
    assert ps["jobs_attempted"] == 14
    assert ps["http_requests_attempted"] == 21
    assert len(recorded) == 21
    assert ps["credits_consumed"] == "0.70"
    assert ps["in_flight_requests"] == {}
    # Verify Odia locale split: Saaras/Bulbul/Translate/DocAI = od-IN, Dictate = or-IN.
    dictate_od = [r for r in recorded if r.url.path == "/v2/dictate"]
    assert any(b"bn-IN" in r.content for r in dictate_od)
    assert any(b"or-IN" in r.content for r in dictate_od)
    client.close()


def test_doc_ai_pre_send_global_http_ceiling_blocks_before_send(tmp_path: Path) -> None:
    """When global HTTP ceiling would be exceeded mid-polling, block BEFORE sending HTTP."""
    p = _paths(tmp_path)
    ledger = PersistentExploratoryLedger(p["ledger"], log_path=p["log"])
    ledger.initialize_ledger()

    # Pre-consume 11 of 13 HTTP requests in Phase 2 so only 2 HTTP calls remain.
    for i in range(11):
        aid = ledger.reserve_http_request(PHASE_2_NAME, f"pre-{i}", method="POST", endpoint="/mock")
        ledger.finalize_http_request(PHASE_2_NAME, aid, outcome="ok", http_status=200)

    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded, doc_ai_pending_polls=5)

    with pytest.raises(ExploratoryBudgetCapError, match="global HTTP ceiling reached"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-doc-ai-en",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            pdf_en=p["pdf_en"],
            api_key="test-secret-key-xyz",
            http_client=client,
            doc_ai_poll_interval_s=0.0,
        )

    # Exactly 2 HTTP calls went out (1 submit + 1 poll); the 3rd (poll #2) was blocked PRE-SEND!
    assert len(recorded) == 2
    ps = ledger.get_phase_state(PHASE_2_NAME)
    assert ps["http_requests_attempted"] == 13
    assert ps["in_flight_requests"] == {}
    client.close()


def test_doc_ai_poll_exhausted_counts_every_poll_pre_send(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded, doc_ai_never_completes=True)
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    with pytest.raises(DocumentAIPollExhaustedError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-doc-ai-en",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            pdf_en=p["pdf_en"],
            api_key="test-secret-key-xyz",
            http_client=client,
            doc_ai_poll_interval_s=0.0,
        )
    # 1 submit + 6 polls = 7 HTTP calls, zero retries.
    assert len(recorded) == 7
    ps = PersistentExploratoryLedger(p["ledger"], log_path=p["log"]).get_phase_state(PHASE_2_NAME)
    assert ps["http_requests_attempted"] == 7
    assert ps["in_flight_requests"] == {}
    client.close()


def test_cross_runner_account_execution_lock_contention_and_release(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded)
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )

    # Simulate scientific pilot holding the shared AccountExecutionLock.
    with AccountExecutionLock(path=p["lock"], runner="pilot.py", metadata={"mode": "scientific"}):
        with pytest.raises(AccountExecutionLockError, match="already held"):
            run_exploratory_smoke(
                phase=PHASE_2_NAME,
                confirm_2dp_balance=True,
                expected_no_concurrent_activity=True,
                balance_before="100.00",
                single_job_id="p2-sarvam-105b",
                ledger_path=p["ledger"],
                log_path=p["log"],
                report_path=p["report"],
                account_lock_path=p["lock"],
                api_key="test-secret-key-xyz",
                http_client=client,
            )
    assert len(recorded) == 0

    # Exception inside exploratory runner must safely release AccountExecutionLock.
    err_client = _make_exploratory_mock_client(
        recorded=recorded,
        status_override={"/v2/chat/completions": 503},
    )
    with pytest.raises(SarvamAPIError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key="test-secret-key-xyz",
            http_client=err_client,
        )
    # Zero retries on HTTP 503.
    assert len(recorded) == 1
    # Lock MUST be free again immediately.
    with AccountExecutionLock(path=p["lock"], runner="pilot.py") as lock_after:
        assert lock_after.is_locked
    client.close()
    err_client.close()


def test_credit_cap_stop_and_zero_inr_credit_comparison(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded)

    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    # Execute job 1 and confirm a tiny 0.01 credit debit (no INR floor comparison!).
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="10.00",
        single_job_id="p2-sarvam-105b",
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
        api_key="test-secret-key-xyz",
        http_client=client,
    )
    conf1 = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        balance_after="9.99",
        ack_checkpoint=True,
        ack_detection_only_budget=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    assert conf1["phase_state"]["credits_consumed"] == "0.01"
    assert conf1["inr_credit_equivalence_verified"] is False

    # Exceeding 3.00 Phase 2 credit cap halts the phase fail-closed.
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="9.99",
        single_job_id="p2-bulbul-kn",
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
        api_key="test-secret-key-xyz",
        http_client=client,
    )
    with pytest.raises(ExploratoryBudgetCapError, match="exceeded phase ceiling"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            balance_after="6.98",  # total 3.02 > 3.00
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )
    # Subsequent job refused because phase is HALTED.
    with pytest.raises(ExploratoryBudgetCapError, match="HALTED"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="6.98",
            single_job_id="p2-mayura-hi-en",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key="test-secret-key-xyz",
            http_client=client,
        )

    # Confirm Phase 3 credit cap is 2.00.
    assert PHASE_CEILINGS[PHASE_3_NAME].max_credits == PHASE_CEILINGS[PHASE_3_NAME].max_credits.__class__("2.00")

    # Confirm source contains ZERO 1.5x INR-vs-credit floor check.
    for mod_path in (
        Path(__file__).resolve().parents[1] / "src" / "conformaindic" / "exploratory_ledger.py",
        Path(__file__).resolve().parents[1] / "src" / "exploratory_smoke.py",
    ):
        txt = mod_path.read_text(encoding="utf-8")
        assert "1.5" not in txt
        assert "gst_inclusive" not in txt.lower()
    client.close()


def test_crash_in_flight_treated_as_consumed_never_auto_replayed(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    ledger = PersistentExploratoryLedger(p["ledger"], log_path=p["log"])
    ledger.initialize_ledger()
    ledger.bind_phase_balance_before(PHASE_2_NAME, "100.00")
    ledger.reserve_job_start(PHASE_2_NAME, "p2-sarvam-105b", product_id="sarvam-105b", language="en-IN")
    # Simulate process crash after pre-send reservation before finalization.
    ledger.reserve_http_request(PHASE_2_NAME, "p2-sarvam-105b", method="POST", endpoint="/v2/chat/completions")

    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded)
    with pytest.raises(ExploratoryAmbiguousReplayError, match="refusing automatic replay"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key="test-secret-key-xyz",
            http_client=client,
        )
    assert len(recorded) == 0
    ps = ledger.get_phase_state(PHASE_2_NAME)
    assert ps["http_requests_attempted"] == 1
    assert ps["in_flight_requests"] == {}
    assert len(ps["ambiguous_consumed_requests"]) == 1
    assert "p2-sarvam-105b" in ps["consumed_job_ids"]
    assert ps["ambiguous_consumed_requests"][0]["auto_replay_allowed"] is False

    # Resume with --resume picks the NEXT unexecuted job (never replays p2-sarvam-105b!).
    rep = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="100.00",
        resume=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
        audio_kn=p["audio_kn"],
        api_key="test-secret-key-xyz",
        http_client=client,
    )
    assert rep["job_result"]["job_id"] == "p2-saaras-kn"
    client.close()


def test_ledger_tamper_deletion_overwrite_and_pilot_isolation(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    ledger = PersistentExploratoryLedger(p["ledger"], log_path=p["log"])
    ledger.initialize_ledger()
    assert ledger.load_state()["schema_version"] == EXPLORATORY_LEDGER_SCHEMA_VERSION

    # Refuse overwrite.
    with pytest.raises(ExploratoryLedgerError, match="overwrite"):
        ledger.initialize_ledger()

    # Reserve 1 job & 1 HTTP.
    ledger.reserve_job_start(PHASE_2_NAME, "p2-sarvam-105b", product_id="sarvam-105b", language="en-IN")
    aid = ledger.reserve_http_request(PHASE_2_NAME, "p2-sarvam-105b", method="POST", endpoint="/v2/chat/completions")
    ledger.finalize_http_request(PHASE_2_NAME, aid, outcome="ok", http_status=200)

    # Simulate rollback / count drop in main ledger JSON.
    tampered = json.loads(p["ledger"].read_text(encoding="utf-8"))
    tampered["phases"][PHASE_2_NAME]["http_requests_attempted"] = 0
    p["ledger"].write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ExploratoryLedgerError, match="rollback"):
        ledger.load_state()

    # Simulate deletion of ledger file while anchor/JSONL remain.
    p["ledger"].unlink()
    with pytest.raises(ExploratoryLedgerError, match="MISSING/DELETED"):
        ledger.load_state()
    with pytest.raises(ExploratoryLedgerError, match="anchor sidecar already exists"):
        ledger.initialize_ledger()

    # Separate ledger isolation: refuse scientific pilot ledger/log names.
    with pytest.raises(ExploratoryLedgerError, match="scientific pilot"):
        PersistentExploratoryLedger(tmp_path / "pilot_budget_ledger.json")
    with pytest.raises(ExploratoryLedgerError, match="scientific pilot"):
        PersistentExploratoryLedger(tmp_path / "ok.json", log_path=tmp_path / "pilot_attempts.jsonl")

    # Verify ledger flock contention.
    p2 = _paths(tmp_path / "lock_test")
    l2 = PersistentExploratoryLedger(p2["ledger"], log_path=p2["log"])
    l2.initialize_ledger()
    with l2._file_lock():
        with pytest.raises(ExploratoryLedgerLockError):
            l2.load_state()


def test_secret_scrubbing_raw_and_urlencoded_and_missing_fixtures_zero_http(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    secret = "sk_sarvam_test+secret/abc=123"
    encoded_secret = urllib.parse.quote(secret, safe="")
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(
        recorded=recorded,
        status_override={"/v2/chat/completions": 401},
        body_override={
            "/v2/chat/completions": {
                "error": {
                    "code": "auth_failed",
                    "message": f"bad key raw={secret} enc={encoded_secret}",
                }
            }
        },
    )
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )

    with pytest.raises(Exception) as exc_info:
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key=secret,
            http_client=client,
        )
    assert secret not in str(exc_info.value)
    assert encoded_secret not in str(exc_info.value)
    report_txt = p["report"].read_text(encoding="utf-8")
    assert secret not in report_txt
    assert encoded_secret not in report_txt
    assert "[REDACTED]" in report_txt
    client.close()

    # Missing speech fixture returns BLOCKED_PENDING_OWNER_SPEECH_FIXTURES with ZERO HTTP attempts!
    p2 = _paths(tmp_path / "blocked_speech")
    recorded2: list[httpx.Request] = []
    client2 = _make_exploratory_mock_client(recorded=recorded2)
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p2["ledger"],
        log_path=p2["log"],
        report_path=p2["report"],
        account_lock_path=p2["lock"],
    )
    rep_speech = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="100.00",
        single_job_id="p2-saaras-kn",
        ledger_path=p2["ledger"],
        log_path=p2["log"],
        report_path=p2["report"],
        account_lock_path=p2["lock"],
        api_key="test-key",
        http_client=client2,
    )
    assert rep_speech["status"] == BLOCKED_SPEECH_STATUS
    assert rep_speech["http_requests_reserved"] == 0
    assert len(recorded2) == 0

    rep_pdf = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="100.00",
        single_job_id="p2-doc-ai-en",
        ledger_path=p2["ledger"],
        log_path=p2["log"],
        report_path=p2["report"],
        account_lock_path=p2["lock"],
        api_key="test-key",
        http_client=client2,
    )
    assert rep_pdf["status"] == BLOCKED_PDF_STATUS
    assert rep_pdf["http_requests_reserved"] == 0
    assert len(recorded2) == 0
    ps2 = PersistentExploratoryLedger(p2["ledger"], log_path=p2["log"]).get_phase_state(PHASE_2_NAME)
    assert ps2["jobs_attempted"] == 0
    assert ps2["http_requests_attempted"] == 0
    client2.close()


def test_fixture_validators_wav_and_pdf(tmp_path: Path) -> None:
    # Valid WAV
    good_wav = _make_speech_like_wav(tmp_path / "good.wav", duration_s=1.0)
    _, meta = validate_wav_fixture(good_wav)
    assert meta["duration_s"] == 1.0
    assert meta["rms_normalized"] > 0.01

    # Built-in chime placeholder rejected
    chime = tmp_path / "chime.wav"
    chime.write_bytes(base64.b64decode(build_minimal_wav_base64()))
    with pytest.raises(ValueError, match="chime placeholder"):
        validate_wav_fixture(chime)

    # Silent WAV rejected
    silent = _make_speech_like_wav(tmp_path / "silent.wav", duration_s=0.5, amplitude=0)
    with pytest.raises(ValueError, match="silent"):
        validate_wav_fixture(silent)

    # Over-duration WAV rejected
    long_wav = _make_speech_like_wav(tmp_path / "long.wav", duration_s=10.5)
    with pytest.raises(ValueError, match="10.0s"):
        validate_wav_fixture(long_wav)

    # Empty & oversized WAV rejected
    empty_wav = tmp_path / "empty.wav"
    empty_wav.write_bytes(b"")
    with pytest.raises(ValueError, match="empty"):
        validate_wav_fixture(empty_wav)

    big_wav = tmp_path / "big.wav"
    big_wav.write_bytes(b"RIFF" + b"\x00" * (1_048_576 + 10))
    with pytest.raises(ValueError, match="exceeds"):
        validate_wav_fixture(big_wav)

    # Valid 1-page PDF
    good_pdf = _make_minimal_pdf(tmp_path / "one.pdf", page_count=1)
    _, pmeta = validate_pdf_fixture(good_pdf)
    assert pmeta["page_count"] == 1

    # 2-page PDF rejected
    two_pdf = _make_minimal_pdf(tmp_path / "two.pdf", page_count=2)
    with pytest.raises(ValueError, match="exactly 1 page"):
        validate_pdf_fixture(two_pdf)

    # Bad magic PDF rejected
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"NOTPDF")
    with pytest.raises(ValueError, match="%PDF-"):
        validate_pdf_fixture(bad_pdf)


def test_live_gate_and_trust_boundary_disclosures(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    with pytest.raises(PrismLiveBlockedError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            allow_live=False,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key="test-key",
        )
    assert "unsigned local filesystem" in LOCAL_EXPLORATORY_LEDGER_TRUST_BOUNDARY_NOTE.lower()
    assert "cannot detect" in ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE.lower()


def test_p2_sarvam_105b_wire_payload_semantics_and_reasoning_disabled(tmp_path: Path) -> None:
    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded)

    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    res = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="100.00",
        single_job_id="p2-sarvam-105b",
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
        api_key="test-secret-key-xyz",
        http_client=client,
    )
    client.close()

    assert res["status"] == "CHECKPOINT_REQUIRED"
    assert res["job_result"]["http_requests_reserved"] == 1
    assert len(recorded) == 1

    wire = json.loads(recorded[0].content.decode("utf-8"))
    assert wire["model"] == "sarvam-105b"
    assert wire["reasoning_effort"] == "none"
    assert wire["max_tokens"] == 512
    assert wire["temperature"] == 0.2
    assert "response_format" not in wire

    user_payload = json.loads(wire["messages"][1]["content"])
    assert user_payload["bound_outcome"] == "REVIEW"
    assert user_payload["recommended_label"] == "alarm_set"
    assert user_payload["prediction_set"] == ["alarm_set", "calendar_set"]
    assert "alarm" in user_payload["utterance_excerpt"].lower()
    assert "cab" not in user_payload["utterance_excerpt"].lower()
    jr = res["job_result"]
    assert jr["contract_version"] == "sdc-exploratory-smoke-v1"
    assert jr["bound_outcome"] == "REVIEW"
    assert jr["never_overrides_verdict"] is True
    assert jr["finish_reason"] == "stop"
    assert jr["reasoning_content_present"] is False
    assert jr["advisory_text"]


def test_p2_sarvam_105b_rejects_truncated_non_empty_response(tmp_path: Path) -> None:
    from conformaindic.integrations.common import SarvamValidationError

    p = _paths(tmp_path)
    recorded: list[httpx.Request] = []
    trunc_client = _make_exploratory_mock_client(
        recorded=recorded,
        status_override={"/v2/chat/completions": 200},
        body_override={
            "/v2/chat/completions": {
                "id": "mock-trunc-001",
                "model": "sarvam-105b",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "length",
                        "message": {
                            "role": "assistant",
                            "content": "Under contract sdc-exploratory-smoke-v1, outcome is REVIEW because",
                        },
                    }
                ],
                "usage": {"prompt_tokens": 130, "completion_tokens": 220},
            }
        },
    )
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    with pytest.raises(SarvamValidationError, match="truncated"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            api_key="test-secret-key-xyz",
            http_client=trunc_client,
        )
    trunc_client.close()
    assert len(recorded) == 1
    rep = json.loads(p["report"].read_text(encoding="utf-8"))
    assert rep["status"] == "FAILED_CHECKPOINT_REQUIRED"
    assert rep["http_requests_reserved"] == 1
    assert rep["usage_accounting_status"] == "MEASURED"
    assert rep["estimated_inr_excl_gst"] == "0.006800"
    assert rep["rejected_usage"]["http_status"] == 200
    assert rep["rejected_usage"]["prompt_tokens"] == 130
    assert rep["rejected_usage"]["completion_tokens"] == 220
    ps = rep["phase_state"]
    assert "p2-sarvam-105b" not in ps["completed_job_keys"]
    assert "p2-sarvam-105b" in ps["consumed_job_ids"]
    assert ps["estimated_inr_excl_gst"] == "0.006800"
    assert ps["pending_checkpoint"]["usage_accounting_status"] == "MEASURED"
    assert ps["pending_checkpoint"]["estimated_inr_excl_gst_for_job"] == "0.006800"
    events = [json.loads(ln) for ln in p["log"].read_text(encoding="utf-8").splitlines() if ln.strip()]
    resolved = [e for e in events if e.get("event") == "http_resolved"]
    assert resolved[-1]["http_status"] == 200


def test_p2_sarvam_105b_unknown_usage_and_retest_cross_ledger_block(tmp_path: Path) -> None:
    from conformaindic.exploratory_ledger import PHASE_2_105B_RETEST_NAME, RETEST_PHASE_CEILINGS
    from conformaindic.integrations.common import SarvamValidationError

    p = _paths(tmp_path)
    retest_ledger = tmp_path / "exploratory_smoke_105b_retest_ledger.json"
    retest_log = tmp_path / "exploratory_smoke_105b_retest_attempts.jsonl"
    retest_report = tmp_path / "exploratory_smoke_105b_retest_report.json"

    # Verify re-test ceiling constants
    ceiling = RETEST_PHASE_CEILINGS[PHASE_2_105B_RETEST_NAME]
    assert ceiling.max_jobs == 1
    assert ceiling.max_http_requests == 1
    assert str(ceiling.max_credits) == "0.50"

    # Init primary ledger & retest ledger
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_NAME,
        init_ledger=True,
        ledger_path=retest_ledger,
        log_path=retest_log,
        report_path=retest_report,
        account_lock_path=p["lock"],
    )

    # Trigger a validation failure with MISSING usage on primary ledger -> must record UNKNOWN, never 0.000000!
    rec1: list[httpx.Request] = []
    unk_client = _make_exploratory_mock_client(
        recorded=rec1,
        status_override={"/v2/chat/completions": 200},
        body_override={
            "/v2/chat/completions": {
                "id": "mock-no-usage",
                "model": "sarvam-105b",
                "choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": ""}}],
            }
        },
    )
    with pytest.raises(SarvamValidationError, match="non-empty string"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            sibling_ledgers=((retest_ledger, retest_log, (PHASE_2_105B_RETEST_NAME,)),),
            api_key="test-secret-key-xyz",
            http_client=unk_client,
        )
    unk_client.close()
    rep_unk = json.loads(p["report"].read_text(encoding="utf-8"))
    assert rep_unk["usage_accounting_status"] == "UNKNOWN"
    assert rep_unk["estimated_inr_excl_gst"] == "UNKNOWN"
    assert rep_unk["phase_state"]["pending_checkpoint"]["estimated_inr_excl_gst_for_job"] == "UNKNOWN"

    # Cross-ledger guard: unresolved checkpoint in primary ledger MUST block p2-sarvam-105b-retest-v1!
    rec_blocked: list[httpx.Request] = []
    ok_client = _make_exploratory_mock_client(recorded=rec_blocked)
    with pytest.raises(ExploratoryCheckpointRequiredError, match="Cross-ledger guard"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="100.00",
            single_job_id="p2-sarvam-105b-retest-v1",
            ledger_path=retest_ledger,
            log_path=retest_log,
            report_path=retest_report,
            account_lock_path=p["lock"],
            sibling_ledgers=((p["ledger"], p["log"], (PHASE_2_NAME, PHASE_3_NAME)),),
            api_key="test-secret-key-xyz",
            http_client=ok_client,
        )
    assert len(rec_blocked) == 0

    # Close primary checkpoint -> retest succeeds (1 HTTP, 0 retries, reasoning_effort='none', max_tokens=512).
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        balance_after="99.99",
        ack_checkpoint=True,
        ack_detection_only_budget=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    res_retest = run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_NAME,
        confirm_2dp_balance=True,
        expected_no_concurrent_activity=True,
        balance_before="99.99",
        single_job_id="p2-sarvam-105b-retest-v1",
        ledger_path=retest_ledger,
        log_path=retest_log,
        report_path=retest_report,
        account_lock_path=p["lock"],
        sibling_ledgers=((p["ledger"], p["log"], (PHASE_2_NAME, PHASE_3_NAME)),),
        api_key="test-secret-key-xyz",
        http_client=ok_client,
    )
    assert res_retest["status"] == "CHECKPOINT_REQUIRED"
    assert len(rec_blocked) == 1
    wire = json.loads(rec_blocked[0].content.decode("utf-8"))
    assert wire["reasoning_effort"] == "none"
    assert wire["max_tokens"] == 512

    # Reverse cross-ledger guard: unresolved checkpoint in retest ledger MUST block primary phase2-6products!
    with pytest.raises(ExploratoryCheckpointRequiredError, match="Cross-ledger guard"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            confirm_2dp_balance=True,
            expected_no_concurrent_activity=True,
            balance_before="99.99",
            single_job_id="p2-mayura-hi-en",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            sibling_ledgers=((retest_ledger, retest_log, (PHASE_2_105B_RETEST_NAME,)),),
            api_key="test-secret-key-xyz",
            http_client=ok_client,
        )
    ok_client.close()

    # Shared AccountExecutionLock blocks concurrent retest execution.
    with AccountExecutionLock(path=p["lock"], runner="other-runner"):
        with pytest.raises(AccountExecutionLockError):
            run_exploratory_smoke(
                phase=PHASE_2_105B_RETEST_NAME,
                balance_after="99.98",
                ack_checkpoint=True,
                ack_detection_only_budget=True,
                ledger_path=retest_ledger,
                log_path=retest_log,
                report_path=retest_report,
                account_lock_path=p["lock"],
            )

    # Confirm retest credit cap (0.50) enforced on checkpoint confirmation.
    with pytest.raises(ExploratoryBudgetCapError, match="0.50"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_NAME,
            balance_after="99.48",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=retest_ledger,
            log_path=retest_log,
            report_path=retest_report,
            account_lock_path=p["lock"],
        )


def test_p2_sarvam_105b_retest_v2_isolated_prompt_and_cross_ledger_block(tmp_path: Path) -> None:
    from conformaindic.exploratory_ledger import (
        PHASE_2_105B_RETEST_NAME,
        PHASE_2_105B_RETEST_V2_NAME,
    )
    from conformaindic.integrations.common import SarvamValidationError

    p = _paths(tmp_path)
    v1_ledger = tmp_path / "exploratory_smoke_105b_retest_ledger.json"
    v1_log = tmp_path / "exploratory_smoke_105b_retest_attempts.jsonl"
    v1_report = tmp_path / "exploratory_smoke_105b_retest_report.json"
    v2_ledger = tmp_path / "exploratory_smoke_105b_retest_v2_ledger.json"
    v2_log = tmp_path / "exploratory_smoke_105b_retest_v2_attempts.jsonl"
    v2_report = tmp_path / "exploratory_smoke_105b_retest_v2_report.json"

    # Initialize primary, v1, and v2 isolated ledgers.
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_NAME,
        init_ledger=True,
        ledger_path=v1_ledger,
        log_path=v1_log,
        report_path=v1_report,
        account_lock_path=p["lock"],
    )
    init_v2 = run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_V2_NAME,
        init_ledger=True,
        ledger_path=v2_ledger,
        log_path=v2_log,
        report_path=v2_report,
        account_lock_path=p["lock"],
    )
    assert init_v2["status"] == "LEDGER_INITIALIZED"

    # Leave an unresolved checkpoint in v1 -> must block v2!
    def _v1_fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "synth-v1-fail",
                "model": "sarvam-105b",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": (
                                "Under contract statistical-default-escalate-v1, bound outcome is REVIEW. "
                                "This is not production-certified."
                            ),
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 30},
            },
        )

    with pytest.raises(SarvamValidationError, match="PROHIBITED_GUARANTEE_CLAIM"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_NAME,
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p2-sarvam-105b-retest-v1",
            ledger_path=v1_ledger,
            log_path=v1_log,
            report_path=v1_report,
            account_lock_path=p["lock"],
            sibling_ledgers=(
                (p["ledger"], p["log"], (PHASE_2_NAME, PHASE_3_NAME)),
                (v2_ledger, v2_log, (PHASE_2_105B_RETEST_V2_NAME,)),
            ),
            api_key="test-secret-key-xyz",
            http_client=httpx.Client(transport=httpx.MockTransport(_v1_fail_handler)),
        )

    seen_payloads: list[dict[str, object]] = []

    def _v2_ok_handler(request: httpx.Request) -> httpx.Response:
        seen_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "id": "synth-v2-ok",
                "model": "sarvam-105b",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": (
                                "Under contract statistical-default-escalate-v1, the bound outcome is REVIEW. "
                                "This output is exploratory statistical screening only, requires human confirmation, "
                                "and keeps external actions blocked."
                            ),
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 150, "completion_tokens": 50},
            },
        )

    siblings_for_v2 = (
        (p["ledger"], p["log"], (PHASE_2_NAME, PHASE_3_NAME)),
        (v1_ledger, v1_log, (PHASE_2_105B_RETEST_NAME,)),
    )

    with pytest.raises(ExploratoryCheckpointRequiredError, match="p2-sarvam-105b-retest-v1"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p2-sarvam-105b-retest-v2",
            ledger_path=v2_ledger,
            log_path=v2_log,
            report_path=v2_report,
            account_lock_path=p["lock"],
            sibling_ledgers=siblings_for_v2,
            api_key="test-secret-key-xyz",
            http_client=httpx.Client(transport=httpx.MockTransport(_v2_ok_handler)),
        )
    assert seen_payloads == []

    # Close v1 checkpoint -> v2 executes exactly 1 HTTP request with corrected prompt, reasoning_effort='none', max_tokens=512.
    run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_NAME,
        balance_after="100.00",
        ack_checkpoint=True,
        ack_detection_only_budget=True,
        ack_sub_resolution_debit=True,
        ledger_path=v1_ledger,
        log_path=v1_log,
        report_path=v1_report,
        account_lock_path=p["lock"],
    )

    # Shared account lock blocks concurrent v2 execution.
    with AccountExecutionLock(path=p["lock"], runner="other-runner"):
        with pytest.raises(AccountExecutionLockError):
            run_exploratory_smoke(
                phase=PHASE_2_105B_RETEST_V2_NAME,
                balance_before="100.00",
                confirm_2dp_balance=True,
                ack_detection_only_budget=True,
                expected_no_concurrent_activity=True,
                single_job_id="p2-sarvam-105b-retest-v2",
                ledger_path=v2_ledger,
                log_path=v2_log,
                report_path=v2_report,
                account_lock_path=p["lock"],
                sibling_ledgers=siblings_for_v2,
                api_key="test-secret-key-xyz",
                http_client=httpx.Client(transport=httpx.MockTransport(_v2_ok_handler)),
            )

    res_v2 = run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_V2_NAME,
        balance_before="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        expected_no_concurrent_activity=True,
        single_job_id="p2-sarvam-105b-retest-v2",
        ledger_path=v2_ledger,
        log_path=v2_log,
        report_path=v2_report,
        account_lock_path=p["lock"],
        sibling_ledgers=siblings_for_v2,
        api_key="test-secret-key-xyz",
        http_client=httpx.Client(transport=httpx.MockTransport(_v2_ok_handler)),
    )
    assert res_v2["status"] == "CHECKPOINT_REQUIRED"
    assert res_v2["job_result"]["status"] == "ok"
    assert res_v2["job_result"]["never_overrides_verdict"] is True
    assert len(seen_payloads) == 1
    sent = seen_payloads[0]
    assert sent["reasoning_effort"] == "none"
    assert sent["max_tokens"] == 512
    sys_msg = sent["messages"][0]["content"]  # type: ignore[index]
    assert "production-certified" not in sys_msg.lower()
    assert "100% accuracy" not in sys_msg.lower()
    assert "guaranteed 5%" not in sys_msg.lower()

    # Confirm 0.50 credit ceiling enforced on v2 checkpoint confirmation.
    with pytest.raises(ExploratoryBudgetCapError, match="0.50"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            balance_after="99.49",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=v2_ledger,
            log_path=v2_log,
            report_path=v2_report,
            account_lock_path=p["lock"],
        )

    # Confirm v2 rejects prohibited guarantee claims even with corrected system prompt.
    v2_bad_ledger = tmp_path / "exploratory_smoke_105b_retest_v2_bad_ledger.json"
    v2_bad_log = tmp_path / "exploratory_smoke_105b_retest_v2_bad_attempts.jsonl"
    v2_bad_report = tmp_path / "exploratory_smoke_105b_retest_v2_bad_report.json"
    run_exploratory_smoke(
        phase=PHASE_2_105B_RETEST_V2_NAME,
        init_ledger=True,
        ledger_path=v2_bad_ledger,
        log_path=v2_bad_log,
        report_path=v2_bad_report,
        account_lock_path=p["lock"],
    )

    def _v2_guarantee_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "synth-v2-bad",
                "model": "sarvam-105b",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": (
                                "Under contract statistical-default-escalate-v1, bound outcome is REVIEW. "
                                "This provides guaranteed <= 5% error rate."
                            ),
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 120, "completion_tokens": 25},
            },
        )

    with pytest.raises(SarvamValidationError, match="PROHIBITED_GUARANTEE_CLAIM"):
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p2-sarvam-105b-retest-v2",
            ledger_path=v2_bad_ledger,
            log_path=v2_bad_log,
            report_path=v2_bad_report,
            account_lock_path=p["lock"],
            sibling_ledgers=(),
            api_key="test-secret-key-xyz",
            http_client=httpx.Client(transport=httpx.MockTransport(_v2_guarantee_handler)),
        )
    rep_bad = json.loads(v2_bad_report.read_text(encoding="utf-8"))
    assert rep_bad["usage_accounting_status"] == "MEASURED"
    assert rep_bad["phase_state"]["pending_checkpoint"]["job_id"] == "p2-sarvam-105b-retest-v2"


def test_cp24_prism_and_saaras_inr_accounting_and_dictate_safety(tmp_path: Path) -> None:
    """Verify Prism token-based INR, Saaras duration-based INR, UNKNOWN fallback, and Dictate safety."""
    from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, MASSIVE_60_INTENT_CRITERIA

    # Build a valid 3.0s 16 kHz mono 16-bit non-silent PCM WAV clip.
    wav_path = tmp_path / "owner_speech_test.wav"
    sr = 16000
    n_frames = sr * 3
    samples = [int(6000 * math.sin(2.0 * math.pi * 220.0 * i / sr)) for i in range(n_frames)]
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{n_frames}h", *samples))

    # 1. Prism MEASURED: 1096 input tokens * ₹4 / 1M = ₹0.004384 excl. GST.
    p_ok = _paths(tmp_path / "prism_ok")
    run_exploratory_smoke(
        phase=PHASE_3_NAME,
        init_ledger=True,
        ledger_path=p_ok["ledger"],
        log_path=p_ok["log"],
        report_path=p_ok["report"],
        account_lock_path=p_ok["lock"],
    )
    prism_body = fixture_prism_response(
        question_id="intent",
        options=list(MASSIVE_60_INTENTS),
        winner="alarm_set",
        p_top=0.62,
        runner_up="calendar_set",
        p_second=0.18,
    )
    prism_body["usage"] = {"input_tokens": 1096, "output_tokens": 0}
    res_p = run_exploratory_smoke(
        phase=PHASE_3_NAME,
        balance_before="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        expected_no_concurrent_activity=True,
        single_job_id="p3-prism-te",
        ledger_path=p_ok["ledger"],
        log_path=p_ok["log"],
        report_path=p_ok["report"],
        account_lock_path=p_ok["lock"],
        sibling_ledgers=(),
        api_key="test-secret-key-xyz",
        http_client=httpx.Client(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, json=prism_body))
        ),
    )
    assert res_p["job_result"]["usage_accounting_status"] == "MEASURED"
    assert res_p["job_result"]["estimated_inr_excl_gst"] == "0.004384"
    assert res_p["phase_state"]["estimated_inr_excl_gst"] == "0.004384"
    assert res_p["phase_state"]["pending_checkpoint"]["usage_accounting_status"] == "MEASURED"

    # 2. Prism missing usage -> UNKNOWN (never falsely 0.000000).
    p_unk = _paths(tmp_path / "prism_unk")
    run_exploratory_smoke(
        phase=PHASE_3_NAME,
        init_ledger=True,
        ledger_path=p_unk["ledger"],
        log_path=p_unk["log"],
        report_path=p_unk["report"],
        account_lock_path=p_unk["lock"],
    )
    prism_no_usage = dict(prism_body)
    prism_no_usage.pop("usage", None)
    from conformaindic.validation import PrismValidationError

    with pytest.raises(PrismValidationError, match="missing usage"):
        run_exploratory_smoke(
            phase=PHASE_3_NAME,
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p3-prism-ml",
            ledger_path=p_unk["ledger"],
            log_path=p_unk["log"],
            report_path=p_unk["report"],
            account_lock_path=p_unk["lock"],
            sibling_ledgers=(),
            api_key="test-secret-key-xyz",
            http_client=httpx.Client(
                transport=httpx.MockTransport(lambda req: httpx.Response(200, json=prism_no_usage))
            ),
        )
    rep_pu = json.loads(p_unk["report"].read_text(encoding="utf-8"))
    assert rep_pu["usage_accounting_status"] == "UNKNOWN"
    assert rep_pu["estimated_inr_excl_gst"] == "UNKNOWN"
    assert rep_pu["phase_state"]["pending_checkpoint"]["estimated_inr_excl_gst_for_job"] == "UNKNOWN"

    # 3. Saaras duration-based INR estimate: 3.0s * ₹0.49 / 60 = ₹0.024500 excl. GST.
    p_sa = _paths(tmp_path / "saaras")
    run_exploratory_smoke(
        phase=PHASE_2_NAME,
        init_ledger=True,
        ledger_path=p_sa["ledger"],
        log_path=p_sa["log"],
        report_path=p_sa["report"],
        account_lock_path=p_sa["lock"],
    )
    res_sa = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        balance_before="100.00",
        confirm_2dp_balance=True,
        ack_detection_only_budget=True,
        expected_no_concurrent_activity=True,
        single_job_id="p2-saaras-kn",
        audio_kn=wav_path,
        ledger_path=p_sa["ledger"],
        log_path=p_sa["log"],
        report_path=p_sa["report"],
        account_lock_path=p_sa["lock"],
        sibling_ledgers=(),
        api_key="test-secret-key-xyz",
        http_client=httpx.Client(
            transport=httpx.MockTransport(
                lambda req: httpx.Response(
                    200,
                    json={"transcript": "synth kn", "language_code": "kn-IN", "request_id": "synth-stt"},
                )
            )
        ),
    )
    assert res_sa["job_result"]["usage_accounting_status"] == "ESTIMATED_FROM_AUDIO_DURATION"
    assert res_sa["job_result"]["audio_duration_s"] == 3.0
    assert res_sa["job_result"]["estimated_inr_excl_gst"] == "0.024500"
    assert res_sa["phase_state"]["estimated_inr_excl_gst"] == "0.024500"

    # 4. Dictate enforces human confirmation and cannot override verdict or execute actions.
    from conformaindic.integrations.dictate import DictateRequest, parse_dictate_response

    dic_res = parse_dictate_response(
        {
            "transcript": "synth or",
            "text": "synth or",
            "language_code": "or-IN",
            "model": "dictate-v1-2026-11-05",
            "usage": {"audio_duration_s": 3.0},
            "request_id": "synth-dic",
        },
        request=DictateRequest(audio_bytes=wav_path.read_bytes(), filename=wav_path.name, language_code="or-IN"),
        latency_s=0.1,
        source_kind="offline_fixture",
    )
    assert dic_res.requires_user_confirmation is True
    assert dic_res.can_override_decision is False
    assert dic_res.can_execute_external_action is False


def test_cp24r_cross_phase_reconciliation_all_safeguards(tmp_path: Path) -> None:
    """Test valid chain, replay protection, tampering, wrong balance, unresolved ckpts, crash recovery & back-compat."""
    from conformaindic.exploratory_ledger import (
        EXPLORATORY_LEDGER_SCHEMA_VERSION,
        PHASE_2_105B_RETEST_V2_NAME,
        PersistentExploratoryLedger,
        _compute_anchor_payload,
    )

    def _build_chain(base: Path) -> tuple[dict[str, Path], Path, Path, Path]:
        p = _paths(base)
        v2_l = base / "v2_ledger.json"
        v2_log = base / "v2_attempts.jsonl"
        v2_rep = base / "v2_report.json"

        # Init primary (phase2 + phase3) & v2
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            init_ledger=True,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            init_ledger=True,
            ledger_path=v2_l,
            log_path=v2_log,
            report_path=v2_rep,
            account_lock_path=p["lock"],
        )
        mock_c = _make_exploratory_mock_client(recorded=[])

        # Target phase2 runs 1 job: 100.00 -> 99.80 (debit 0.20)
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            balance_before="100.00",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p2-mayura-hi-en",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            sibling_ledgers=(),
            api_key="test-secret-key-xyz",
            http_client=mock_c,
        )
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            balance_after="99.80",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )

        # Sibling v2 runs 1 job: 99.80 -> 99.30 (debit 0.50)
        def _ok_105b(req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "id": "synth-105b",
                    "model": "sarvam-105b",
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": (
                                    "Under contract statistical-default-escalate-v1, bound outcome is REVIEW. "
                                    "This is uncertified exploratory statistical screening requiring human confirmation "
                                    "and external actions remain blocked."
                                ),
                            },
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 20},
                },
            )

        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            balance_before="99.80",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p2-sarvam-105b-retest-v2",
            ledger_path=v2_l,
            log_path=v2_log,
            report_path=v2_rep,
            account_lock_path=p["lock"],
            sibling_ledgers=(),
            api_key="test-secret-key-xyz",
            http_client=httpx.Client(transport=httpx.MockTransport(_ok_105b)),
        )
        run_exploratory_smoke(
            phase=PHASE_2_105B_RETEST_V2_NAME,
            balance_after="99.30",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=v2_l,
            log_path=v2_log,
            report_path=v2_rep,
            account_lock_path=p["lock"],
        )

        # Sibling phase3 (same ledger file as phase2) runs 1 job: 99.30 -> 99.27 (debit 0.03)
        run_exploratory_smoke(
            phase=PHASE_3_NAME,
            balance_before="99.30",
            confirm_2dp_balance=True,
            ack_detection_only_budget=True,
            expected_no_concurrent_activity=True,
            single_job_id="p3-prism-te",
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
            sibling_ledgers=(),
            api_key="test-secret-key-xyz",
            http_client=mock_c,
        )
        run_exploratory_smoke(
            phase=PHASE_3_NAME,
            balance_after="99.27",
            ack_checkpoint=True,
            ack_detection_only_budget=True,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )
        mock_c.close()
        return p, v2_l, v2_log, v2_rep

    # 1. Valid reconciliation + backward compatibility (strip cross_phase_reconciliations & anchor key).
    p, v2_l, v2_log, _ = _build_chain(tmp_path / "valid")
    raw_state = json.loads(p["ledger"].read_text(encoding="utf-8"))
    for ph in raw_state["phases"].values():
        ph.pop("cross_phase_reconciliations", None)
    p["ledger"].write_text(json.dumps(raw_state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    anchor_p = p["ledger"].with_name(p["ledger"].name + ".anchor.json")
    raw_anchor = json.loads(anchor_p.read_text(encoding="utf-8"))
    for ph in raw_anchor["phases"].values():
        ph.pop("reconciliation_count", None)
    anchor_p.write_text(json.dumps(raw_anchor, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    links = (
        (v2_l, v2_log, (PHASE_2_105B_RETEST_V2_NAME,), PHASE_2_105B_RETEST_V2_NAME),
        (p["ledger"], p["log"], (PHASE_2_NAME, PHASE_3_NAME), PHASE_3_NAME),
    )

    # Lock contention must block reconciliation.
    with AccountExecutionLock(path=p["lock"], runner="other-runner"):
        with pytest.raises(AccountExecutionLockError):
            run_exploratory_smoke(
                phase=PHASE_2_NAME,
                reconcile_from_siblings=True,
                reconcile_target_balance="99.27",
                reconcile_links=links,
                ledger_path=p["ledger"],
                log_path=p["log"],
                report_path=p["report"],
                account_lock_path=p["lock"],
            )

    # Wrong/unexplained balance must fail closed without mutating ledger.
    with pytest.raises(ExploratoryLedgerError, match="Unexplained balance difference"):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            reconcile_from_siblings=True,
            reconcile_target_balance="99.26",
            reconcile_links=links,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )

    rep = run_exploratory_smoke(
        phase=PHASE_2_NAME,
        reconcile_from_siblings=True,
        reconcile_target_balance="99.27",
        reconcile_links=links,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    assert rep["status"] == "BALANCE_RECONCILED"
    assert rep["http_requests_sent"] == 0
    assert rep["phase_state"]["last_confirmed_balance"] == "99.27"
    assert rep["phase_state"]["credits_consumed"] == "0.20"  # UNCHANGED!
    assert rep["reconciliation"]["multi_file_transactional_atomicity"] is False
    assert len(rep["reconciliation"]["source_links"]) == 2

    # 2. Duplicate / replay rejection (even though mutable whole-ledger hash changed).
    with pytest.raises(ExploratoryLedgerError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            reconcile_from_siblings=True,
            reconcile_target_balance="99.27",
            reconcile_links=links,
            ledger_path=p["ledger"],
            log_path=p["log"],
            report_path=p["report"],
            account_lock_path=p["lock"],
        )

    # 3. Tampered sibling evidence (anchor rollback / debit mismatch) fails closed.
    p_t, v2_lt, v2_logt, _ = _build_chain(tmp_path / "tampered")
    tampered = json.loads(v2_lt.read_text(encoding="utf-8"))
    tampered["phases"][PHASE_2_105B_RETEST_V2_NAME]["credits_consumed"] = "0.49"
    v2_lt.write_text(json.dumps(tampered, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ExploratoryLedgerError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            reconcile_from_siblings=True,
            reconcile_target_balance="99.27",
            reconcile_links=(
                (v2_lt, v2_logt, (PHASE_2_105B_RETEST_V2_NAME,), PHASE_2_105B_RETEST_V2_NAME),
                (p_t["ledger"], p_t["log"], (PHASE_2_NAME, PHASE_3_NAME), PHASE_3_NAME),
            ),
            ledger_path=p_t["ledger"],
            log_path=p_t["log"],
            report_path=p_t["report"],
            account_lock_path=p_t["lock"],
        )

    # 4. Unresolved checkpoint in sibling fails closed.
    p_u, v2_lu, v2_logu, _ = _build_chain(tmp_path / "unresolved")
    l_u = json.loads(v2_lu.read_text(encoding="utf-8"))
    l_u["phases"][PHASE_2_105B_RETEST_V2_NAME]["pending_checkpoint"] = {"job_id": "pending-x"}
    v2_lu.write_text(json.dumps(l_u, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ExploratoryCheckpointRequiredError):
        run_exploratory_smoke(
            phase=PHASE_2_NAME,
            reconcile_from_siblings=True,
            reconcile_target_balance="99.27",
            reconcile_links=(
                (v2_lu, v2_logu, (PHASE_2_105B_RETEST_V2_NAME,), PHASE_2_105B_RETEST_V2_NAME),
                (p_u["ledger"], p_u["log"], (PHASE_2_NAME, PHASE_3_NAME), PHASE_3_NAME),
            ),
            ledger_path=p_u["ledger"],
            log_path=p_u["log"],
            report_path=p_u["report"],
            account_lock_path=p_u["lock"],
        )

    # 5. Simulated partial crash between JSONL append and ledger replace fails closed!
    p_c, v2_lc, v2_logc, _ = _build_chain(tmp_path / "crash")
    with p_c["log"].open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "sequence": 99,
                    "utc_timestamp": "2026-12-26T16:00:00+00:00",
                    "phase": PHASE_2_NAME,
                    "event": "cross_phase_balance_reconciled",
                    "reconciliation_id": "xpr-crash",
                }
            )
            + "\n"
        )
    with pytest.raises(ExploratoryLedgerError, match="partial crash"):
        PersistentExploratoryLedger(
            p_c["ledger"], log_path=p_c["log"], phase_names=(PHASE_2_NAME, PHASE_3_NAME)
        ).load_state()


def test_cp25_optional_phase3_jobs_blocked_at_execution_boundary(tmp_path: Path) -> None:
    """Verify all 7 optional Phase 3 split jobs are suspended in dry-run and fail closed before ledger/HTTP."""
    expected_suspended = frozenset(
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
    assert SUSPENDED_PHASE3_STATUS == "SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25"
    assert SUSPENDED_OPTIONAL_PHASE3_JOB_IDS == expected_suspended

    p = _paths(tmp_path)

    # 1. Full Phase 3 dry-run marks all 7 optional split jobs suspended (and 7 Prism jobs READY).
    full_dry = run_exploratory_smoke(
        phase=PHASE_3_NAME,
        dry_run=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
        audio_kn=p["audio_kn"],
        audio_or=p["audio_or"],
        audio_bn=p["audio_bn"],
        pdf_en=p["pdf_en"],
    )
    assert full_dry["status"] == "DRY_RUN_READY"
    assert set(full_dry["suspended_jobs"]) == expected_suspended
    assert full_dry["http_requests_sent"] == 0
    for item in full_dry["jobs"]:
        if item["job_id"] in expected_suspended:
            assert item["readiness"] == SUSPENDED_PHASE3_STATUS
        else:
            assert item["readiness"] == "READY"
    assert not p["ledger"].exists()

    # 2. Initialize isolated ledger and snapshot exact bytes/sequence before blocked execution attempts.
    run_exploratory_smoke(
        phase=PHASE_3_NAME,
        init_ledger=True,
        ledger_path=p["ledger"],
        log_path=p["log"],
        report_path=p["report"],
        account_lock_path=p["lock"],
    )
    ledger_bytes_before = p["ledger"].read_bytes()
    log_bytes_before = p["log"].read_bytes() if p["log"].exists() else b""
    recorded: list[httpx.Request] = []
    client = _make_exploratory_mock_client(recorded=recorded, doc_ai_pending_polls=1)
    try:
        for job_id in sorted(expected_suspended):
            # Single-job dry-run returns overall SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25.
            single_dry = run_exploratory_smoke(
                phase=PHASE_3_NAME,
                dry_run=True,
                single_job_id=job_id,
                ledger_path=p["ledger"],
                log_path=p["log"],
                report_path=p["report"],
                account_lock_path=p["lock"],
                audio_or=p["audio_or"],
                audio_bn=p["audio_bn"],
                pdf_en=p["pdf_en"],
            )
            assert single_dry["status"] == SUSPENDED_PHASE3_STATUS
            assert single_dry["jobs"][0]["readiness"] == SUSPENDED_PHASE3_STATUS
            assert single_dry["suspended_jobs"] == [job_id]
            assert single_dry["http_requests_sent"] == 0

            # Non-dry-run with MockTransport and allow_live=True still fails closed with 0 HTTP & 0 ledger mutation.
            with pytest.raises(PrismLiveBlockedError, match=SUSPENDED_PHASE3_STATUS):
                run_exploratory_smoke(
                    phase=PHASE_3_NAME,
                    allow_live=True,
                    confirm_2dp_balance=True,
                    expected_no_concurrent_activity=True,
                    balance_before="100.00",
                    single_job_id=job_id,
                    ledger_path=p["ledger"],
                    log_path=p["log"],
                    report_path=p["report"],
                    account_lock_path=p["lock"],
                    sibling_ledgers=(),
                    audio_or=p["audio_or"],
                    audio_bn=p["audio_bn"],
                    pdf_en=p["pdf_en"],
                    api_key="test-secret-key-xyz",
                    http_client=client,
                    doc_ai_poll_interval_s=0.0,
                )
    finally:
        client.close()

    assert len(recorded) == 0
    assert p["ledger"].read_bytes() == ledger_bytes_before
    assert (p["log"].read_bytes() if p["log"].exists() else b"") == log_bytes_before
    ps = PersistentExploratoryLedger(p["ledger"], log_path=p["log"]).get_phase_state(PHASE_3_NAME)
    assert ps["jobs_attempted"] == 0
    assert ps["http_requests_attempted"] == 0
    assert ps["balance_before"] is None
    assert ps["pending_checkpoint"] is None
