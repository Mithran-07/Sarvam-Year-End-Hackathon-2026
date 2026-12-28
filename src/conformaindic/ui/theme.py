"""ConformaIndic CP30 design tokens, navigation metadata, and offline-first light CSS.

Apple Intelligence-inspired light theme × hybrid conversational workspace.
Strictly offline: zero Google Fonts CDN imports, zero ``@import`` statements, zero
external URLs, and full ``prefers-reduced-motion`` support.

All foreground/background pairs satisfy WCAG 2.2 AA contrast (>= 4.5:1 for normal text):
- Primary text ``#292E40`` on ``#FAFBFE``: 13.02:1
- Secondary text ``#5A6277`` on ``#FAFBFE``: 5.89:1 (``#5A6277`` on ``#EEF1F8`` = 5.39:1)
- White ``#FFFFFF`` on primary button ``#4365B8``: 5.54:1 (``#5275C9`` used for accents/orb only)
- Active sidebar route text ``#35519A`` on ``#EEF2FB``: 6.70:1
- Clarification text ``#8A5A12`` on ``#FDF5E6``: 5.46:1 (``#D6A052`` used for borders/orb only)
- Success text ``#337653`` on ``#E8F5EE``: 4.86:1
- Error text ``#A63437`` on ``#FDF0F0``: 5.97:1
"""

from __future__ import annotations

from typing import Any

import streamlit as st

# Retained metadata constants for backward compatibility with existing modules/tests.
FIGMA_FILE_KEY = "kIIQmzEUWju0AhETA3mZ62"
FIGMA_PAGE_ID = "0:1"

FONT_STACK = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', "
    "'Noto Sans', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Devanagari', "
    "'Noto Sans Telugu', 'Noto Sans Malayalam', 'Noto Sans Bengali', "
    "'Noto Sans Gujarati', 'Noto Sans Gurmukhi', 'Noto Sans Oriya', "
    "'Tamil Sangam MN', 'Kannada Sangam MN', 'Kohinoor Devanagari', "
    "'Kohinoor Telugu', 'Malayalam Sangam MN', 'Bangla Sangam MN', "
    "'Gujarati Sangam MN', 'Gurmukhi MN', 'Oriya Sangam MN', "
    "'Segoe UI', system-ui, sans-serif"
)

COLORS: dict[str, str] = {
    "canvas": "#FAFBFE",
    "surface": "#FFFFFF",
    "lavender": "#E4EAFF",
    "rose": "#F9E3ED",
    "sky": "#E0F3FA",
    "pill_neutral_bg": "#EEF1F8",
    "nav_active_bg": "#EEF2FB",
    "bar_track": "#E6ECF5",
    "primary": "#4365B8",
    "primary_dark": "#35519A",
    "primary_accent": "#5275C9",
    "mint_bg": "#E8F5EE",
    "mint_text": "#337653",
    "ink": "#292E40",
    "secondary": "#5A6277",
    "muted": "#5A6277",
    "border": "#D8DEF1",
    "amber_bg": "#FDF5E6",
    "amber_accent": "#D6A052",
    "amber_text": "#8A5A12",
    "danger_bg": "#FDF0F0",
    "danger_text": "#A63437",
}

RADIUS: dict[str, str] = {
    "card": "20px",
    "card_lg": "24px",
    "composer": "22px",
    "button": "12px",
    "nav": "12px",
    "segmented_well": "12px",
    "pill": "999px",
}

SHADOWS: dict[str, str] = {
    "card": "0 4px 24px rgba(41, 46, 64, 0.05), 0 1px 3px rgba(41, 46, 64, 0.04)",
    "floating": "0 10px 34px rgba(67, 101, 184, 0.08), 0 2px 8px rgba(41, 46, 64, 0.05)",
    "tab_active": "0 2px 6px rgba(41, 46, 64, 0.08)",
}

# Exact 8 advanced-workspace tabs preserving all existing capabilities & test contracts.
TAB_LABELS: tuple[str, ...] = (
    "Text",
    "Speech",
    "Document",
    "Translate",
    "Review + Dictate",
    "Language lab",
    "Evidence & policy",
    "Product readiness",
)

WORKSPACE_GROUPS: tuple[tuple[str, str, tuple[str, ...], str, str, str], ...] = (
    (
        "Analyze",
        "Text",
        ("Text", "Speech", "Document", "Translate", "Review + Dictate"),
        "Workspace  /  Reliability workbench",
        "Reliability workbench",
        (
            "Understand user intent, inspect uncertainty and route safely — "
            "in the language your users speak."
        ),
    ),
    (
        "Language lab",
        "Language lab",
        ("Language lab",),
        "Workspace  /  Multilingual intelligence lab",
        "Multilingual intelligence lab",
        (
            "Compare matched requests across languages without turning an "
            "exploratory sample into a scientific claim."
        ),
    ),
    (
        "Evidence & policy",
        "Evidence & policy",
        ("Evidence & policy",),
        "Workspace  /  Evidence & policy",
        "Evidence & policy",
        (
            "See why a verdict was reached and what must be verified before "
            "a decision can be certified."
        ),
    ),
    (
        "Product readiness",
        "Product readiness",
        ("Product readiness",),
        "Workspace  /  Product readiness",
        "Product readiness",
        (
            "A transparent view of the seven product adapters and the "
            "difference between offline and live evidence."
        ),
    ),
)


def active_workspace_for_tab(tab_label: str) -> dict[str, Any]:
    """Return metadata for the workspace group containing ``tab_label``."""
    for label, default_tab, member_tabs, breadcrumb, page_title, page_subtitle in WORKSPACE_GROUPS:
        if tab_label in member_tabs:
            return {
                "label": label,
                "default_tab": default_tab,
                "member_tabs": member_tabs,
                "breadcrumb": breadcrumb,
                "page_title": page_title,
                "page_subtitle": page_subtitle,
            }
    label, default_tab, member_tabs, breadcrumb, page_title, page_subtitle = WORKSPACE_GROUPS[0]
    return {
        "label": label,
        "default_tab": default_tab,
        "member_tabs": member_tabs,
        "breadcrumb": breadcrumb,
        "page_title": page_title,
        "page_subtitle": page_subtitle,
    }


