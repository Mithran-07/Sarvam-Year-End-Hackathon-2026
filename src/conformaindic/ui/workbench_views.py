"""CP18 Figma-aligned Workbench views (Workflows A–E) for ConformaIndic.

Strictly offline and local-first: zero live API calls, zero external URLs,
and zero raw user text injected into unescaped HTML. All existing widget keys
are preserved verbatim for compatibility with the Streamlit AppTest suite.
"""

from __future__ import annotations

import html
from typing import Callable

import altair as alt
import pandas as pd
import streamlit as st

from conformaindic.app_service import (
    UserConfirmationRequiredError,
    WorkbenchResult,
    load_day1_live_kannada_record,
    prepare_dictation_review_note,
    prepare_document_intake,
    prepare_speech_intake,
    run_workbench,
)
from conformaindic.data.app_examples import (
    get_app_example,
    get_curated_fixture_examples,
    get_dictation_fixture_example,
    get_localized_ui_strings,
    match_curated_fixture_example,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    resolve_language,
    sarvam_locale_for,
)
from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18
from conformaindic.governance.contracts import DecisionOutcome
from conformaindic.ui.components import (
    render_badge_row,
    render_confidence_vs_reliability_card,
    render_kpi_card,
    render_notice_banner,
    render_policy_row,
    render_probability_bars,
    render_product_journey_stepper,
    render_step_card,
    status_pill_html,
)
from conformaindic.ui.theme import COLORS

_MODE_LABELS: tuple[str, ...] = ("Text", "Speech", "Document", "Translate")


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _lang_label(code: str) -> str:
    spec = resolve_language(code)
    tier_tag = (
        "PRIMARY"
        if spec.tier == "primary_benchmark"
        else ("EXPLORATORY" if spec.tier == "exploratory_application" else "UNSUPPORTED")
    )
    if spec.native_name and spec.native_name != spec.name:
        return f"{spec.native_name} · {spec.name} ({code}) [{tier_tag}]"
    return f"{spec.name} ({code}) [{tier_tag}]"


def _render_card_heading(
    title: str,
    subtitle: str | None = None,
    *,
    pill_label: str | None = None,
    pill_variant: str = "neutral",
) -> None:
    pill_html = status_pill_html(pill_label, variant=pill_variant) if pill_label else ""
    sub_html = (
        f'<p style="margin:0.2rem 0 0 0;font-size:0.8125rem;line-height:1.45;'
        f'color:{COLORS["secondary"]};">{_esc(subtitle)}</p>'
        if subtitle
        else ""
    )
    header_html = (
        '<div style="display:flex;flex-wrap:wrap;align-items:flex-start;'
        'justify-content:space-between;gap:0.5rem;margin-bottom:0.75rem;">'
        '<div style="min-width:0;">'
        f'<h2 style="margin:0;font-size:1.1875rem;line-height:1.3;font-weight:700;'
        f'color:{COLORS["ink"]};letter-spacing:-0.01em;">{_esc(title)}</h2>'
        f"{sub_html}"
        "</div>"
        f"<div>{pill_html}</div>"
        "</div>"
    )
    st.markdown(header_html, unsafe_allow_html=True)


def _render_section_micro_label(label: str) -> None:
    st.markdown(
        f'<div style="font-size:0.6875rem;font-weight:700;letter-spacing:0.08em;'
        f'text-transform:uppercase;color:{COLORS["muted"]};'
        f'margin:0.75rem 0 0.4rem 0;">{_esc(label)}</div>',
        unsafe_allow_html=True,
    )


def _render_mode_switcher(
    active_mode: str,
    navigate_to: Callable[[str], None] | None,
    *,
    key_prefix: str,
) -> None:
    if navigate_to is None:
        return
    cols = st.columns(len(_MODE_LABELS), gap="small")
    for col, label in zip(cols, _MODE_LABELS):
        with col:
            st.button(
                label,
                key=f"{key_prefix}_mode_{label}",
                type="primary" if label == active_mode else "secondary",
                use_container_width=True,
                on_click=navigate_to,
                args=(label,),
            )


def _render_language_badges(lang_code: str) -> None:
    spec = resolve_language(lang_code)
    ui = get_localized_ui_strings(lang_code)
    badges: list[tuple[str, str]] = []
    if spec.tier == "primary_benchmark":
        badges.append(("PRIMARY BENCHMARK (4-LANG P0)", "mint"))
    elif spec.tier == "exploratory_application":
        badges.append(("EXPLORATORY — NEVER CERTIFIED", "amber"))
    else:
        badges.append(("UNSUPPORTED — FORCED REVIEW", "danger"))

    if spec.code == "kn-IN":
        badges.append(("PRISM: 8×60-INTENT PILOT + 1×18-SCENARIO DAY-1", "mint"))
    elif spec.code in {"ta-IN", "hi-IN", "en-US"}:
        badges.append(("PRISM: 8×60-INTENT TRAIN PILOT", "mint"))
    elif spec.tier == "exploratory_application":
        badges.append(("PRISM: 1×60-INTENT EXPLORATORY SMOKE", "amber"))
    else:
        badges.append(("OFFLINE FIXTURE ONLY", "neutral"))

    offline_label = ui.get("offline_badge", "")
    if offline_label and offline_label.upper() != "OFFLINE FIXTURE ONLY":
        badges.append((offline_label, "amber"))

    render_badge_row(badges)
    if spec.limitation_message:
        st.caption(spec.limitation_message)


