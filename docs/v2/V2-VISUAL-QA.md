# Viveka AI V2 — Visual QA Summary

All screenshots captured against the built production bundle (`frontend/dist`) served locally by `conformaindic.web_adapter` via headless Google Chrome (CDP), with `0` console errors and `0` external network requests.

| Screenshot | Route / State | Viewport | Notes |
| --- | --- | --- | --- |
| `01_landing_desktop_1440.png` | `/` Light | `1440×900` | Seamless blended optical prism (`mix-blend-mode: multiply`), crisp hero hierarchy, 4-facet V mark |
| `01c_landing_dark_1440.png` | `/` Dark | `1440×900` | Rounded framed prism with emerald rim glow, high-contrast navy/mint palette |
| `02_landing_mobile_390.png` | `/` Mobile | `390×844` | Zero horizontal overflow (`0px`), responsive mobile drawer, centered CTAs |
| `03_playground_analysis_1440.png` | `/playground` | `1440×900` | Dual-mode synthetic & backend-fixture selector, ranked probabilities, 3 independent policy cards |
| `04_flagship_story_s1_1440.png` | `/stories/transfer` S1 | `1440×900` | Tamil/English typography over Chennai dusk artwork, chapter progress bar, controls |
| `05_story_branch_outcome_1440.png` | `/stories/transfer` S6 | `1440×900` | Clarify branch outcome with hypothetical disclaimer and live branch switcher |
| `06_interactive_lab_1440.png` | `/lab` Threshold | `1440×900` | 159-item / 49-accepted Tamil histogram, aligned `50% / 75% / 100%` slider labels, `22.4%` synthetic selective risk |
| `07_3d_showcase_1440.png` | `/showcase` WebGL | `1440×900` | Live Three.js WebGL optical V prism with brighter fill light and high-contrast badge |
| `08_language_explorer_1440.png` | `/languages` | `1440×900` | Crisp Tamil, Hindi, Kannada, and English script comparison + review status |
| `09_research_evidence_1440.png` | `/research` | `1440×900` | Honest `Empirical results unavailable`, `APPROVED_PLAN_SHA256 = None`, independent policy table |
| `10_guided_judge_demo_1440.png` | `/demo` Step 1 | `1440×900` | 7-step judge walkthrough hook (`91% confident. Would you act?`) |
| `11_voice_experience_1440.png` | `/voice` | `1440×900` | Gated 7-state preview with zero live mic capture and explicit text fallback |

## Intentional Deviations From Figma

- Google Fonts external `<link>` removed so the built app makes **0 external requests** in offline mode (system/Noto fallbacks render crisp Indic scripts).
- Unimplemented secondary stories (`5` previews) render explicit `Preview only · Planned` badges rather than nonfunctional play buttons.
- Product film area uses an honest footage-pending modal (`DEMO_MEDIA_CONFIG.available = false`).
- All empirical metrics and native-speaker reviews remain honestly marked `Unavailable` / `Pending`.
