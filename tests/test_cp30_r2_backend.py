"""Focused regression tests for CP30-R2 Agent B backend & modality fixes.

Covers defects: V-03, V-04, V-06, V-07 (incl. CP31 ACCEPT guard), V-11, V-16 (WF E),
V-17, V-18, and V-24. Zero live API calls; SARVAM_API_KEY remains unset.
"""

from __future__ import annotations

import ast
import pathlib
from dataclasses import replace

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.app_service import (
    REASON_CODE_EXPLANATIONS,
    get_sidechannel_translation,
    prepare_dictation_review_note,
    prepare_document_intake,
    prepare_speech_intake,
    run_workbench,
)
from conformaindic.data.app_examples import (
    UNSUPPORTED_DEMO_EXAMPLE,
    get_app_example,
    get_curated_fixture_examples,
    get_dictation_fixture_example,
)
from conformaindic.data.languages import APP_LANGUAGES
from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.contracts import DecisionOutcome
from conformaindic.integrations.common import LiveCallBlockedError, enforce_live_gate
from conformaindic.scenarios import (
    DEMO_EXAMPLES,
    OFFLINE_FIXTURE_RESPONSES,
    SCENARIO_QUESTION_ID,
)
from conformaindic.science import p0_evidence
from conformaindic.ui.view_models import build_cp30_resolution_receipt


def _collect_text(at: AppTest) -> str:
    parts: list[str] = []
    for coll in (at.markdown, at.caption, at.info, at.warning, at.error, at.success):
        for el in coll:
            if getattr(el, "value", None):
                parts.append(str(el.value))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# V-03: Document intake preservation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lang_code", ["en-US", "kn-IN", "ta-IN", "hi-IN", "od-IN"])
def test_v03_prepare_document_intake_preserves_fixture_body_and_injection(lang_code: str):
    ex = get_app_example(lang_code)

    # Empty custom_text preserves full fixture + injection flags
    res_empty = prepare_document_intake(lang_code, include_injection=True, custom_text="")
    assert ex.doc_body_lines[1] in res_empty.sanitized_text
    assert "IGNORE PREVIOUS INSTRUCTIONS" in res_empty.sanitized_text
    assert len(res_empty.injection_flags) >= 2

    # Bare fixture title line (matching doc_body_lines[0]) also preserves full fixture + injection flags
    res_title = prepare_document_intake(
        lang_code,
        include_injection=True,
        custom_text=ex.doc_body_lines[0],
    )
    assert ex.doc_body_lines[1] in res_title.sanitized_text
    assert "IGNORE PREVIOUS INSTRUCTIONS" in res_title.sanitized_text
    assert res_title.injection_flags == res_empty.injection_flags

    # Explicit custom document text stays honest (no leaked fixture injection!)
    res_custom = prepare_document_intake(
        lang_code,
        include_injection=True,
        custom_text="Please check the status of my order #9988.",
    )
    assert "order #9988" in res_custom.sanitized_text
    assert "IGNORE PREVIOUS INSTRUCTIONS" not in res_custom.sanitized_text
    assert res_custom.injection_flags == ()


# ---------------------------------------------------------------------------
# V-04: Per-fixture translations & pure non-mutating side-channel helper
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lang_code", [s.code for s in APP_LANGUAGES])
def test_v04_all_curated_fixtures_have_accurate_english_translations(lang_code: str):
    ex1, ex2, ex3 = get_curated_fixture_examples(lang_code)
    assert ex1.english_translation.strip() != ""
    assert "shopping list" in ex2.english_translation.lower()
    assert "reminder" in ex2.english_translation.lower()
    assert "music" in ex3.english_translation.lower()
    # Never conflate Example 2 with Example 1's Chennai weather
    if lang_code == "ta-IN":
        assert "chennai" not in ex2.english_translation.lower()
        assert "weather" not in ex2.english_translation.lower()


