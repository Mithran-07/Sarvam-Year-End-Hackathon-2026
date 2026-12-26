"""ConformaIndic CP18 design tokens, navigation model, and local-first CSS theme.

All styling is strictly offline and local-first: zero Google Fonts CDN imports,
zero ``@import`` statements, zero external URLs, and zero temporary asset links.
Tokens mirror the Figma reference file ``kIIQmzEUWju0AhETA3mZ62`` (page ``0:1``).
"""

from __future__ import annotations

from typing import Any

import streamlit as st

FIGMA_FILE_KEY = "kIIQmzEUWju0AhETA3mZ62"
FIGMA_PAGE_ID = "0:1"

FONT_STACK = (
    "'DM Sans', 'Noto Sans', 'Noto Sans Kannada', 'Noto Sans Tamil', "
    "'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Malayalam', "
    "'Noto Sans Bengali', 'Noto Sans Gujarati', 'Noto Sans Gurmukhi', "
    "'Noto Sans Oriya', 'Kannada Sangam MN', 'Tamil Sangam MN', "
    "'Kohinoor Devanagari', 'Kohinoor Telugu', 'Malayalam Sangam MN', "
    "'Bangla Sangam MN', 'Gujarati Sangam MN', 'Gurmukhi MN', "
    "'Oriya Sangam MN', -apple-system, BlinkMacSystemFont, 'Segoe UI', "
    "system-ui, sans-serif"
)

COLORS: dict[str, str] = {
    "canvas": "#F4F6F4",
    "surface": "#FFFFFF",
    "pill_neutral_bg": "#EDF1F0",
    "bar_track": "#E8EEEB",
    "primary": "#087C6D",
    "primary_dark": "#075D52",
    "mint_bg": "#E7F5EF",
    "ink": "#172D2B",
    "secondary": "#586D6A",
    "muted": "#526663",
    "border": "#DCE5E1",
    "amber_bg": "#FFF5DF",
    "amber_text": "#905B12",
    "danger_bg": "#FCEEEE",
    "danger_text": "#A63E3D",
}

RADIUS: dict[str, str] = {
    "card": "14px",
    "card_lg": "16px",
    "button": "9px",
    "nav": "8px",
    "segmented_well": "10px",
    "pill": "20px",
}

SHADOWS: dict[str, str] = {
    "card": "0 1px 2px rgba(23, 45, 43, 0.04)",
    "tab_active": "0 1px 2px rgba(23, 45, 43, 0.08)",
}

# Exact 8 tabs preserving Streamlit AppTest contract (len(at.tabs) == 8).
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

# Maps Figma's 4 sidebar navigation items to:
# (label, default_tab_label, member_tabs, breadcrumb, page_title, page_subtitle)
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
    """Return active workspace metadata dictionary for the given tab label."""
    normalized = (tab_label or "").strip()
    for (
        label,
        default_tab_label,
        member_tabs,
        breadcrumb,
        page_title,
        page_subtitle,
    ) in WORKSPACE_GROUPS:
        if normalized in member_tabs or normalized == label:
            return {
                "label": label,
                "default_tab_label": default_tab_label,
                "member_tabs": member_tabs,
                "breadcrumb": breadcrumb,
                "page_title": page_title,
                "page_subtitle": page_subtitle,
            }
    label, default_tab_label, member_tabs, breadcrumb, page_title, page_subtitle = (
        WORKSPACE_GROUPS[0]
    )
    return {
        "label": label,
        "default_tab_label": default_tab_label,
        "member_tabs": member_tabs,
        "breadcrumb": breadcrumb,
        "page_title": page_title,
        "page_subtitle": page_subtitle,
    }


