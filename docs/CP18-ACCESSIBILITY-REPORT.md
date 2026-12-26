# CP18 Accessibility Report — ConformaIndic Command Center

Static WCAG 2.1, keyboard, motion, touch-target, Indic typography, and
responsive audit for the offline Streamlit UI (`src/conformaindic/ui/theme.py`,
`src/conformaindic/ui/components.py`, `src/conformaindic/ui/workbench_views.py`,
`src/conformaindic/ui/observatory_views.py`, and `.streamlit/config.toml`).

> **Live browser QA status:** **PASS** (verified on `http://127.0.0.1:8501`
> after fresh hard reload following `theme.py` + `app.py` fixes — `0` console
> errors, `0` external CDN requests, `0` failed requests, `0` privacy leaks,
> `0px` page overflow across `1440×900`, `1280×800`, `768×1024`, and `390×844`).
> See Section 7 for viewport measurements and sanitized screenshot index.

---

## 1. Static WCAG 2.1 Contrast Audit

Contrast ratios were recomputed directly from the sRGB hex tokens exported in
`src/conformaindic/ui/theme.py` (`COLORS`).

| Token Pair | Foreground | Background | Ratio | WCAG 2.1 Level | Usage |
| :--- | :---: | :---: | ---: | :--- | :--- |
| Ink on surface | `#172D2B` | `#FFFFFF` | `14.52:1` | AAA | Primary headings, card copy, KPI values |
| Ink on canvas | `#172D2B` | `#F4F6F4` | `13.37:1` | AAA | Page headings & body on canvas |
| Ink on amber banner | `#172D2B` | `#FFF5DF` | `13.40:1` | AAA | Notice banner body copy |
| Ink on mint banner | `#172D2B` | `#E7F5EF` | `12.93:1` | AAA | Sidebar mode card body copy |
| Ink on danger banner | `#172D2B` | `#FCEEEE` | `12.86:1` | AAA | Injection / blocked notice body copy |
| Primary dark on surface | `#075D52` | `#FFFFFF` | `7.79:1` | AAA | Brand wordmark, active tab text, top readout |
| White on primary dark | `#FFFFFF` | `#075D52` | `7.79:1` | AAA | Primary button hover state |
| Primary dark on mint | `#075D52` | `#E7F5EF` | `6.94:1` | AA | Active sidebar nav, mint status pill |
| Danger text on surface | `#A63E3D` | `#FFFFFF` | `6.22:1` | AA | Inline danger accent |
| Amber text on surface | `#905B12` | `#FFFFFF` | `5.69:1` | AA | Amber top probability readout |
| Secondary on surface | `#586D6A` | `#FFFFFF` | `5.51:1` | AA | Subtitles, default nav text, descriptions |
| Danger text on danger bg | `#A63E3D` | `#FCEEEE` | `5.51:1` | AA | Denied/blocked pills & injection banners |
| Amber text on amber bg | `#905B12` | `#FFF5DF` | `5.25:1` | AA | Certification off, Review, Missing, Pending |
| White on primary | `#FFFFFF` | `#087C6D` | `5.10:1` | AA | Primary CTA button, active journey step badge |
| Secondary on canvas | `#586D6A` | `#F4F6F4` | `5.07:1` | AA | Page subtitle on canvas |
| Secondary on neutral pill | `#586D6A` | `#EDF1F0` | `4.84:1` | AA | Neutral status pills & inactive tabs |
| **Muted on surface** | **`#526663`** | **`#FFFFFF`** | **`6.11:1`** | **AA (normal text)** | Uppercase `11px` (`0.6875rem`) micro-labels (`TOP INTENT`, KPI labels, `stMetricLabel`, `.ci-journey-label`, `.ci-sidebar-section-label`) |
| **Muted on canvas** | **`#526663`** | **`#F4F6F4`** | **`5.62:1`** | **AA (normal text)** | Uppercase `11px` (`0.6875rem`) micro-labels on `#F4F6F4` |

### Resolved Contrast & Micro-Label Upgrade (`#7A8B87` -> `#526663`)
- Darkened `--ci-muted` from `#7A8B87` (`3.58:1` on `#FFFFFF`, `3.29:1` on
  `#F4F6F4`, AA-large only) to `#526663` (`6.11:1` on `#FFFFFF`, `5.62:1` on
  `#F4F6F4`, **WCAG 2.1 AA pass for normal text**).
- Increased micro-label font sizes (`[data-testid="stMetricLabel"]`,
  `.ci-kpi-label`, `.ci-journey-label`, `.ci-sidebar-section-label`, and
  `_render_section_micro_label`) from `10px` (`0.625rem`) to `11px`
  (`0.6875rem`).
- Essential body text, interactive labels, status pills, and warnings all use
  higher-contrast tokens (`>= 4.84:1`).

---

## 2. Keyboard Navigation & Focus Visibility