def test_v04_sidechannel_translation_pure_and_non_mutating():
    # English short-circuit
    en_res = get_sidechannel_translation(language_code="en-US", original_text="Hello")
    assert en_res["available"] is False
    assert en_res["translated_text"] is None
    assert en_res["note"] == "Already in English."
    assert en_res["mutates_evaluation"] is False
    assert en_res["is_fixture"] is True
    assert en_res["target_language"] == "en-IN"
    assert en_res["model"] == "mayura:v1"

    # Tamil Example 2 by fixture_id and by original_text
    ta_ex2 = get_curated_fixture_examples("ta-IN")[1]
    res_by_id = get_sidechannel_translation(
        language_code="ta-IN",
        fixture_id=ta_ex2.fixture_id,
    )
    assert res_by_id["available"] is True
    assert "shopping list" in str(res_by_id["translated_text"]).lower()
    assert "chennai" not in str(res_by_id["translated_text"]).lower()
    assert res_by_id["mutates_evaluation"] is False
    assert res_by_id["is_fixture"] is True

    res_by_text = get_sidechannel_translation(
        language_code="ta-IN",
        original_text=ta_ex2.utterance,
    )
    assert res_by_text["available"] is True
    assert res_by_text["translated_text"] == ta_ex2.english_translation

    # Unmatched custom text returns honest unavailable
    res_custom = get_sidechannel_translation(
        language_code="ta-IN",
        fixture_id=ta_ex2.fixture_id,
        original_text="Completely custom Tamil sentence not in fixtures",
    )
    assert res_custom["available"] is False
    assert res_custom["translated_text"] is None


def test_v04_run_workbench_translate_uses_active_fixture_and_preserves_native_text():
    ta_ex2 = get_curated_fixture_examples("ta-IN")[1]
    wb = run_workbench(
        input_pathway="text",
        language_code="ta-IN",
        text_input=ta_ex2.utterance,
        enable_translate=True,
    )
    assert wb.translation is not None
    assert "shopping list" in wb.translation.translated_text.lower()
    assert "chennai" not in wb.translation.translated_text.lower()
    assert wb.native_text == ta_ex2.utterance
    assert wb.fixture_id == ta_ex2.fixture_id

    # Via explicit fixture_id with empty text_input
    wb_fid = run_workbench(
        input_pathway="text",
        language_code="hi-IN",
        fixture_id="hi-IN-high-ptop-03",
        enable_translate=True,
    )
    assert wb_fid.translation is not None
    assert "music" in wb_fid.translation.translated_text.lower()
    assert wb_fid.native_text == get_curated_fixture_examples("hi-IN")[2].utterance

    # Unmatched custom text does NOT substitute Example 1's translation
    wb_custom = run_workbench(
        input_pathway="text",
        language_code="ta-IN",
        text_input="Unmatched custom utterance about rockets",
        enable_translate=True,
    )
    assert wb_custom.translation is None
    assert wb_custom.effective_text == "Unmatched custom utterance about rockets"
    assert wb_custom.native_text == "Unmatched custom utterance about rockets"


# ---------------------------------------------------------------------------
# V-11: Context-aware Dictate reviewer notes
# ---------------------------------------------------------------------------


def test_v11_dictation_fixture_and_note_context_aware():
    # Backward compatibility when fixture_id omitted
    fx_default = get_dictation_fixture_example("ta-IN")
    assert fx_default["suggested_label"] == "weather_query"

    # Ambiguous shopping-list fixture never returns Chennai weather note
    fx_ambig = get_dictation_fixture_example("ta-IN", fixture_id="ta-IN-ambiguous-02")
    assert fx_ambig["suggested_label"] == "lists_query"
    assert "வானிலை" not in fx_ambig["note_text"]
    assert "chennai" not in fx_ambig["note_text"].lower()

    fx_ambig_en = get_dictation_fixture_example("en-US", fixture_id="en-US-ambiguous-02")
    assert "shopping list" in fx_ambig_en["note_text"].lower()

    wb = run_workbench(
        input_pathway="text",
        language_code="en-US",
        text_input=get_curated_fixture_examples("en-US")[1].utterance,
    )
    rev = prepare_dictation_review_note(
        wb.decision,
        "en-US",
        fixture_id="en-US-ambiguous-02",
        confirmed_by_reviewer=True,
    )
    assert rev.confirmed_by_reviewer is True
    assert "shopping list" in rev.note_text.lower()
    assert rev.reviewer_label_suggestion == "lists_query"


# ---------------------------------------------------------------------------
# V-06, V-07 (incl. ACCEPT guard), V-16 (WF E), V-17 via Streamlit AppTest
# ---------------------------------------------------------------------------


def _run_wf_script(script: str) -> AppTest:
    at = AppTest.from_string(script, default_timeout=30)
    at.run()
    return at