def build_theme_css() -> str:
    """Build the complete local-first CP18 CSS stylesheet as a ``<style>`` block."""
    return f"""<style>
:root {{
  --ci-canvas: {COLORS["canvas"]};
  --ci-surface: {COLORS["surface"]};
  --ci-pill-neutral-bg: {COLORS["pill_neutral_bg"]};
  --ci-bar-track: {COLORS["bar_track"]};
  --ci-primary: {COLORS["primary"]};
  --ci-primary-dark: {COLORS["primary_dark"]};
  --ci-mint-bg: {COLORS["mint_bg"]};
  --ci-ink: {COLORS["ink"]};
  --ci-secondary: {COLORS["secondary"]};
  --ci-muted: {COLORS["muted"]};
  --ci-border: {COLORS["border"]};
  --ci-amber-bg: {COLORS["amber_bg"]};
  --ci-amber-text: {COLORS["amber_text"]};
  --ci-danger-bg: {COLORS["danger_bg"]};
  --ci-danger-text: {COLORS["danger_text"]};
  --ci-font: {FONT_STACK};
  --ci-radius-card: {RADIUS["card"]};
  --ci-radius-card-lg: {RADIUS["card_lg"]};
  --ci-radius-btn: {RADIUS["button"]};
  --ci-radius-nav: {RADIUS["nav"]};
  --ci-radius-well: {RADIUS["segmented_well"]};
  --ci-radius-pill: {RADIUS["pill"]};
  --ci-shadow-card: {SHADOWS["card"]};
  --ci-shadow-tab: {SHADOWS["tab_active"]};
  --ci-transition: 150ms ease;
}}

/* Hide heading anchor chain icon to keep card titles crisp like Figma */
[data-testid="stHeaderActionElements"],
.ci-topbar a,
h1 a, h2 a, h3 a {{
  display: none !important;
}}

/* Base reset & offline-first typography — preserve Streamlit's bundled MaterialSymbols-Rounded icon font */
html, body, [data-testid="stAppViewContainer"], .stApp {{
  background-color: var(--ci-canvas) !important;
  color: var(--ci-ink) !important;
  font-family: var(--ci-font) !important;
  box-sizing: border-box;
  overflow-x: hidden;
}}

*, *::before, *::after {{
  box-sizing: border-box;
}}

/* Apply DM Sans / Indic stack ONLY to text elements, NEVER overriding Streamlit icon ligature spans */
[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] td,
[data-testid="stAppViewContainer"] th,
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3,
[data-testid="stAppViewContainer"] h4,
[data-testid="stAppViewContainer"] label,
[data-testid="stAppViewContainer"] input,
[data-testid="stAppViewContainer"] textarea,
[data-testid="stAppViewContainer"] select,
[data-testid="stAppViewContainer"] button,
[data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] {{
  font-family: var(--ci-font);
}}

[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] td,
[data-testid="stAppViewContainer"] th {{
  overflow-wrap: anywhere;
}}

/* Explicitly restore Streamlit's bundled Material Symbols font for all icon spans */
[data-testid="stIconMaterial"],
span[data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] span,
[data-testid="stExpandSidebarButton"] span,
[data-testid="stExpanderToggleIcon"] {{
  font-family: "Material Symbols Rounded" !important;
  font-weight: normal !important;
  font-style: normal !important;
  letter-spacing: normal !important;
  text-transform: none !important;
  white-space: nowrap !important;
  word-wrap: normal !important;
  direction: ltr !important;
  font-feature-settings: "liga" 1 !important;
  -webkit-font-feature-settings: "liga" 1 !important;
  -webkit-font-smoothing: antialiased !important;
}}

/* Avoid mid-word wrapping inside Streamlit button labels */
[data-testid="baseButton-primary"] p,
[data-testid="stBaseButton-primary"] p,
[data-testid="baseButton-secondary"] p,
[data-testid="stBaseButton-secondary"] p,
[data-testid="baseButton-primary"] div,
[data-testid="stBaseButton-primary"] div,
[data-testid="baseButton-secondary"] div,
[data-testid="stBaseButton-secondary"] div {{
  white-space: nowrap !important;
  overflow-wrap: normal !important;
  word-break: normal !important;
  margin: 0 !important;
}}

/* Keep nested button rows (Text / Speech / Document / Translate) crisp with zero mid-word wrap */
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {{
  display: flex !important;
  flex-wrap: wrap !important;
  gap: 0.35rem !important;
}}
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
  flex: 1 1 auto !important;
  min-width: max-content !important;
  width: auto !important;
}}

/* Clean header & remove Streamlit rainbow decoration */
[data-testid="stDecoration"] {{
  display: none !important;
}}

[data-testid="stHeader"] {{
  background-color: var(--ci-canvas) !important;
  border-bottom: 1px solid var(--ci-border) !important;
  height: 3.25rem !important;
}}

[data-testid="stMainBlockContainer"],
.main .block-container,
section.stMain > div.block-container,
[data-testid="stAppViewContainer"] section.stMain [data-testid="stMainBlockContainer"] {{
  padding-top: 4.75rem !important;
  padding-bottom: 2.5rem !important;
  max-width: 1280px !important;
  overflow-wrap: anywhere;
}}

.ci-topbar {{
  margin-top: 0.25rem !important;
}}

/* Sidebar shell */
[data-testid="stSidebar"] {{
  background-color: var(--ci-surface) !important;
  border-right: 1px solid var(--ci-border) !important;
}}

[data-testid="stSidebarContent"] {{
  padding: 1.25rem 1rem 1.5rem 1rem !important;
}}

@media (min-width: 769px) {{
  [data-testid="stSidebar"][aria-expanded="true"] {{
    min-width: 248px !important;
    max-width: 248px !important;
    width: 248px !important;
  }}
}}

/* Compact mode switcher handled above with min-width: max-content */

/* Focus accessibility */
button:focus-visible,
a:focus-visible,
input:focus-visible,
textarea:focus-visible,
select:focus-visible,
[role="tab"]:focus-visible,
[data-baseweb="select"] *:focus-visible,
summary:focus-visible {{
  outline: 2px solid var(--ci-primary) !important;
  outline-offset: 2px !important;
}}

/* Segmented pill bar for st.tabs */
[data-baseweb="tab-list"] {{
  background-color: var(--ci-pill-neutral-bg) !important;
  padding: 4px !important;
  border-radius: var(--ci-radius-well) !important;
  border: 1px solid var(--ci-border) !important;
  gap: 4px !important;
  overflow-x: auto !important;
  overflow-y: hidden !important;
  flex-wrap: nowrap !important;
  scrollbar-width: thin;
  margin-bottom: 1rem !important;
}}

[data-baseweb="tab-list"]::-webkit-scrollbar {{
  height: 4px;
}}

[data-baseweb="tab-list"]::-webkit-scrollbar-thumb {{
  background-color: var(--ci-border);
  border-radius: 999px;
}}

[data-baseweb="tab-highlight"],
[data-baseweb="tab-border"] {{
  display: none !important;
  height: 0 !important;
  background: transparent !important;
}}

[data-baseweb="tab"] {{
  background-color: transparent !important;
  color: var(--ci-secondary) !important;
  border-radius: var(--ci-radius-nav) !important;
  border: 1px solid transparent !important;
  padding: 0.45rem 0.85rem !important;
  min-height: 44px !important;
  white-space: nowrap !important;
  flex-shrink: 0 !important;
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  transition: background-color var(--ci-transition), color var(--ci-transition),
              box-shadow var(--ci-transition), border-color var(--ci-transition) !important;
}}

[data-baseweb="tab"]:hover {{
  color: var(--ci-ink) !important;
  background-color: rgba(255, 255, 255, 0.65) !important;
}}

[data-baseweb="tab"][aria-selected="true"] {{
  background-color: var(--ci-surface) !important;
  color: var(--ci-primary-dark) !important;
  border-color: var(--ci-border) !important;
  font-weight: 600 !important;
  box-shadow: var(--ci-shadow-tab) !important;
}}

[data-baseweb="tab"] p {{
  margin: 0 !important;
  font-size: 0.875rem !important;
  line-height: 1.25 !important;
  color: inherit !important;
}}

/* Buttons */
[data-testid="baseButton-primary"],
[data-testid="stBaseButton-primary"] {{
  background-color: var(--ci-primary) !important;
  border: 1px solid var(--ci-primary) !important;
  color: #FFFFFF !important;
  border-radius: var(--ci-radius-btn) !important;
  min-height: 44px !important;
  font-weight: 600 !important;
  font-size: 0.875rem !important;
  padding: 0.5rem 1rem !important;
  transition: background-color var(--ci-transition), border-color var(--ci-transition),
              box-shadow var(--ci-transition) !important;
}}

[data-testid="baseButton-primary"]:hover,
[data-testid="stBaseButton-primary"]:hover {{
  background-color: var(--ci-primary-dark) !important;
  border-color: var(--ci-primary-dark) !important;
  color: #FFFFFF !important;
}}

[data-testid="baseButton-secondary"],
[data-testid="stBaseButton-secondary"],
[data-testid="stDownloadButton"] button {{
  background-color: var(--ci-surface) !important;
  border: 1px solid var(--ci-border) !important;
  color: var(--ci-ink) !important;
  border-radius: var(--ci-radius-btn) !important;
  min-height: 44px !important;
  font-weight: 500 !important;
  font-size: 0.875rem !important;
  padding: 0.5rem 0.95rem !important;
  transition: background-color var(--ci-transition), border-color var(--ci-transition),
              color var(--ci-transition) !important;
}}

[data-testid="baseButton-secondary"]:hover,
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stDownloadButton"] button:hover {{
  background-color: var(--ci-canvas) !important;
  border-color: var(--ci-muted) !important;
  color: var(--ci-ink) !important;
}}

/* Fix Streamlit 1.58 sidebar button alignment and icon font isolation */
[data-testid="stSidebar"] [data-testid="stIconMaterial"],
[data-testid="stHeader"] [data-testid="stIconMaterial"] {{
  font-family: "Material Symbols Rounded", "Material Symbols Outlined", sans-serif !important;
  font-size: 20px !important;
}}

/* Override button horizontal padding slightly for compact multi-button rows */
[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] button {{
  padding-left: 0.65rem !important;
  padding-right: 0.65rem !important;
}}

/* Override mobile/tablet top padding so content always clears fixed Streamlit header */
@media (max-width: 1280px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-top: 4.75rem !important;
  }}
}}
@media (max-width: 768px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-top: 4.75rem !important;
  }}
}}
div.ci-nav-active button,
div.ci-nav-active a,
[data-testid="stElementContainer"]:has(.ci-nav-active) + [data-testid="stElementContainer"] button {{
  background-color: var(--ci-mint-bg) !important;
  border: 1px solid transparent !important;
  color: var(--ci-primary-dark) !important;
  border-radius: var(--ci-radius-nav) !important;
  min-height: 44px !important;
  font-size: 0.875rem !important;
  font-weight: 600 !important;
  justify-content: flex-start !important;
  text-align: left !important;
  box-shadow: none !important;
  width: 100% !important;
}}

div.ci-nav-active button p,
[data-testid="stElementContainer"]:has(.ci-nav-active) + [data-testid="stElementContainer"] button p {{
  color: var(--ci-primary-dark) !important;
  font-weight: 600 !important;
  text-align: left !important;
}}

div.ci-nav-default button,
div.ci-nav-default a,
[data-testid="stElementContainer"]:has(.ci-nav-default) + [data-testid="stElementContainer"] button {{
  background-color: transparent !important;
  border: 1px solid transparent !important;
  color: var(--ci-secondary) !important;
  border-radius: var(--ci-radius-nav) !important;
  min-height: 44px !important;
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  justify-content: flex-start !important;
  text-align: left !important;
  box-shadow: none !important;
  width: 100% !important;
}}

div.ci-nav-default button:hover,
[data-testid="stElementContainer"]:has(.ci-nav-default) + [data-testid="stElementContainer"] button:hover {{
  background-color: var(--ci-canvas) !important;
  border-color: transparent !important;
  color: var(--ci-ink) !important;
}}

div.ci-nav-default button p,
[data-testid="stElementContainer"]:has(.ci-nav-default) + [data-testid="stElementContainer"] button p {{
  color: inherit !important;
  text-align: left !important;
}}

.ci-nav-active,
.ci-nav-default {{
  display: none;
  height: 0;
  margin: 0;
  padding: 0;
}}

/* Cards & bordered containers */
[data-testid="stVerticalBlockBorderWrapper"] {{
  background-color: var(--ci-surface) !important;
  border: 1px solid var(--ci-border) !important;
  border-radius: var(--ci-radius-card) !important;
  box-shadow: var(--ci-shadow-card) !important;
}}

.ci-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  box-shadow: var(--ci-shadow-card);
  padding: 1rem 1.25rem;
  margin-bottom: 0.75rem;
}}

/* Expanders */
[data-testid="stExpander"] {{
  background-color: var(--ci-surface) !important;
  border: 1px solid var(--ci-border) !important;
  border-radius: var(--ci-radius-card) !important;
  box-shadow: var(--ci-shadow-card) !important;
  overflow: hidden;
}}

[data-testid="stExpander"] summary {{
  color: var(--ci-ink) !important;
  font-weight: 600 !important;
  font-size: 0.9rem !important;
  min-height: 44px;
}}

/* Metrics */
[data-testid="stMetric"] {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  padding: 0.875rem 1rem;
  box-shadow: var(--ci-shadow-card);
}}

[data-testid="stMetricLabel"] {{
  color: var(--ci-muted) !important;
  font-size: 0.6875rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.08em !important;
  text-transform: uppercase !important;
}}

[data-testid="stMetricValue"] {{
  color: var(--ci-ink) !important;
  font-variant-numeric: tabular-nums !important;
}}

/* Form inputs & selects */
textarea,
input[type="text"],
input[type="number"],
[data-baseweb="textarea"],
[data-baseweb="input"],
[data-baseweb="select"] > div {{
  background-color: var(--ci-surface) !important;
  border-color: var(--ci-border) !important;
  color: var(--ci-ink) !important;
  border-radius: var(--ci-radius-btn) !important;
}}

[data-baseweb="textarea"]:focus-within,
[data-baseweb="input"]:focus-within,
[data-baseweb="select"] > div:focus-within {{
  border-color: var(--ci-primary) !important;
}}

/* Dataframes & tables */
[data-testid="stDataFrame"],
[data-testid="stTable"] {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  overflow: hidden;
  max-width: 100%;
}}

/* Topbar & Page header */
.ci-topbar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.75rem;
  margin-bottom: 1rem;
  border-bottom: 1px solid var(--ci-border);
  flex-wrap: wrap;
}}

.ci-topbar-right {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}}

.ci-breadcrumb {{
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--ci-secondary);
  letter-spacing: 0.01em;
}}

.ci-page-header {{
  margin-bottom: 1rem;
}}

.ci-page-title {{
  margin: 0 0 0.35rem 0;
  font-size: 2rem;
  line-height: 1.18;
  font-weight: 700;
  color: var(--ci-ink);
  letter-spacing: -0.02em;
}}

.ci-page-subtitle {{
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--ci-secondary);
  max-width: 68ch;
}}

/* Status pills */
.ci-badge-row {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin: 0.25rem 0 0.75rem 0;
}}

.ci-pill {{
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.25rem 0.6875rem;
  border-radius: var(--ci-radius-pill);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: 0.01em;
  border: 1px solid transparent;
  white-space: normal;
  max-width: 100%;
}}

.ci-pill-dot {{
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: currentColor;
  flex-shrink: 0;
}}

.ci-pill-mint {{
  background-color: var(--ci-mint-bg);
  color: var(--ci-primary-dark);
  border-color: rgba(8, 124, 109, 0.18);
}}

.ci-pill-amber {{
  background-color: var(--ci-amber-bg);
  color: var(--ci-amber-text);
  border-color: rgba(144, 91, 18, 0.18);
}}

.ci-pill-neutral {{
  background-color: var(--ci-pill-neutral-bg);
  color: var(--ci-secondary);
  border-color: var(--ci-border);
}}

.ci-pill-danger {{
  background-color: var(--ci-danger-bg);
  color: var(--ci-danger-text);
  border-color: rgba(166, 62, 61, 0.2);
}}

.ci-pill-teal {{
  background-color: var(--ci-primary);
  color: #FFFFFF;
  border-color: var(--ci-primary);
}}

/* KPI Card */
.ci-kpi-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  box-shadow: var(--ci-shadow-card);
  padding: 1rem 1.125rem;
  height: 100%;
  min-width: 0;
}}

.ci-kpi-label {{
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ci-muted);
  margin-bottom: 0.45rem;
}}

.ci-kpi-value {{
  font-size: 1.5rem;
  line-height: 1.2;
  font-weight: 700;
  color: var(--ci-ink);
  font-variant-numeric: tabular-nums;
  margin-bottom: 0.35rem;
  overflow-wrap: anywhere;
}}

.ci-kpi-caption {{
  font-size: 0.8125rem;
  line-height: 1.4;
  color: var(--ci-secondary);
}}

/* Notice Banner */
.ci-notice {{
  display: flex;
  align-items: flex-start;
  gap: 0.625rem;
  padding: 0.8125rem 1rem;
  border-radius: var(--ci-radius-card);
  border: 1px solid var(--ci-border);
  margin: 0.5rem 0 0.75rem 0;
}}

.ci-notice-dot {{
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 0.35rem;
  flex-shrink: 0;
  background-color: currentColor;
}}

.ci-notice-content {{
  min-width: 0;
}}

.ci-notice-title {{
  font-size: 0.8125rem;
  font-weight: 700;
  line-height: 1.35;
  margin-bottom: 0.15rem;
}}

.ci-notice-body {{
  font-size: 0.8125rem;
  line-height: 1.45;
  color: var(--ci-ink);
}}

.ci-notice-amber {{
  background-color: var(--ci-amber-bg);
  color: var(--ci-amber-text);
  border-color: rgba(144, 91, 18, 0.22);
}}

.ci-notice-mint {{
  background-color: var(--ci-mint-bg);
  color: var(--ci-primary-dark);
  border-color: rgba(8, 124, 109, 0.2);
}}

.ci-notice-danger {{
  background-color: var(--ci-danger-bg);
  color: var(--ci-danger-text);
  border-color: rgba(166, 62, 61, 0.22);
}}

.ci-notice-neutral {{
  background-color: var(--ci-pill-neutral-bg);
  color: var(--ci-secondary);
  border-color: var(--ci-border);
}}

.ci-notice-teal {{
  background-color: var(--ci-mint-bg);
  color: var(--ci-primary-dark);
  border-color: rgba(8, 124, 109, 0.32);
}}

/* Probability Bars */
.ci-prob-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  box-shadow: var(--ci-shadow-card);
  padding: 1rem 1.25rem;
  margin: 0.5rem 0 0.75rem 0;
}}

.ci-prob-subtitle {{
  font-size: 0.8125rem;
  color: var(--ci-secondary);
  margin: 0 0 0.75rem 0;
}}

.ci-prob-list {{
  display: flex;
  flex-direction: column;
  gap: 0.625rem;
}}

.ci-prob-row {{
  display: grid;
  grid-template-columns: minmax(120px, 1.2fr) minmax(90px, 2fr) auto;
  align-items: center;
  gap: 0.75rem;
}}

.ci-prob-label {{
  font-size: 0.8125rem;
  color: var(--ci-secondary);
  overflow-wrap: anywhere;
}}

.ci-prob-label-top {{
  color: var(--ci-ink);
  font-weight: 600;
}}

.ci-prob-track {{
  width: 100%;
  height: 10px;
  border-radius: 999px;
  background-color: var(--ci-bar-track);
  overflow: hidden;
}}

.ci-prob-fill {{
  height: 100%;
  border-radius: 999px;
  transition: width var(--ci-transition);
}}

.ci-prob-fill-teal {{
  background-color: var(--ci-primary);
}}

.ci-prob-fill-teal-muted {{
  background-color: rgba(8, 124, 109, 0.42);
}}

.ci-prob-fill-amber {{
  background-color: #B97719;
}}

.ci-prob-fill-amber-muted {{
  background-color: rgba(185, 119, 25, 0.42);
}}

.ci-prob-fill-neutral {{
  background-color: var(--ci-muted);
}}

.ci-prob-fill-neutral-muted {{
  background-color: rgba(82, 102, 99, 0.45);
}}

.ci-prob-value {{
  font-size: 0.8125rem;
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
  color: var(--ci-amber-text);
  font-weight: 700;
}}

/* Policy row */
.ci-policy-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  padding: 0.875rem 1.125rem;
  margin-bottom: 0.5rem;
}}

.ci-policy-copy {{
  min-width: 0;
}}

.ci-policy-title {{
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--ci-ink);
  margin-bottom: 0.15rem;
}}

.ci-policy-subtitle {{
  font-size: 0.8125rem;
  line-height: 1.4;
  color: var(--ci-secondary);
}}

/* Step Card */
.ci-step-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card-lg);
  box-shadow: var(--ci-shadow-card);
  padding: 1.25rem;
  margin: 0.5rem 0 0.875rem 0;
}}

.ci-step-card-title {{
  margin: 0 0 0.25rem 0;
  font-size: 1.1875rem;
  font-weight: 700;
  color: var(--ci-ink);
  line-height: 1.3;
}}

.ci-step-card-subtitle {{
  margin: 0 0 1rem 0;
  font-size: 0.875rem;
  color: var(--ci-secondary);
  line-height: 1.45;
}}

.ci-step-list {{
  display: flex;
  flex-direction: column;
  gap: 0.625rem;
  margin-bottom: 1rem;
}}

.ci-step-item {{
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.625rem 0.75rem;
  border-radius: 10px;
  background-color: var(--ci-canvas);
  border: 1px solid var(--ci-border);
}}

.ci-step-index {{
  width: 24px;
  height: 24px;
  border-radius: 999px;
  background-color: var(--ci-mint-bg);
  color: var(--ci-primary-dark);
  font-size: 0.75rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 0.1rem;
}}

.ci-step-title {{
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--ci-ink);
  margin-bottom: 0.1rem;
}}

.ci-step-body {{
  font-size: 0.8125rem;
  color: var(--ci-secondary);
  line-height: 1.4;
}}

/* Product Journey Stepper (CP18-F) */
.ci-journey {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  box-shadow: var(--ci-shadow-card);
  padding: 0.875rem 1rem;
  margin: 0.5rem 0 0.875rem 0;
}}

.ci-journey-label {{
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ci-muted);
  margin-bottom: 0.625rem;
}}

.ci-journey-track {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem;
}}

.ci-journey-step {{
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.35rem 0.65rem;
  border-radius: 999px;
  background-color: var(--ci-pill-neutral-bg);
  border: 1px solid var(--ci-border);
  color: var(--ci-secondary);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.2;
}}

.ci-journey-step-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background-color: var(--ci-surface);
  color: var(--ci-secondary);
  font-size: 0.6875rem;
  font-weight: 700;
}}

.ci-journey-step-active {{
  background-color: var(--ci-mint-bg);
  border-color: rgba(8, 124, 109, 0.35);
  color: var(--ci-primary-dark);
}}

.ci-journey-step-active .ci-journey-step-num {{
  background-color: var(--ci-primary);
  color: #FFFFFF;
}}

.ci-journey-step-opt {{
  border-style: dashed;
}}

.ci-journey-arrow {{
  color: var(--ci-muted);
  font-size: 0.8125rem;
  user-select: none;
}}

/* Confidence vs Reliability comparison card (CP18-C) */
.ci-compare-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card-lg);
  box-shadow: var(--ci-shadow-card);
  padding: 1.25rem;
  margin: 0.625rem 0 0.875rem 0;
}}

.ci-compare-header {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.875rem;
}}

.ci-compare-title {{
  margin: 0;
  font-size: 1.1875rem;
  font-weight: 700;
  color: var(--ci-ink);
}}

.ci-compare-grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.875rem;
  margin-bottom: 0.875rem;
}}

.ci-compare-col {{
  border: 1px solid var(--ci-border);
  border-radius: 12px;
  padding: 0.875rem 1rem;
  background-color: var(--ci-canvas);
}}

.ci-compare-col-governed {{
  background-color: var(--ci-surface);
  border-color: rgba(8, 124, 109, 0.35);
}}

.ci-compare-col-title {{
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--ci-ink);
  margin: 0 0 0.625rem 0;
}}

.ci-compare-col-sub {{
  font-size: 0.75rem;
  color: var(--ci-secondary);
  margin: -0.35rem 0 0.625rem 0;
}}

.ci-compare-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.625rem;
  padding: 0.45rem 0;
  border-top: 1px solid var(--ci-border);
  font-size: 0.8125rem;
}}

.ci-compare-row-label {{
  color: var(--ci-secondary);
}}

.ci-compare-row-val {{
  color: var(--ci-ink);
  font-weight: 600;
  text-align: right;
  font-variant-numeric: tabular-nums;
}}

/* Readiness indicators grid (CP18-E) */
.ci-readiness-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem;
  margin: 0.5rem 0 0.875rem 0;
}}

.ci-readiness-card {{
  background-color: var(--ci-surface);
  border: 1px solid var(--ci-border);
  border-radius: var(--ci-radius-card);
  box-shadow: var(--ci-shadow-card);
  padding: 0.875rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  min-width: 0;
}}

.ci-readiness-header {{
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
}}

.ci-readiness-title {{
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--ci-ink);
  line-height: 1.3;
}}

.ci-readiness-detail {{
  font-size: 0.8125rem;
  line-height: 1.4;
  color: var(--ci-secondary);
}}

/* Sidebar brand & mode card */
.ci-sidebar-brand {{
  padding: 0.25rem 0.25rem 0.875rem 0.25rem;
  margin-bottom: 0.75rem;
  border-bottom: 1px solid var(--ci-border);
}}

.ci-brand-wordmark {{
  font-size: 1.4375rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ci-primary-dark);
  line-height: 1.2;
  margin: 0 0 0.2rem 0;
}}

.ci-brand-tagline {{
  font-size: 0.75rem;
  color: var(--ci-secondary);
  line-height: 1.35;
  margin: 0;
}}

.ci-sidebar-section-label {{
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ci-muted);
  margin: 0.75rem 0.25rem 0.4rem 0.25rem;
}}

.ci-sidebar-mode-card {{
  margin-top: 1rem;
  padding: 0.8125rem 0.875rem;
  border-radius: 12px;
  background-color: var(--ci-mint-bg);
  border: 1px solid rgba(8, 124, 109, 0.2);
}}

.ci-sidebar-mode-title {{
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--ci-primary-dark);
  margin: 0 0 0.25rem 0;
}}

.ci-sidebar-mode-body {{
  font-size: 0.75rem;
  line-height: 1.4;
  color: var(--ci-ink);
  margin: 0;
}}

/* Responsive breakpoints */
@media (max-width: 1280px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
  }}
  .ci-page-title {{
    font-size: 1.75rem;
  }}
}}

@media (max-width: 768px) {{
  [data-testid="stMainBlockContainer"], .main .block-container {{
    padding-top: 4.75rem !important;
    padding-left: 0.875rem !important;
    padding-right: 0.875rem !important;
  }}
  [data-testid="stHorizontalBlock"] {{
    flex-direction: column !important;
    gap: 0.75rem !important;
  }}
  [data-testid="stHorizontalBlock"] > [data-testid="column"],
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
    width: 100% !important;
    flex: 1 1 100% !important;
    min-width: 0 !important;
  }}
  .ci-page-title {{
    font-size: 1.5rem;
  }}
  .ci-page-subtitle {{
    font-size: 0.9rem;
  }}
  .ci-compare-grid {{
    grid-template-columns: 1fr;
  }}
  .ci-policy-row {{
    flex-direction: column;
    align-items: flex-start;
  }}
  .ci-prob-row {{
    grid-template-columns: 1fr auto;
    gap: 0.35rem 0.625rem;
  }}
  .ci-prob-track {{
    grid-column: 1 / -1;
    order: 3;
  }}
  [data-baseweb="tab"] {{
    min-height: 44px !important;
    font-size: 0.875rem !important;
  }}
  [data-testid="stAppViewContainer"] p,
  .ci-step-body,
  .ci-policy-subtitle,
  .ci-notice-body,
  .ci-readiness-detail {{
    font-size: 0.875rem;
  }}
}}

@media (max-width: 480px) {{
  .ci-page-title {{
    font-size: 1.375rem;
  }}
  .ci-kpi-value {{
    font-size: 1.25rem;
  }}
  .ci-readiness-grid {{
    grid-template-columns: 1fr;
  }}
  .ci-journey-track {{
    gap: 0.3rem;
  }}
  .ci-step-card,
  .ci-compare-card,
  .ci-prob-card {{
    padding: 0.95rem;
  }}
}}

/* Reduced motion */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }}
}}
</style>"""


def inject_theme() -> None:
    """Inject the CP18 local-first CSS stylesheet into the active Streamlit app."""
    st.markdown(build_theme_css(), unsafe_allow_html=True)
