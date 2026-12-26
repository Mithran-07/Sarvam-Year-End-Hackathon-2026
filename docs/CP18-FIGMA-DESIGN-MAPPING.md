# CP18 Figma Design Mapping

Maps the Figma reference file `kIIQmzEUWju0AhETA3mZ62` (page `0:1`, overview
frame `2:505`, 9 screens, and 46 `ON_CLICK -> NAVIGATE_TO` prototype
interactions) to ConformaIndic's offline Streamlit architecture while preserving
the existing `len(at.tabs) == 8` contract.

> **Offline note:** This mapping is static documentation only. The Streamlit
> application never fetches Figma APIs, remote assets, or external URLs at
> runtime. Per-layer Figma trigger IDs remain in the source Figma file.

## 1. Navigation Architecture Alignment

Figma groups the interface into **4 left-sidebar workspace destinations**, while
Streamlit exposes **8 top-level `st.tabs` (`TAB_LABELS`)** so all existing
`AppTest` checks remain intact.

| Sidebar Workspace (`WORKSPACE_GROUPS`) | Default Tab | Member Tabs | Breadcrumb | Page Title |
| :--- | :--- | :--- | :--- | :--- |
| `Analyze` | `Text` | `Text`, `Speech`, `Document`, `Translate`, `Review + Dictate` | `Workspace  /  Reliability workbench` | `Reliability workbench` |
| `Language lab` | `Language lab` | `Language lab` | `Workspace  /  Multilingual intelligence lab` | `Multilingual intelligence lab` |
| `Evidence & policy` | `Evidence & policy` | `Evidence & policy` | `Workspace  /  Evidence & policy` | `Evidence & policy` |
| `Product readiness` | `Product readiness` | `Product readiness` | `Workspace  /  Product readiness` | `Product readiness` |

Helper function: `conformaindic.ui.active_workspace_for_tab(tab_label)` returns
the active workspace metadata dictionary (`label`, `default_tab_label`,
`member_tabs`, `breadcrumb`, `page_title`, `page_subtitle`).

## 2. Screen-by-Screen Mapping (Overview `2:505` + 9 Screens)

| Figma Node | Role in Reference Design | Streamlit Target Tab / View | Primary UI Primitives (`conformaindic.ui`) |
| :--- | :--- | :--- | :--- |
| `2:505` | Design overview & system frame | All views (shared shell + tokens) | `inject_theme()`, `render_sidebar_brand()`, `render_sidebar_mode_card()`, `render_topbar()` |
| `4:25` | Analyze — Text entry & initial workbench state | `Text` (tab 0) | `render_page_header()`, `render_product_journey_stepper()`, `render_badge_row()`, `render_notice_banner()` |
| `2:524` | Analyze — Text results with probability bars | `Text` (tab 0, post-analysis view) | `render_kpi_card()`, `render_probability_bars(bar_variant="teal")`, `render_confidence_vs_reliability_card()` |
| `4:158` | Analyze — Speech intake workflow | `Speech` (tab 1) | `render_step_card()`, `render_status_pill("Speech fixture required", "amber")`, `render_notice_banner()` |
| `4:294` | Analyze — Document intake workflow | `Document` (tab 2) | `render_step_card()`, `render_policy_row()`, `render_notice_banner()` |
| `4:430` | Analyze — Optional Translate workflow | `Translate` (tab 3) | `render_step_card()`, `render_badge_row()`, `render_notice_banner()` |
| `2:642` | Analyze — Review + Dictate (ambiguous / human confirmation bars) | `Review + Dictate` (tab 4) | `render_probability_bars(bar_variant="amber")`, `render_step_card()`, `render_notice_banner(show_dot=True)` |
| `2:751` | Multilingual intelligence lab | `Language lab` (tab 5) | `render_page_header()`, `render_kpi_card()`, `render_badge_row()`, `render_notice_banner()` |
| `2:861` | Evidence & policy register | `Evidence & policy` (tab 6) | `render_policy_row()`, `render_readiness_indicators()`, `render_notice_banner()` |
| `2:955` | Product readiness & adapter transparency | `Product readiness` (tab 7) | `render_product_journey_stepper()`, `render_readiness_indicators()`, `render_policy_row()` |

## 3. Prototype Interaction Mapping (46 `ON_CLICK -> NAVIGATE_TO` Transitions)

Figma defines **46** `ON_CLICK -> NAVIGATE_TO` prototype transitions across the
9 screens. In Streamlit, every transition maps to one of four deterministic,
offline client mechanisms:

| Transition Group | Source Screens | Target Screens / States | Streamlit Mechanism |
| :--- | :--- | :--- | :--- |
| Sidebar workspace navigation (`Analyze`, `Language lab`, `Evidence & policy`, `Product readiness`) | All 9 screens (`4:25`, `2:524`, `4:158`, `4:294`, `4:430`, `2:642`, `2:751`, `2:861`, `2:955`) | Default tab for target workspace (`Text`, `Language lab`, `Evidence & policy`, `Product readiness`) | Sidebar `st.button` wrapped in `ci-nav-active` / `ci-nav-default` updating active workspace/tab state callback |
| Segmented modality tab bar (`Text`, `Speech`, `Document`, `Translate`, `Review + Dictate`) | `4:25`, `2:524`, `4:158`, `4:294`, `4:430`, `2:642` | Any of the 5 Analyze modality views | Native `st.tabs(TAB_LABELS)` styled as Figma segmented pill well (`[data-baseweb="tab-list"]`) |
| Primary Analyze / Reset action transitions | `4:25` <-> `2:524` (and review handoff -> `2:642`) | Initial Text workbench <-> Analyzed probability view / Review + Dictate confirmation state | Primary CTA `st.button(..., type="primary")` running offline `app_service` functions (zero live API calls) |
| Cross-workspace evidence & readiness deep links | `2:524`, `2:642`, `2:751` -> `2:861` / `2:955` | `Evidence & policy` (`2:861`) and `Product readiness` (`2:955`) | Secondary `st.button` / tab switch guiding operators to policy rows and readiness indicators |

> **Fidelity note:** Raw per-trigger Figma layer IDs are not replicated inside
> the Python codebase because Streamlit handles tab activation natively via
> `st.tabs(TAB_LABELS)`. Keeping all 8 tab labels unchanged guarantees
> backward compatibility with existing headless `AppTest` verification suites.

## 4. Token-to-Code Ownership

| Artifact | Purpose |
| :--- | :--- |
| `.streamlit/config.toml` | Light base theme matching `#F4F6F4`, `#FFFFFF`, `#087C6D`, `#172D2B` |
| `src/conformaindic/ui/theme.py` | Tokens, `FONT_STACK`, `TAB_LABELS`, `WORKSPACE_GROUPS`, `active_workspace_for_tab()`, `build_theme_css()`, `inject_theme()` |
| `src/conformaindic/ui/components.py` | 15 reusable HTML-escaped CP18 UI primitives |
| `src/conformaindic/ui/__init__.py` | Public re-export surface (`__all__`) |
| `docs/CP18-DESIGN-SYSTEM.md` | Full token, contrast, typography, component, and responsive specification |
