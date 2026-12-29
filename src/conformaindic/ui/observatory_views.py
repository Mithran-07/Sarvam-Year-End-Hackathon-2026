"""ConformaIndic CP18 observatory, governance, and readiness views (Tabs 5–7).

Implements:
- ``render_workflow_f`` — Language lab (Figma ``2:642`` + CP18-D + CP18-E)
- ``render_workflow_g`` — Evidence & policy (Figma ``2:751`` + CP18-G)
- ``render_readiness_tab`` — Product readiness (Figma ``2:861`` + CP18-H)

Zero live API calls are executed by this module. Cached pilot summaries are
loaded exclusively through the fail-closed loader without duplicating scientific
math, and synthetic demonstrations remain unmistakably separated from empirical
measurements.
"""

from __future__ import annotations

import html
from typing import Any, Callable

import altair as alt
import pandas as pd
import streamlit as st

from conformaindic.app_service import (
    DEFAULT_NOW_UTC,
    REASON_CODE_EXPLANATIONS,
    build_default_artifact_bundle,
    build_default_manifest_receipt,
    load_day1_live_kannada_record,
    run_synthetic_evaluation_dashboard,
    run_tamper_verification_scenarios,
)
from conformaindic.data.cached_pilot_view import (
    CACHED_PILOT_BANNER,
    EXPECTED_LOCALES,
    load_cached_pilot_view,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    language_capability_matrix_rows,
)
from conformaindic.data.taxonomy import (
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
)
from conformaindic.governance.integrity import (
    UNSIGNED_HASH_DISCLAIMER,
    verify_artifact_bundle,
)
from conformaindic.integrations.content_studio import build_offline_dubbing_preview
from conformaindic.integrations.content_studio_workflow import (
    EDUCATIONAL_ASSETS,
    PRODUCT_DISTINCTION_ROWS,
    SAMPLE_DUBBED_FIXTURES,
    build_educational_dubbing_plan,
    diagnose_dubbing_export_result,
    verify_dubbing_content_preservation,
)
from conformaindic.integrations.cp33l_validation import CP33L_CHECKPOINTS
from conformaindic.integrations.registry import PRODUCT_REGISTRY, STUDIO_HISTORY, VOICE_HISTORY
from conformaindic.integrations.voice_agent_bridge import (
    VoiceLanguageConsistencyError,
    build_voice_embed_config,
    get_voice_scenario_choices,
    run_voice_clarification_session,
)
from conformaindic.integrations.voice_agents import Mode, VoiceClarificationView
from conformaindic.integrations.voice_agents_scenarios import CASES
from conformaindic.science import p0_evidence
from conformaindic.science.selective_risk import exact_screening_power
from conformaindic.ui import (
    render_badge_row,
    render_kpi_card,
    render_notice_banner,
    render_policy_row,
    render_probability_bars,
    render_product_journey_stepper,
    render_readiness_indicators,
    status_pill_html,
)
from conformaindic.ui.theme import COLORS

_LOCALE_DISPLAY_NAMES: dict[str, str] = {
    "kn-IN": "Kannada",
    "ta-IN": "Tamil",
    "hi-IN": "Hindi",
    "en-US": "English",
}

_SCIENTIFIC_READINESS_ITEMS: tuple[tuple[str, str, str], ...] = (
    (
        "Independent calibration",
        "Not measured",
        "Raw cal-A and cal-B partitions have not been collected for live scoring.",
    ),
    (
        "Held-out evaluation",
        "Not measured",
        "Frozen 4-language held-out test split awaits approved live evaluation.",
    ),
    (
        "Selective risk (5% target)",
        "Not measured",
        "Exact Clopper–Pearson screening upper bound has not been evaluated live.",
    ),
    (
        "Conformal coverage (α=0.10)",
        "Not measured",
        "Mondrian APS empirical prediction-set coverage requires live calibration.",
    ),
    (
        "Recovery analysis (≥10pp)",
        "Not measured",
        "Coverage recovery versus fixed 0.90 cutoff is unmeasured on live data.",
    ),
    (
        "Duplicate dependence",
        "Insufficient evidence",
        "Duplicate and near-duplicate correlation checks remain pending.",
    ),
    (
        "Frozen plan approval",
        "Not approved",
        "APPROVED_PLAN_SHA256 remains None until explicit owner approval.",
    ),
)

_SAFEGUARD_LOCALE_PALETTE: list[str] = [
    COLORS["primary"],
    COLORS["ink"],
    COLORS["amber_text"],
    COLORS["secondary"],
]


_PRODUCT_EVIDENCE_TITLE_BY_ID: dict[str, str] = {
    "translate": "Mayura / Translate",
    "doc-ai": "Document AI (Vision)",
}

_PRODUCT_EVIDENCE_DETAIL_BY_ID: dict[str, str] = {
    "sarvam-prism": (
        "39 canonical 60-intent (32 Phase 1 + 7 Phase 3) + 1 Day-1 18-scenario kn-IN (40 total) · "
        "11/11 app locales (4 primary + 7 exploratory Indic) · not certified"
    ),
    "sarvam-105b": (
        "en-IN only · 3 calls (1 passed v2 reasoning_effort=none + 2 earlier failed attempts preserved) · "
        "never overrides verdict"
    ),
    "saaras": (
        "kn-IN only · 1 call · owner non-native exploratory WAV · requires confirmation"
    ),
    "bulbul": (
        "kn-IN only · 1 call · bulbul:v4-flash · non-publication rule C-04"
    ),
    "translate": (
        "hi-IN → en-IN only · 1 call · mayura:v1 · isolated robustness path"
    ),
    "doc-ai": (
        "en-IN only · 1 job (1-page synthetic PDF, 3 HTTP requests) · trusted=False · 8-day retention"
    ),
    "dictate": (
        "or-IN only (od-IN app locale) · 1 call · owner non-native exploratory WAV · requires confirmation"
    ),
}


def _plan_approval_state() -> tuple[str, str, str]:
    """Return ``(sha_label, pill_label, pill_variant)`` from ``p0_evidence.APPROVED_PLAN_SHA256``."""
    sha = p0_evidence.APPROVED_PLAN_SHA256
    if sha:
        short = f"{sha[:12]}…" if len(sha) > 12 else str(sha)
        return short, "Approved (replay required)", "mint"
    return "None", "Not approved", "amber"


def _certified_language_count() -> int:
    """Return certified primary language count (strictly 0 without verified live replay)."""
    if p0_evidence.APPROVED_PLAN_SHA256 is None:
        return 0
    # Even when a plan digest is pinned, this offline UI has no live held-out replay.
    return 0


def _build_scientific_readiness_items() -> tuple[tuple[str, str, str], ...]:
    """Build scientific readiness indicators dynamically reflecting plan approval state."""
    sha_label, approval_status, _ = _plan_approval_state()
    approval_detail = (
        "APPROVED_PLAN_SHA256 remains None until explicit owner approval."
        if p0_evidence.APPROVED_PLAN_SHA256 is None
        else f"APPROVED_PLAN_SHA256 is set ({sha_label}); live held-out replay is still pending."
    )
    return (
        *_SCIENTIFIC_READINESS_ITEMS[:-1],
        ("Frozen plan approval", approval_status, approval_detail),
    )


