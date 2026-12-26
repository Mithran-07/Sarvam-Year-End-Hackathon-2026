"""Reusable HTML-escaped UI primitives for ConformaIndic CP18.

Every dynamic string passed into HTML markup is escaped via ``html.escape(..., quote=True)``.
Markup strings omit 4-space leading indentation so Streamlit's Markdown parser never
misinterprets rendered HTML as code blocks.
"""

from __future__ import annotations

import html
import math
from typing import Sequence

import streamlit as st

_ALLOWED_PILL_VARIANTS = {"mint", "amber", "neutral", "danger", "teal"}
_ALLOWED_NOTICE_VARIANTS = {"amber", "mint", "danger", "neutral", "teal"}
_ALLOWED_BAR_VARIANTS = {"teal", "amber", "neutral"}

DEFAULT_JOURNEY_STAGES: tuple[tuple[str, str], ...] = (
    ("Input", "User text, speech, or document"),
    ("Confirm", "Explicit human confirmation gate"),
    ("Translate (opt)", "Optional Mayura translation"),
    ("Prism", "Structured intent probabilities"),
    ("Core", "Evidence & selective-risk governance"),
    ("105B", "Optional reasoning support"),
    ("Bulbul (opt)", "Optional speech synthesis"),
    ("Review + Dictate", "Human review & dictation closeout"),
)


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _norm_variant(variant: str, allowed: set[str], fallback: str) -> str:
    cleaned = (variant or "").strip().lower()
    return cleaned if cleaned in allowed else fallback


def _safe_prob(raw: float) -> tuple[float, str]:
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return 0.0, "N/A"
    if not math.isfinite(val):
        return 0.0, "N/A"
    clamped = max(0.0, min(1.0, val))
    return clamped, f"{val * 100:.1f}% ({val:.3f})"


def _infer_status_variant(status_text: str) -> str:
    text = (status_text or "").strip().lower()
    if any(
        token in text
        for token in ("denied", "fail", "error", "blocked", "tamper", "reject", "alert")
    ):
        return "danger"
    if any(
        token in text
        for token in (
            "missing",
            "not measured",
            "not approved",
            "not verified",
            "pending",
            "required",
            "off",
            "unsigned",
            "exploratory",
            "unverified",
            "partial",
            "none",
        )
    ):
        return "amber"
    if any(
        token in text
        for token in ("confirmed", "present", "verified", "observed", "pass", "ready", "enabled")
    ):
        return "mint"
    return "neutral"


def status_pill_html(label: str, variant: str = "neutral") -> str:
    """Return HTML markup for a semantic status pill."""
    v = _norm_variant(variant, _ALLOWED_PILL_VARIANTS, "neutral")
    dot_html = '<span class="ci-pill-dot" aria-hidden="true"></span>' if v in {"amber", "danger", "mint"} else ""
    return f'<span class="ci-pill ci-pill-{v}">{dot_html}{_esc(label)}</span>'


def render_status_pill(label: str, variant: str = "neutral") -> None:
    """Render a semantic status pill."""
    st.markdown(status_pill_html(label, variant=variant), unsafe_allow_html=True)


