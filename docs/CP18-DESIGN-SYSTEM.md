# CP18 Design System — ConformaIndic Reliability Command Center

This document defines the offline, local-first design system implemented in
`src/conformaindic/ui/theme.py`, `src/conformaindic/ui/components.py`, and
`.streamlit/config.toml`, aligned to Figma reference file
`kIIQmzEUWju0AhETA3mZ62` (page `0:1`).

## 1. Design Principles

- **Offline & local-first:** Zero Google Fonts CDN calls, zero `@import` rules,
  zero external URLs, and zero temporary Figma asset links.
- **Evidence before decoration:** Calm light surfaces (`#F4F6F4` canvas,
  `#FFFFFF` cards) keep semantic status pills and probability bars legible.
- **Honest scientific hierarchy:** Unmeasured, missing, unsigned, and
  exploratory states are always rendered in amber (`#FFF5DF` / `#905B12`);
  blocked/denied/injection alerts use danger rose (`#FCEEEE` / `#A63E3D`).
- **Accessible & responsive:** WCAG-verified primary/secondary contrast pairs,
  `>= 44px` interactive targets, `:focus-visible` outlines, reduced-motion
  support, and clean column stacking at `<= 768px`.

## 2. Color Tokens

| Token Key | CSS Variable | Hex | Role |
| :--- | :--- | :--- | :--- |
| `canvas` | `--ci-canvas` | `#F4F6F4` | App background, segmented well, nested neutral cards |
| `surface` | `--ci-surface` | `#FFFFFF` | Cards, 248px desktop sidebar, active segmented pill |
| `pill_neutral_bg` | `--ci-pill-neutral-bg` | `#EDF1F0` | Neutral status pills, tab bar well, stepper default |
| `bar_track` | `--ci-bar-track` | `#E8EEEB` | Horizontal probability bar tracks |
| `primary` | `--ci-primary` | `#087C6D` | Primary CTA background, primary probability bar fill |
| `primary_dark` | `--ci-primary-dark` | `#075D52` | Brand wordmark, active nav/tab text, top probability readout |
| `mint_bg` | `--ci-mint-bg` | `#E7F5EF` | Active nav bg, Confirmed/Present/Observed/Unsigned trust callout |
| `ink` | `--ci-ink` | `#172D2B` | H1/card headings, primary body text |
| `secondary` | `--ci-secondary` | `#586D6A` | Subtitles, default nav text, body descriptions |
| `muted` | `--ci-muted` | `#7A8B87` | Micro uppercase labels (`WORKSPACE`, `TOP INTENT`, KPI labels) |
| `border` | `--ci-border` | `#DCE5E1` | Hairline `1px solid` card, input, sidebar, and row borders |
| `amber_bg` | `--ci-amber-bg` | `#FFF5DF` | Certification off, Review, Missing, Not measured, Pending |
| `amber_text` | `--ci-amber-text` | `#905B12` | Text/icon color inside amber badges, banners, and bars |
| `danger_bg` | `--ci-danger-bg` | `#FCEEEE` | Denied, blocked, and prompt-injection alert background |
| `danger_text` | `--ci-danger-text` | `#A63E3D` | Text/icon color inside danger pills and alerts |

## 3. WCAG 2.1 Contrast Verification

All ratios are computed from the exact sRGB hex tokens above:

| Foreground / Background Pair | Colors | Ratio | Level |
| :--- | :--- | ---: | :--- |
| Ink on surface card | `#172D2B` / `#FFFFFF` | `14.52:1` | AAA |
| Ink on canvas | `#172D2B` / `#F4F6F4` | `13.37:1` | AAA |
| Secondary on surface | `#586D6A` / `#FFFFFF` | `5.51:1` | AA |
| Secondary on canvas | `#586D6A` / `#F4F6F4` | `5.07:1` | AA |
| Muted uppercase on surface | `#7A8B87` / `#FFFFFF` | `3.58:1` | AA-large* |
| Primary dark on surface | `#075D52` / `#FFFFFF` | `7.79:1` | AAA |
| Primary dark on mint bg | `#075D52` / `#E7F5EF` | `6.94:1` | AA |
| White on primary CTA | `#FFFFFF` / `#087C6D` | `5.10:1` | AA |
| White on primary dark hover | `#FFFFFF` / `#075D52` | `7.79:1` | AAA |
| Amber text on amber bg | `#905B12` / `#FFF5DF` | `5.25:1` | AA |
| Danger text on danger bg | `#A63E3D` / `#FCEEEE` | `5.51:1` | AA |
| Secondary on neutral pill | `#586D6A` / `#EDF1F0` | `4.84:1` | AA |

`*` `#7A8B87` matches the Figma micro-label token and is used strictly for
non-critical uppercase eyebrow labels (`WORKSPACE`, `TOP INTENT`, KPI labels).
Essential body text, status labels, and interactive controls use `#172D2B`,
`#586D6A`, `#075D52`, `#905B12`, or `#A63E3D` (all `>= 4.84:1`).

## 4. Typography & Offline Indic Font Stack

- **Font stack (local-first, zero CDN):**
  `'DM Sans', 'Noto Sans', 'Noto Sans Kannada', 'Noto Sans Tamil', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', 'Noto Sans Gurmukhi', 'Noto Sans Oriya', 'Kannada Sangam MN', 'Tamil Sangam MN', 'Kohinoor Devanagari', 'Kohinoor Telugu', 'Malayalam Sangam MN', 'Bangla Sangam MN', 'Gujarati Sangam MN', 'Gurmukhi MN', 'Oriya Sangam MN', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif`