def build_theme_css() -> str:
    """Return the complete offline-only CP30 stylesheet."""
    c = COLORS
    return f"""<style>
:root {{
  --ci-canvas: {c["canvas"]};
  --ci-surface: {c["surface"]};
  --ci-lavender: {c["lavender"]};
  --ci-rose: {c["rose"]};
  --ci-sky: {c["sky"]};
  --ci-pill-neutral-bg: {c["pill_neutral_bg"]};
  --ci-nav-active-bg: {c["nav_active_bg"]};
  --ci-bar-track: {c["bar_track"]};
  --ci-primary: {c["primary"]};
  --ci-primary-dark: {c["primary_dark"]};
  --ci-primary-accent: {c["primary_accent"]};
  --ci-mint-bg: {c["mint_bg"]};
  --ci-mint-text: {c["mint_text"]};
  --ci-ink: {c["ink"]};
  --ci-secondary: {c["secondary"]};
  --ci-muted: {c["muted"]};
  --ci-border: {c["border"]};
  --ci-amber-bg: {c["amber_bg"]};
  --ci-amber-accent: {c["amber_accent"]};
  --ci-amber-text: {c["amber_text"]};
  --ci-danger-bg: {c["danger_bg"]};
  --ci-danger-text: {c["danger_text"]};
  --ci-font: {FONT_STACK};
  --ci-radius-card: {RADIUS["card"]};
  --ci-radius-card-lg: {RADIUS["card_lg"]};
  --ci-radius-composer: {RADIUS["composer"]};
  --ci-radius-btn: {RADIUS["button"]};
  --ci-radius-nav: {RADIUS["nav"]};
  --ci-radius-well: {RADIUS["segmented_well"]};
  --ci-radius-pill: {RADIUS["pill"]};
  --ci-shadow-card: {SHADOWS["card"]};
  --ci-shadow-floating: {SHADOWS["floating"]};
  --ci-shadow-tab: {SHADOWS["tab_active"]};
}}

*, *::before, *::after {{
  box-sizing: border-box;
}}

/* Hide anchor link buttons on headings */
.ci-topbar a, h1 a, h2 a, h3 a, [data-testid="stHeaderActionElements"] {{
  display: none !important;
}}

/* Base light canvas with subtle ambient pastel illumination (decorative only) */
html, body, [data-testid="stAppViewContainer"], .stApp {{
  font-family: var(--ci-font) !important;
  color: var(--ci-ink) !important;
  background-color: var(--ci-canvas) !important;
  background-image:
    radial-gradient(640px circle at 12% 4%, rgba(228, 234, 255, 0.55), transparent 62%),
    radial-gradient(580px circle at 88% 8%, rgba(249, 227, 237, 0.45), transparent 60%),
    radial-gradient(620px circle at 76% 88%, rgba(224, 243, 250, 0.48), transparent 65%);
  background-attachment: fixed;
  overflow-x: hidden;
  max-width: 100%;
}}

[data-testid="stMain"],
section.stMain {{
  overflow-x: hidden !important;
  max-width: 100% !important;
  min-width: 0 !important;
}}

/* Preserve Streamlit bundled icon fonts */
[data-testid="stIconMaterial"], .material-symbols-rounded {{
  font-family: "Material Symbols Rounded" !important;
  white-space: nowrap !important;
}}

/* Main header strip — keep light and uncluttered */
[data-testid="stHeader"] {{
  background: transparent !important;
}}

[data-testid="stMainBlockContainer"], .main .block-container {{
  max-width: 1080px !important;
  width: 100% !important;
  min-width: 0 !important;
  padding-top: 2.25rem !important;
  padding-bottom: 2.5rem !important;
  padding-left: 1.5rem !important;
  padding-right: 1.5rem !important;
  overflow-x: hidden !important;
}}

/* Keep wide embedded elements scrollable without overflowing stMain */
[data-testid="stDataFrame"],
[data-testid="stTable"],
[data-testid="stJson"],
[data-testid="stCodeBlock"],
[data-testid="stMain"] pre,
[data-testid="stMain"] table {{
  max-width: 100% !important;
  overflow-x: auto !important;
  -webkit-overflow-scrolling: touch;
}}

[data-testid="stMain"] code {{
  overflow-wrap: anywhere;
  word-break: break-word;
}}

[data-testid="stLayoutWrapper"],
[data-testid="stTabs"],
[data-testid="stTabPanel"],
[data-testid="stExpander"] {{
  max-width: 100% !important;
  min-width: 0 !important;
}}

[data-testid="stRadio"] > div[role="radiogroup"] {{
  display: flex !important;
  flex-wrap: wrap !important;
  gap: 0.35rem 0.85rem !important;
}}

/* Floating frosted-glass sidebar (compact so entire sidebar fits cleanly on 715px height) */
[data-testid="stSidebar"] {{
  background: transparent !important;
  border-right: none !important;
}}

[data-testid="stSidebar"] > div:first-child {{
  margin: 0.5rem 0 0.5rem 0.6rem;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.84) !important;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border: 1px solid rgba(216, 222, 241, 0.88);
  box-shadow: var(--ci-shadow-floating);
  height: calc(100vh - 1rem) !important;
  max-height: calc(100vh - 1rem) !important;
  overflow-y: auto !important;
  overscroll-behavior: contain;
}}

[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {{
  padding: 0.65rem 0.75rem 0.75rem 0.75rem !important;
}}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
  gap: 0.45rem !important;
}}

/* Streamlit 1.58 applies negative margin-bottom on markdown containers; neutralize it
   inside the compact sidebar so brand/MENU labels never overlap adjacent buttons (R2-02). */
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
  margin-bottom: 0 !important;
}}

[data-testid="stSidebar"] [data-testid="stElementContainer"] {{
  margin-bottom: 0 !important;
}}

[data-testid="stSidebar"] hr {{
  margin: 0.45rem 0 !important;
  border-color: var(--ci-border) !important;
}}

.ci-sidebar-brand {{
  padding: 0.1rem 0.25rem 0.5rem 0.25rem;
  margin-bottom: 0;
}}

.ci-brand-wordmark {{
  font-size: 1.12rem;
  font-weight: 700;
  color: var(--ci-ink);
  letter-spacing: -0.02em;
  line-height: 1.2;
}}

.ci-brand-tagline {{
  font-size: 0.76rem;
  color: var(--ci-secondary);
  margin: 0.15rem 0 0 0;
  line-height: 1.3;
}}

.ci-sidebar-section-label {{
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ci-secondary);
  padding: 0.45rem 0.35rem 0.2rem 0.35rem;
  line-height: 1.3;
  margin-bottom: 0;
}}

.ci-sidebar-mode-card {{
  background: rgba(238, 241, 248, 0.82);
  border: 1px solid var(--ci-border);
  border-radius: 13px;
  padding: 0.55rem 0.68rem;
  margin-top: 0.2rem;
}}

.ci-sidebar-mode-title {{
  font-size: 0.76rem;
  font-weight: 700;
  color: var(--ci-ink);
  margin-bottom: 0.15rem;
}}

.ci-sidebar-mode-body {{
  font-size: 0.72rem;
  color: var(--ci-secondary);
  line-height: 1.35;
  margin: 0;
}}

/* Sidebar active/inactive route buttons — reliable Streamlit 1.58 kind selectors (V-14) */
[data-testid="stSidebar"] button[kind="primary"],
[data-testid="stSidebar"] button[kind="secondary"] {{
  min-height: 44px !important;
  width: 100% !important;
  border-radius: var(--ci-radius-nav) !important;
  font-size: 0.88rem !important;
  padding: 0.4rem 0.7rem !important;
  transition: background-color 180ms ease, border-color 180ms ease, color 180ms ease, box-shadow 180ms ease;
}}

/* Active route pill: crisp #EEF2FB tint with #35519A ink (WCAG AA 6.70:1) */
[data-testid="stSidebar"] button[kind="primary"] {{
  justify-content: flex-start !important;
  background-color: var(--ci-nav-active-bg) !important;
  border: 1px solid rgba(67, 101, 184, 0.38) !important;
  color: var(--ci-primary-dark) !important;
  font-weight: 600 !important;
  box-shadow: 0 1px 4px rgba(67, 101, 184, 0.10) !important;
}}

[data-testid="stSidebar"] button[kind="primary"]:hover {{
  background-color: var(--ci-lavender) !important;
  border-color: rgba(67, 101, 184, 0.52) !important;
  color: var(--ci-primary-dark) !important;
}}

/* Keep "+ New request" CTA distinct in solid #4365B8 primary fill (WCAG AA 5.54:1) */
[data-testid="stSidebar"] .st-key-cp30_sidebar_new_request button[kind="primary"] {{
  justify-content: center !important;
  background-color: var(--ci-primary) !important;
  border: 1px solid var(--ci-primary) !important;
  color: #FFFFFF !important;
  font-weight: 600 !important;
  box-shadow: 0 3px 12px rgba(67, 101, 184, 0.24) !important;
}}

[data-testid="stSidebar"] .st-key-cp30_sidebar_new_request button[kind="primary"]:hover {{
  background-color: var(--ci-primary-dark) !important;
  border-color: var(--ci-primary-dark) !important;
  color: #FFFFFF !important;
}}

/* Inactive route buttons: transparent surface, clean light hover */
[data-testid="stSidebar"] button[kind="secondary"] {{
  justify-content: flex-start !important;
  background-color: transparent !important;
  border: 1px solid transparent !important;
  color: var(--ci-ink) !important;
  font-weight: 500 !important;
  box-shadow: none !important;
}}

[data-testid="stSidebar"] button[kind="secondary"]:hover {{
  background-color: rgba(228, 234, 255, 0.52) !important;
  border-color: rgba(216, 222, 241, 0.85) !important;
  color: var(--ci-primary-dark) !important;
}}

[data-testid="stSidebar"] button[kind="primary"] p,
[data-testid="stSidebar"] button[kind="secondary"] p {{
  color: inherit !important;
  margin: 0 !important;
  white-space: nowrap !important;
  overflow-wrap: normal !important;
  word-break: normal !important;
}}

/* Legacy hidden marker utility retained for compatibility with older Streamlit & CP18 tests */
.ci-nav-active,
.ci-nav-default {{
  display: none;
  height: 0;
  margin: 0;
  padding: 0;
}}

/* Legacy 44px fallback selector retained solely for CP18 contract test compatibility */
.ci-nav-active + div button,
.ci-nav-default + div button {{
  min-height: 44px !important;
}}

/* Global buttons (44px min touch target & AA contrast primary fill) */
.stButton > button,
[data-testid="stDownloadButton"] > button {{
  min-height: 44px !important;
  border-radius: var(--ci-radius-btn) !important;
  font-family: var(--ci-font) !important;
  font-size: 0.9rem !important;
  font-weight: 600 !important;
  overflow-wrap: normal !important;
  word-break: normal !important;
  hyphens: none !important;
  transition: transform 160ms ease, background-color 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}}

.stButton > button p,
[data-testid="stDownloadButton"] > button p {{
  overflow-wrap: normal !important;
  word-break: normal !important;
  hyphens: none !important;
  margin: 0 !important;
}}

.stButton > button[kind="primary"] {{
  background-color: var(--ci-primary) !important;
  border: 1px solid var(--ci-primary) !important;
  color: #FFFFFF !important;
  box-shadow: 0 3px 12px rgba(67, 101, 184, 0.24) !important;
}}

.stButton > button[kind="primary"]:hover {{
  background-color: var(--ci-primary-dark) !important;
  border-color: var(--ci-primary-dark) !important;
  color: #FFFFFF !important;
}}

.stButton > button[kind="secondary"],
[data-testid="stDownloadButton"] > button {{
  background-color: var(--ci-surface) !important;
  border: 1px solid var(--ci-border) !important;
  color: var(--ci-ink) !important;
}}

.stButton > button[kind="secondary"]:hover,
[data-testid="stDownloadButton"] > button:hover {{
  background-color: rgba(228, 234, 255, 0.35) !important;
  border-color: #BCC7E8 !important;
}}

/* Prevent mid-word wrapping ("Documen / t") and 1-letter vertical stacks in mode switchers */
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {{
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: wrap !important;
  gap: 0.4rem !important;
}}

[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
  flex: 1 1 auto !important;
  min-width: max-content !important;
  width: auto !important;
}}

[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] button {{
  white-space: nowrap !important;
  padding-left: 0.65rem !important;
  padding-right: 0.65rem !important;
}}

[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] button p {{
  white-space: nowrap !important;
}}

/* Focus-visible outlines (WCAG 2.2 AA) */
button:focus-visible,
[role="tab"]:focus-visible,
input:focus-visible,
textarea:focus-visible,
select:focus-visible,
[data-baseweb="select"] *:focus-visible {{
  outline: 2.5px solid var(--ci-primary) !important;
  outline-offset: 2px !important;
}}

/* Inputs / Composer styling */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {{
  background-color: var(--ci-surface) !important;
  border: 1px solid var(--ci-border) !important;
  border-radius: 14px !important;
  color: var(--ci-ink) !important;
  font-family: var(--ci-font) !important;
  font-size: 1rem !important;
  line-height: 1.5 !important;
  letter-spacing: 0 !important;
  padding: 0.65rem 0.9rem !important;
  min-height: 46px !important;
}}

[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {{
  border-color: var(--ci-primary) !important;
  box-shadow: 0 0 0 3px rgba(67, 101, 184, 0.14) !important;
}}

/* Bordered containers (Streamlit 1.58 stLayoutWrapper + legacy fallback) */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"][style*="border"] {{
  background: rgba(255, 255, 255, 0.92) !important;
  border: 1px solid var(--ci-border) !important;
  border-radius: var(--ci-radius-card) !important;
  box-shadow: var(--ci-shadow-card) !important;
}}

/* CP30 Primary Homepage & Hero */
.ci-cp30-topbar {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 0.75rem;
  margin-bottom: 0.45rem;
}}

.ci-cp30-brand {{
  font-size: 1rem;
  font-weight: 700;
  color: var(--ci-ink);
  letter-spacing: -0.015em;
}}

.ci-cp30-hero {{
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center !important;
  max-width: 720px;
  margin: 0.1rem auto 0.65rem auto;
  padding: 0 0.25rem;
}}

.ci-cp30-hero p {{
  text-align: center !important;
  margin-left: auto !important;
  margin-right: auto !important;
}}

.ci-cp30-greeting {{
  font-size: 2.35rem;
  font-weight: 700;
  line-height: 1.25;
  color: var(--ci-ink);
  margin: 0.1rem 0 0.1rem 0;
  letter-spacing: 0;
  overflow-wrap: anywhere;
  text-align: center !important;
}}

.ci-cp30-tagline {{
  font-size: 1.2rem;
  font-weight: 600;
  line-height: 1.3;
  color: var(--ci-primary-dark);
  margin: 0 0 0.2rem 0;
  text-align: center !important;
}}

.ci-cp30-sub {{
  font-size: 0.96rem;
  line-height: 1.5;
  color: var(--ci-secondary);
  margin: 0 auto !important;
  max-width: 66ch;
  text-align: center !important;
}}

.ci-cp30-lang-note {{
  font-size: 0.78rem;
  color: var(--ci-secondary);
  margin: 0.2rem 0 0 0;
}}

.ci-cp30-how-strip {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.45rem;
  margin: 0.65rem auto 0.1rem auto;
  max-width: 720px;
}}

.ci-cp30-how-step {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.12rem;
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 12px;
  padding: 0.48rem 0.65rem;
  min-width: 0;
}}

.ci-cp30-how-num {{
  font-size: 0.76rem;
  font-weight: 700;
  color: var(--ci-primary-dark);
}}

.ci-cp30-how-desc {{
  font-size: 0.73rem;
  line-height: 1.3;
  color: var(--ci-secondary);
  text-align: center;
}}

.ci-cp30-evidence-ribbon {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.38rem;
  margin: 0 0 0.35rem 0;
}}

.ci-cp30-ev-chip {{
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background: #F1F5F9;
  border: 1px solid var(--ci-border);
  border-radius: 999px;
  padding: 0.22rem 0.62rem;
  font-size: 0.75rem;
  color: #0F172A;
  font-variant-numeric: tabular-nums;
}}

.ci-cp30-ev-chip-safe {{
  background: var(--ci-mint-bg);
  border-color: rgba(51, 118, 83, 0.25);
  color: var(--ci-mint-text);
}}

.ci-cp30-pause-line {{
  font-size: 0.8rem;
  line-height: 1.42;
  color: var(--ci-secondary);
  margin: 0.15rem 0 0.45rem 0;
}}

.ci-cp30-mode-line {{
  font-size: 0.82rem;
  line-height: 1.45;
  color: var(--ci-secondary);
  margin: 0 0 0.45rem 0;
}}

.ci-cp30-utterance-box {{
  background: var(--ci-canvas);
  border: 1px solid var(--ci-border);
  border-left: 3px solid var(--ci-primary-accent);
  border-radius: 14px;
  padding: 0.75rem 1rem;
  margin: 0.4rem 0 0.75rem 0;
  max-width: 100%;
}}

.ci-cp30-utterance-text {{
  font-size: 1.08rem;
  font-weight: 600;
  line-height: 1.55;
  color: var(--ci-ink);
  margin: 0;
  letter-spacing: 0;
  overflow-wrap: anywhere;
  max-height: 180px;
  overflow-y: auto;
}}

.ci-cp30-utterance-meta {{
  font-size: 0.8rem;
  color: var(--ci-secondary);
  margin: 0.25rem 0 0 0;
}}

.ci-cp30-result-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.6rem;
  margin: 0.65rem 0;
}}

.ci-cp30-result-tile {{
  background: var(--ci-canvas);
  border: 1px solid var(--ci-border);
  border-radius: 14px;
  padding: 0.75rem 0.9rem;
  min-width: 0;
}}

.ci-cp30-result-tile-full {{
  grid-column: 1 / -1;
}}

.ci-cp30-result-k {{
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--ci-secondary);
  margin-bottom: 0.18rem;
}}

.ci-cp30-result-v {{
  font-size: 0.95rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--ci-ink);
  letter-spacing: 0;
  overflow-wrap: anywhere;
}}

.ci-cp30-safety-strip {{
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--ci-mint-bg);
  border: 1px solid rgba(51, 118, 83, 0.25);
  border-radius: 12px;
  padding: 0.65rem 0.9rem;
  margin: 0.5rem 0 0.75rem 0;
  color: var(--ci-mint-text);
  font-size: 0.9rem;
  font-weight: 600;
}}

.ci-cp30-section-title {{
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--ci-ink);
  margin: 0 0 0.2rem 0;
  line-height: 1.3;
}}

.ci-cp30-section-sub {{
  font-size: 0.9rem;
  color: var(--ci-secondary);
  margin: 0 0 0.75rem 0;
  line-height: 1.45;
}}

/* Pearlescent AI Orb (all 7 states covered explicitly) */
@keyframes ci-orb-float {{
  0%, 100% {{ transform: translateY(0px); }}
  50% {{ transform: translateY(-4px); }}
}}

@keyframes ci-orb-pulse {{
  0%, 100% {{ transform: scale(1); }}
  50% {{ transform: scale(1.045); }}
}}

@keyframes ci-orb-spin {{
  0% {{ transform: rotate(0deg); }}
  100% {{ transform: rotate(360deg); }}
}}

.ci-orb-wrap,
.ci-orb-wrap-compact {{
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.28rem;
  margin: 0.1rem auto 0.2rem auto;
}}

.ci-orb-state-idle,
.ci-orb-state-listening,
.ci-orb-state-processing,
.ci-orb-state-clarification,
.ci-orb-state-recorded,
.ci-orb-state-unavailable,
.ci-orb-state-error {{
  position: relative;
}}

.ci-orb-stage {{
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}}

.ci-orb-shadow {{
  position: absolute;
  bottom: 2px;
  width: 56px;
  height: 10px;
  border-radius: 50%;
  background: radial-gradient(ellipse at center, rgba(67, 101, 184, 0.20), transparent 72%);
}}

.ci-orb-shadow-idle {{ background: radial-gradient(ellipse at center, rgba(82, 117, 201, 0.20), transparent 72%); }}
.ci-orb-shadow-listening {{ background: radial-gradient(ellipse at center, rgba(67, 101, 184, 0.28), transparent 72%); }}
.ci-orb-shadow-processing {{ background: radial-gradient(ellipse at center, rgba(82, 117, 201, 0.24), transparent 72%); }}
.ci-orb-shadow-clarification {{ background: radial-gradient(ellipse at center, rgba(214, 160, 82, 0.28), transparent 72%); }}
.ci-orb-shadow-recorded {{ background: radial-gradient(ellipse at center, rgba(51, 118, 83, 0.24), transparent 72%); }}
.ci-orb-shadow-unavailable {{ background: radial-gradient(ellipse at center, rgba(90, 98, 119, 0.18), transparent 72%); }}
.ci-orb-shadow-error {{ background: radial-gradient(ellipse at center, rgba(166, 52, 55, 0.24), transparent 72%); }}

.ci-orb-wrap-compact .ci-orb-shadow {{
  width: 40px;
  height: 8px;
}}

.ci-orb-svg {{
  display: block;
}}

.ci-orb-anim-idle {{
  animation: ci-orb-float 4.8s ease-in-out infinite;
}}

.ci-orb-anim-listening {{
  animation: ci-orb-pulse 1.8s ease-in-out infinite;
}}

.ci-orb-anim-processing {{
  animation: ci-orb-spin 6s linear infinite;
}}

.ci-orb-anim-clarification,
.ci-orb-anim-recorded,
.ci-orb-anim-unavailable,
.ci-orb-anim-error {{
  animation: none;
}}

.ci-orb-caption {{
  display: inline-flex;
  align-items: center;
  padding: 0.2rem 0.65rem;
  border-radius: var(--ci-radius-pill);
  font-size: 0.76rem;
  font-weight: 600;
  border: 1px solid var(--ci-border);
  background: var(--ci-surface);
  color: var(--ci-secondary);
}}

.ci-orb-caption-idle {{
  background: var(--ci-surface);
  border-color: var(--ci-border);
  color: var(--ci-secondary);
}}

.ci-orb-caption-listening {{
  background: var(--ci-nav-active-bg);
  border-color: rgba(67, 101, 184, 0.32);
  color: var(--ci-primary-dark);
}}

.ci-orb-caption-processing {{
  background: var(--ci-nav-active-bg);
  border-color: rgba(82, 117, 201, 0.32);
  color: var(--ci-primary-dark);
}}

.ci-orb-caption-clarification {{
  background: var(--ci-amber-bg);
  border-color: var(--ci-amber-accent);
  color: var(--ci-amber-text);
}}

.ci-orb-caption-recorded {{
  background: var(--ci-mint-bg);
  border-color: rgba(51, 118, 83, 0.3);
  color: var(--ci-mint-text);
}}

.ci-orb-caption-unavailable {{
  background: var(--ci-pill-neutral-bg);
  border-color: var(--ci-border);
  color: var(--ci-secondary);
}}

.ci-orb-caption-error {{
  background: var(--ci-danger-bg);
  border-color: rgba(166, 52, 55, 0.3);
  color: var(--ci-danger-text);
}}

/* Shared CP18 / Advanced workspace component classes (restored & re-skinned to CP30 AA light palette) */
.ci-topbar {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 0.75rem;
  padding-bottom: 0.55rem;
  margin-bottom: 0.75rem;
  border-bottom: 1px solid var(--ci-border);
}}

.ci-breadcrumb {{
  font-size: 0.82rem;
  color: var(--ci-secondary);
}}

.ci-topbar-right {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}}

.ci-page-header {{
  margin-bottom: 0.75rem;
}}

.ci-page-title {{
  margin: 0 0 0.2rem 0;
  font-size: 1.75rem;
  line-height: 1.22;
  font-weight: 700;
  color: var(--ci-ink);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}}

.ci-page-subtitle {{
  margin: 0;
  font-size: 0.94rem;
  line-height: 1.48;
  color: var(--ci-secondary);
  max-width: 68ch;
}}

.ci-badge-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
  margin: 0.25rem 0 0.65rem 0;
}}

.ci-pill {{
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.24rem 0.68rem;
  border-radius: var(--ci-radius-pill);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.25;
  border: 1px solid transparent;
  white-space: normal;
  max-width: 100%;
  overflow-wrap: anywhere;
}}

.ci-pill-dot {{
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  flex-shrink: 0;
}}

.ci-pill-neutral {{
  background: var(--ci-pill-neutral-bg);
  color: var(--ci-secondary);
  border-color: var(--ci-border);
}}

.ci-pill-mint {{
  background: var(--ci-mint-bg);
  color: var(--ci-mint-text);
  border-color: rgba(51, 118, 83, 0.22);
}}

.ci-pill-teal {{
  background: var(--ci-nav-active-bg);
  color: var(--ci-primary-dark);
  border-color: rgba(67, 101, 184, 0.28);
}}

.ci-pill-amber {{
  background: var(--ci-amber-bg);
  color: var(--ci-amber-text);
  border-color: rgba(214, 160, 82, 0.55);
}}

.ci-pill-danger {{
  background: var(--ci-danger-bg);
  color: var(--ci-danger-text);
  border-color: rgba(166, 52, 55, 0.28);
}}

.ci-kpi-card {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 16px;
  padding: 0.85rem 1rem;
  box-shadow: var(--ci-shadow-card);
  margin-bottom: 0.5rem;
  height: 100%;
  min-width: 0;
  max-width: 100%;
}}

.ci-kpi-label {{
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ci-secondary);
  margin-bottom: 0.3rem;
}}

.ci-kpi-value {{
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--ci-ink);
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
  margin-bottom: 0.25rem;
  overflow-wrap: anywhere;
}}

.ci-kpi-caption {{
  font-size: 0.78rem;
  color: var(--ci-secondary);
  line-height: 1.38;
}}

.ci-notice {{
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  border-radius: 14px;
  padding: 0.75rem 0.95rem;
  margin: 0.45rem 0 0.65rem 0;
  border: 1px solid var(--ci-border);
  background: var(--ci-pill-neutral-bg);
  color: var(--ci-ink);
  max-width: 100%;
}}

.ci-notice-content {{
  min-width: 0;
  flex: 1 1 auto;
}}

.ci-notice-amber {{
  background: var(--ci-amber-bg);
  color: var(--ci-amber-text);
  border-color: rgba(214, 160, 82, 0.55);
}}

.ci-notice-mint {{
  background: var(--ci-mint-bg);
  color: var(--ci-mint-text);
  border-color: rgba(51, 118, 83, 0.25);
}}

.ci-notice-danger {{
  background: var(--ci-danger-bg);
  color: var(--ci-danger-text);
  border-color: rgba(166, 52, 55, 0.28);
}}

.ci-notice-neutral {{
  background: var(--ci-pill-neutral-bg);
  color: var(--ci-secondary);
  border-color: var(--ci-border);
}}

.ci-notice-teal {{
  background: var(--ci-nav-active-bg);
  color: var(--ci-primary-dark);
  border-color: rgba(67, 101, 184, 0.28);
}}

.ci-notice-dot {{
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 0.36rem;
  flex-shrink: 0;
  background: var(--ci-secondary);
}}

.ci-notice-amber .ci-notice-dot {{ background: var(--ci-amber-text); }}
.ci-notice-mint .ci-notice-dot {{ background: var(--ci-mint-text); }}
.ci-notice-danger .ci-notice-dot {{ background: var(--ci-danger-text); }}
.ci-notice-neutral .ci-notice-dot {{ background: var(--ci-secondary); }}
.ci-notice-teal .ci-notice-dot {{ background: var(--ci-primary); }}

.ci-notice-title {{
  font-size: 0.85rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--ci-ink);
  margin-bottom: 0.12rem;
}}

.ci-notice-amber .ci-notice-title {{ color: var(--ci-amber-text); }}
.ci-notice-mint .ci-notice-title {{ color: var(--ci-mint-text); }}
.ci-notice-danger .ci-notice-title {{ color: var(--ci-danger-text); }}
.ci-notice-neutral .ci-notice-title {{ color: var(--ci-secondary); }}
.ci-notice-teal .ci-notice-title {{ color: var(--ci-primary-dark); }}

.ci-notice-body {{
  font-size: 0.83rem;
  line-height: 1.45;
  color: var(--ci-ink);
  overflow-wrap: anywhere;
}}

/* Probability Bars */
.ci-prob-card {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 16px;
  padding: 0.95rem 1.1rem;
  box-shadow: var(--ci-shadow-card);
  margin: 0.45rem 0 0.7rem 0;
  max-width: 100%;
  min-width: 0;
}}

.ci-prob-subtitle {{
  font-size: 0.82rem;
  color: var(--ci-secondary);
  margin: 0 0 0.7rem 0;
  line-height: 1.4;
}}

.ci-prob-list {{
  display: flex;
  flex-direction: column;
  gap: 0.58rem;
}}

.ci-prob-row {{
  display: grid;
  grid-template-columns: minmax(110px, 1.2fr) minmax(80px, 2fr) auto;
  align-items: center;
  gap: 0.65rem;
}}

.ci-prob-label {{
  font-size: 0.82rem;
  color: var(--ci-secondary);
  overflow-wrap: anywhere;
}}

.ci-prob-label-top {{
  color: var(--ci-ink);
  font-weight: 600;
}}

.ci-prob-track {{
  width: 100%;
  height: 9px;
  border-radius: 999px;
  background: var(--ci-bar-track);
  overflow: hidden;
}}

.ci-prob-fill {{
  height: 100%;
  border-radius: 999px;
  background: var(--ci-primary);
  transition: width 180ms ease;
}}

.ci-prob-fill-teal {{ background-color: var(--ci-primary); }}
.ci-prob-fill-teal-muted {{ background-color: rgba(67, 101, 184, 0.36); }}
.ci-prob-fill-amber {{ background-color: var(--ci-amber-accent); }}
.ci-prob-fill-amber-muted {{ background-color: rgba(214, 160, 82, 0.45); }}
.ci-prob-fill-neutral {{ background-color: #6E7891; }}
.ci-prob-fill-neutral-muted {{ background-color: rgba(110, 120, 145, 0.40); }}

.ci-prob-value,
.ci-prob-val {{
  font-size: 0.81rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
  color: var(--ci-secondary);
}}

.ci-prob-value-top {{
  font-weight: 700;
  color: var(--ci-primary-dark);
}}

.ci-prob-value-amber {{
  font-weight: 700;
  color: var(--ci-amber-text);
}}

/* Policy row */
.ci-policy-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.55rem 0.9rem;
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 14px;
  padding: 0.8rem 1rem;
  margin-bottom: 0.5rem;
  max-width: 100%;
}}

.ci-policy-copy {{
  min-width: 0;
  flex: 1 1 200px;
}}

.ci-policy-title {{
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--ci-ink);
  margin-bottom: 0.14rem;
  overflow-wrap: anywhere;
}}

.ci-policy-subtitle {{
  font-size: 0.81rem;
  color: var(--ci-secondary);
  line-height: 1.4;
  overflow-wrap: anywhere;
}}

/* Step Card */
.ci-step-card {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 18px;
  padding: 1.15rem 1.2rem;
  box-shadow: var(--ci-shadow-card);
  margin: 0.5rem 0 0.8rem 0;
  max-width: 100%;
  min-width: 0;
}}

.ci-step-card-title {{
  margin: 0 0 0.22rem 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--ci-ink);
  line-height: 1.3;
}}

.ci-step-card-subtitle {{
  margin: 0 0 0.9rem 0;
  font-size: 0.86rem;
  color: var(--ci-secondary);
  line-height: 1.45;
}}

.ci-step-list {{
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  margin-bottom: 0.95rem;
}}

.ci-step-item {{
  display: flex;
  align-items: flex-start;
  gap: 0.72rem;
  padding: 0.62rem 0.78rem;
  border-radius: 12px;
  background: var(--ci-canvas);
  border: 1px solid var(--ci-border);
  min-width: 0;
}}

.ci-step-index {{
  width: 24px;
  height: 24px;
  border-radius: 999px;
  background: var(--ci-nav-active-bg);
  border: 1px solid rgba(67, 101, 184, 0.25);
  color: var(--ci-primary-dark);
  font-size: 0.75rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 0.08rem;
}}

.ci-step-title {{
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--ci-ink);
  margin-bottom: 0.14rem;
}}

.ci-step-body {{
  font-size: 0.82rem;
  color: var(--ci-secondary);
  line-height: 1.42;
  margin: 0;
}}

/* Product Journey Stepper */
.ci-journey {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 16px;
  box-shadow: var(--ci-shadow-card);
  padding: 0.82rem 0.95rem;
  margin: 0.45rem 0 0.8rem 0;
  max-width: 100%;
  overflow-x: auto;
}}

.ci-journey-label {{
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ci-secondary);
  margin-bottom: 0.55rem;
}}

.ci-journey-track {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.36rem;
}}

.ci-journey-step {{
  display: inline-flex;
  align-items: center;
  gap: 0.36rem;
  padding: 0.32rem 0.62rem;
  border-radius: 999px;
  background: var(--ci-pill-neutral-bg);
  border: 1px solid var(--ci-border);
  color: var(--ci-secondary);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.2;
  max-width: 100%;
}}

.ci-journey-step-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--ci-surface);
  color: var(--ci-secondary);
  font-size: 0.68rem;
  font-weight: 700;
  flex-shrink: 0;
}}

.ci-journey-step-active {{
  background: var(--ci-nav-active-bg);
  border-color: rgba(67, 101, 184, 0.38);
  color: var(--ci-primary-dark);
}}

.ci-journey-step-active .ci-journey-step-num {{
  background: var(--ci-primary);
  color: #FFFFFF;
}}

.ci-journey-step-opt {{
  border-style: dashed;
}}

.ci-journey-arrow {{
  color: var(--ci-muted);
  font-size: 0.8rem;
  user-select: none;
}}

/* Confidence vs Reliability comparison card */
.ci-compare-card {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 18px;
  padding: 1.1rem 1.15rem;
  box-shadow: var(--ci-shadow-card);
  margin: 0.55rem 0 0.85rem 0;
  max-width: 100%;
  min-width: 0;
}}

.ci-compare-header {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.8rem;
}}

.ci-compare-title {{
  margin: 0;
  font-size: 1.12rem;
  font-weight: 700;
  color: var(--ci-ink);
  line-height: 1.3;
}}

.ci-compare-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.78rem;
  margin-bottom: 0.85rem;
}}

.ci-compare-col {{
  border: 1px solid var(--ci-border);
  border-radius: 14px;
  padding: 0.85rem 0.95rem;
  background: var(--ci-canvas);
  min-width: 0;
}}

.ci-compare-col-governed {{
  background: var(--ci-surface);
  border-color: rgba(67, 101, 184, 0.35);
}}

.ci-compare-col-title {{
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--ci-ink);
  margin: 0 0 0.25rem 0;
  line-height: 1.32;
}}

.ci-compare-col-sub {{
  font-size: 0.75rem;
  color: var(--ci-secondary);
  margin: 0 0 0.6rem 0;
  line-height: 1.38;
}}

.ci-compare-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.25rem 0.65rem;
  padding: 0.48rem 0;
  border-top: 1px solid var(--ci-border);
  font-size: 0.8125rem;
}}

.ci-compare-row-label {{
  color: var(--ci-secondary);
  min-width: 0;
}}

.ci-compare-row-val {{
  color: var(--ci-ink);
  font-weight: 600;
  text-align: right;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
  max-width: 100%;
}}

/* Readiness indicators grid */
.ci-readiness-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.68rem;
  margin: 0.5rem 0 0.85rem 0;
  max-width: 100%;
}}

.ci-readiness-card {{
  background: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: 14px;
  box-shadow: var(--ci-shadow-card);
  padding: 0.82rem 0.92rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  min-width: 0;
}}

.ci-readiness-header {{
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.4rem 0.5rem;
}}

.ci-readiness-title {{
  font-size: 0.87rem;
  font-weight: 600;
  color: var(--ci-ink);
  line-height: 1.3;
  min-width: 0;
}}

.ci-readiness-detail {{
  font-size: 0.8rem;
  color: var(--ci-secondary);
  line-height: 1.4;
  margin: 0;
  overflow-wrap: anywhere;
}}

/* Tabs inside Advanced workspace (clean pill bar with safe horizontal scrolling) */
[data-testid="stTabs"] [role="tablist"],
[data-baseweb="tab-list"] {{
  gap: 0.25rem !important;
  flex-wrap: nowrap !important;
  overflow-x: auto !important;
  overflow-y: hidden !important;
  max-width: 100% !important;
  scrollbar-width: thin;
  -webkit-overflow-scrolling: touch;
  padding: 0.2rem 0.1rem 0.35rem 0.1rem !important;
}}

[data-testid="stTabs"] [role="tab"],
[data-baseweb="tab"] {{
  min-height: 44px !important;
  border-radius: 10px !important;
  font-size: 0.86rem !important;
  font-weight: 600 !important;
  white-space: nowrap !important;
  flex-shrink: 0 !important;
}}

/* Responsive breakpoints */
@media (max-width: 1280px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-top: 1.85rem !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
  }}
  .ci-cp30-greeting {{
    font-size: 2.05rem;
  }}
}}

@media (max-width: 1024px) {{
  .ci-cp30-greeting {{
    font-size: 1.9rem;
  }}
}}

@media (max-width: 960px) {{
  /* Wrap horizontal button & card rows smoothly at 862x715 with sidebar open */
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] {{
    flex-wrap: wrap !important;
    gap: 0.65rem !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
    flex: 1 1 260px !important;
    min-width: min(100%, 240px) !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
    flex: 1 1 auto !important;
    min-width: max-content !important;
    width: auto !important;
  }}
  .ci-compare-grid {{
    grid-template-columns: 1fr;
  }}
}}

@media (max-width: 768px) {{
  [data-testid="stSidebar"] {{
    max-width: min(86vw, 300px) !important;
  }}
  [data-testid="stSidebar"] > div:first-child {{
    margin: 0.35rem;
    border-radius: 18px;
    height: calc(100vh - 0.7rem) !important;
    max-height: calc(100vh - 0.7rem) !important;
  }}
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-top: 3.1rem !important;
    padding-left: 0.875rem !important;
    padding-right: 0.875rem !important;
    padding-bottom: 1.75rem !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] {{
    flex-direction: column !important;
    gap: 0.6rem !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
    width: 100% !important;
    flex: 1 1 100% !important;
    min-width: 0 !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {{
    flex-direction: row !important;
    flex-wrap: wrap !important;
    gap: 0.4rem !important;
  }}
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {{
    flex: 1 1 auto !important;
    min-width: max-content !important;
    width: auto !important;
  }}
  .ci-cp30-greeting {{
    font-size: 1.65rem;
  }}
  .ci-cp30-tagline {{
    font-size: 1.05rem;
  }}
  .ci-cp30-sub {{
    font-size: 0.88rem;
  }}
  .ci-cp30-result-grid,
  .ci-cp30-how-strip,
  .ci-compare-grid {{
    grid-template-columns: 1fr;
  }}
  .ci-policy-row {{
    flex-direction: column;
    align-items: flex-start;
  }}
  .ci-prob-row {{
    grid-template-columns: 1fr auto;
    gap: 0.35rem 0.6rem;
  }}
  .ci-prob-track {{
    grid-column: 1 / -1;
    order: 3;
  }}
  .ci-page-title {{
    font-size: 1.35rem;
  }}
}}

@media (max-width: 480px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-left: 0.65rem !important;
    padding-right: 0.65rem !important;
  }}
  .ci-cp30-greeting {{
    font-size: 1.5rem;
  }}
  .ci-cp30-tagline {{
    font-size: 0.98rem;
  }}
  .ci-pill {{
    font-size: 0.72rem;
    padding: 0.2rem 0.55rem;
  }}
  .ci-compare-card,
  .ci-step-card,
  .ci-prob-card {{
    padding: 0.85rem;
  }}
  .ci-compare-row {{
    flex-direction: column;
    align-items: flex-start;
    gap: 0.18rem;
  }}
  .ci-compare-row-val {{
    text-align: left;
  }}
  .ci-readiness-grid {{
    grid-template-columns: 1fr;
  }}
  .ci-kpi-value {{
    font-size: 1.25rem;
  }}
}}

/* Accessibility: honor prefers-reduced-motion */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    scroll-behavior: auto !important;
  }}
  .ci-orb-anim-idle,
  .ci-orb-anim-listening,
  .ci-orb-anim-processing {{
    animation: none !important;
  }}
}}
</style>"""


def inject_theme() -> None:
    """Inject the CP30 offline-first light CSS stylesheet into Streamlit."""
    st.markdown(build_theme_css(), unsafe_allow_html=True)