def render_topbar(
    breadcrumb: str,
    cert_label: str = "Certification off",
    *,
    mode_label: str | None = "Public Fixture-Only Demo",
) -> None:
    """Render the workspace top bar with breadcrumb, optional mode pill, and certification pill."""
    pills: list[str] = []
    if mode_label:
        pills.append(status_pill_html(mode_label, variant="neutral"))
    pills.append(status_pill_html(cert_label, variant="amber"))
    markup = (
        '<div class="ci-topbar">'
        f'<div class="ci-breadcrumb">{_esc(breadcrumb)}</div>'
        f'<div class="ci-topbar-right">{"".join(pills)}</div>'
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    """Render the Figma H1 page title and secondary subtitle."""
    markup = (
        '<div class="ci-page-header">'
        f'<h1 class="ci-page-title">{_esc(title)}</h1>'
        f'<p class="ci-page-subtitle">{_esc(subtitle)}</p>'
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_badge_row(badges: Sequence[tuple[str, str]]) -> None:
    """Render a horizontal wrapping row of ``(label, variant)`` status pills."""
    if not badges:
        return
    pills = "".join(status_pill_html(label, variant=variant) for label, variant in badges)
    st.markdown(f'<div class="ci-badge-row">{pills}</div>', unsafe_allow_html=True)


def render_kpi_card(label: str, value: str, caption: str) -> None:
    """Render a compact Figma-styled KPI metric card."""
    markup = (
        '<div class="ci-kpi-card">'
        f'<div class="ci-kpi-label">{_esc(label)}</div>'
        f'<div class="ci-kpi-value">{_esc(value)}</div>'
        f'<div class="ci-kpi-caption">{_esc(caption)}</div>'
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_notice_banner(
    title: str,
    body: str,
    variant: str = "amber",
    *,
    show_dot: bool = False,
) -> None:
    """Render a semantic notice callout banner."""
    v = _norm_variant(variant, _ALLOWED_NOTICE_VARIANTS, "amber")
    dot_html = '<span class="ci-notice-dot" aria-hidden="true"></span>' if show_dot else ""
    markup = (
        f'<div class="ci-notice ci-notice-{v}" role="status">'
        f"{dot_html}"
        '<div class="ci-notice-content">'
        f'<div class="ci-notice-title">{_esc(title)}</div>'
        f'<div class="ci-notice-body">{_esc(body)}</div>'
        "</div>"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_probability_bars(
    items: Sequence[tuple[str, float]],
    *,
    highlight_top: bool = True,
    bar_variant: str = "teal",
    subtitle: str | None = None,
) -> None:
    """Render Figma-style horizontal probability bars on ``#E8EEEB`` tracks."""
    bv = _norm_variant(bar_variant, _ALLOWED_BAR_VARIANTS, "teal")
    if not items:
        render_notice_banner(
            "No probability vector available",
            "Submit or load an offline fixture record to inspect class probabilities.",
            variant="neutral",
        )
        return

    rows: list[str] = []
    for idx, (label, prob) in enumerate(items):
        clamped, readout = _safe_prob(prob)
        is_top = highlight_top and idx == 0
        width_pct = f"{clamped * 100:.2f}%"
        fill_cls = f"ci-prob-fill-{bv}" if is_top or not highlight_top else f"ci-prob-fill-{bv}-muted"
        label_cls = "ci-prob-label ci-prob-label-top" if is_top else "ci-prob-label"
        if is_top and bv == "amber":
            val_cls = "ci-prob-value ci-prob-value-amber"
        elif is_top and bv == "teal":
            val_cls = "ci-prob-value ci-prob-value-top"
        else:
            val_cls = "ci-prob-value"
        rows.append(
            '<div class="ci-prob-row">'
            f'<div class="{label_cls}">{_esc(label)}</div>'
            '<div class="ci-prob-track" role="progressbar" '
            f'aria-valuenow="{clamped * 100:.1f}" aria-valuemin="0" aria-valuemax="100" '
            f'aria-label="{_esc(label)}">'
            f'<div class="ci-prob-fill {fill_cls}" style="width: {width_pct};"></div>'
            "</div>"
            f'<div class="{val_cls}">{_esc(readout)}</div>'
            "</div>"
        )

    sub_html = f'<p class="ci-prob-subtitle">{_esc(subtitle)}</p>' if subtitle else ""
    markup = (
        '<div class="ci-prob-card">'
        f"{sub_html}"
        f'<div class="ci-prob-list">{"".join(rows)}</div>'
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_policy_row(
    title: str,
    subtitle: str,
    status_label: str,
    status_variant: str = "neutral",
) -> None:
    """Render a policy/evidence key-value row with a right-aligned status pill."""
    pill = status_pill_html(status_label, variant=status_variant)
    markup = (
        '<div class="ci-policy-row">'
        '<div class="ci-policy-copy">'
        f'<div class="ci-policy-title">{_esc(title)}</div>'
        f'<div class="ci-policy-subtitle">{_esc(subtitle)}</div>'
        "</div>"
        f"<div>{pill}</div>"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_step_card(
    title: str,
    subtitle: str,
    steps: Sequence[tuple[str, str]],
    *,
    notice_title: str = "No certification or live action",
    notice_body: str = (
        "This workspace illustrates the offline reliability workflow only. "
        "Scientific certification is disabled."
    ),
) -> None:
    """Render a numbered workflow step card with an embedded governance notice."""
    step_items = "".join(
        '<div class="ci-step-item">'
        f'<div class="ci-step-index">{idx}</div>'
        "<div>"
        f'<div class="ci-step-title">{_esc(step_title)}</div>'
        f'<div class="ci-step-body">{_esc(step_body)}</div>'
        "</div>"
        "</div>"
        for idx, (step_title, step_body) in enumerate(steps, start=1)
    )
    notice_html = (
        '<div class="ci-notice ci-notice-amber" role="status" style="margin-bottom: 0;">'
        '<span class="ci-notice-dot" aria-hidden="true"></span>'
        '<div class="ci-notice-content">'
        f'<div class="ci-notice-title">{_esc(notice_title)}</div>'
        f'<div class="ci-notice-body">{_esc(notice_body)}</div>'
        "</div>"
        "</div>"
    )
    markup = (
        '<div class="ci-step-card">'
        f'<h3 class="ci-step-card-title">{_esc(title)}</h3>'
        f'<p class="ci-step-card-subtitle">{_esc(subtitle)}</p>'
        f'<div class="ci-step-list">{step_items}</div>'
        f"{notice_html}"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_product_journey_stepper(
    active_stage: str | None = None,
    *,
    stages: Sequence[tuple[str, str]] | None = None,
) -> None:
    """Render the CP18-F 8-step product journey stepper."""
    resolved = tuple(stages) if stages is not None else DEFAULT_JOURNEY_STAGES
    active_norm = (active_stage or "").strip().lower()
    parts: list[str] = []
    for idx, (label, detail) in enumerate(resolved, start=1):
        is_active = bool(active_norm) and active_norm in label.strip().lower()
        is_opt = "(opt)" in label.lower()
        classes = ["ci-journey-step"]
        if is_active:
            classes.append("ci-journey-step-active")
        if is_opt:
            classes.append("ci-journey-step-opt")
        aria_current = ' aria-current="step"' if is_active else ""
        parts.append(
            f'<div class="{" ".join(classes)}" title="{_esc(detail)}"{aria_current}>'
            f'<span class="ci-journey-step-num">{idx}</span>'
            f"<span>{_esc(label)}</span>"
            "</div>"
        )
        if idx < len(resolved):
            parts.append('<span class="ci-journey-arrow" aria-hidden="true">&#8594;</span>')

    markup = (
        '<nav class="ci-journey" aria-label="Product reliability journey">'
        '<div class="ci-journey-label">End-to-end reliability journey</div>'
        f'<div class="ci-journey-track">{"".join(parts)}</div>'
        "</nav>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_confidence_vs_reliability_card(
    *,
    raw_p_top: float,
    rescaled_confidence: float | None,
    outcome: str,
    language_code: str,
    cutoff: float = 0.90,
) -> None:
    """Render the CP18-C side-by-side comparison card without fabricated gains."""
    clamped_raw, raw_readout = _safe_prob(raw_p_top)
    cutoff_val = max(0.0, min(1.0, float(cutoff)))
    crosses = clamped_raw >= cutoff_val
    cutoff_state = f"Crosses {cutoff_val:.2f} cutoff" if crosses else f"Below {cutoff_val:.2f} cutoff"
    cutoff_pill = status_pill_html(cutoff_state, variant="amber" if crosses else "neutral")

    if rescaled_confidence is None:
        rescaled_display = "Not available"
    else:
        _, rescaled_display = _safe_prob(rescaled_confidence)

    auth_display = f"{outcome} · External action blocked"
    lang_pill = status_pill_html(f"Language: {language_code}", variant="neutral")
    not_measured_pill = status_pill_html("Not measured", variant="amber")
    missing_pill = status_pill_html("Missing", variant="amber")
    outcome_variant = _infer_status_variant(outcome)
    if outcome_variant == "mint":
        outcome_variant = "amber"
    auth_pill = status_pill_html(auth_display, variant=outcome_variant)

    left_col = (
        '<div class="ci-compare-col">'
        f'<div class="ci-compare-col-title">Conventional Fixed-Confidence {cutoff_val:.2f} Cutoff</div>'
        '<div class="ci-compare-col-sub">Threshold-only heuristic — no certification guarantee</div>'
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Raw probability</span>'
        f'<span class="ci-compare-row-val">{_esc(raw_readout)}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Rescaled confidence</span>'
        f'<span class="ci-compare-row-val">{_esc(rescaled_display)}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Cutoff status</span>'
        f'<span class="ci-compare-row-val">{cutoff_pill}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Empirical correctness</span>'
        f'<span class="ci-compare-row-val">{not_measured_pill}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Calibration evidence</span>'
        f'<span class="ci-compare-row-val">{missing_pill}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Decision authorization</span>'
        '<span class="ci-compare-row-val">Unverified threshold rule</span>'
        "</div>"
        "</div>"
    )

    right_col = (
        '<div class="ci-compare-col ci-compare-col-governed">'
        '<div class="ci-compare-col-title">ConformaIndic Evidence-Bound Governance</div>'
        '<div class="ci-compare-col-sub">Blocks uncertified actions pending calibration evidence</div>'
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Raw probability</span>'
        f'<span class="ci-compare-row-val">{_esc(raw_readout)}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Rescaled confidence</span>'
        f'<span class="ci-compare-row-val">{_esc(rescaled_display)}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Empirical correctness</span>'
        f'<span class="ci-compare-row-val">{not_measured_pill}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Calibration evidence</span>'
        f'<span class="ci-compare-row-val">{missing_pill}</span>'
        "</div>"
        '<div class="ci-compare-row">'
        '<span class="ci-compare-row-label">Decision authorization</span>'
        f'<span class="ci-compare-row-val">{auth_pill}</span>'
        "</div>"
        "</div>"
    )

    warning_html = (
        '<div class="ci-notice ci-notice-amber" role="alert" style="margin: 0;">'
        '<span class="ci-notice-dot" aria-hidden="true"></span>'
        '<div class="ci-notice-content">'
        '<div class="ci-notice-title">A threshold crossing does not certify correctness.</div>'
        '<div class="ci-notice-body">'
        "Raw or rescaled probabilities are model outputs, not calibrated error guarantees. "
        "No empirical improvement percentage is claimed while held-out metrics remain not measured."
        "</div>"
        "</div>"
        "</div>"
    )

    markup = (
        '<div class="ci-compare-card">'
        '<div class="ci-compare-header">'
        '<h3 class="ci-compare-title">Confidence vs. Evidence-Bound Reliability</h3>'
        f"{lang_pill}"
        "</div>"
        f'<div class="ci-compare-grid">{left_col}{right_col}</div>'
        f"{warning_html}"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_readiness_indicators(items: Sequence[tuple[str, str, str]]) -> None:
    """Render the CP18-E scientific readiness indicators grid from ``(title, status, detail)`` tuples."""
    if not items:
        return
    cards: list[str] = []
    for title, status, detail in items:
        variant = _infer_status_variant(status)
        pill = status_pill_html(status, variant=variant)
        cards.append(
            '<div class="ci-readiness-card">'
            '<div class="ci-readiness-header">'
            f'<div class="ci-readiness-title">{_esc(title)}</div>'
            f"{pill}"
            "</div>"
            f'<div class="ci-readiness-detail">{_esc(detail)}</div>'
            "</div>"
        )
    st.markdown(f'<div class="ci-readiness-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def render_sidebar_brand() -> None:
    """Render the Figma sidebar ConformaIndic wordmark and section header."""
    markup = (
        '<div class="ci-sidebar-brand">'
        '<div class="ci-brand-wordmark">ConformaIndic</div>'
        '<p class="ci-brand-tagline">Multilingual reliability &amp; evidence-bound governance</p>'
        "</div>"
        '<div class="ci-sidebar-section-label">Workspace</div>'
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_sidebar_mode_card() -> None:
    """Render the sidebar offline/unsigned trust mode callout card."""
    markup = (
        '<div class="ci-sidebar-mode-card" role="status">'
        '<div class="ci-sidebar-mode-title">Public Fixture-Only Demo · Offline mode</div>'
        '<p class="ci-sidebar-mode-body">'
        "Zero live API calls are triggered from this interface. "
        "Outputs use deterministic curated fixtures only, with unsigned local consistency checks; "
        "scientific certification remains off."
        "</p>"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)
