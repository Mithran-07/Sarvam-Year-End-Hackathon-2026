# Viveka AI V2 — Visual Fidelity Correction Report

- **Branch:** `feature/viveka-ai-v2-frontend`
- **Worktree:** `<isolated-worktree>`
- **Previous Commit:** `040f9936ad6bd25988705fa31aa57d05ab3cf84a`
- **Authoritative Figma V2 Source:** `sjMGZPICG0WJg9WKjAEK1d` (canvas `0:1`, Landing `3:43`)
- **Evidence Directory:** `docs/v2/visual-fidelity/` (`26` PNGs: before/after captures, Figma side-by-sides, 50% opacity overlay, and pixel diff)

## 1. Landing Page Corrections Completed (`3:43`)

| Area | Previous Mismatch (`040f993`) | Corrected Implementation (Figma Exact) |
| --- | --- | --- |
| **Hero prism (`3:87`)** | Undersized (`290px`) inside a visible rounded box with drop shadow | Exact `494×494px` at `(112, 9)` inside `740×506px` diagram, `mix-blend-mode: darken` in Light mode (seamless, zero box border); framed halo in Dark mode with dark-ink `Explore the prism` contrast |
| **Multilingual input pathways** | Missing visual connectors | Exact responsive inline SVG dotted teal curves (`#087f70` / `#5e9e97`) with circle start nodes linking `தமிழ்`, `हिन्दी`, `ಕನ್ನಡ`, and `English` into the prism with interactive highlight |
| **Decision output pathways** | Floating pills disconnected, nested pill-inside-card boxes | Exact emerald (`#087f70`), amber (`#c27a1a`), and coral (`#bd5146`) curved pathways with hollow origin rings & endpoint dots feeding floating `DecisionIndicator` pills using exact Figma icons (`accept`, `clarify`, `escalate`) and shadow `0 5px 8px rgba(0,38,46,0.07)` |
| **Hero headline & typography (`3:514`)** | Wide 2-line wrap, smaller scale | Exact `Inter SemiBold 73px / 77px`, `tracking: -0.05em`, 3-line stack (`AI that knows` / `when to act, ask,` / `or escalate.`), `516px` lead (`20px / 31px`), exact `32×16` prism spectrum eyebrow SVG |
| **Hero height & viewport fold** | Section 01 pushed off-screen | Compact `40px / 46px` hero padding matching Figma fold so white Section 01 (`Confidence is not the same as reliability.`) peeks crisply at `1440×900` |
| **Header & navigation (`3:197`)** | `80px` height, bordered native `<select>`, bordered moon button | Exact `92px` height, `80px` gutters, `45.1×38.54` V mark, `28px` wordmark, `9.3px` tagline, `36px` nav gap, borderless Figma globe+locale menu (`EN/TA/HI/KN`), borderless moon/sun icon |
| **Section 01 (`3:46`)** | Gray background & double-bordered choice rows | Exact distinct `#FFFFFF` band, `90px` two-column gap, `#FAF9F5` rounded-`18px` right panel with floating `DecisionIndicator` pills + text + `↗` |
| **Dark Film & Story bands** | Overly dark `#0e1a26` background | Exact `#142332` navy matching Figma |

## 2. Whole-Application Visual Corrections

- **Flagship Story (`/stories/transfer`, `compare_story_s1.png`):** Removed duplicate standard header/footer for true full-screen immersive playback matching Figma `3:805`, raised artwork brightness/scrim clarity.
- **Guided Judge Demo (`/demo`, `compare_demo.png`):** Removed duplicate standard header/footer, added seafoam `#83ebd1` `91%` emphasis and mint/amber confidence bar matching Figma `3:83`.
- **Interactive Lab (`/lab`, `compare_lab.png`):** Exact `159`-item Tamil histogram (`49` accepted / `110` withheld), aligned `50% / 75% / 100%` slider scale, crisp white/navy contrast.
- **Language Explorer, Playground, Voice, Research, 3D Showcase:** Inherit upgraded `92px` header, exact floating `DecisionIndicator` icons, `#142332` stage cards, and accessible Dark mode contrast.

## 3. Remaining Intentional Deviations

- **Offline font fallback:** External Google Fonts `<link>` omitted so the app makes `0` external network requests in offline mode; native system / Noto fallbacks are used.
- **3D Showcase (`compare_showcase.png`):** Renders live interactive Three.js WebGL optical geometry (`4-facet` rotating study with drag/zoom/pause/2D fallback) rather than a static pre-rendered PNG.
- **Figma MCP sign-in:** Re-signing into the Figma MCP plugin is only needed if inspecting additional non-cached sub-frames beyond the extracted node set already saved locally.
- **Verification note:** `0px` horizontal overflow verified at `1440px`, `1280px`, `768px`, and `390px`; `0` console errors; `0` external requests. No numerical similarity scores are fabricated.
