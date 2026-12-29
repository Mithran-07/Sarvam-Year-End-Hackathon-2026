# Viveka AI V2 — First Acceptance Checkpoint (Landing Page)

- **Audited Build:** `feature/viveka-ai-v2-frontend` @ `a0aa6118a31f1afb2f351792c993e578ae6ce1e4`
- **Live Local URL:** `http://127.0.0.1:8790`
- **Reference Set:** `NEW SARVAM/Home.png` (`1440×3401`), `NEW SARVAM/Home dark.png` (`1440×3401`), plus live Figma MCP `3:43` and `3:15381`
- **Visual Regression Harness:** `scripts/visual_regression_v2.mjs` (`VISUAL_REGRESSION_CAPTURED=2 ERRORS=0 EXTERNAL=0`)
- **Frontend Status:** **UNCHANGED** pending owner approval (audit-only turn).

## 1. Separate Statuses

| Check | Status | Notes |
| --- | --- | --- |
| **FUNCTIONAL STATUS** | `PASS` | `0` console errors, `0` external network requests, bundled SIL OFL `Inter` + `Noto Sans` WOFF2 loaded, interactive language/scenario/theme/routing working |
| **VISUAL STATUS (`Home.png` Light)** | `DEVIATIONS_PENDING` | Exact `92px` header, `73/77px` `Inter`, `494×494` seamless prism, dotted input curves, colored output curves, floating pills, `#FFFFFF` Section 01. Full height is `3290px` vs Figma `3401px` (`111px` shorter across lower sections). |
| **VISUAL STATUS (`Home dark.png` Dark)** | `DEVIATIONS_PENDING` | **Material upgrade ready:** replace our keyed Light PNG + CSS radial glow with the **dedicated original `prism-optical-study-dark.png`** freshly extracted from Figma MCP `3:15381` (`mix-blend-mode: lighten/screen` over `#142332` for exact caustic ripples & concentric rings). |

## 2. Strategic Recommendation (Do NOT Discard Existing Frontend)

**Keep the existing working React + Vite + TypeScript + `/api/v2/*` frontend** — do NOT rewrite from raw Figma Tailwind exports. Raw MCP exports contain hardcoded static copy, no routing state machines, no responsive breakpoints, no accessibility semantics, and no Python backend wiring.

Instead, apply **targeted Priority B upgrades** on top of `a0aa611`:

1. **Drop in exact `prism-optical-study-dark.png` (`4a6a7525a5ba7641.png`)** + `viveka-prism-dark.svg` from Figma MCP `3:15381` (eliminates the only visible hero graphic difference in Dark mode).
2. **Apply exact `get_motion_context` `2.8s` keyframes** (`rotateX: [0,4,0]`, `rotateY: [0,-9,0]` + staggered `12px` input-stream pulses, honoring `prefers-reduced-motion`).
3. **Tune lower-band vertical rhythm (`3290px → 3401px`)** and align default header locale display (`EN` vs `TA`) if desired.
4. **Systematically audit & align the remaining 8 screens** (`Playground`, `Stories`, `Lab`, `Showcase`, `Voice`, `Languages`, `Research`, `Demo`) plus the `32` responsive frames from page `3:17983` using `scripts/visual_regression_v2.mjs` against all `90` `NEW SARVAM` PNGs.

## 3. Evidence Generated

- `docs/v2/visual-audit/V2-90-FRAME-MANIFEST.md` & `.json` (`90/90` exact node matches)
- `docs/v2/visual-audit/checkpoint-1/home_light_side_by_side_exact1440.png`
- `docs/v2/visual-audit/checkpoint-1/home_light_overlay_50pct.png`
- `docs/v2/visual-audit/checkpoint-1/home_light_diff.png`
- `docs/v2/visual-audit/checkpoint-1/home_light_full_side_by_side.png`
- `docs/v2/visual-audit/checkpoint-1/home_dark_side_by_side_exact1440.png`
- `docs/v2/visual-audit/checkpoint-1/home_dark_overlay_50pct.png`
- `docs/v2/visual-audit/checkpoint-1/home_dark_diff.png`
- `docs/v2/visual-audit/checkpoint-1/home_dark_full_side_by_side.png`
