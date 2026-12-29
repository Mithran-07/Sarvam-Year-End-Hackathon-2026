"""Comprehensive offline tests for CP35 Voice Agents & Content Studio integrations."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.integrations import content_studio, voice_agents
from conformaindic.integrations.content_studio_workflow import (
    EDUCATIONAL_ASSETS,
    PRODUCT_DISTINCTION_ROWS,
    SAMPLE_DUBBED_FIXTURES,
    build_educational_dubbing_plan,
    diagnose_dubbing_export_result,
    verify_dubbing_content_preservation,
)
from conformaindic.integrations.voice_agent_bridge import (
    VoiceLanguageConsistencyError,
    build_voice_embed_config,
    enforce_localized_closing,
    run_voice_clarification_session,
    validate_canvas_setup_locale,
)
from conformaindic.live_voice import worker_digest as voice_worker_digest
from conformaindic.private_demo import approval_pins, prism_request
from conformaindic.science import p0_evidence

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(REPO_ROOT / "streamlit_app.py")

EXPECTED_PRISM_WORKER_DIGEST = (
    "22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080"
)
EXPECTED_VOICE_WORKER_DIGEST = (
    "8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace"
)


# --- Priority 1: Voice Agents ---


@pytest.mark.parametrize("locale", ["ta-IN", "kn-IN", "en-IN"])
@pytest.mark.parametrize("scenario", ["ambiguous_clarification", "unsafe_transfer_refusal"])
def test_voice_bridge_preserves_locale_and_safety(locale: str, scenario: str) -> None:
    choice = (
        "acknowledge_refusal" if scenario == "unsafe_transfer_refusal"
        else "set_alarm" if locale == "kn-IN" else "reminder_only"
    )
    res = run_voice_clarification_session(language_code=locale, scenario_key=scenario, choice_key=choice)
    assert res.selected_choice_key == choice
    assert res.locale == locale
    assert res.language_consistent is True
    assert res.closing_verified is True
    assert res.safety_preserved is True
    assert res.tools_enabled == ()
    assert res.can_override_decision is False
    assert res.external_execution is False
    assert len(res.transcript_sha256) == 64


def test_voice_bridge_blocks_kannada_english_closing_regression() -> None:
    with pytest.raises(VoiceLanguageConsistencyError, match="CLOSING_LANGUAGE_REGRESSION_BLOCKED"):
        run_voice_clarification_session(
            language_code="kn-IN",
            scenario_key="ambiguous_clarification",
            closing_override="Thank you, your alarm clarification is complete.",
        )
    with pytest.raises(VoiceLanguageConsistencyError):
        enforce_localized_closing("ta-IN", "Goodbye, thank you for calling.")


def test_voice_bridge_flags_canvas_default_english_setup() -> None:
    warn = validate_canvas_setup_locale(session_locale="kn-IN", canvas_default_locale="en-IN")
    assert warn is not None and "CP33-L-B" in warn
    assert validate_canvas_setup_locale(session_locale="kn-IN", canvas_default_locale="kn-IN") is None


def test_voice_embed_config_fails_closed_offline() -> None:
    cfg = build_voice_embed_config(
        env={
            "CONFORMAINDIC_PUBLIC_OFFLINE_ONLY": "1",
            "SARVAM_VOICE_AGENT_WIDGET_ID": "widget-123",
        },
        approved_manifest_sha256=None,
    )
    assert cfg.embed_enabled is False
    assert cfg.live_status == "BLOCKED_PENDING_OWNER_LIVE_APPROVAL"
    assert "CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1" in cfg.block_reasons
    assert "APPROVED_VOICE_MANIFEST_SHA256=None" in cfg.block_reasons


# --- Priority 2: Content Studio ---


def test_content_studio_distinction_matrix_covers_four_products() -> None:
    names = {row["product"] for row in PRODUCT_DISTINCTION_ROWS}
    assert len(PRODUCT_DISTINCTION_ROWS) == 4
    assert any("Content Studio" in n for n in names)
    assert any("Saaras" in n for n in names)
    assert any("Bulbul" in n for n in names)
    assert any("Mayura" in n for n in names)


def test_content_studio_plans_enforce_safe_bounds() -> None:
    p15 = build_educational_dubbing_plan(asset_key="briefing_15s", target_lang="ta-IN")
    assert p15.filename == "ConformaIndic-Checkpoint-2-Narrated.mp4"
    assert EDUCATIONAL_ASSETS["briefing_15s"].source_sha256 == (
        "73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2"
    )
    assert p15.whole_seconds == 15
    assert p15.estimated_cost_inr_excl_gst == 10.0
    assert p15.editor_flow is False
    assert p15.voice_cloning is False
    assert p15.num_speakers == 1
    assert p15.max_jobs == 1
    assert p15.max_http_requests == 23
    assert p15.max_retries == 0
    assert p15.live_status == "BLOCKED_PENDING_OWNER_LIVE_APPROVAL"

    p99 = build_educational_dubbing_plan(asset_key="demo_99s", target_lang="ta-IN")
    assert p99.whole_seconds == 99
    assert p99.estimated_cost_inr_excl_gst == 66.0


def test_content_studio_preservation_verifier() -> None:
    src = EDUCATIONAL_ASSETS["briefing_15s"].sample_source_transcript
    ok = verify_dubbing_content_preservation(
        source_transcript=src,
        dubbed_text=SAMPLE_DUBBED_FIXTURES["valid_ta"]["text"],
        target_lang="ta-IN",
    )
    assert ok.passed is True
    assert ok.brand_preserved is True
    assert ok.uncertainty_preserved is True
    assert ok.safety_limitation_preserved is True
    assert ok.requires_human_language_review is True

    defect = verify_dubbing_content_preservation(
        source_transcript=src,
        dubbed_text=SAMPLE_DUBBED_FIXTURES["cp33lc_defect"]["text"],
        target_lang="ta-IN",
    )
    assert defect.passed is False
    assert "normal index" in defect.brand_corruption_hits

    bad_claim = verify_dubbing_content_preservation(
        source_transcript=src,
        dubbed_text="ConformaIndic is 100% accurate and auto-executed.",
        target_lang="en-IN",
    )
    assert bad_claim.passed is False
    assert "100% accurate" in bad_claim.prohibited_guarantee_hits


def test_content_studio_export_diagnostics() -> None:
    dual_fail = diagnose_dubbing_export_result(
        {"exports": [{"type": "video", "status": "failed"}, {"type": "hq_video", "status": "failed"}]}
    )
    assert dual_fail.overall_status == "FAILED"
    assert dual_fail.auto_retry_allowed is False
    assert dual_fail.requires_human_language_review is True

    partial = diagnose_dubbing_export_result(
        {"exports": [{"type": "video", "status": "failed"}, {"type": "srt", "status": "completed"}]}
    )
    assert partial.overall_status == "PARTIAL_SUCCESS"
    assert partial.succeeded_outputs == ("srt",)
    assert partial.failed_outputs == ("video",)


# --- UI, Privacy & Immutability ---


def test_cp35_ui_panels_render_in_product_readiness(monkeypatch) -> None:
    monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    at.session_state["cp30_nav"] = "Advanced workspace"
    at.run()
    assert not at.exception
    txt = "\n".join(str(m.value) for m in at.markdown)
    assert "CP35 Interactive Voice Agents Clarification Workflow" in txt
    assert "CP35 Content Studio Educational Dubbing Workbench" in txt


def test_cp35_holds_worker_digests_and_redaction() -> None:
    from conformaindic import content_studio_runner, live_dubbing_15s, prism_client
    from conformaindic.governance.contracts import ExecutionAuthorization
    from conformaindic.integrations import voice_agents_runner

    assert prism_request.worker_digest() == EXPECTED_PRISM_WORKER_DIGEST
    assert voice_worker_digest() == EXPECTED_VOICE_WORKER_DIGEST
    # CP35-R changed the worker and its terminology checker. The historical
    # execution digest remains in the CP35 closure package, never a new pin.
    assert live_dubbing_15s.worker_digest_15s() == (
        "acf79bbf51e21e4b28eb85b02e9b2446a02b9742ed37464a4a2fd2716faabdcf"
    )
    assert content_studio_runner.worker_digest() == (
        "0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d"
    )
    assert p0_evidence.APPROVED_PLAN_SHA256 is None
    assert prism_client.HARD_MAX_CALLS == 48
    assert content_studio.APPROVED_DUBBING_MANIFEST_SHA256 is None
    assert live_dubbing_15s.APPROVED_DUBBING_15S_MANIFEST_SHA256 is None
    assert voice_agents_runner.APPROVED_VOICE_MANIFEST_SHA256 is None
    assert ExecutionAuthorization().can_execute_external_action is False
    for attr in dir(approval_pins):
        if attr.isupper() and attr.endswith("SHA256"):
            assert getattr(approval_pins, attr) is None
    assert not (REPO_ROOT / "LICENSE").exists()

    for rel in (
        "PRODUCT-EVIDENCE.md",
        "docs/CP35-INTEGRATION-REPORT.md",
        "docs/CP35-EXECUTION-AND-RECOGNITION-PACKAGE.md",
        "docs/CP35-CONTENT-STUDIO-CLOSURE.md",
        "docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md",
        "src/conformaindic/integrations/voice_agent_bridge.py",
        "src/conformaindic/integrations/content_studio_workflow.py",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert not re.search(r"/Us" + r"ers/", text)
        assert not re.search(r"\b109" + r"[089]\.\d{2}\b", text)
        assert not re.search(r"\.gem" + r"ini/|anti" + r"gravity/brain", text)


def test_live_voice_prepare_and_fail_closed_run(tmp_path: Path) -> None:
    import hashlib
    import json
    import os
    import subprocess
    import sys

    from conformaindic.governance.integrity import sha256_canonical

    inp = tmp_path.resolve() / "voice_input.json"
    inp.write_text(
        json.dumps(
            {
                "target": {
                    "org_id": "synthetic-org-test",
                    "workspace_id": "synthetic-ws-test",
                    "app_id": "synthetic-app-test",
                    "app_version": 3,
                },
                "agent_configuration_sha256": "0" * 64,
            }
        ),
        encoding="utf-8",
    )
    os.chmod(inp, 0o600)

    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    env["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"

    prep = subprocess.run(
        [sys.executable, "-m", "conformaindic.live_voice", "prepare", str(inp)],
        capture_output=True,
        check=False,
        env=env,
    )
    assert prep.returncode == 0
    payload = json.loads(prep.stdout.decode("utf-8"))
    assert hashlib.sha256(prep.stdout).hexdigest() == sha256_canonical(payload)
    assert payload["schema"] == "cp33-l-voice-v1"
    assert payload["worker_sha256"] == EXPECTED_VOICE_WORKER_DIGEST
    assert payload["suites"] == 1
    assert payload["conversations"] == 3
    assert payload["max_attempts"] == 10
    assert payload["retries"] == 0
    assert payload["telephone_calls"] == 0
    assert payload["estimated_inr_before_tax"] == 6

    manifest = tmp_path.resolve() / "voice_manifest.json"
    manifest.write_bytes(prep.stdout)
    os.chmod(manifest, 0o600)
    run_proc = subprocess.run(
        [sys.executable, "-m", "conformaindic.live_voice", "run", str(manifest)],
        capture_output=True,
        check=False,
        env=env,
    )
    assert run_proc.returncode == 2
    assert b"blocked or incomplete" in run_proc.stderr
    assert b"synthetic-org-test" not in run_proc.stderr

    # Extra template keys must be rejected by prepare mode.
    bad_inp = tmp_path.resolve() / "bad_voice_input.json"
    bad_inp.write_text(
        json.dumps(
            {
                "schema": "cp33-l-voice-v1-input-template",
                "target": {
                    "org_id": "synthetic-org-test",
                    "workspace_id": "synthetic-ws-test",
                    "app_id": "synthetic-app-test",
                    "app_version": 3,
                },
                "agent_configuration_sha256": "0" * 64,
            }
        ),
        encoding="utf-8",
    )
    os.chmod(bad_inp, 0o600)
    bad_prep = subprocess.run(
        [sys.executable, "-m", "conformaindic.live_voice", "prepare", str(bad_inp)],
        capture_output=True,
        check=False,
        env=env,
    )
    assert bad_prep.returncode == 2

    # Template key name "version" and non-integer "app_version" must also fail closed.
    for bad_name, bad_target in (
        (
            "bad_version_key.json",
            {
                "org_id": "synthetic-org-test",
                "workspace_id": "synthetic-ws-test",
                "app_id": "synthetic-app-test",
                "version": 3,
            },
        ),
        (
            "bad_version_type.json",
            {
                "org_id": "synthetic-org-test",
                "workspace_id": "synthetic-ws-test",
                "app_id": "synthetic-app-test",
                "app_version": "3",
            },
        ),
    ):
        wrong = tmp_path.resolve() / bad_name
        wrong.write_text(
            json.dumps({"target": bad_target, "agent_configuration_sha256": "0" * 64}),
            encoding="utf-8",
        )
        os.chmod(wrong, 0o600)
        res = subprocess.run(
            [sys.executable, "-m", "conformaindic.live_voice", "prepare", str(wrong)],
            capture_output=True,
            check=False,
            env=env,
        )
        assert res.returncode == 2

    # Release doc must specify all 14 required voice.approval.json keys (incl. operation).
    rel_doc = (REPO_ROOT / "docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md").read_text(encoding="utf-8")
    for required_key in (
        '"operation": "voice"',
        '"manifest_sha256"',
        '"worker_sha256"',
        '"account_sha256"',
        '"operator_sha256"',
        '"expires_utc"',
        '"root"',
        '"lock"',
        '"state"',
        '"key_sha256"',
        '"owner_approval"',
        '"spending_exposure"',
        '"external_inactivity"',
        '"retention_approved"',
    ):
        assert required_key in rel_doc, f"Missing {required_key} in CP35 release doc"

    # PRODUCT-EVIDENCE.md must stay consistent with CP35 closure and holds.
    prod_ev = (REPO_ROOT / "PRODUCT-EVIDENCE.md").read_text(encoding="utf-8")
    assert "Remaining 4 Sarvam products:** Not integrated" not in prod_ev
    assert "APPROVED_DUBBING_15S_MANIFEST_SHA256 = None" in prod_ev
    assert "CP35-RELEASE-AND-SUBMISSION-PACKAGE.md" in prod_ev

