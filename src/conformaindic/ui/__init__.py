"""ConformaIndic CP18 UI design system and reusable Streamlit components.

Exports are loaded lazily via PEP 562 so pure-Python submodules such as
``conformaindic.ui.view_models`` can be imported by production API servers
without requiring Streamlit to be installed.
"""

from __future__ import annotations

import importlib
from typing import Any

_COMPONENT_EXPORTS = (
    "DEFAULT_JOURNEY_STAGES",
    "render_badge_row",
    "render_confidence_vs_reliability_card",
    "render_kpi_card",
    "render_notice_banner",
    "render_page_header",
    "render_policy_row",
    "render_probability_bars",
    "render_product_journey_stepper",
    "render_readiness_indicators",
    "render_sidebar_brand",
    "render_sidebar_mode_card",
    "render_status_pill",
    "render_step_card",
    "render_topbar",
    "status_pill_html",
)
_ORB_EXPORTS = (
    "DEFAULT_ORB_LABELS",
    "VALID_ORB_STATES",
    "build_ai_orb_html",
    "render_ai_orb",
)
_THEME_EXPORTS = (
    "COLORS",
    "FIGMA_FILE_KEY",
    "FIGMA_PAGE_ID",
    "FONT_STACK",
    "RADIUS",
    "SHADOWS",
    "TAB_LABELS",
    "WORKSPACE_GROUPS",
    "active_workspace_for_tab",
    "build_theme_css",
    "inject_theme",
)

_EXPORT_TO_MODULE: dict[str, str] = {
    **{name: "conformaindic.ui.components" for name in _COMPONENT_EXPORTS},
    **{name: "conformaindic.ui.orb" for name in _ORB_EXPORTS},
    **{name: "conformaindic.ui.theme" for name in _THEME_EXPORTS},
}

__all__ = list(_EXPORT_TO_MODULE.keys())


def __getattr__(name: str) -> Any:
    mod_name = _EXPORT_TO_MODULE.get(name)
    if mod_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = importlib.import_module(mod_name)
    value = getattr(mod, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(list(globals().keys()) + __all__)