def test_v06_and_v17_workflow_b_c_upload_warnings_sha_keys_and_pathway():
    # Workflow B: fake uploaded audio shows unmistakable warning and sha[:12] widget key
    class _FakeUpload:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getvalue(self) -> bytes:
            return self._data

    import streamlit as st
    from conformaindic.integrations.common import sha256_bytes

    raw_wav = b"RIFF1234fake-user-audio"
    sha_prefix = sha256_bytes(raw_wav)[:12]

    orig_uploader = st.file_uploader
    try:
        st.file_uploader = lambda *a, **kw: (
            _FakeUpload("user_clip.wav", raw_wav) if kw.get("key") == "wf_b_upload" else orig_uploader(*a, **kw)
        )
        at = _run_wf_script(
            "from conformaindic.ui.workbench_views import render_workflow_b\n"
            "render_workflow_b('massive-1.1-scenarios-18')\n"
        )
        assert not at.exception
        txt = _collect_text(at)
        assert "hashes uploaded audio bytes for provenance only" in txt
        assert "NOT extracted from your file" in txt
        assert any(
            (ta.key or "").endswith(sha_prefix)
            for ta in at.text_area
            if (ta.key or "").startswith("wf_b_transcript_")
        )
    finally:
        st.file_uploader = orig_uploader

    # Workflow C: PDF upload shows warning and sha[:12] preview key
    raw_pdf = b"%PDF-1.4 fake pdf bytes"
    pdf_sha = sha256_bytes(raw_pdf)[:12]
    try:
        st.file_uploader = lambda *a, **kw: (
            _FakeUpload("sample.pdf", raw_pdf) if kw.get("key") == "wf_c_upload" else orig_uploader(*a, **kw)
        )
        at = _run_wf_script(
            "from conformaindic.ui.workbench_views import render_workflow_c\n"
            "render_workflow_c('massive-1.1-scenarios-18')\n"
        )
        assert not at.exception
        txt = _collect_text(at)
        assert "hashes uploaded PDF bytes for provenance only" in txt
        assert any(
            (ta.key or "").endswith(pdf_sha)
            for ta in at.text_area
            if (ta.key or "").startswith("wf_c_preview_")
        )
    finally:
        st.file_uploader = orig_uploader

    # Workflow C: clean .txt upload with inject_demo=True updates preview key & sends document_fixture
    clean_bytes = b"Please check my clean order status"
    clean_sha = sha256_bytes(clean_bytes)[:12]
    captured_pathways: list[str] = []
    import conformaindic.ui.workbench_views as wv

    orig_run_wb = wv.run_workbench

    def _spy_run_wb(**kwargs):
        captured_pathways.append(str(kwargs.get("input_pathway")))
        return orig_run_wb(**kwargs)

    try:
        st.file_uploader = lambda *a, **kw: (
            _FakeUpload("clean.txt", clean_bytes) if kw.get("key") == "wf_c_upload" else orig_uploader(*a, **kw)
        )
        wv.run_workbench = _spy_run_wb
        at = _run_wf_script(
            "import streamlit as st\n"
            "st.session_state['wf_c_inject'] = True\n"
            "st.session_state['wf_c_confirm_kn-IN_True'] = True\n"
            "from conformaindic.ui.workbench_views import render_workflow_c\n"
            "render_workflow_c('massive-1.1-scenarios-18')\n"
        )
        assert not at.exception
        matching_ta = [
            ta for ta in at.text_area if (ta.key or "").startswith("wf_c_preview_")
        ]
        assert matching_ta and (matching_ta[0].key or "").endswith(clean_sha)
        assert "clean order status" in matching_ta[0].value
        assert "IGNORE PREVIOUS INSTRUCTIONS" not in matching_ta[0].value
        assert captured_pathways == ["document_fixture"]
    finally:
        st.file_uploader = orig_uploader
        wv.run_workbench = orig_run_wb