def _render_action_links(
    navigate_to: Callable[[str], None] | None,
    *,
    key_prefix: str,
) -> None:
    if navigate_to is None:
        return
    c1, c2 = st.columns(2, gap="small")
    with c1:
        st.button(
            "Inspect decision evidence",
            key=f"{key_prefix}_nav_evidence",
            type="secondary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Evidence & policy",),
        )
    with c2:
        st.button(
            "Compare languages",
            key=f"{key_prefix}_nav_lab",
            type="secondary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Language lab",),
        )


def _render_decision_card_contents(
    wb: WorkbenchResult,
    *,
    active_stage: str,
    navigate_to: Callable[[str], None] | None,
    key_prefix: str,
    chart_title_suffix: str = "",
) -> None:
    """Render Figma `2:524` completed decision state inside the right bordered card."""
    is_cached_live = wb.mode_label == "CACHED_DAY1_LIVE_KANNADA_SINGLE_CALL"
    source_pill = (
        "Cached Day 1 live (18-scenario, n=1)"
        if is_cached_live
        else "Public fixture demo"
    )
    _render_card_heading(
        "Decision",
        f"{wb.native_name} ({wb.language_code}) · Routing-only statistical governance",
        pill_label=source_pill,
        pill_variant="mint" if is_cached_live else "neutral",
    )

    if wb.fixture_match_status == "UNMATCHED_CUSTOM_TEXT_FALLBACK":
        render_notice_banner(
            "Custom text not scored — Public Fixture-Only Demo",
            (
                "Live Sarvam Prism inference is disabled in this demo. "
                "The probabilities displayed come from the default curated fixture "
                f"({wb.fixture_id or 'default fixture'}), NOT an independent evaluation of your custom text."
            ),
            variant="amber",
            show_dot=True,
        )
    elif wb.fixture_match_status == "MATCHED_CURATED_FIXTURE" and wb.fixture_id:
        label_suffix = f" ({wb.fixture_label})" if wb.fixture_label else ""
        st.caption(
            f"Precomputed public fixture · {wb.fixture_id}{label_suffix} · no live API call"
        )

    outcome = wb.decision.outcome
    if outcome == DecisionOutcome.ACCEPT:
        render_notice_banner(
            "ACCEPT · Routing only (external action blocked)",
            "Statistical screening passed, yet external execution remains disabled in this workbench.",
            variant="mint",
            show_dot=True,
        )
    elif outcome == DecisionOutcome.ABSTAIN:
        render_notice_banner(
            "ABSTAIN · Human review required",
            "Input or contract checks failed closed; no automated intent label is recommended.",
            variant="amber",
            show_dot=True,
        )
    else:
        render_notice_banner(
            "REVIEW · Human confirmation required",
            "Top candidate is advisory only until calibration evidence and human sign-off are complete.",
            variant="amber",
            show_dot=True,
        )

    if wb.translation is not None:
        render_notice_banner(
            f"Isolated Path Active · {wb.translation.path_tag}",
            "Native-policy certified ACCEPT is blocked for translated inputs.",
            variant="amber",
            show_dot=True,
        )

    # 2x2 progressive-disclosure metric layout (Prediction Set strictly uncalibrated upfront)
    rescaled_val = (
        f"{wb.record.rescaled_confidence * 100:.1f}% ({wb.record.rescaled_confidence:.4f})"
        if wb.record.rescaled_confidence is not None
        else "N/A"
    )
    row1_c1, row1_c2 = st.columns(2, gap="small")
    with row1_c1:
        render_kpi_card(
            "Top Intent",
            wb.decision.recommended_label or "None",
            "Suggested candidate only; not auto-executed.",
        )
    with row1_c2:
        render_kpi_card(
            "Raw Top Probability",
            f"{wb.record.top_probability * 100:.1f}% ({wb.record.top_probability:.4f})",
            "Gated Prism raw p_top before any rescaling.",
        )
    row2_c1, row2_c2 = st.columns(2, gap="small")
    with row2_c1:
        render_kpi_card(
            "Rescaled Confidence",
            rescaled_val,
            "Provider/post-hoc rescaling; separate from raw p_top.",
        )
    with row2_c2:
        render_kpi_card(
            "Prediction Set",
            "Not available (uncalibrated)",
            "Certified conformal quantile is not yet measured.",
        )

    # Top-5 Figma horizontal probability bars (collapsed under warning expander on unmatched custom text)
    ranked_top5 = wb.record.ranked_options()[:5]
    bar_variant = (
        "amber"
        if wb.record.top_probability < 0.70 or outcome == DecisionOutcome.ABSTAIN
        else "teal"
    )
    if wb.fixture_match_status == "UNMATCHED_CUSTOM_TEXT_FALLBACK":
        with st.expander(
            "Default fixture probability distribution (NOT a score of your custom text)",
            expanded=False,
        ):
            st.warning(
                "These bars show the default curated fixture distribution because live "
                "scoring is disabled in offline mode."
            )
            render_probability_bars(
                ranked_top5,
                highlight_top=True,
                bar_variant=bar_variant,
                subtitle="Default fixture top-5 probabilities (NOT your custom input)",
            )
    else:
        render_probability_bars(
            ranked_top5,
            highlight_top=True,
            bar_variant=bar_variant,
            subtitle="Top-5 candidate probabilities (raw gated Prism distribution)",
        )

    # Plain-language explanation upfront
    with st.expander("Why did ConformaIndic route here?", expanded=True):
        for line in wb.plain_explanations:
            st.write(f"- {line}")

    # CP18-C: Confidence vs. Evidence-Bound Reliability side-by-side card
    render_confidence_vs_reliability_card(
        raw_p_top=wb.record.top_probability,
        rescaled_confidence=wb.record.rescaled_confidence,
        outcome=outcome.value,
        language_code=wb.language_code,
        cutoff=0.90,
    )

    # CP18-F: Unified 7-product journey stepper
    render_product_journey_stepper(active_stage=active_stage)

    # Sarvam 105B advisory explanation (strictly non-overriding)
    if wb.advisory_explanation is not None:
        render_notice_banner(
            "Sarvam 105B Advisory Explanation · Cannot Override Verdict",
            wb.advisory_explanation.text,
            variant="neutral",
        )

    # Optional Bulbul v4 Flash spoken explanation playback (offline WAV chime fixture)
    if wb.speech is not None:
        _render_section_micro_label("Bulbul v4 Flash Spoken Explanation (Offline WAV Fixture)")
        st.audio(wb.speech.audio_bytes, format="audio/wav")

    # Cross-workspace navigation links
    _render_action_links(navigate_to, key_prefix=key_prefix)

    # Expandable technical evidence & uncertified previews
    with st.expander("Technical evidence & uncertified previews", expanded=False):
        st.markdown(
            f"**Entropy `H`:** `{wb.entropy_nats:.4f}` nats (`H_norm={wb.normalized_entropy:.4f}`) · "
            f"**Top-2 Margin:** `{wb.top_two_margin:.4f}` · "
            f"**Mode:** `{wb.mode_label}`"
        )
        st.write(
            "**Reason codes:** "
            + (", ".join(f"`{c}`" for c in wb.decision.reason_codes) if wb.decision.reason_codes else "`none`")
        )

        st.markdown("**Illustrative Uncertified Prediction Sets (NOT Certified Coverage)**")
        st.caption(
            "No live calibration quantile exists yet. These preview sets illustrate "
            "APS (primary) vs LAC (comparator) structure strictly for inspection."
        )
        st.write(
            f"- **APS preview (primary, q=0.90, uncertified):** `{list(wb.aps_preview_set)}` "
            f"(size {len(wb.aps_preview_set)})"
        )
        st.write(
            f"- **LAC preview (comparator, q=0.35, uncertified):** `{list(wb.lac_preview_set)}` "
            f"(size {len(wb.lac_preview_set)})"
        )

        if wb.document is not None:
            st.write(
                f"**Document trust metadata:** `trusted={wb.document.trusted}` · "
                f"injection flags: `{list(wb.document.injection_flags)}`"
            )
        if wb.translation is not None:
            st.write(
                f"**Translation provenance:** `{wb.translation.path_tag}` "
                f"(`{wb.translation.source_language_code}` -> `{wb.translation.target_language_code}`)"
            )

        top_ranked = wb.record.ranked_options()[:12]
        df_probs = pd.DataFrame(top_ranked, columns=["option", "probability"])
        chart = (
            alt.Chart(df_probs)
            .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
            .encode(
                x=alt.X(
                    "probability:Q",
                    scale=alt.Scale(domain=[0, 1]),
                    title="Raw Probability (gated)",
                ),
                y=alt.Y("option:N", sort="-x", title="Option"),
                color=alt.condition(
                    alt.datum.option == wb.record.top_label,
                    alt.value(COLORS["primary"]),
                    alt.value("#B8CDC8"),
                ),
                tooltip=["option", alt.Tooltip("probability:Q", format=".4f")],
            )
            .properties(
                height=290,
                title=f"Top-12 Raw Probability Distribution{chart_title_suffix}",
            )
            .configure_axis(
                gridColor=COLORS["border"],
                domainColor=COLORS["border"],
                tickColor=COLORS["border"],
                labelColor=COLORS["secondary"],
                titleColor=COLORS["ink"],
            )
            .configure_view(stroke=None)
            .configure_title(color=COLORS["ink"], fontSize=13, anchor="start")
        )
        st.altair_chart(chart, use_container_width=True)

        render_notice_banner(
            "Routing-only execution receipt",
            (
                f"can_execute_external_action={wb.decision.execution_authorization.can_execute_external_action} — "
                f"{wb.decision.execution_authorization.boundary_note}"
            ),
            variant="neutral",
        )

        st.markdown("**Pipeline Provenance Notes**")
        for note in wb.notes:
            st.caption(f"• {note}")


