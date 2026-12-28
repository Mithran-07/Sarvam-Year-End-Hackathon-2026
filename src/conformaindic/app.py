"""ConformaIndic — Clarity in every language (CP30).

Apple Intelligence-inspired light theme × hybrid conversational workspace.
Zero live API calls are executed by this interface. Primary views stay plain-language
and uncluttered; all 8 preserved technical, scientific, and readiness views live
inside the secondary Advanced workspace.
"""

from __future__ import annotations

import streamlit as st

from conformaindic.data.cached_pilot_view import load_cached_pilot_view
from conformaindic.data.taxonomy import TAXONOMY_ID_SCENARIOS_18
from conformaindic.ui.advanced_workspace import render_advanced_workspace
from conformaindic.ui.components import render_sidebar_brand, render_sidebar_mode_card
from conformaindic.ui.session_state import (
    PRIMARY_NAV_ITEMS,
    init_cp30_state,
    reset_active_request,
)
from conformaindic.ui.theme import inject_theme
from conformaindic.ui.workspace_home import (
    render_how_it_works_page,
    render_primary_flow,
    render_recent_requests_page,
)


def _cb_nav(route: str) -> None:
    if route == "New request":
        reset_active_request(clear_composer=True, navigate_home=True)
        st.session_state["cp30_nav"] = "Home"
    elif route == "Home":
        if st.session_state.get("cp30_ui_state") in ("INPUT", "UNAVAILABLE", "ERROR"):
            reset_active_request(clear_composer=True, navigate_home=True)
        st.session_state["cp30_nav"] = "Home"
    elif route in PRIMARY_NAV_ITEMS:
        st.session_state["cp30_nav"] = route


def _render_floating_sidebar(active_route: str) -> None:
    """Render the minimal CP30 floating frosted-glass sidebar (5 primary items)."""
    with st.sidebar:
        render_sidebar_brand()
        st.button(
            "+ New request",
            key="cp30_sidebar_new_request",
            type="primary",
            use_container_width=True,
            on_click=_cb_nav,
            args=("New request",),
        )
        st.markdown('<div class="ci-sidebar-section-label">Menu</div>', unsafe_allow_html=True)
        nav_keys = {
            "Home": "nav_home",
            "New request": "nav_new_request",
            "Recent requests": "nav_recent",
            "How it works": "nav_how_it_works",
            "Advanced workspace": "nav_advanced",
        }
        for item in PRIMARY_NAV_ITEMS:
            if item == "New request":
                continue
            is_active = active_route == item
            st.button(
                item,
                key=nav_keys[item],
                type="primary" if is_active else "secondary",
                use_container_width=True,
                on_click=_cb_nav,
                args=(item,),
            )

        st.divider()
        render_sidebar_mode_card()


def main() -> None:
    st.set_page_config(
        page_title="ConformaIndic — Clarity in every language",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_theme()
    init_cp30_state()

    if st.session_state.get("cp30_nav") not in PRIMARY_NAV_ITEMS:
        st.session_state["cp30_nav"] = "Home"
    active_route = str(st.session_state["cp30_nav"])

    taxonomy_id = str(st.session_state.get("cp30_taxonomy_id") or TAXONOMY_ID_SCENARIOS_18)

    _render_floating_sidebar(active_route)

    if active_route == "Recent requests":
        render_recent_requests_page()
    elif active_route == "How it works":
        render_how_it_works_page()
    elif active_route == "Advanced workspace":
        render_advanced_workspace(taxonomy_id)
    else:
        render_primary_flow(taxonomy_id)


if __name__ == "__main__":
    main()
