"""CP30-R2 UI CSS coverage, responsive layout, and Streamlit 1.58 contract tests.

Covers defects V-13, V-14, and V-15:
- Zero orphaned ``ci-*`` classes emitted across ``src/conformaindic/ui/*.py`` and ``app.py``
- All previously dropped CP18 component classes restored in CP30 light theme
- Reliable Streamlit 1.58 sidebar active-route highlight (``button[kind="primary"]``)
  and removal of dead ``.ci-nav-active + div button`` / ``.ci-nav-default + div button`` rules
- Streamlit 1.58 bordered container / ``stLayoutWrapper`` handling & button wrap guards
- Compact scrollable sidebar sizing for ``715px``-tall viewports
- Mobile ``overflow-x`` scoping for Advanced workspace tabs, tables, code blocks, and radios
- Preserved CP30 WCAG 2.2 AA palette tokens, offline-only CSS, and ``prefers-reduced-motion``
"""

from __future__ import annotations

import pathlib
import re

from streamlit.testing.v1 import AppTest

from conformaindic.ui.orb import VALID_ORB_STATES
from conformaindic.ui.theme import COLORS, build_theme_css

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
UI_DIR = REPO_ROOT / "src" / "conformaindic" / "ui"
APP_PATH = REPO_ROOT / "src" / "conformaindic" / "app.py"

_PILL_VARIANTS = ("mint", "amber", "neutral", "danger", "teal")
_NOTICE_VARIANTS = ("amber", "mint", "danger", "neutral", "teal")
_BAR_VARIANTS = ("teal", "amber", "neutral")

# Exact 35 static/variant classes dropped in CP30-R1 (see audit #180 / V-13).
_RESTORED_CP18_CLASSES = (
    "ci-compare-col",
    "ci-compare-col-governed",
    "ci-compare-col-sub",
    "ci-compare-col-title",
    "ci-compare-header",
    "ci-compare-row",
    "ci-compare-row-label",
    "ci-compare-row-val",
    "ci-compare-title",
    "ci-journey",
    "ci-journey-arrow",
    "ci-journey-label",
    "ci-journey-step-active",
    "ci-journey-step-num",
    "ci-journey-step-opt",
    "ci-notice-content",
    "ci-notice-neutral",
    "ci-policy-copy",
    "ci-prob-fill-amber-muted",
    "ci-prob-fill-neutral-muted",
    "ci-prob-fill-teal",
    "ci-prob-fill-teal-muted",
    "ci-prob-label-top",
    "ci-prob-list",
    "ci-prob-subtitle",
    "ci-prob-value",
    "ci-prob-value-amber",
    "ci-prob-value-top",
    "ci-readiness-header",
    "ci-readiness-title",
    "ci-step-card-subtitle",
    "ci-step-card-title",
    "ci-step-index",
    "ci-step-item",
    "ci-step-list",
)


def _wcag_ratio(fg: str, bg: str) -> float:
    def _lum(hx: str) -> float:
        rgb = [int(hx[i : i + 2], 16) / 255.0 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    la, lb = _lum(fg), _lum(bg)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _collect_emitted_ci_classes() -> set[str]:
    files = [p for p in sorted(UI_DIR.rglob("*.py")) if p.name != "theme.py"]
    files.append(APP_PATH)
    emitted: set[str] = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"ci-[a-z0-9-]+(?:\{[a-z_]+\})?(?:-[a-z0-9]+)?", text):
            tok = match.group(0)
            if "{v}" in tok:
                variants = _PILL_VARIANTS if "pill" in tok else _NOTICE_VARIANTS
                for variant in variants:
                    emitted.add(tok.replace("{v}", variant))
            elif "{bv}" in tok:
                for variant in _BAR_VARIANTS:
                    emitted.add(tok.replace("{bv}", variant))
            elif "{norm}" in tok:
                for state in VALID_ORB_STATES:
                    emitted.add(tok.replace("{norm}", state))
            else:
                emitted.add(tok)
    return emitted


def _defined_css_classes(css: str) -> set[str]:
    return set(re.findall(r"\.(ci-[a-z0-9-]+)(?![a-z0-9-])", css))


def test_zero_orphaned_ci_classes_across_ui_and_app() -> None:
    css = build_theme_css()
    emitted = _collect_emitted_ci_classes()
    defined = _defined_css_classes(css)
    missing = sorted(emitted - defined)
    assert not missing, f"Orphaned ci-* classes missing CSS rules in theme.py: {missing}"