Verified in `src/conformaindic/ui/theme.py` (`build_theme_css()`):
- Explicit `:focus-visible` rule applies `outline: 2px solid var(--ci-primary) !important; outline-offset: 2px !important;` to:
  - `button`, `a`, `input`, `textarea`, `select`
  - `[role="tab"]`
  - `[data-baseweb="select"] *`
  - `summary` (expander headers)
- Input containers also highlight borders with `var(--ci-primary)` on `:focus-within`.
- Semantic ARIA attributes in `src/conformaindic/ui/components.py`:
  - `render_notice_banner`: `role="status"` (standard notices)
  - `render_confidence_vs_reliability_card` warning: `role="alert"`
  - `render_probability_bars`: `role="progressbar"` with `aria-valuenow`,
    `aria-valuemin="0"`, `aria-valuemax="100"`, and escaped `aria-label`
  - `render_product_journey_stepper`: `<nav aria-label="Product reliability journey">`
    with `aria-current="step"` on the active stage
  - Decorative pill/notice dots and journey arrows marked `aria-hidden="true"`.
- **Note:** Native `st.tabs` supports keyboard arrow-key tab navigation via
  BaseWeb. All dynamic strings injected into HTML are escaped via
  `html.escape(..., quote=True)`.

---

## 3. Motion & Reduced-Motion Support

- Transitions use a restrained `150ms ease` (`--ci-transition`) limited to
  background color, text color, border color, shadow, and bar width.
- `@media (prefers-reduced-motion: reduce)` forces:
  - `transition-duration: 0.01ms !important;`
  - `animation-duration: 0.01ms !important;`
  - `scroll-behavior: auto !important;`
- No auto-playing animations, pulsing dots, or distracting parallax effects.

---

## 4. Touch Target Sizing (`>= 44px` Target Review)

| Control | Desktop (`> 768px`) | Tablet/Mobile (`<= 768px`) | Meets `44px`? |
| :--- | :---: | :---: | :--- |
| Primary CTA (`stBaseButton-primary`) | `min-height: 44px` | `min-height: 44px` | Yes |
| Secondary & download buttons | `min-height: 44px` | `min-height: 44px` | Yes |
| Expander summary (`stExpander summary`) | `min-height: 44px` | `min-height: 44px` | Yes |
| Segmented tabs (`[data-baseweb="tab"]`) | `min-height: 44px` | `min-height: 44px` | Yes |
| Sidebar workspace nav buttons | `min-height: 44px` | `min-height: 44px` | Yes |

- All interactive buttons, expander summaries, segmented tabs, and sidebar
  workspace navigation buttons now meet the `>= 44px` target height across both
  desktop and tablet/mobile viewports (exceeding WCAG 2.5.8 AA `24×24px`).

---

## 5. Indic Script Font Fallback Stack (Offline-First)

Verified zero external font fetches (`fonts.googleapis.com`, `fonts.gstatic.com`,
`@import`, `http://`, `https://` absent from `theme.py`).

Local-first `FONT_STACK`:
```
'DM Sans', 'Noto Sans',
'Noto Sans Kannada', 'Noto Sans Tamil', 'Noto Sans Devanagari',
'Noto Sans Telugu', 'Noto Sans Malayalam', 'Noto Sans Bengali',
'Noto Sans Gujarati', 'Noto Sans Gurmukhi', 'Noto Sans Oriya',
'Kannada Sangam MN', 'Tamil Sangam MN', 'Kohinoor Devanagari',
'Kohinoor Telugu', 'Malayalam Sangam MN', 'Bangla Sangam MN',
'Gujarati Sangam MN', 'Gurmukhi MN', 'Oriya Sangam MN',
-apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif
```

- Covers all 10 Indic scripts in the 11-language app registry (Kannada, Tamil,
  Hindi/Marathi Devanagari, Telugu, Malayalam, Bengali, Gujarati, Punjabi
  Gurmukhi, Odia) with both Noto Sans (Linux/cross-platform) and Apple Sangam /
  Kohinoor system fallbacks (macOS).
- Tabular numerals (`font-variant-numeric: tabular-nums`) keep probability
  readouts, KPI values, and comparison rows vertically aligned.
- `overflow-wrap: anywhere` prevents long native-script strings or reason codes
  from overflowing bordered cards.

---

## 6. Minor Static & Residual Polish Findings

- **Resolved during CP18 QA:** Duplicate `WORKSPACE` eyebrow in `app.py`
  (previously duplicated `render_sidebar_brand()`) was fixed and verified in
  live browser inspection (single `WORKSPACE` eyebrow confirmed at `1440×900`).