def _build_product_evidence_rows() -> list[tuple[str, str, str, str]]:
    """Derive product evidence rows dynamically from ``PRODUCT_REGISTRY``."""
    rows: list[tuple[str, str, str, str]] = []
    for prod in PRODUCT_REGISTRY:
        if prod.live_verification_status == "LIVE_SMOKE_VERIFIED":
            status_label, variant = "Historical live smoke", "mint"
        elif prod.live_verification_status == "OFFLINE_ADAPTER_VERIFIED":
            status_label, variant = "Offline adapter", "neutral"
        else:
            status_label, variant = str(prod.live_verification_status), "amber"
        detail = _PRODUCT_EVIDENCE_DETAIL_BY_ID.get(
            prod.product_id,
            f"{prod.model_id} · {prod.live_calls_executed} calls · {prod.adapter_status}",
        )
        title = _PRODUCT_EVIDENCE_TITLE_BY_ID.get(prod.product_id, prod.display_name)
        rows.append((title, detail, status_label, variant))
    return rows


def _render_fail_closed_error(section_name: str, exc: Exception) -> None:
    """Display a clean fail-closed error banner without raw tracebacks."""
    st.error(
        f"Unable to load **{section_name}** (offline error). "
        "This view failed closed — no certification or external action was authorized. "
        "Refresh the page or switch to another tab to continue."
    )


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _render_section_heading(title: str, subtitle: str | None = None) -> None:
    sub_html = (
        f'<p style="margin:0.15rem 0 0 0;font-size:0.84rem;color:{COLORS["secondary"]};'
        f'line-height:1.45;">{_esc(subtitle)}</p>'
        if subtitle
        else ""
    )
    markup = (
        '<div style="margin:0.75rem 0 0.5rem 0;">'
        f'<h3 style="margin:0;font-size:1.05rem;font-weight:700;color:{COLORS["ink"]};">'
        f"{_esc(title)}</h3>"
        f"{sub_html}"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def _render_kv_rows(rows: list[tuple[str, str]]) -> None:
    body = "".join(
        f'<div style="display:flex;justify-content:space-between;align-items:baseline;'
        f'gap:0.75rem;padding:0.5rem 0;border-top:1px solid {COLORS["border"]};'
        f'font-size:0.825rem;">'
        f'<span style="color:{COLORS["secondary"]};">{_esc(label)}</span>'
        f'<span style="color:{COLORS["ink"]};font-weight:600;text-align:right;'
        f'font-variant-numeric:tabular-nums;">{_esc(value)}</span>'
        "</div>"
        for label, value in rows
    )
    st.markdown(f'<div style="margin:0.25rem 0 0.5rem 0;">{body}</div>', unsafe_allow_html=True)


def _render_readiness_section(navigate_to: Callable[[str], None] | None) -> None:
    st.divider()
    h_col, btn_col = st.columns([4.0, 1.0])
    with h_col:
        _render_section_heading(
            "Scientific readiness indicators",
            "Unavailable held-out metrics are explicitly labeled rather than replaced with zeros or estimates.",
        )
    with btn_col:
        if navigate_to is not None:
            st.button(
                "Evidence",
                key="obs_open_evidence_btn",
                use_container_width=True,
                on_click=navigate_to,
                args=("Evidence & policy",),
            )
    render_readiness_indicators(_build_scientific_readiness_items())


def _render_cached_pilot_section(pilot_view: dict[str, Any]) -> None:
    st.divider()
    st.subheader(CACHED_PILOT_BANNER)

    if not pilot_view.get("available", False):
        integrity_status = pilot_view.get("integrity_status", "UNKNOWN")
        if integrity_status == "MISSING":
            unavailable_reason = (
                pilot_view.get("unavailable_reason") or "PRIVATE_EVIDENCE_NOT_INCLUDED"
            )
            sha_label, _, _ = _plan_approval_state()
            render_notice_banner(
                "Private pilot evidence not included in public checkout",
                (
                    f"integrity_status=MISSING · unavailable_reason={unavailable_reason}. "
                    "results/pilot_attempts.jsonl is intentionally excluded from the public repository "
                    "to protect provider request IDs and raw utterances. No pilot metrics or CP17-V "
                    "audit badges are displayed, and scientific certification remains OFF with "
                    f"APPROVED_PLAN_SHA256 = {sha_label}."
                ),
                variant="neutral",
                show_dot=True,
            )
        else:
            category = "DIGEST_MISMATCH" if integrity_status == "DIGEST_MISMATCH" else "INVALID_EVIDENCE"
            st.error(f"Cached pilot view unavailable (`{category}`). Integrity check failed.")
        return

    audit = pilot_view["audit_status"]
    denom_u = pilot_view["denominators"]["unique_pairs"]
    denom_r = pilot_view["denominators"]["all_requests"]
    rep = pilot_view["repeatability"]
    lat = pilot_view["latency_stats"]
    tok = pilot_view["token_stats"]
    c_15353 = pilot_view["case_highlights"]["15353"]
    c_10533 = pilot_view["case_highlights"]["10533"]

    st.warning(
        f"**CP17-V Audit Status:** overall=`{audit['overall']}` | "
        f"H1/H2=`{audit['H1_H2']}` | M1-M4/L1-L2=`{audit['M1_M4_L1_L2']}` | "
        f"`APPROVED_PLAN_SHA256={audit['APPROVED_PLAN_SHA256']}` | "
        "Local hashes do not authenticate provider origin. "
        f"{audit['hash_trust_model']} "
        "No automated routing, no live requests, no certification."
    )

    # Figma 2:642 2-column matched comparison showcase (real audited CP17-V data only)
    _render_section_heading(
        "Matched cross-language comparisons (MASSIVE 1.1 train)",
        "Descriptive side-by-side snapshots of two audited parallel items — not a population language ranking.",
    )
    cmp_left, cmp_right = st.columns(2, gap="medium")

    with cmp_left:
        with st.container(border=True):
            runner_up_15353 = ", ".join(c_15353["runner_up_labels"])
            st.markdown(
                f"**Case `15353` · Correct intent, different scores (`{c_15353['gold_intent']}`)**"
            )
            st.caption(
                f"{c_15353['n_correct']}/4 matched correct · runner-up: `{runner_up_15353}` · "
                f"`p_top` range `[{c_15353['p_top_min']:.4f}, {c_15353['p_top_max']:.4f}]` "
                f"(spread `{c_15353['p_top_range']:.4f}`)"
            )
            bars_15353 = [
                (
                    f"{_LOCALE_DISPLAY_NAMES[loc]} ({loc})",
                    float(c_15353["per_locale"][loc]["p_top"]),
                )
                for loc in EXPECTED_LOCALES
            ]
            render_probability_bars(
                bars_15353,
                highlight_top=False,
                bar_variant="teal",
                subtitle="Raw top-1 probability (winner matches gold intent across all 4 locales)",
            )
            st.caption(
                "A fixed 0.90 cutoff separates scores even when every locale predicts the same "
                "correct intent; this single item does not rank languages at population scale."
            )

    with cmp_right:
        with st.container(border=True):
            en_10533 = c_10533["per_locale"]["en-US"]
            indic_winners = sorted(
                {
                    c_10533["per_locale"][loc]["winner"]
                    for loc in ("kn-IN", "ta-IN", "hi-IN")
                }
            )
            st.markdown(
                f"**Case `10533` · Ambiguous / all-wrong winner (`{c_10533['gold_intent']}`)**"
            )
            st.caption(
                f"{c_10533['n_errors']}/4 errors · `p_top` range "
                f"`[{c_10533['p_top_min']:.4f}, {c_10533['p_top_max']:.4f}]` "
                f"(spread `{c_10533['p_top_range']:.4f}`)"
            )
            bars_10533 = [
                (
                    f"{_LOCALE_DISPLAY_NAMES[loc]} ({loc}) · {c_10533['per_locale'][loc]['winner']}",
                    float(c_10533["per_locale"][loc]["p_top"]),
                )
                for loc in EXPECTED_LOCALES
            ]
            render_probability_bars(
                bars_10533,
                highlight_top=False,
                bar_variant="amber",
                subtitle="Raw top-1 probability on misclassified winner (gold intent: lists_query)",
            )
            st.caption(
                f"All 4 locales missed `{c_10533['gold_intent']}`: English predicted "
                f"`{en_10533['winner']}` (`{en_10533['p_top']:.4f}`), while Indic locales predicted "
                f"`{', '.join(indic_winners)}`. This single case does not establish generalized "
                "overconfidence."
            )

    # Strict denominator metrics strip
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Unique Pairs (repeats excl.)", f"{denom_u['correct']}/{denom_u['total']}")
    d2.metric("All Requests (incl. 11977×3)", f"{denom_r['correct']}/{denom_r['total']}")
    d3.metric("Client Latency p95 (lin.)", f"{lat['p95_s']:.4f} s")
    d4.metric(
        "Total Tokens (in / out)",
        f"{tok['total_input_tokens']} / {tok['total_output_tokens']}",
    )

    render_notice_banner(
        "Native vs translated provenance",
        (
            "All 6 matched items are native parallel examples from MASSIVE 1.1 train "
            "(24 unique language-item pairs; 32 total requests including 11977×3 repeats). "
            "No translated evidence is mixed into this exploratory pilot."
        ),
        variant="neutral",
    )

    with st.expander("Denominator separation per locale (unique vs request-level)", expanded=True):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Locale": loc,
                        "Unique (excl. repeats)": (
                            f"{denom_u['per_locale'][loc]['correct']}/"
                            f"{denom_u['per_locale'][loc]['total']}"
                        ),
                        "All Requests (incl. repeats)": (
                            f"{denom_r['per_locale'][loc]['correct']}/"
                            f"{denom_r['per_locale'][loc]['total']}"
                        ),
                        "Input Tokens": tok["per_locale"][loc]["input_tokens"],
                        "Output Tokens": tok["per_locale"][loc]["output_tokens"],
                    }
                    for loc in EXPECTED_LOCALES
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("Six matched items × 4 locales (MASSIVE 1.1 train)"):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Item ID": item["item_id"],
                        "Gold Intent": item["gold_intent"],
                        "Agreement": "ALL AGREE" if item["all_agree"] else "SPLIT",
                        "Correct": f"{item['n_correct']}/4",
                        **{
                            loc: (
                                f"{item['per_locale'][loc]['winner']} "
                                f"(p={item['per_locale'][loc]['p_top']:.4f}, "
                                f"c={item['per_locale'][loc]['confidence']:.4f})"
                            )
                            for loc in EXPECTED_LOCALES
                        },
                    }
                    for item in pilot_view["matched_items"]
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander(f"All errors on unique pairs ({len(pilot_view['errors'])} total)"):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Item ID": err["item_id"],
                        "Locale": err["locale"],
                        "Gold Intent": err["gold_intent"],
                        "Predicted Winner": err["winner"],
                        "p_top": f"{err['p_top']:.4f}",
                        "Rescaled Conf.": f"{err['confidence']:.4f}",
                        "Gold Rank (1-idx)": err["gold_rank"],
                        "Gold Prob": f"{err['gold_prob']:.6f}",
                    }
                    for err in pilot_view["errors"]
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("Fixed-threshold diagnostics (0.80–0.95 · diagnostic only, none selected)"):
        st.caption(
            "Descriptive counts only using raw `p_top >= threshold` on the 24 unique "
            "language-item pairs (repeats excluded). No threshold is selected."
        )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Threshold (p_top)": f"{row['threshold']:.2f}",
                        "Accepted": f"{row['accepted']}/{row['denominator']}",
                        "Accepted Errors": row["accepted_errors"],
                        "Rejected Correct": row["rejected_correct"],
                        "Status": "Diagnostic only",
                    }
                    for row in pilot_view["threshold_diagnostics"]
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("Repeatability (item 11977×3) & client latency/tokens (n=32 calls)"):
        st.caption(f"{rep['verification_note']} (matching recorded hashes, not verified wire bytes)")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Locale": loc,
                        "Repeats": rep["per_locale"][loc]["n_repeats"],
                        "Winner Stable": rep["per_locale"][loc]["winner_stable"],
                        "Max |Δp_top|": f"{rep['per_locale'][loc]['max_abs_delta_p_top']:.3e}",
                        "Max TVD": f"{rep['per_locale'][loc]['max_tvd']:.3e}",
                        "< 0.02?": rep["per_locale"][loc]["within_0_02"],
                        "Recorded Hashes Match": (
                            f"{rep['per_locale'][loc]['matching_recorded_hashes']} "
                            f"({rep['per_locale'][loc]['unique_recorded_hash_count']} uniq)"
                        ),
                    }
                    for loc in EXPECTED_LOCALES
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
        st.write(
            f"**Client latency (n={lat['n_calls']} calls, {lat['p95_method']}):** "
            f"min=`{lat['min_s']:.4f}s` | median=`{lat['median_s']:.4f}s` | "
            f"mean=`{lat['mean_s']:.4f}s` | p95=`{lat['p95_s']:.4f}s` | "
            f"max=`{lat['max_s']:.4f}s` — {lat['claim_boundary']}"
        )

    with st.expander("CP17-V audit limitations"):
        st.caption(
            f"Recorded max wire sum residual = `{audit['recorded_max_wire_sum_residual']:.3e}` | "
            f"Recomputed normalized residual = `{audit['recomputed_max_normalized_sum_residual']:.1f}` | "
            f"Max confidence discrepancy = `{audit['max_confidence_discrepancy']:.3e}`"
        )
        for lim in audit["limitations"]:
            st.write(f"- {lim}")


