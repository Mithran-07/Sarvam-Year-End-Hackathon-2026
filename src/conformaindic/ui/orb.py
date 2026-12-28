"""Lightweight pure CSS + inline SVG pearlescent AI orb for ConformaIndic CP30.

Strictly offline and dependency-free (zero WebGL/Three.js, zero external assets).
Truthful state machine: never simulates fake listening or live inference activity,
never relies on color alone (always accompanied by accessible visible state text),
and respects ``prefers-reduced-motion``.
"""

from __future__ import annotations

import html
from typing import Literal

import streamlit as st

OrbState = Literal[
    "idle",
    "listening",
    "processing",
    "clarification",
    "recorded",
    "unavailable",
    "error",
]

VALID_ORB_STATES: frozenset[str] = frozenset(
    {
        "idle",
        "listening",
        "processing",
        "clarification",
        "recorded",
        "unavailable",
        "error",
    }
)

DEFAULT_ORB_LABELS: dict[str, str] = {
    "idle": "Ready · Offline fixture demo",
    "listening": "Listening",
    "processing": "Checking fixture",
    "clarification": "Clarification needed",
    "recorded": "Clarification recorded · No external action",
    "unavailable": "Unavailable in offline demo",
    "error": "Needs attention",
}


def build_ai_orb_html(
    state: str = "idle",
    *,
    label: str | None = None,
    compact: bool = False,
) -> str:
    """Return HTML markup for the pearlescent 3D-style AI orb and accessible status text."""
    norm = state.strip().lower() if isinstance(state, str) else "idle"
    if norm not in VALID_ORB_STATES:
        norm = "idle"
    text = html.escape(label if label is not None else DEFAULT_ORB_LABELS[norm], quote=True)
    size_cls = "ci-orb-wrap-compact" if compact else "ci-orb-wrap"

    # Unique gradient IDs per state so multiple instances on one page stay valid SVG.
    gid_base = f"ciOrbBase_{norm}"
    gid_glow = f"ciOrbGlow_{norm}"
    gid_sheen = f"ciOrbSheen_{norm}"

    palettes: dict[str, tuple[str, str, str, str]] = {
        "idle": ("#E4EAFF", "#F9E3ED", "#E0F3FA", "#5275C9"),
        "listening": ("#DCE8FF", "#E0F3FA", "#E4EAFF", "#4365B8"),
        "processing": ("#E4EAFF", "#E0F3FA", "#F9E3ED", "#5275C9"),
        "clarification": ("#FFF2DA", "#FDE7C0", "#F9E3ED", "#D6A052"),
        "recorded": ("#E2F4EA", "#E0F3FA", "#E8F5EE", "#337653"),
        "unavailable": ("#ECEFF6", "#E6EAF2", "#F4F6FA", "#687187"),
        "error": ("#FCEBEB", "#F9E3ED", "#FBE4E4", "#A63437"),
    }
    c1, c2, c3, accent = palettes[norm]
    px = "58" if compact else "86"

    return (
        f'<div class="{size_cls} ci-orb-state-{norm}" role="status" aria-live="polite" '
        f'aria-label="{text}">'
        '<div class="ci-orb-stage" aria-hidden="true">'
        f'<div class="ci-orb-shadow ci-orb-shadow-{norm}"></div>'
        f'<svg class="ci-orb-svg ci-orb-anim-{norm}" width="{px}" height="{px}" viewBox="0 0 120 120" '
        'xmlns="http://www.w3.org/2000/svg" focusable="false">'
        "<defs>"
        f'<radialGradient id="{gid_base}" cx="36%" cy="30%" r="72%">'
        f'<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.98"/>'
        f'<stop offset="38%" stop-color="{c1}" stop-opacity="0.96"/>'
        f'<stop offset="72%" stop-color="{c2}" stop-opacity="0.94"/>'
        f'<stop offset="100%" stop-color="{c3}" stop-opacity="0.98"/>'
        "</radialGradient>"
        f'<radialGradient id="{gid_glow}" cx="68%" cy="74%" r="60%">'
        f'<stop offset="0%" stop-color="{accent}" stop-opacity="0.52"/>'
        f'<stop offset="55%" stop-color="{c3}" stop-opacity="0.22"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        "</radialGradient>"
        f'<linearGradient id="{gid_sheen}" x1="18%" y1="10%" x2="82%" y2="88%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.88"/>'
        '<stop offset="45%" stop-color="#FFFFFF" stop-opacity="0.16"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.45"/>'
        "</linearGradient>"
        "</defs>"
        f'<circle cx="60" cy="60" r="48" fill="url(#{gid_base})"/>'
        f'<circle cx="60" cy="60" r="48" fill="url(#{gid_glow})"/>'
        f'<ellipse cx="47" cy="36" rx="22" ry="11" transform="rotate(-18 47 36)" fill="url(#{gid_sheen})"/>'
        f'<circle cx="60" cy="60" r="47.5" fill="none" stroke="rgba(255,255,255,0.85)" stroke-width="1.5"/>'
        f'<circle cx="60" cy="60" r="52" fill="none" stroke="{accent}" stroke-opacity="0.22" stroke-width="1.5"/>'
        "</svg>"
        "</div>"
        f'<span class="ci-orb-caption ci-orb-caption-{norm}">{text}</span>'
        "</div>"
    )


def render_ai_orb(
    state: str = "idle",
    *,
    label: str | None = None,
    compact: bool = False,
) -> None:
    """Render the pearlescent AI orb and explicit state caption in Streamlit."""
    st.markdown(build_ai_orb_html(state, label=label, compact=compact), unsafe_allow_html=True)