- **Resolved during CP20-R2 accessibility & navigation hardening:**
  - Darkened `COLORS["muted"]` (`#7A8B87` -> `#526663`; `6.11:1` on `#FFFFFF`,
    `5.62:1` on `#F4F6F4`, WCAG 2.1 AA normal text).
  - Increased micro-labels (`[data-testid="stMetricLabel"]`, `.ci-kpi-label`,
    `.ci-journey-label`, `.ci-sidebar-section-label`, and
    `_render_section_micro_label`) from `10px` (`0.625rem`) to `11px`
    (`0.6875rem`).
  - Bumped desktop `[data-baseweb="tab"]` (`40px -> 44px`) and sidebar nav
    buttons (`42px -> 44px`) to `min-height: 44px !important`.
  - Fixed active sidebar nav CSS selector to use exact adjacent-sibling
    `[data-testid="stElementContainer"]:has(.ci-nav-active) + [data-testid="stElementContainer"] button`
    (and matching `.ci-nav-default` rules), removing the broken
    `.ci-nav-active-marker` / broad parent `[data-testid="stVerticalBlock"]:has(...)`
    rules so only the active workspace button receives the mint highlight.
  - Fixed navigation callbacks on `obs_open_evidence_btn` and
    `obs_return_to_analysis_btn` in `observatory_views.py` to use
    `on_click=navigate_to, args=(...)` instead of mutating widget-bound
    `session_state["workspace_tab"]` post-render inside `if st.button(...):`.

Non-blocking residual polish items:
1. **Wide DataFrame container scrolling:** Wide table cells (such as `Detected
   Codes` in the tamper matrix) scroll horizontally inside their container
   rather than clipping the page.
2. **Dropdown option truncation:** Long language dropdown option strings
   truncate with ellipsis inside the narrow left column.
3. **Static CSS breakpoint coverage:** `@media (max-width: 1280px)`,
   `@media (max-width: 768px)`, and `@media (max-width: 480px)` are all present;
   horizontal blocks stack cleanly to single column at `<= 768px`, and body copy
   floors at `14px` (`0.875rem`).

---

## 7. Live Browser Verification Results (`http://127.0.0.1:8501`)

Verified via fresh hard reload after `theme.py` + `app.py` fixes:

- **Console errors:** `0`
- **Network requests:** `15` total (all local `127.0.0.1:8501`), `0` failed requests, `0` external CDN requests
- **Privacy redaction leaks (timestamped run IDs, account balances, local absolute filesystem paths, recorded request IDs):** `0` across all inspected views

| Viewport | Layout / Overflow | Navigation / Header / Icons | Controls & Indic Rendering | Status |
| :--- | :--- | :--- | :--- | :--- |
| **`1440×900`** (desktop) | `stApp` `1440×900` (`0px` overflow) | Breadcrumb `y=98.8px` (`+38.8px` clear below `60px` header); `Certification off` pill `y=96px`; single `WORKSPACE` eyebrow; crisp Material Symbols (`<<` collapse & `>` expander chevrons, zero ligature text overlap) | Mode buttons single row at `y=519.8` with zero mid-word wrap (`Text 71.5×44px`, `Speech 89.9×44px`, `Document 106.9×44px`, `Translate 100.6×44px`); Indic glyphs (`ಕನ್ನಡ`, `தமிழ்`, `हिन्दी`, `ଓଡ଼ିଆ`) crisp with zero tofu/clipping; `:focus-visible` `#087C6D` ring confirmed on keyboard focus | **PASS** |
| **`1280×800`** (laptop) | `stApp` `1280×800` (`sidebar=248px`, `main=1032px`, `0px` overflow) | Sidebar width matches desktop spec; clean header separation | Mode buttons single row with zero wrap (`Text 67.3×44px`, `Speech 85.7×44px`, `Document 102.7×44px`, `Translate 96.4×44px`) | **PASS** |
| **`768×1024`** (tablet) | `stApp` `768×1024` (`sidebar=300px`, `main=468px`, `0px` overflow) | Crisp `<<` collapse icon; breadcrumb clear below header | Clean vertical card stacking (`Analyze a request` at `y=400.2px`, `Decision` at `y=1631.8px`) | **PASS** |
| **`390×844`** (mobile) | `stApp` `390×844` (`0px` overflow) | Crisp `>>` expand icon in top header with zero overlap on breadcrumb (`y=98.8px`) or `Certification off` (`y=96px`) | Mode buttons `330×44px` (`>= 44px`); visible tabs `44px` tall (`>= 44px`); crisp Kannada glyphs | **PASS** |

### Captured Sanitized Screenshots
- `screenshots/desktop_1440_analyze.png`
- `screenshots/desktop_1440_language_lab.png`
- `screenshots/desktop_1440_evidence_policy.png`
- `screenshots/desktop_1440_evidence_expanders.png`
- `screenshots/desktop_1440_product_readiness.png`
- `screenshots/laptop_1280_analyze.png`
- `screenshots/tablet_768_analyze.png`
- `screenshots/mobile_390_analyze.png`