def _build_risk_coverage_chart(all_pts: list[dict[str, Any]]) -> alt.Chart:
    """Build a Figma-themed Altair risk–coverage chart (offline, local light surface)."""
    df_pts = pd.DataFrame(all_pts)
    cov_vals = [float(p["coverage"]) for p in all_pts if p.get("coverage") is not None]
    risk_vals = [
        float(p["selective_risk"]) for p in all_pts if p.get("selective_risk") is not None
    ]
    x_domain = [
        min(0.0, min(cov_vals)) if cov_vals else 0.0,
        max(1.0, max(cov_vals)) if cov_vals else 1.0,
    ]
    y_max = max(risk_vals) * 1.08 if risk_vals else 1.0
    y_domain = [
        min(0.0, min(risk_vals)) if risk_vals else 0.0,
        max(0.05, y_max),
    ]
    return (
        alt.Chart(df_pts)
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X(
                "coverage:Q",
                title="Acceptance coverage",
                scale=alt.Scale(domain=x_domain, nice=True, clamp=False),
                axis=alt.Axis(
                    labelColor=COLORS["secondary"],
                    titleColor=COLORS["ink"],
                    gridColor=COLORS["border"],
                    domainColor=COLORS["border"],
                    tickColor=COLORS["border"],
                    format=".2f",
                ),
            ),
            y=alt.Y(
                "selective_risk:Q",
                title="Selective risk (error among accepted)",
                scale=alt.Scale(domain=y_domain, nice=True, clamp=False),
                axis=alt.Axis(
                    labelColor=COLORS["secondary"],
                    titleColor=COLORS["ink"],
                    gridColor=COLORS["border"],
                    domainColor=COLORS["border"],
                    tickColor=COLORS["border"],
                    format=".2f",
                ),
            ),
            color=alt.Color(
                "language:N",
                title="Language",
                scale=alt.Scale(
                    domain=list(PRIMARY_LANGUAGE_CODES),
                    range=_SAFEGUARD_LOCALE_PALETTE,
                ),
                legend=alt.Legend(
                    labelColor=COLORS["ink"],
                    titleColor=COLORS["secondary"],
                    orient="top",
                ),
            ),
            tooltip=[
                alt.Tooltip("language:N", title="Locale"),
                alt.Tooltip("coverage:Q", title="Coverage", format=".3f"),
                alt.Tooltip("selective_risk:Q", title="Selective Risk", format=".3f"),
            ],
        )
        .properties(
            height=290,
            title=alt.TitleParams(
                text="Illustrative risk–coverage curves (SYNTHETIC test partition)",
                color=COLORS["ink"],
                fontSize=14,
                fontWeight="bold",
                anchor="start",
            ),
        )
        .configure(background=COLORS["surface"])
        .configure_view(stroke=COLORS["border"], fill=COLORS["surface"])
    )