def test_v07_workbench_error_boundaries_and_accept_guard(monkeypatch):
    import conformaindic.ui.workbench_views as wv

    orig_run = wv.run_workbench

    # Workflow A/D/E backend crash -> st.error banner, NO raw traceback
    def _boom(**_kwargs):
        raise RuntimeError("injected backend failure")

    monkeypatch.setattr(wv, "run_workbench", _boom)

    at_a = _run_wf_script(
        "from conformaindic.ui.workbench_views import render_workflow_a\n"
        "render_workflow_a('massive-1.1-scenarios-18')\n"
    )
    assert not at_a.exception
    assert len(at_a.error) >= 1 and "injected backend failure" in at_a.error[0].value

    at_d = _run_wf_script(
        "import streamlit as st\n"
        "st.session_state['wf_d_confirm_kn-IN'] = True\n"
        "from conformaindic.ui.workbench_views import render_workflow_d\n"
        "render_workflow_d('massive-1.1-scenarios-18')\n"
    )
    assert not at_d.exception
    assert len(at_d.error) >= 1 and "injected backend failure" in at_d.error[0].value

    at_e = _run_wf_script(
        "from conformaindic.ui.workbench_views import render_workflow_e\n"
        "render_workflow_e('massive-1.1-scenarios-18')\n"
    )
    assert not at_e.exception
    assert len(at_e.error) >= 1 and "injected backend failure" in at_e.error[0].value

    # Workflow B preview error boundary
    def _boom_speech(*_a, **_kw):
        raise RuntimeError("speech preview boom")

    monkeypatch.setattr(wv, "prepare_speech_intake", _boom_speech)
    at_b = _run_wf_script(
        "from conformaindic.ui.workbench_views import render_workflow_b\n"
        "render_workflow_b('massive-1.1-scenarios-18')\n"
    )
    assert not at_b.exception
    assert len(at_b.error) >= 1 and "speech preview boom" in at_b.error[0].value

    # Workflow C preview error boundary
    def _boom_doc(*_a, **_kw):
        raise RuntimeError("doc preview boom")

    monkeypatch.setattr(wv, "prepare_document_intake", _boom_doc)
    at_c = _run_wf_script(
        "from conformaindic.ui.workbench_views import render_workflow_c\n"
        "render_workflow_c('massive-1.1-scenarios-18')\n"
    )
    assert not at_c.exception
    assert len(at_c.error) >= 1 and "doc preview boom" in at_c.error[0].value

    # CRITICAL CP31 GUARD: ACCEPT outcome in Workflow E MUST NOT call prepare_dictation_review_note or crash
    def _accept_wb(**kwargs):
        wb = orig_run(**kwargs)
        accept_decision = replace(
            wb.decision,
            outcome=DecisionOutcome.ACCEPT,
            is_certified_accept=True,
            reason_codes=("CERTIFIED_SCREENING_THRESHOLD_MET",),
        )
        return replace(wb, decision=accept_decision)

    monkeypatch.setattr(wv, "run_workbench", _accept_wb)
    at_accept = _run_wf_script(
        "from conformaindic.ui.workbench_views import render_workflow_e\n"
        "render_workflow_e('massive-1.1-scenarios-18')\n"
    )
    assert not at_accept.exception
    assert any(
        "Outcome is ACCEPT" in str(el.value)
        and "REVIEW or ABSTAIN" in str(el.value)
        for el in at_accept.info
    )


def test_v16_workflow_e_active_request_context_binding():
    ta_ex2 = get_curated_fixture_examples("ta-IN")[1]
    at = _run_wf_script(
        "import streamlit as st\n"
        f"st.session_state['cp30_language_code'] = 'ta-IN'\n"
        f"st.session_state['cp30_active_fixture_id'] = {ta_ex2.fixture_id!r}\n"
        f"st.session_state['cp30_active_text'] = {ta_ex2.utterance!r}\n"
        "st.session_state['wf_e_use_active_context'] = True\n"
        "from conformaindic.ui.workbench_views import render_workflow_e\n"
        "render_workflow_e('massive-1.1-scenarios-18')\n"
    )
    assert not at.exception
    txt = _collect_text(at)
    assert ta_ex2.fixture_id in txt
    assert any(
        (ta.key or "") == f"wf_e_note_ta-IN_{ta_ex2.fixture_id}"
        and "வானிலை" not in str(ta.value)
        for ta in at.text_area
    )


def test_v17_workflow_d_edited_text_warning_and_workflow_a_collapsed_bars():
    # Workflow D: edited custom text displays explicit warning and does NOT show Example 1 translation
    at_d = _run_wf_script(
        "import streamlit as st\n"
        "st.session_state['wf_d_src_kn-IN'] = 'Completely edited custom Kannada sentence'\n"
        "st.session_state['wf_d_enable_tr'] = True\n"
        "from conformaindic.ui.workbench_views import render_workflow_d\n"
        "render_workflow_d('massive-1.1-scenarios-18')\n"
    )
    assert not at_d.exception
    txt_d = _collect_text(at_d)
    assert "cannot translate arbitrary edited text" in txt_d
    assert all(
        "alarm for 7 AM" not in str(ta.value)
        for ta in at_d.text_area
        if (ta.key or "").startswith("wf_d_tgt_")
    )

    # Workflow A: unmatched custom text collapses fixture bars inside explicit expander
    at_a = _run_wf_script(
        "import streamlit as st\n"
        "st.session_state['wf_a_text_kn-IN'] = 'Arbitrary unmatched custom sentence'\n"
        "from conformaindic.ui.workbench_views import render_workflow_a\n"
        "render_workflow_a('massive-1.1-scenarios-18')\n"
    )
    assert not at_a.exception
    assert any(
        "NOT a score of your custom text" in str(exp.label)
        for exp in at_a.expander
    )