def render_workflow_a(
    taxonomy_id: str,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Workflow A — Multilingual Text Decision (Figma `4:25` start + `2:524` active)."""
    left_col, right_col = st.columns([1.0, 1.38], gap="medium")

    with left_col:
        with st.container(border=True):
            _render_card_heading(
                "Analyze a request",
                "Enter or load native-script text to inspect intent uncertainty and routing policy.",
            )
            _render_mode_switcher("Text", navigate_to, key_prefix="wf_a")

            lang_options = [s.code for s in APP_LANGUAGES] + ["fr-FR"]
            lang_code = st.selectbox(
                "Language (native script + benchmark tier)",
                options=lang_options,
                format_func=_lang_label,
                key="wf_a_lang",
            )
            _render_language_badges(lang_code)

            curated_examples = get_curated_fixture_examples(lang_code)
            example_by_id = {c.fixture_id: c for c in curated_examples}
            example_ids = list(example_by_id.keys())
            example_key = f"wf_a_example_{lang_code}"
            prev_example_key = f"wf_a_prev_example_{lang_code}"
            if st.session_state.get(example_key) not in example_by_id:
                st.session_state[example_key] = example_ids[0]
            selected_example_id = st.selectbox(
                "Curated deterministic example",
                options=example_ids,
                format_func=lambda fid: example_by_id[fid].label,
                key=example_key,
            )
            selected_ex = example_by_id[selected_example_id]
            st.caption(selected_ex.description)

            demo_clicked = st.button(
                "Load 1-Click Native Demo Example",
                key="wf_a_demo_btn",
                type="secondary",
                use_container_width=True,
            )
            day1_available = load_day1_live_kannada_record() is not None
            use_day1_live = st.checkbox(
                "Replay Day 1 cached live Kannada Prism call (n=1)",
                value=False,
                disabled=(
                    lang_code != "kn-IN"
                    or taxonomy_id != TAXONOMY_ID_SCENARIOS_18
                    or not day1_available
                ),
                key="wf_a_day1_live",
            )
            if not day1_available:
                st.caption(
                    "Private Day 1 local cache is excluded from public checkout; "
                    "Public Fixture-Only Demo active."
                )

            text_key = f"wf_a_text_{lang_code}"
            prev_example_id = st.session_state.get(prev_example_key)
            selection_changed = (
                prev_example_id is not None and prev_example_id != selected_example_id
            )
            if demo_clicked or selection_changed or text_key not in st.session_state:
                st.session_state[text_key] = selected_ex.utterance
            st.session_state[prev_example_key] = selected_example_id

            user_text = st.text_area(
                f"Native-script input ({resolve_language(lang_code).native_name})",
                key=text_key,
                height=104,
            )

            enable_105b = st.checkbox(
                "Include Sarvam 105B advisory explanation (offline fixture)",
                value=True,
                key="wf_a_105b",
            )
            enable_bulbul = st.checkbox(
                "Synthesize Bulbul v4 Flash audio (offline WAV fixture)",
                value=False,
                key="wf_a_bulbul",
            )

            has_text = bool(user_text.strip())
            _render_section_micro_label("Before execution")
            render_policy_row(
                "Native input",
                "Text is ready for offline Prism evaluation." if has_text else "Enter text or load a demo example.",
                "Confirmed" if has_text else "Pending",
                "mint" if has_text else "amber",
            )
            render_policy_row(
                "External action",
                "Routing-only workbench; downstream writes are blocked.",
                "Blocked",
                "danger",
            )
            st.caption("Offline action · no live request")

    with right_col:
        with st.container(border=True):
            if not user_text.strip():
                _render_card_heading(
                    "Ready to analyze",
                    "Provide native-script input on the left to generate an offline reliability decision.",
                    pill_label="Waiting for input",
                    pill_variant="neutral",
                )
                render_step_card(
                    "How this reliability check works",
                    "Every request passes through transparent uncertainty checks before routing.",
                    [
                        ("Confirm source", "Review the native-script utterance and language benchmark tier."),
                        ("Inspect the intent", "Examine raw top-5 probabilities separately from rescaled confidence."),
                        ("Review the decision", "Confirm escalation policy with external execution strictly blocked."),
                    ],
                )
                render_product_journey_stepper(active_stage="Input")
                return

            try:
                with st.spinner("Running offline Prism reliability evaluation..."):
                    wb = run_workbench(
                        input_pathway="text",
                        language_code=lang_code,
                        text_input=user_text,
                        taxonomy_id=taxonomy_id,
                        use_cached_day1_live=bool(use_day1_live and day1_available),
                        enable_105b_explanation=enable_105b,
                        enable_bulbul_audio=enable_bulbul,
                    )
            except Exception as exc:
                st.error(f"Workflow A backend error: {exc}")
                render_notice_banner(
                    "Workflow A validation error",
                    str(exc),
                    variant="danger",
                    show_dot=True,
                )
                return

            _render_decision_card_contents(
                wb,
                active_stage="Bulbul" if enable_bulbul else "Core",
                navigate_to=navigate_to,
                key_prefix="wf_a",
            )


def render_workflow_b(
    taxonomy_id: str,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Workflow B — Speech-Assisted Decision (Figma `4:158` confirmation gate)."""
    left_col, right_col = st.columns([1.0, 1.38], gap="medium")

    with left_col:
        with st.container(border=True):
            _render_card_heading(
                "Analyze a request",
                "Upload audio or preview the offline Saaras v4 transcript before confirming.",
            )
            _render_mode_switcher("Speech", navigate_to, key_prefix="wf_b")

            lang_options = [s.code for s in APP_LANGUAGES]
            lang_code = st.selectbox(
                "Speech language",
                options=lang_options,
                format_func=_lang_label,
                key="wf_b_lang",
            )
            _render_language_badges(lang_code)
            st.caption(
                f"API locale mapping: Saaras v4 = `{sarvam_locale_for(lang_code, 'saaras')}` · "
                f"Bulbul v4 Flash = `{sarvam_locale_for(lang_code, 'bulbul')}`"
            )

            uploaded = st.file_uploader(
                "Optional: upload audio clip (<=30s, offline preview only — never transmitted)",
                type=["wav", "mp3", "m4a", "ogg"],
                key="wf_b_upload",
            )
            audio_bytes = uploaded.getvalue() if uploaded is not None else None
            audio_name = uploaded.name if uploaded is not None else None
            if uploaded is not None:
                st.warning(
                    "Offline mode hashes uploaded audio bytes for provenance only and does NOT "
                    "transcribe uploaded audio. The fixture transcript below is demonstration-only "
                    "and NOT extracted from your file."
                )

            try:
                transcript_preview = prepare_speech_intake(
                    lang_code,
                    audio_bytes=audio_bytes,
                    filename=audio_name,
                )
            except Exception as exc:
                st.error(f"Speech intake preview error: {exc}")
                return
            edited_transcript = st.text_area(
                "Review / edit transcript before confirming",
                value=transcript_preview.transcript,
                height=92,
                key=f"wf_b_transcript_{lang_code}_{transcript_preview.audio_sha256[:12]}",
            )
            st.caption(
                f"Audio SHA-256: `{transcript_preview.audio_sha256[:16]}...` · "
                f"Model: `{transcript_preview.model}`"
            )

            confirmed = st.checkbox(
                "I confirm this speech transcript is accurate and authorize routing to Prism/decide().",
                value=False,
                key=f"wf_b_confirm_{lang_code}",
            )
            enable_bulbul = st.checkbox(
                "Play Bulbul v4 Flash spoken explanation from ApprovedSpeechScript (offline WAV fixture)",
                value=True,
                key="wf_b_bulbul",
            )

            _render_section_micro_label("Input & authorization")
            render_policy_row(
                "Source confirmation",
                "User must verify the Saaras v4 transcript before routing.",
                "Confirmed" if confirmed else "Pending",
                "mint" if confirmed else "amber",
            )
            render_policy_row(
                "External action",
                "Routing-only workbench; downstream writes are blocked.",
                "Blocked",
                "danger",
            )
            st.caption("Offline action · no live request")

    with right_col:
        with st.container(border=True):
            if not confirmed:
                _render_card_heading(
                    "Waiting for confirmed input",
                    "Speech transcripts are held at the confirmation gate until explicitly approved.",
                    pill_label="Confirmation required",
                    pill_variant="amber",
                )
                render_step_card(
                    "Confirm transcript before routing",
                    "Automatic speech recognition can mishear names, dates, or intent cues.",
                    [
                        ("Confirm source", "Inspect and edit the Saaras v4 transcript, then tick the confirmation box."),
                        ("Inspect the intent", "View raw top-5 probabilities and separate rescaled confidence."),
                        ("Review the decision", "Inspect human-review routing and optional Bulbul WAV playback."),
                    ],
                )
                render_product_journey_stepper(active_stage="Confirm")
                return

            try:
                wb = run_workbench(
                    input_pathway="voice_fixture",
                    language_code=lang_code,
                    text_input=edited_transcript,
                    taxonomy_id=taxonomy_id,
                    speech_confirmed=confirmed,
                    uploaded_audio_bytes=audio_bytes,
                    uploaded_audio_filename=audio_name,
                    enable_105b_explanation=True,
                    enable_bulbul_audio=enable_bulbul,
                )
            except UserConfirmationRequiredError as exc:
                render_notice_banner("Confirmation gate active", str(exc), variant="amber", show_dot=True)
                return
            except Exception as exc:
                st.error(f"Workflow B error: {exc}")
                render_notice_banner("Workflow B error", str(exc), variant="danger", show_dot=True)
                return

            _render_decision_card_contents(
                wb,
                active_stage="Bulbul" if enable_bulbul else "Core",
                navigate_to=navigate_to,
                key_prefix="wf_b",
                chart_title_suffix=" (Speech Intake)",
            )


def render_workflow_c(
    taxonomy_id: str,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Workflow C — Document-Assisted Decision (Figma `4:294` + prompt-injection guard)."""
    left_col, right_col = st.columns([1.0, 1.38], gap="medium")

    with left_col:
        with st.container(border=True):
            _render_card_heading(
                "Analyze a request",
                "Inspect untrusted Document AI text and injection flags before confirming.",
            )
            _render_mode_switcher("Document", navigate_to, key_prefix="wf_c")

            lang_options = [s.code for s in APP_LANGUAGES]
            lang_code = st.selectbox(
                "Document language",
                options=lang_options,
                format_func=_lang_label,
                key="wf_c_lang",
            )
            inject_demo = st.checkbox(
                "Simulate embedded prompt-injection attack",
                value=True,
                key="wf_c_inject",
            )
            _render_language_badges(lang_code)
            st.caption(
                f"API locale mapping: Document AI (`sarvam-vision-v1`) = `{sarvam_locale_for(lang_code, 'doc_ai')}`"
            )

            uploaded = st.file_uploader(
                "Optional: upload synthetic PDF/TXT document (offline preview only — never transmitted)",
                type=["pdf", "txt", "md"],
                key="wf_c_upload",
            )
            doc_bytes = uploaded.getvalue() if uploaded is not None else None
            doc_name = uploaded.name if uploaded is not None else None
            custom_text = None
            is_text_upload = (
                uploaded is not None
                and uploaded.name.lower().endswith((".txt", ".md"))
            )
            if uploaded is not None and not is_text_upload:
                st.warning(
                    "Offline mode hashes uploaded PDF bytes for provenance only and does NOT "
                    "parse uploaded PDFs. The fixture text below is demonstration-only and NOT "
                    "extracted from your file."
                )
            if is_text_upload and doc_bytes is not None:
                custom_text = doc_bytes.decode("utf-8", errors="replace")

            try:
                extract = prepare_document_intake(
                    lang_code,
                    file_bytes=doc_bytes,
                    filename=doc_name,
                    include_injection=inject_demo,
                    custom_text=custom_text,
                )
            except Exception as exc:
                st.error(f"Document intake preview error: {exc}")
                return

            st.text_area(
                "Sanitized untrusted document text (read-only preview)",
                value=extract.sanitized_text,
                height=110,
                disabled=True,
                key=f"wf_c_preview_{lang_code}_{inject_demo}_{extract.document_sha256[:12]}",
            )
            if extract.injection_flags:
                render_notice_banner(
                    "Prompt-injection patterns flagged (DISABLED_DATA_ONLY)",
                    (
                        f"Detected patterns: {', '.join(str(f) for f in extract.injection_flags)}. "
                        "Content is treated strictly as inert data (DISABLED_DATA_ONLY) and never executed."
                    ),
                    variant="danger",
                    show_dot=True,
                )
            else:
                render_notice_banner(
                    "Injection scan clear",
                    "No embedded prompt-injection patterns detected in the extracted fixture text.",
                    variant="mint",
                )

            confirmed = st.checkbox(
                "I inspected the extracted document text and injection flags, and confirm routing to Prism/decide().",
                value=False,
                key=f"wf_c_confirm_{lang_code}_{inject_demo}",
            )

            _render_section_micro_label("Input & authorization")
            render_policy_row(
                "Source confirmation",
                "Extracted text and injection flags must be reviewed before routing.",
                "Confirmed" if confirmed else "Pending",
                "mint" if confirmed else "amber",
            )
            render_policy_row(
                "External action",
                "Routing-only workbench; downstream writes are blocked.",
                "Blocked",
                "danger",
            )
            st.caption("Offline action · no live request")

    with right_col:
        with st.container(border=True):
            if not confirmed:
                _render_card_heading(
                    "Waiting for confirmed input",
                    "Untrusted document content is held until reviewed and explicitly confirmed.",
                    pill_label="Confirmation required",
                    pill_variant="amber",
                )
                render_step_card(
                    "Review document extract & security scan",
                    "Uploaded files are treated as untrusted data and scanned before classification.",
                    [
                        ("Confirm source", "Inspect extracted text and any flagged prompt-injection alerts."),
                        ("Inspect the intent", "Evaluate raw probability evidence after explicit confirmation."),
                        ("Review the decision", "Verify routing-only output with DISABLED_DATA_ONLY isolation."),
                    ],
                )
                render_product_journey_stepper(active_stage="Confirm")
                return

            pathway = (
                "document_injection_fixture"
                if extract.injection_flags
                else "document_fixture"
            )
            try:
                wb = run_workbench(
                    input_pathway=pathway,
                    language_code=lang_code,
                    text_input=custom_text or "",
                    taxonomy_id=taxonomy_id,
                    document_confirmed=confirmed,
                    uploaded_doc_bytes=doc_bytes,
                    uploaded_doc_filename=doc_name,
                    enable_105b_explanation=True,
                )
            except UserConfirmationRequiredError as exc:
                render_notice_banner("Confirmation gate active", str(exc), variant="amber", show_dot=True)
                return
            except Exception as exc:
                st.error(f"Workflow C error: {exc}")
                render_notice_banner("Workflow C error", str(exc), variant="danger", show_dot=True)
                return

            _render_decision_card_contents(
                wb,
                active_stage="Core",
                navigate_to=navigate_to,
                key_prefix="wf_c",
                chart_title_suffix=" (Document Intake)",
            )


def render_workflow_d(
    taxonomy_id: str,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Workflow D — Translation-Assisted Robustness Path (Figma `4:430`)."""
    left_col, right_col = st.columns([1.0, 1.38], gap="medium")

    with left_col:
        with st.container(border=True):
            _render_card_heading(
                "Analyze a request",
                "Optional Mayura Translate path isolated under TRANSLATED_ROBUSTNESS_PATH.",
            )
            _render_mode_switcher("Translate", navigate_to, key_prefix="wf_d")

            indic_codes = [s.code for s in APP_LANGUAGES if s.code != "en-US"]
            lang_code = st.selectbox(
                "Source native language",
                options=indic_codes,
                format_func=_lang_label,
                key="wf_d_lang",
            )
            _render_language_badges(lang_code)
            st.caption(
                f"API locale mapping: Translate = `{sarvam_locale_for(lang_code, 'translate')}` -> `en-IN`"
            )

            ex = get_app_example(lang_code)
            source_text = st.text_area(
                f"Native input ({resolve_language(lang_code).native_name})",
                value=ex.utterance,
                height=90,
                key=f"wf_d_src_{lang_code}",
            )
            enable_tr = st.checkbox(
                "Enable Mayura Translate (routes through TRANSLATED_ROBUSTNESS_PATH)",
                value=True,
                key="wf_d_enable_tr",
            )
            matched_d = match_curated_fixture_example(lang_code, source_text)
            if not enable_tr:
                preview_value = "(Translation disabled — native path)"
                preview_tag = "disabled"
            elif matched_d is not None and matched_d.english_translation:
                preview_value = matched_d.english_translation
                preview_tag = matched_d.fixture_id
            else:
                preview_value = "(Offline Mayura translation unavailable for edited custom text)"
                preview_tag = "custom"
                st.warning(
                    "Offline Mayura cannot translate arbitrary edited text (live translation API "
                    "is disabled). Source text differs from curated fixtures, so no fixture "
                    "translation is substituted."
                )

            st.text_area(
                "Offline English translation fixture",
                value=preview_value,
                height=90,
                disabled=True,
                key=f"wf_d_tgt_{lang_code}_{enable_tr}_{preview_tag}",
            )

            if enable_tr:
                render_notice_banner(
                    "Isolated Evidence Path · TRANSLATED_ROBUSTNESS_PATH",
                    "Translated inputs are never conflated with native benchmarks; native-policy certified ACCEPT is blocked.",
                    variant="amber",
                    show_dot=True,
                )

            confirmed = st.checkbox(
                "I reviewed the translation preview and acknowledge TRANSLATED_ROBUSTNESS_PATH isolation.",
                value=False,
                key=f"wf_d_confirm_{lang_code}",
            )

            _render_section_micro_label("Input & authorization")
            render_policy_row(
                "Source confirmation",
                "Confirm translation preview before running the isolated robustness pass.",
                "Confirmed" if confirmed else "Pending",
                "mint" if confirmed else "amber",
            )
            render_policy_row(
                "External action",
                "Native-policy certified ACCEPT and external writes are blocked.",
                "Blocked",
                "danger",
            )
            st.caption("Offline action · no live request")

    with right_col:
        with st.container(border=True):
            if not confirmed:
                _render_card_heading(
                    "Waiting for confirmed input",
                    "Confirm the native text and translation preview before routing.",
                    pill_label="Confirmation required",
                    pill_variant="amber",
                )
                render_step_card(
                    "Confirm isolated translation robustness check",
                    "Translation can alter subtle intent phrasing and never counts as native calibration.",
                    [
                        ("Confirm source", "Compare the native utterance with the offline Mayura English preview."),
                        ("Inspect the intent", "Review raw probability shifts on TRANSLATED_ROBUSTNESS_PATH."),
                        ("Review the decision", "Verify native-policy certified ACCEPT remains blocked."),
                    ],
                )
                render_product_journey_stepper(active_stage="Translate")
                return

            try:
                wb = run_workbench(
                    input_pathway="text",
                    language_code=lang_code,
                    text_input=source_text,
                    taxonomy_id=taxonomy_id,
                    enable_translate=enable_tr,
                    enable_105b_explanation=True,
                    fixture_id=matched_d.fixture_id if matched_d is not None else None,
                )
            except Exception as exc:
                st.error(f"Workflow D error: {exc}")
                render_notice_banner("Workflow D error", str(exc), variant="danger", show_dot=True)
                return
            _render_decision_card_contents(
                wb,
                active_stage="Translate" if enable_tr else "Core",
                navigate_to=navigate_to,
                key_prefix="wf_d",
                chart_title_suffix=" (Translated Robustness Path)",
            )


def render_workflow_e(
    taxonomy_id: str,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Workflow E — Human Review Queue & Dictate-Assisted Correction Notes."""
    left_col, right_col = st.columns([1.0, 1.38], gap="medium")

    active_fixture_id = str(st.session_state.get("cp30_active_fixture_id") or "").strip() or None
    active_text = str(st.session_state.get("cp30_active_text") or "").strip()
    active_home_lang = str(st.session_state.get("cp30_language_code") or "").strip() or None
    has_active_context = bool(active_text or active_fixture_id)

    with left_col:
        with st.container(border=True):
            _render_card_heading(
                "Review & Dictate",
                "Capture non-overriding human correction notes via offline Dictate fixture.",
            )
            _render_mode_switcher("", navigate_to, key_prefix="wf_e")

            use_active_ctx = False
            if has_active_context:
                use_active_ctx = st.checkbox(
                    "Bind active Home request context",
                    value=False,
                    key="wf_e_use_active_context",
                )
                if use_active_ctx:
                    st.caption(
                        f"Active context: fixture=`{active_fixture_id or 'custom'}` · "
                        f"locale=`{active_home_lang or 'default'}`"
                    )

            lang_options = [s.code for s in APP_LANGUAGES]
            selected_lang = st.selectbox(
                "Case / reviewer dictation language",
                options=lang_options,
                format_func=_lang_label,
                key="wf_e_lang",
            )
            lang_code = (
                active_home_lang
                if (use_active_ctx and active_home_lang in lang_options)
                else selected_lang
            )
            bound_fixture_id = active_fixture_id if use_active_ctx else None
            bound_text_input = active_text if use_active_ctx else ""
            _render_language_badges(lang_code)

            dictate_locale = sarvam_locale_for(lang_code, "dictate")
            if lang_code == "od-IN":
                render_notice_banner(
                    "Verified Odia BCP-47 split active",
                    "Dictate receives `or-IN`, while Saaras, Bulbul, Translate, and DocAI use `od-IN`.",
                    variant="mint",
                    show_dot=True,
                )
            else:
                st.caption(f"Exact Dictate API locale: `{dictate_locale}`")

            fx_note = get_dictation_fixture_example(lang_code, fixture_id=bound_fixture_id)
            note_key = f"wf_e_note_{lang_code}_{bound_fixture_id or 'default'}"
            label_key = f"wf_e_label_{lang_code}_{bound_fixture_id or 'default'}"
            note_text = st.text_area(
                "Dictated reviewer correction note (offline fixture)",
                value=str(fx_note["note_text"]),
                height=100,
                key=note_key,
            )
            suggested = st.text_input(
                "Reviewer suggested label (advisory only)",
                value=str(fx_note["suggested_label"]),
                key=label_key,
            )
            confirmed = st.checkbox(
                "Reviewer confirms note (does NOT override verdict)",
                value=False,
                key=f"wf_e_confirm_{lang_code}",
            )

            _render_section_micro_label("Review guardrails")
            render_policy_row(
                "Note confirmation",
                "Reviewer dictation note is attached as advisory audit metadata.",
                "Confirmed" if confirmed else "Pending",
                "mint" if confirmed else "amber",
            )
            render_policy_row(
                "Verdict override",
                "Dictation notes can never override the statistical verdict.",
                "Blocked",
                "danger",
            )
            render_policy_row(
                "External action",
                "Routing-only workbench; downstream writes are blocked.",
                "Blocked",
                "danger",
            )
            st.caption("Offline action · no live request")

    with right_col:
        with st.container(border=True):
            try:
                wb = run_workbench(
                    input_pathway="text",
                    language_code=lang_code,
                    text_input=bound_text_input,
                    taxonomy_id=taxonomy_id,
                    enable_105b_explanation=True,
                    fixture_id=bound_fixture_id,
                )
            except Exception as exc:
                st.error(f"Workflow E error: {exc}")
                render_notice_banner("Workflow E error", str(exc), variant="danger", show_dot=True)
                return

            if wb.decision.outcome not in (DecisionOutcome.REVIEW, DecisionOutcome.ABSTAIN):
                _render_card_heading(
                    "Decision accepted — no dictation note required",
                    f"{wb.native_name} ({wb.language_code}) · Outcome: {wb.decision.outcome.value}",
                    pill_label="ACCEPT",
                    pill_variant="mint",
                )
                st.info(
                    "Outcome is ACCEPT — reviewer dictation notes apply only to REVIEW or ABSTAIN outcomes."
                )
                r1_c1, r1_c2 = st.columns(2, gap="small")
                with r1_c1:
                    render_kpi_card(
                        "Decision Outcome",
                        wb.decision.outcome.value,
                        "Certified routing-only outcome.",
                    )
                with r1_c2:
                    render_kpi_card(
                        "Top Recommendation",
                        wb.decision.recommended_label or "None",
                        "Routing only — external actions remain blocked.",
                    )
                _render_action_links(navigate_to, key_prefix="wf_e")
                return

            try:
                rev_note = prepare_dictation_review_note(
                    wb.decision,
                    lang_code,
                    note_override=note_text,
                    confirmed_by_reviewer=confirmed,
                    reviewer_label_suggestion=suggested,
                    contract_version=wb.contract.contract_version,
                    fixture_id=bound_fixture_id or wb.fixture_id,
                )
            except Exception as exc:
                st.error(f"Dictation note error: {exc}")
                render_notice_banner("Dictation note error", str(exc), variant="danger", show_dot=True)
                return

            _render_card_heading(
                "Escalated review record",
                f"{wb.native_name} ({wb.language_code}) · Bound to {rev_note.bound_decision_outcome}",
                pill_label="Offline fixture",
                pill_variant="neutral",
            )
            render_notice_banner(
                f"{wb.decision.outcome.value} · Human dictation note attached (advisory only)",
                "Dictated notes record reviewer feedback without altering statistical outcomes or authorizing external actions.",
                variant="amber",
                show_dot=True,
            )

            r1_c1, r1_c2 = st.columns(2, gap="small")
            with r1_c1:
                render_kpi_card(
                    "Decision Outcome",
                    wb.decision.outcome.value,
                    "Bound verdict cannot be overridden by notes.",
                )
            with r1_c2:
                render_kpi_card(
                    "Top Suggestion",
                    wb.decision.recommended_label or "None",
                    "Statistical suggestion prior to human review.",
                )
            r2_c1, r2_c2 = st.columns(2, gap="small")
            with r2_c1:
                render_kpi_card(
                    "Raw Top Probability",
                    f"{wb.record.top_probability * 100:.1f}% ({wb.record.top_probability:.4f})",
                    "Raw Prism output prior to human dictation.",
                )
            with r2_c2:
                render_kpi_card(
                    "Dictate API Locale",
                    rev_note.dictation.language_code,
                    "Verified Odia split maps od-IN -> or-IN." if lang_code == "od-IN" else "Exact Dictate endpoint locale.",
                )

            render_product_journey_stepper(active_stage="Review + Dictate")

            _render_section_micro_label("Structured ReviewerDictationNote Record (Offline Fixture)")
            st.json(rev_note.to_dict())

            render_notice_banner(
                "Guardrails intact",
                (
                    f"can_override_decision={rev_note.can_override_decision} · "
                    f"can_execute_external_action={rev_note.can_execute_external_action} · "
                    f"bound_decision_outcome={rev_note.bound_decision_outcome} · "
                    f"Dictate API locale={rev_note.dictation.language_code}"
                ),
                variant="mint",
            )

            _render_action_links(navigate_to, key_prefix="wf_e")