- **Scale:**
  - H1 page title (`.ci-page-title`): `32px` (`2rem`) Bold, line-height `1.18`, tracking `-0.02em`
  - Brand wordmark (`.ci-brand-wordmark`): `23px` (`1.4375rem`) Bold, `#075D52`
  - Card title (`.ci-step-card-title`, `.ci-compare-title`): `19px` (`1.1875rem`) Bold
  - Page subtitle (`.ci-page-subtitle`): `15px` (`0.9375rem`) Regular, `#586D6A`
  - Default nav / tab label: `14px` (`0.875rem`) Medium/Semibold
  - Body copy & probability rows: `13px` (`0.8125rem`) Regular (`14px` on `<= 768px`)
  - Status pills: `12px` (`0.75rem`) Semibold
  - Micro uppercase labels: `10px` (`0.625rem`) Bold, tracking `0.08em`, uppercase
- **Numeric alignment:** KPI values, metrics, and probability readouts use
  `font-variant-numeric: tabular-nums`.

## 5. Spacing, Radii, Shadows & Motion

- **Spacing grid:** `8px` base unit (`0.25rem` / `0.5rem` / `0.75rem` / `1rem` / `1.25rem` / `1.5rem`).
- **Radii:**
  - Cards: `14px` (`--ci-radius-card`), large feature cards: `16px` (`--ci-radius-card-lg`)
  - Segmented tab bar well: `10px` (`--ci-radius-well`)
  - Primary/secondary buttons & inputs: `9px` (`--ci-radius-btn`)
  - Nav items & active segmented pill: `8px` (`--ci-radius-nav`)
  - Status pills, bars & journey steps: `20px` / `999px`
- **Shadows:**
  - Cards: `0 1px 2px rgba(23, 45, 43, 0.04)`
  - Active segmented pill: `0 1px 2px rgba(23, 45, 43, 0.08)`
- **Transitions:** `150ms ease` for hover, tab, and bar-width changes; disabled
  under `@media (prefers-reduced-motion: reduce)`.
- **Focus outlines:** `2px solid #087C6D; outline-offset: 2px` on `:focus-visible`.

## 6. Component Catalog (`src/conformaindic/ui/components.py`)

All dynamic text is escaped via `html.escape(..., quote=True)`.

| Function | Purpose |
| :--- | :--- |
| `render_topbar(breadcrumb, cert_label="Certification off")` | Workspace breadcrumb and top-right amber certification pill |
| `render_page_header(title, subtitle)` | H1 heading (`#172D2B`) and secondary subtitle (`#586D6A`) |
| `status_pill_html(label, variant="neutral")` | Returns HTML for `mint`, `amber`, `neutral`, `danger`, or `teal` pill |
| `render_status_pill(label, variant="neutral")` | Renders a single semantic status pill |
| `render_badge_row(badges)` | Horizontal wrapping row of `(label, variant)` status pills |
| `render_kpi_card(label, value, caption)` | Compact KPI card with uppercase micro label and tabular numeral |
| `render_notice_banner(title, body, variant="amber", *, show_dot=False)` | Semantic callout banner (`role="status"`) |
| `render_probability_bars(items, *, highlight_top=True, bar_variant="teal", subtitle=None)` | Pill-end horizontal probability bars on `#E8EEEB` tracks with `%` + decimal readouts |
| `render_policy_row(title, subtitle, status_label, status_variant="neutral")` | Policy/evidence row with right-aligned semantic status pill |
| `render_step_card(title, subtitle, steps, *, notice_title=..., notice_body=...)` | Numbered workflow card with embedded amber governance notice |
| `render_product_journey_stepper(active_stage=None, *, stages=None)` | 8-step CP18-F journey (`Input` to `Review + Dictate`) |
| `render_confidence_vs_reliability_card(*, raw_p_top, rescaled_confidence, outcome, language_code, cutoff=0.90)` | Side-by-side CP18-C comparison with explicit non-certification warning and zero fabricated gain metrics |
| `render_readiness_indicators(items)` | Responsive card grid for CP18-E scientific readiness indicators |
| `render_sidebar_brand()` | Sidebar wordmark (`ConformaIndic`) and `WORKSPACE` section label |
| `render_sidebar_mode_card()` | Mint callout confirming offline, unsigned local mode |

## 7. Responsive Breakpoints

- **Desktop (`> 1280px`):** `248px` white sidebar (`#FFFFFF`), `1280px` max
  content width, horizontal segmented pill bar, side-by-side comparison grid.
- **Compact desktop / tablet (`<= 1280px`):** Tighter horizontal padding
  (`1.25rem`), H1 scaled to `28px`.
- **Tablet / mobile (`<= 768px`):** `[data-testid="stHorizontalBlock"]` stacks
  vertically, comparison grid and policy rows become single-column, probability
  bars move track below label/readout, tabs enforce `44px` minimum touch height,
  body copy floors at `14px`.
- **Small phone (`<= 480px`):** H1 `22px`, KPI value `20px`, single-column
  readiness grid, compact card padding (`0.95rem`).

## 8. Streamlit Theme Configuration (`.streamlit/config.toml`)

```toml
[theme]
base = "light"
primaryColor = "#087C6D"
backgroundColor = "#F4F6F4"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#172D2B"
font = "sans serif"
```