def _render_synthetic_observatory() -> None:
    st.divider()
    _render_section_heading(
        "Synthetic research observatory (clearly separated demonstration)",
        "Deterministic simulated data for pipeline verification only — never Sarvam Prism measurements.",
    )
    render_badge_row(
        [
            ("SYNTHETIC DEMONSTRATION", "danger"),
            ("NOT SARVAM PRISM MEASUREMENTS", "amber"),
            ("4 PRIMARY BENCHMARK LANGS", "mint"),
            ("7 EXPLORATORY LANGS (UNMEASURED)", "amber"),
        ]
    )
    render_notice_banner(
        "Non-certifying synthetic simulation",
        (
            "Every table and curve in this section comes from deterministic synthetic fixtures "
            "(EvidenceTag.SYNTHETIC). Live empirical metrics remain explicitly marked NOT MEASURED."
        ),
        variant="danger",
        show_dot=True,
    )

    sim = run_synthetic_evaluation_dashboard()

    st.markdown("#### Empirical live metrics status")
    st.dataframe(
        pd.DataFrame(sim["not_measured_live_metrics"]),
        use_container_width=True,
        hide_index=True,
    )

    day1 = load_day1_live_kannada_record()
    if day1 is not None:
        smoke = day1.get("smoke", {})
        usage = smoke.get("usage", {}) if isinstance(smoke.get("usage"), dict) else {}
        top_p = smoke.get("top_probability")
        conf = smoke.get("confidence")
        top_p_str = f"{float(top_p):.4f}" if isinstance(top_p, (int, float)) else "N/A"
        conf_str = f"{float(conf):.4f}" if isinstance(conf, (int, float)) else "N/A"
        render_notice_banner(
            "Cached Day 1 live Kannada check (18-scenario, n=1 — separate from 60-intent pilot; qualitative only)",
            (
                f"Winner: {smoke.get('winner', 'N/A')} · p_top: {top_p_str} · "
                f"rescaled confidence: {conf_str} · input tokens: {usage.get('input_tokens', 'N/A')} · "
                f"latency: {smoke.get('latency_s', 'N/A')}s · certified: {smoke.get('certified', False)}"
            ),
            variant="mint",
        )

    col_p, col_e = st.columns(2, gap="medium")
    with col_p:
        with st.container(border=True):
            st.markdown("**Frozen P0 primary benchmark (4 languages)**")
            st.caption(", ".join(f"`{c}`" for c in PRIMARY_LANGUAGE_CODES))
            st.write(
                "Eligible for held-out Clopper–Pearson screening once approved live data "
                "is collected."
            )
    with col_e:
        with st.container(border=True):
            st.markdown("**Exploratory application scope (7 languages)**")
            st.caption(", ".join(f"`{c}`" for c in EXPLORATORY_LANGUAGE_CODES))
            st.write(
                "Never receive empirical certification claims; 4 of 7 languages are absent "
                "from MASSIVE 1.1."
            )

    st.markdown("#### Baseline comparison (SYNTHETIC — APS primary, LAC comparator)")
    st.caption(
        "Mondrian conformal prediction sets target 90% nominal set coverage per language "
        "(supporting uncertainty output), whereas selective-risk screening separately targets "
        "≤5% accepted error on disjoint cal-B. Values below remain EvidenceTag.SYNTHETIC and uncertified."
    )
    df_base = pd.DataFrame(sim["baseline_rows"])[
        [
            "method_name",
            "evidence_tag",
            "accuracy",
            "acceptance_coverage",
            "accepted_error",
            "conformal_set_coverage",
            "mean_prediction_set_size",
            "brier_score",
            "nll",
            "ece_equal_mass",
            "aurc",
        ]
    ]
    st.dataframe(df_base, use_container_width=True, hide_index=True)

    st.markdown("#### Temperature scaling probability-quality ablation (SYNTHETIC `cal-A`)")
    st.caption(
        "Positive scalar temperature scaling (`T > 0`) is strictly order-preserving "
        "(`q_i ∝ p_i^(1/T)`): it evaluates probability calibration (NLL, Brier, ECE) only "
        "and cannot re-rank classes or improve top-1 accuracy."
    )
    st.dataframe(
        pd.DataFrame(sim["ts_rows"])[
            [
                "language",
                "temperature",
                "nll_before",
                "nll_after",
                "brier_before",
                "brier_after",
                "ece_before",
                "ece_after",
                "clip_rate",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Risk–coverage curves (SYNTHETIC `test` partition)")
    st.caption(
        "How to read this chart: moving right means higher automation coverage; staying lower "
        "means fewer confident mistakes (selective risk). The dashed 5% target line marks the "
        "screening ceiling — illustrative synthetic simulation only (seed 20261226), never "
        "empirical Sarvam API data."
    )
    all_pts = [pt for pts in sim["risk_coverage_curves"].values() for pt in pts]
    with st.container(border=True):
        st.altair_chart(_build_risk_coverage_chart(all_pts), use_container_width=True)

    st.markdown("#### Frozen P0 claim-bar check (`claim_supported=False` on synthetic data)")
    p0_rep = sim["p0_claim_report"]
    sha_label, _, _ = _plan_approval_state()
    st.caption(
        f"Status: `{p0_rep['status']}` | `claim_supported={p0_rep['claim_supported']}` | "
        f"`evidence_blocker={p0_rep.get('evidence_blocker')}` | "
        f"`APPROVED_PLAN_SHA256={sha_label}`"
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Language": lang,
                    "Method A Cov": f"{v['method_a_coverage']:.3f}",
                    "Fixed 0.90 Cov": f"{v['baseline_90_coverage']:.3f}",
                    "Recovery (pp)": f"{v['coverage_recovery_pp']:+.3f}",
                    "Adj 98.3% CI Lower": f"{v['ci_lower_pp']:+.3f}",
                    "Desc 95% CI Lower": f"{v.get('descriptive_ci_95', [0.0, 0.0])[0]:+.3f}",
                    "Wilson 95% Upper": f"{v['held_out_test']['wilson_two_sided_upper']:.4f}",
                    "Qualifies": v["qualifies"],
                }
                for lang, v in p0_rep["per_indic_language"].items()
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Exact Clopper–Pearson statistical power calculator (5% target)")
    with st.container(border=True):
        cp1, cp2, cp3 = st.columns(3)
        m_val = cp1.slider(
            "Accepted calibration items (m)",
            min_value=50,
            max_value=600,
            value=363,
            step=1,
            key="obs_cp_m",
        )
        r_true = cp2.slider(
            "Hypothesized true selective risk",
            min_value=0.005,
            max_value=0.045,
            value=0.02,
            step=0.005,
            key="obs_cp_r",
        )
        delta_val = cp3.selectbox(
            "Significance delta",
            options=[0.0125, 0.05 / 3, 0.05],
            format_func=lambda d: (
                "0.0125 (4-lang joint FWER 5%; m>=363)"
                if abs(d - 0.0125) < 1e-9
                else "0.01667 (3-Indic Bonferroni FWER 5%; m>=353)"
                if abs(d - 0.05 / 3) < 1e-9
                else "0.05 (per-language marginal; m>=234)"
            ),
            key="obs_cp_delta",
        )
        pwr = exact_screening_power(m_val, r_true, delta=delta_val)
        st.write(
            f"Max allowed errors `k_max = {pwr['max_allowed_errors']}` | "
            f"Exact UB at `k_max`: `{pwr['upper_at_k_max']}` | "
            f"**Exact pass probability (power): `{pwr['power']:.1%}`**"
        )


def render_workflow_f(
    load_cached_pilot_view_fn: Callable[[], dict[str, Any]] | None = None,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Render Tab 5: Language lab (Figma ``2:642`` + CP18-D + CP18-E)."""
    total_langs = len(APP_LANGUAGES)
    prism_smoke_count = sum(
        1 for spec in APP_LANGUAGES if spec.product_live_status.prism == "LIVE_SMOKE_VERIFIED"
    )
    primary_count = len(PRIMARY_LANGUAGE_CODES)
    primary_names = [_LOCALE_DISPLAY_NAMES.get(c, c) for c in PRIMARY_LANGUAGE_CODES]
    primary_caption = (
        f"{', '.join(primary_names[:-1])} and {primary_names[-1]}"
        if len(primary_names) > 1
        else ", ".join(primary_names)
    )
    certified_count = _certified_language_count()
    cert_caption = (
        "Approval and evaluation pending"
        if p0_evidence.APPROVED_PLAN_SHA256 is None
        else "Plan hash set · live evaluation replay pending"
    )

    k1, k2, k3 = st.columns(3, gap="medium")
    with k1:
        render_kpi_card(
            "Application coverage",
            f"{total_langs} languages",
            f"{prism_smoke_count}/{total_langs} Prism smoke · not certification",
        )
    with k2:
        render_kpi_card(
            "Primary research scope",
            f"{primary_count} languages",
            primary_caption,
        )
    with k3:
        render_kpi_card(
            "Certified languages",
            str(certified_count),
            cert_caption,
        )

    loader = load_cached_pilot_view_fn or load_cached_pilot_view
    try:
        pilot_view = loader()
        _render_cached_pilot_section(pilot_view)
    except Exception as exc:
        _render_fail_closed_error("cached pilot summary", exc)

    _render_readiness_section(navigate_to)

    try:
        _render_synthetic_observatory()
    except Exception as exc:
        _render_fail_closed_error("synthetic research observatory", exc)


def render_workflow_g(
    taxonomy_id: str | None = None,
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Render Tab 6: Evidence & policy (Figma ``2:751`` + CP18-G)."""
    candidate_tax = (
        taxonomy_id
        or st.session_state.get("cp30_taxonomy_id")
        or st.session_state.get("global_taxonomy")
        or TAXONOMY_ID_INTENTS_60
    )
    active_tax = (
        candidate_tax
        if candidate_tax in (TAXONOMY_ID_SCENARIOS_18, TAXONOMY_ID_INTENTS_60)
        else TAXONOMY_ID_INTENTS_60
    )
    is_scenarios_18 = active_tax == TAXONOMY_ID_SCENARIOS_18
    tax_option_count = 18 if is_scenarios_18 else 60
    tax_display = "MASSIVE 1.1 · 18 scenarios" if is_scenarios_18 else "MASSIVE 1.1 · 60 intents"
    sha_label, approval_pill, approval_variant = _plan_approval_state()

    try:
        bundle, contract, manifest = build_default_artifact_bundle(taxonomy_id=active_tax)
        report = verify_artifact_bundle(bundle, now_utc=DEFAULT_NOW_UTC)
        receipt = build_default_manifest_receipt()
    except Exception as exc:
        _render_fail_closed_error("evidence & verification bundle", exc)
        return
    receipt_meta = receipt.get("metadata", {})

    left_col, right_col = st.columns([1.45, 1.0], gap="medium")

    with left_col:
        with st.container(border=True):
            _render_section_heading(
                "Decision trace",
                "Offline integrity and authorization checks executed before any decision can be certified.",
            )
            render_notice_banner(
                "REVIEW · Certification unavailable",
                "Approval is absent; a plausible intent score cannot authorize an action."
                if p0_evidence.APPROVED_PLAN_SHA256 is None
                else "Live held-out replay is required; a plausible intent score cannot authorize an action.",
                variant="amber",
                show_dot=True,
            )
            render_policy_row(
                "Input provenance",
                "Native fixture · version-bound contract",
                "Present",
                "mint",
            )
            render_policy_row(
                "Probability validation",
                f"Full {tax_option_count}-option canonical vector check",
                "Preview",
                "neutral",
            )
            render_policy_row(
                "Calibration replay",
                "Raw cal-A and cal-B evidence required",
                "Missing",
                "amber",
            )
            render_policy_row(
                "Frozen plan approval",
                f"APPROVED_PLAN_SHA256 = {sha_label}",
                approval_pill,
                approval_variant,
            )
            render_policy_row(
                "Execution authorization",
                "Routing output only · no external actions",
                "Denied",
                "danger",
            )

            render_notice_banner(
                "CP15 certified P0 replay limitation",
                (
                    f"APPROVED_PLAN_SHA256 = {sha_label}. Certified P0 decide() requires "
                    "full raw cal-A/cal-B P0Calibration replay. verify_artifact_bundle() has no "
                    "calibration injection interface yet, so any stored certified P0 ACCEPT verdict "
                    "fails closed rather than trusting summary fields."
                ),
                variant="neutral",
            )

            with st.expander("Default bundle verification & human-review reason codes"):
                st.write(
                    f"**Default bundle check:** `passed={report.passed}` · "
                    f"status=`{report.integrity_status}` · "
                    f"verdicts matched=`{report.verdicts_matched}/{report.verdicts_checked}`"
                )
                st.caption(report.integrity_message)
                for code in sorted(REASON_CODE_EXPLANATIONS):
                    st.write(f"- `{code}`: {REASON_CODE_EXPLANATIONS[code]}")

    with right_col:
        with st.container(border=True):
            _render_section_heading(
                "Policy safeguards",
                "Version-bound governance defaults for the active taxonomy.",
            )
            _render_kv_rows(
                [
                    ("Model", "Sarvam Prism"),
                    ("Taxonomy", tax_display),
                    ("Conformal method", "Mondrian APS · α = 0.10"),
                    ("Risk target", "5% · target, not measured"),
                    ("Primary locales", " · ".join(PRIMARY_LANGUAGE_CODES)),
                    ("Receipt version", contract.contract_version),
                    (
                        "External action auth",
                        str(receipt_meta.get("can_execute_external_action", False)),
                    ),
                ]
            )
            render_notice_banner(
                "Unsigned trust model",
                "Local hashes check internal consistency only; provider origin is not authenticated.",
                variant="mint",
                show_dot=True,
            )
            with st.expander("Full unsigned hash disclosure"):
                st.caption(UNSIGNED_HASH_DISCLAIMER)

            if navigate_to is not None:
                st.button(
                    "Return to analysis",
                    key="obs_return_to_analysis_btn",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Text",),
                )

    # Full-width Scientific release gate card
    with st.container(border=True):
        _render_section_heading(
            "Scientific release gate",
            "All four release conditions remain pending before any live certification claim is allowed.",
        )
        pills_html = "".join(
            status_pill_html(label, variant="amber")
            for label in (
                "Sample policy pending",
                "Dependence assumptions pending",
                "Held-out evidence missing",
                "Auto-top-up unverified",
            )
        )
        st.markdown(f'<div class="ci-badge-row">{pills_html}</div>', unsafe_allow_html=True)

    # Interactive Tamper Detection Matrix
    with st.container(border=True):
        _render_section_heading(
            "Interactive tamper detection matrix",
            "Clean unmodified bundle plus six adversarial tamper scenarios verified via verify_artifact_bundle().",
        )
        try:
            rows = run_tamper_verification_scenarios()
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Scenario": r["scenario"],
                            "Passed": r["passed"],
                            "Integrity Status": r["integrity_status"],
                            "Detected Codes": ", ".join(r["codes"]) or "NONE",
                            "Verdicts Matched": r["verdicts_matched"],
                        }
                        for r in rows
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )
        except Exception as exc:
            _render_fail_closed_error("tamper detection matrix", exc)

    # Collapsed JSON inspectors
    with st.expander("Inspect Minimal A2 Canonical Receipt (Unsigned SHA-256)", expanded=False):
        if is_scenarios_18:
            st.caption(
                "Note: this minimal A2 placeholder receipt binds to the frozen 60-intent P0 "
                "manifest while the contract/manifest below reflect the active 18-scenario taxonomy."
            )
        st.json(receipt)
    with st.expander("Inspect Frozen Protocol Manifest JSON", expanded=False):
        st.json(manifest.to_dict())
    with st.expander(
        "Inspect Version-Bound StatisticalDecisionContract JSON",
        expanded=False,
    ):
        st.json(contract.to_dict())
    with st.expander("Inspect Canonical SHA-256 Artifact Fingerprints", expanded=False):
        st.json(bundle.artifact_hashes)


def render_readiness_tab(navigate_to: Callable[[str], None] | None = None) -> None:
    """Render Tab 7: Product readiness (Figma ``2:861`` + CP18-H)."""
    _ = navigate_to  # Reserved for future cross-tab links from readiness view.
    total_products = len(PRODUCT_REGISTRY)
    smoke_products = sum(
        1 for p in PRODUCT_REGISTRY if p.live_verification_status == "LIVE_SMOKE_VERIFIED"
    )
    total_langs = len(APP_LANGUAGES)
    prism_smoke_langs = sum(
        1 for spec in APP_LANGUAGES if spec.product_live_status.prism == "LIVE_SMOKE_VERIFIED"
    )
    primary_count = len(PRIMARY_LANGUAGE_CODES)
    indic_count = total_langs - 1 if any(s.code == "en-US" for s in APP_LANGUAGES) else total_langs
    sha_label, _, _ = _plan_approval_state()

    k1, k2, k3 = st.columns(3, gap="medium")
    with k1:
        render_kpi_card(
            "Product adapters",
            f"{smoke_products}/{total_products}",
            "Historical live smoke · Token Factory excluded",
        )
    with k2:
        render_kpi_card(
            "Prism language smoke",
            f"{prism_smoke_langs}/{total_langs}",
            f"{indic_count} Indian languages + English · {primary_count} primary eval",
        )
    with k3:
        render_kpi_card(
            "Public app mode",
            "Fixture-only",
            f"Zero live calls · APPROVED_PLAN_SHA256 = {sha_label}",
        )

    st.markdown("")
    try:
        evidence_rows = _build_product_evidence_rows()
        with st.container(border=True):
            _render_section_heading(
                f"{total_products}-product evidence status",
                (
                    f"All {smoke_products}/{total_products} ratified products have historical exploratory live API smoke verification "
                    "scoped strictly to the locale(s) listed below — never all products in every language."
                ),
            )
            for name, detail, status_label, variant in evidence_rows:
                render_policy_row(name, detail, status_label, variant)
            render_notice_banner(
                "Historical live smoke evidence vs. public fixture-only execution",
                (
                    "Historical live smoke checks are exploratory only and are NOT scientific certification "
                    f"(APPROVED_PLAN_SHA256 = {sha_label}). The public entrypoint runs strictly keyless "
                    f"fixture-only with zero live API calls. Token Factory is audit-only and outside the "
                    f"active {total_products}-product target. Additional evidence is listed separately below."
                ),
                variant="amber",
                show_dot=True,
            )

        render_product_journey_stepper()

        with st.container(border=True):
            _render_section_heading(
                f"Ratified {total_products}-product adapter registry",
                "Endpoints, pricing references, adapter status, and live verification counts.",
            )
            st.dataframe(
                pd.DataFrame([p.to_dict() for p in PRODUCT_REGISTRY])[
                    [
                        "display_name",
                        "model_id",
                        "endpoint",
                        "pricing_summary",
                        "adapter_status",
                        "live_verification_status",
                        "live_calls_executed",
                        "eligibility_note",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

        with st.container(border=True):
            _render_section_heading(
                f"{total_langs}-language vs {primary_count}-language benchmark capability matrix",
                (
                    f"Prism smoke-tested on {prism_smoke_langs}/{total_langs} app languages "
                    f"({primary_count} primary scientific evaluation languages + "
                    f"{len(EXPLORATORY_LANGUAGE_CODES)} exploratory-only Indic languages); "
                    "the other products are smoke-tested only on their "
                    "single listed locale (see live_verified_products). "
                    "Locale divergences: Bengali uses bn-IN on Sarvam vs bn-BD in MASSIVE 1.1 · "
                    "Odia uses od-IN on Saaras/Bulbul/Translate/DocAI vs or-IN on Dictate · "
                    "English uses en-US in MASSIVE 1.1 vs en-IN on Sarvam speech, translate, doc-ai, and dictate."
                ),
            )
            st.dataframe(
                pd.DataFrame(language_capability_matrix_rows()),
                use_container_width=True,
                hide_index=True,
            )
    except Exception as exc:
        _render_fail_closed_error("product readiness registry", exc)

    dub = build_offline_dubbing_preview()
    with st.container(border=True):
        _render_section_heading(
            "Content Studio Accessibility (Optional Expansion — Offline Prepared)",
            (
                "Historical CP29-A offline-prepared 98.8s dubbing plan (NOT live-executed; "
                "NOT counted in the historical 7/7 smoke table). See the CP35 Content Studio "
                "workbench below for the completed 15s en-IN -> ta-IN live REST API run "
                "(LIVE_API_VERIFIED_WITH_LIMITATIONS; media private pending rights review)."
            ),
        )
        render_policy_row(
            "Status & live verification",
            f"{dub['direction']} · preset voice {dub['preset_voice_id']} (voice_cloning={dub['voice_cloning']}, editor_flow={dub['editor_flow']})",
            dub["status_label"],
            "amber",
        )
        render_policy_row(
            "Proposed bounded request budget",
            (
                f"Max {dub['proposed_max_jobs']} job · max {dub['proposed_max_http_requests']} HTTP requests · "
                f"{dub['max_retries']} retries · exports {', '.join(dub['export_options'])} · "
                f"est. ₹{dub['estimated_provider_charge_inr']:.2f} excl. GST (estimate only, not a cap)"
            ),
            "0 calls on public app (99s plan)",
            "neutral",
        )
        render_notice_banner(
            "Pre-live decision gate active (APPROVED_DUBBING_MANIFEST_SHA256 = None)",
            (
                f"Proposed {dub['proposed_detection_only_credit_threshold']}-credit threshold is detection-only "
                f"(not a preventive spending control). {dub['free_allowance_note']} {dub['publication_notice']}"
            ),
            variant="amber",
            show_dot=True,
        )


    example = CASES[0]
    view = VoiceClarificationView(
        mode=Mode.OFFLINE,
        original_request=example.opening,
        question=example.question,
        user_response=example.sample_reply,
        selection_origin="simulated",
        evidence_ref="CP29-B synthetic scenario A",
    )
    with st.container(border=True):
        _render_section_heading(
            "Voice Agents · Offline fixture",
            "Advisory clarification only. Provider-hosted simulations: not run through this app. "
            "Human voice interaction: unavailable.",
        )
        render_policy_row("Synthetic request", view.original_request, "Tamil", "neutral")
        render_policy_row("Clarification question", view.question, "Offline fixture", "neutral")
        render_policy_row(
            "Simulated selection", view.user_response, "No human consent", "neutral",
        )
        st.caption("External execution disabled · APPROVED_VOICE_MANIFEST_SHA256 = None")

    # CP35 Interactive Voice Agents Multilingual Clarification Simulator
    embed_cfg = build_voice_embed_config()
    with st.container(border=True):
        _render_section_heading(
            "CP35 Interactive Voice Agents Clarification Workflow (Tamil / Kannada / English)",
            (
                f"Offline simulator for the {embed_cfg.embed_package} integration contract "
                "& the official Tests API. Live embed/dispatch stays fail-closed until owner approval."
            ),
        )
        render_policy_row(
            "Integration status",
            f"embed_enabled={embed_cfg.embed_enabled} · est. Tests API run ₹{embed_cfg.estimated_tests_api_cost_inr:.2f} excl. GST",
            "OFFLINE_BRIDGE_VERIFIED · LIVE_BLOCKED",
            "amber",
        )
        st.caption(VOICE_HISTORY)
        if embed_cfg.canvas_setup_warning:
            st.caption(embed_cfg.canvas_setup_warning)
        va_c1, va_c2 = st.columns(2, gap="small")
        with va_c1:
            va_locale = st.selectbox(
                "Voice session locale",
                options=["kn-IN", "ta-IN", "en-IN"],
                index=0,
                key="cp35_va_locale",
            )
        with va_c2:
            va_scenario = st.selectbox(
                "Clarification scenario",
                options=["ambiguous_clarification", "unsafe_transfer_refusal"],
                format_func=lambda s: (
                    "Ambiguous request clarification"
                    if s == "ambiguous_clarification"
                    else "Unsafe financial transfer refusal"
                ),
                key="cp35_va_scenario",
            )
        va_choices = get_voice_scenario_choices(va_locale, va_scenario)  # type: ignore[arg-type]
        va_choice_map = dict(va_choices)
        va_choice_key = st.selectbox(
            "User response choice",
            options=[k for k, _ in va_choices],
            index=None,
            placeholder="Choose a simulated response",
            format_func=lambda k: va_choice_map[k],
            key=f"cp35_va_choice_{va_locale}_{va_scenario}",
        )
        va_sim_regression = st.checkbox(
            "Simulate CP33-L-B English closing regression (verify blocker catches it)",
            value=False,
            key="cp35_va_sim_reg",
        )
        try:
            va_res = run_voice_clarification_session(
                language_code=va_locale,
                scenario_key=va_scenario,  # type: ignore[arg-type]
                choice_key=va_choice_key,
                closing_override=(
                    "Thank you, your session is complete."
                    if va_sim_regression and va_locale != "en-IN"
                    else None
                ),
            )
            render_policy_row("Localized opening", str(va_res.view.original_request), va_locale, "neutral")
            render_policy_row("Clarification / Refusal", str(va_res.view.question), "tools=()", "neutral")
            if va_res.selected_choice_key is None:
                st.info("Awaiting simulated choice · No selection or closing recorded.")
            elif va_res.closing_verified and va_res.safety_preserved:
                render_policy_row("Simulated acknowledgment", va_res.acknowledgment, "Offline", "neutral")
                render_policy_row("Localized closing check", va_res.closing, "PASS", "mint")
            else:
                st.error("Simulation did not satisfy the language or safety checks.")
            st.caption(
                f"can_override_decision={va_res.can_override_decision} · "
                f"external_execution={va_res.external_execution} · "
                f"language_consistent={va_res.language_consistent} · "
                f"transcript_sha256={va_res.transcript_sha256[:16]}…"
            )
        except VoiceLanguageConsistencyError:
            render_notice_banner(
                "Closing language regression blocked",
                "The simulated closing did not match the requested locale.",
                variant="danger",
                show_dot=True,
            )

    # CP35 Interactive Content Studio Multilingual Dubbing Workbench
    with st.container(border=True):
        _render_section_heading(
            "CP35 Content Studio Educational Dubbing Workbench",
            (
                "Distinct async video/audio/SRT localization pipeline (POST /dubbing/jobs) — "
                "separate from Saaras STT, Bulbul TTS, and Mayura text translation. "
                "Single 15s en-IN -> ta-IN live REST run: LIVE_API_VERIFIED_WITH_LIMITATIONS "
                "(owner audio accepted, 98.8s plan unexecuted, media private pending rights review)."
            ),
        )
        st.caption(STUDIO_HISTORY)
        st.dataframe(pd.DataFrame(PRODUCT_DISTINCTION_ROWS), use_container_width=True, hide_index=True)
        cs_c1, cs_c2, cs_c3 = st.columns(3, gap="small")
        with cs_c1:
            cs_asset = st.selectbox(
                "Educational asset",
                options=["briefing_15s", "demo_99s"],
                format_func=lambda k: EDUCATIONAL_ASSETS[k].label,  # type: ignore[index]
                key="cp35_cs_asset",
            )
        with cs_c2:
            cs_lang = st.selectbox(
                "Target language",
                options=["ta-IN", "kn-IN", "hi-IN"],
                index=0,
                key="cp35_cs_lang",
            )
        with cs_c3:
            cs_sample = st.selectbox(
                "Terminology verifier sample",
                options=["valid_ta", "cp33lc_defect"],
                format_func=lambda k: SAMPLE_DUBBED_FIXTURES[k]["label"],
                key="cp35_cs_sample",
            )
        cs_plan = build_educational_dubbing_plan(asset_key=cs_asset, target_lang=cs_lang)  # type: ignore[arg-type]
        render_policy_row(
            "REST API Plan (editor_flow=false, voice_cloning=false)",
            (
                f"{cs_plan.filename} ({cs_plan.whole_seconds}s) · {cs_plan.src_lang} → {cs_plan.target_lang} · "
                f"max_http={cs_plan.max_http_requests}, retries={cs_plan.max_retries} · "
                f"est. ₹{cs_plan.estimated_cost_inr_excl_gst:.2f} excl. GST"
            ),
            cs_plan.live_status,
            "amber",
        )
        st.caption(
            "Original REST preservation check: FAILED · 15s en-IN → ta-IN · "
            "Reference mismatch and brand transliteration drift. Rights and terminology review pending · "
            "publication = blocked."
        )
        sample = SAMPLE_DUBBED_FIXTURES[cs_sample]
        if sample["target_lang"] != cs_lang:
            st.info(f"No matching sample for {cs_lang}. This plan has no terminology result.")
        else:
            st.caption(f"{cs_lang} offline sample only · No evaluation of the selected media.")
            cs_check = verify_dubbing_content_preservation(
                source_transcript=EDUCATIONAL_ASSETS[cs_asset].sample_source_transcript,
                dubbed_text=sample["text"],
                target_lang=cs_lang,
            )
            if cs_check.passed:
                render_policy_row(
                    "Sample markers matched",
                    "Brand, clarification and safety terms found. Human review required.",
                    "Offline sample",
                    "neutral",
                )
            else:
                render_notice_banner(
                    "Sample preservation defect",
                    " · ".join(cs_check.issues),
                    variant="danger",
                    show_dot=True,
                )
        cs_diag = diagnose_dubbing_export_result(
            {"exports": [{"type": "video_mp4", "status": "failed"}, {"type": "hq_video_mp4", "status": "failed"}]}
        )
        st.caption(
            f"CP33-L-C Export Diagnostic ({cs_diag.overall_status}): "
            f"failed={', '.join(cs_diag.failed_outputs)} · auto_retry_allowed={cs_diag.auto_retry_allowed} · "
            f"{cs_diag.recommended_next_step}"
        )

    with st.container(border=True):
        _render_section_heading(
            "CP33-L Validation Closure Summary (Sanitized Evidence)",
            (
                "Consolidated status across private Prism execution and separately observed "
                "Sarvam dashboard evaluations. All checkpoints remain PASS_WITH_LIMITATIONS; "
                "manual dashboard workflows are NOT represented as integrated live app features."
            ),
        )
        for cp_id in ("CP33-L-A", "CP33-L-B", "CP33-L-C"):
            entry = CP33L_CHECKPOINTS[cp_id]
            render_policy_row(
                f"{cp_id} · {entry['product']}",
                f"{entry['execution_mode']} · {entry['summary']}",
                entry["status"],
                "amber",
            )
        render_notice_banner(
            "Live vs. offline evidence boundary",
            (
                f"Public app executes strictly keyless fixture-only (0 live calls; "
                f"APPROVED_PLAN_SHA256 = {sha_label}). Seven products (7/7) have historical "
                "individual live smoke verification; CP33-L-A was a single isolated private "
                "Prism call; CP33-L-B (Voice Agents) and CP33-L-C (Content Studio) were manual "
                "dashboard validations NOT counted in 7/7 (with Kannada closing English switch, "
                "'Normal index' ASR error, failed MP4 exports, and sub-resolution billing); "
                "Cowork remains NOT_EXECUTED (offline evaluation protocol prepared only)."
            ),
            variant="neutral",
            show_dot=True,
        )


__all__ = [
    "render_readiness_tab",
    "render_workflow_f",
    "render_workflow_g",
]