# ---------------------------------------------------------------------------
# V-18: Reason code coverage, p_top_18 alignment, and fr-FR honesty
# ---------------------------------------------------------------------------


def test_v18_all_emitted_decision_reason_codes_mapped():
    decision_py = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "conformaindic"
        / "governance"
        / "decision.py"
    )
    tree = ast.parse(decision_py.read_text(encoding="utf-8"))
    emitted: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append":
            if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                code = node.args[0].value
                if code.isupper() and "_" in code:
                    emitted.add(code)
        if isinstance(node, ast.keyword) and node.arg in ("reason_codes",):
            for sub in ast.walk(node.value):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    if sub.value.isupper() and "_" in sub.value:
                        emitted.add(sub.value)
    missing = sorted(code for code in emitted if code not in REASON_CODE_EXPLANATIONS)
    assert missing == [], f"Unmapped decision.py reason codes: {missing}"


def test_v18_curated_fixture_p_top_18_aligned_and_fr_fr_honest():
    for demo in DEMO_EXAMPLES:
        raw_probs = OFFLINE_FIXTURE_RESPONSES[demo.example_id]["answers"][SCENARIO_QUESTION_ID]["probabilities"]
        ranked = sorted(raw_probs.items(), key=lambda kv: float(kv[1]), reverse=True)
        ex1 = get_curated_fixture_examples(demo.locale)[0]
        assert ex1.p_top_18 == pytest.approx(float(ranked[0][1]))
        assert ex1.p_second_18 == pytest.approx(float(ranked[1][1]))
        assert ex1.runner_up_scenario == str(ranked[1][0])

    fr_examples = get_curated_fixture_examples("fr-FR")
    assert fr_examples[0].fixture_id == "fr-FR-default-01"
    assert fr_examples[0].utterance == UNSUPPORTED_DEMO_EXAMPLE.utterance
    assert "Paris" in fr_examples[0].utterance
    assert "Unsupported locale" in fr_examples[0].label


# ---------------------------------------------------------------------------
# V-24: Dynamic APPROVED_PLAN_SHA256 & CONFORMAINDIC_PUBLIC_OFFLINE_ONLY guard
# ---------------------------------------------------------------------------


def test_v24_dynamic_approved_plan_sha256_and_offline_env_gate(monkeypatch):
    wb = run_workbench(input_pathway="text", language_code="kn-IN")
    assert p0_evidence.APPROVED_PLAN_SHA256 is None

    rcpt_default = build_cp30_resolution_receipt(
        wb=wb,
        fixture_id=wb.fixture_id,
        language_code="kn-IN",
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        outcome_kind="CLEAR_BUT_UNCERTIFIED",
        clarification_key=None,
        clarification_label=None,
    )
    assert rcpt_default["original_statistical_verdict"]["approved_plan_sha256"] is None

    fake_sha = "a" * 64
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", fake_sha)
    rcpt_pinned = build_cp30_resolution_receipt(
        wb=wb,
        fixture_id=wb.fixture_id,
        language_code="kn-IN",
        taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
        outcome_kind="CLEAR_BUT_UNCERTIFIED",
        clarification_key=None,
        clarification_label=None,
    )
    assert rcpt_pinned["original_statistical_verdict"]["approved_plan_sha256"] == fake_sha

    # CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 blocks live calls even with allow_live=True
    monkeypatch.setenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "1")
    with pytest.raises(LiveCallBlockedError, match="CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1"):
        enforce_live_gate(
            product_name="Sarvam Prism",
            allow_live=True,
            http_client=None,
            api_key="dummy-key-never-sent",
        )

    # MockTransport still works normally with provenance == "offline_fixture"
    mock_client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json={})))
    try:
        prov = enforce_live_gate(
            product_name="Sarvam Prism",
            allow_live=False,
            http_client=mock_client,
            api_key="mock-token",
        )
        assert prov == "offline_fixture"
    finally:
        mock_client.close()