def test_all_restored_cp18_classes_and_prob_value_alias_present() -> None:
    css = build_theme_css()
    defined = _defined_css_classes(css)
    missing = [cls for cls in _RESTORED_CP18_CLASSES if cls not in defined]
    assert not missing, f"Missing restored CP18 classes: {missing}"
    # Both canonical .ci-prob-value and legacy alias .ci-prob-val are defined
    assert "ci-prob-value" in defined
    assert "ci-prob-val" in defined


def test_v14_sidebar_active_route_uses_streamlit_158_kind_selectors() -> None:
    css = build_theme_css()
    assert '[data-testid="stSidebar"] button[kind="primary"]' in css
    assert '[data-testid="stSidebar"] button[kind="secondary"]' in css
    assert '.st-key-cp30_sidebar_new_request button[kind="primary"]' in css
    assert "ci-nav-active-bg" in css
    # Dead adjacent-sibling selectors must NOT own active/inactive colors/borders
    legacy_match = re.search(
        r"\.ci-nav-active \+ div button,\s*\.ci-nav-default \+ div button\s*\{([^}]*)\}",
        css,
        re.S,
    )
    if legacy_match:
        body = legacy_match.group(1)
        assert "background" not in body
        assert "border" not in body
        assert "color" not in body


def test_v13_layout_wrapper_button_nowrap_and_compact_sidebar() -> None:
    css = build_theme_css()
    assert '[data-testid="stLayoutWrapper"]' in css
    assert '[data-testid="stSidebarContent"]' in css
    assert '[data-testid="stSidebarUserContent"]' in css
    assert "overflow-y: auto" in css
    # Nested mode-switcher rows prevent mid-word wraps ("Documen / t") and 1-letter vertical stacks
    assert (
        '[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] '
        '[data-testid="stHorizontalBlock"]'
    ) in css
    assert "min-width: max-content !important" in css
    assert "white-space: nowrap !important" in css
    assert "word-break: normal !important" in css
    assert "@media (max-width: 960px)" in css


def test_v15_mobile_overflow_guards_for_advanced_workspace() -> None:
    css = build_theme_css()
    assert '[data-testid="stMain"]' in css
    assert "overflow-x: hidden !important" in css
    assert '[data-testid="stTabs"] [role="tablist"]' in css
    assert '[data-testid="stDataFrame"]' in css
    assert '[data-testid="stJson"]' in css
    assert '[data-testid="stCodeBlock"]' in css
    assert "overflow-x: auto !important" in css
    assert '[data-testid="stRadio"] > div[role="radiogroup"]' in css
    assert "max-width: min(86vw, 300px) !important" in css
    assert "@media (max-width: 768px)" in css
    assert "@media (max-width: 480px)" in css


def test_cp30_wcag_palette_offline_only_and_reduced_motion_preserved() -> None:
    assert COLORS["primary"].upper() == "#4365B8"
    assert COLORS["amber_text"].upper() == "#8A5A12"
    assert COLORS["amber_bg"].upper() == "#FDF5E6"
    assert _wcag_ratio("#FFFFFF", COLORS["primary"]) >= 4.5
    assert _wcag_ratio(COLORS["primary_dark"], COLORS["nav_active_bg"]) >= 4.5
    assert _wcag_ratio(COLORS["amber_text"], COLORS["amber_bg"]) >= 4.5
    assert _wcag_ratio(COLORS["mint_text"], COLORS["mint_bg"]) >= 4.5
    assert _wcag_ratio(COLORS["danger_text"], COLORS["danger_bg"]) >= 4.5
    assert _wcag_ratio(COLORS["ink"], COLORS["canvas"]) >= 4.5
    assert _wcag_ratio(COLORS["secondary"], COLORS["canvas"]) >= 4.5

    css = build_theme_css()
    assert "prefers-reduced-motion: reduce" in css
    assert ":focus-visible" in css
    lowered = css.lower()
    for forbidden in ("http://", "https://", "fonts.googleapis.com", "@import"):
        assert forbidden not in lowered


def test_theme_renders_cleanly_in_home_and_advanced_workspace() -> None:
    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    assert not at.exception
    at.button(key="nav_advanced").click().run()
    assert not at.exception
    assert len(at.tabs) == 8
