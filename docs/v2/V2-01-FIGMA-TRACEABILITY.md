# V2-01 — Figma V2 Design Extraction & Traceability Matrix

- **Authoritative Figma File:** `sjMGZPICG0WJg9WKjAEK1d` (canvas `0:1` — *13 — Interaction prototypes*)
- **Access Status:** Verified via authenticated Figma MCP plugin (`get_metadata`, `get_variable_defs`, `get_design_context`, `get_screenshot`). Figma file was **not modified**.
- **Top-level Frame Inventory:** `90` frames inspected in canvas `0:1` (mapped into 10 clean, reusable application routes rather than 90 fragmented pages).

## 1. Extracted Design Tokens & Identity

- **Brand Logo (`3:108` / `3:109`):** Exact 4-facet geometric V SVG (`viewBox="0 0 45.1 38.54"`), saved locally at `frontend/public/assets/icons/viveka-v-symbol.svg` — fills `#142332`, `#087F70`, `#087F70`, `#54D6B5`.
- **Palette Variables:**
  - `Ink / Palette/Navy`: `#142332`
  - `Accept / Palette/Emerald`: `#087f70`
  - `Palette/Mint`: `#49bfa3` · `Palette/Seafoam`: `#83ebd1`
  - `Surface / Paper`: `#faf9f5` · `Warm Ivory`: `#f4f1e9` · `Panel`: `#ffffff`
  - `Rule`: `#dadfd9` · `Secondary / Slate`: `#536473` · `Cloud`: `#b6c7cf`
  - `Clarify`: `#975500` (WCAG darkened on white to `#8f4f00`)
  - `Escalate`: `#af4339` (WCAG darkened on white to `#a43b31`)
- **Typography:** `Inter` (`74/80` display, `48/56` title, `32/40` heading, `20/32` lead, `16/25` body, `14/20` caption) + `Noto Sans Tamil / Devanagari / Kannada` fallbacks.
- **Downloaded Local Visual Assets (zero temporary Figma URLs in code):**
  - `prism-optical-study.png` (`893K`)
  - `film-poster.png` (`2.4M`)
  - `story-transfer-s1.png` (`2.4M`)
  - `story-assistant-s2.png` (`2.7M`)
  - `story-threshold-s4.png` (`2.7M`)
  - `story-askagain-s5.png` (`2.6M`)
  - `story-review-s6.png` (`2.4M`)
  - `judge-transfer-transit.png` (`2.1M`)

## 2. Traceability Matrix (Figma Node → Component → Route → Backend)

| Figma Node | Design Name | Component | Route | Backend Dependency | Provenance | Priority | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `3:43` / `3:15381` | Home (Light & Dark) | `HomeScreen.tsx` | `/` | Local + `/api/v2/scenarios` | `SYNTHETIC_DEMONSTRATION` | P0 | `PASS` |
| `23:6231` / `23:6261` | Demo Poster / Footage Pending | `DemoPosterModal.tsx` | Modal from `/` | `mediaConfig.ts` | Footage pending | P0 | `PASS` |
| `3:50` / `3:1322–1779` | AI Playground + Decision States | `PlaygroundScreen.tsx` | `/playground` | `POST /api/v2/playground/analyze` | `SYNTHETIC_DEMONSTRATION` / `OFFLINE_FIXTURE_NOT_LIVE_API` / `UNAVAILABLE` | P0 | `PASS` |
| `3:55` | Playable Stories Library | `StoriesLibraryScreen` | `/stories` | Local data (`stories.ts`) | Flagship playable + 5 Planned | P0 | `PASS_WITH_LIMITATIONS` |
| `3:805–1227` | Flagship ₹10,000 Story (6 scenes, 3 outcomes) | `FlagshipStoryScreen` | `/stories/transfer` | Local data (`stories.ts`) | `SYNTHETIC_DEMONSTRATION` | P0 | `PASS` |
| `3:60` / `3:2232–4190` | Interactive Lab (6 labs, 27 states) | `LabScreen.tsx` | `/lab` | `/api/v2/lab/*` (Python math) | `SYNTHETIC_DEMONSTRATION` / `PENDING_EVALUATION` | P1 | `PASS` |
| `3:65` / `3:9955–10341` | 3D Showcase (5 stages) | `ShowcaseScreen.tsx` + `ShowcaseScene3D.tsx` | `/showcase` | Lazy Three.js + 2D fallback | `SYNTHETIC_DEMONSTRATION` | P1 | `PASS_WITH_LIMITATIONS` |
| `3:70` / `3:11541–12066` | Viveka Voice (7 states) | `VoiceScreen.tsx` | `/voice` | Gated offline preview only | `UNAVAILABLE` (mic upload disabled) | P2 | `PASS_WITH_LIMITATIONS` |
| `3:74` / `3:13472–13589` | Language Explorer (4 languages + compare) | `LanguagesScreen.tsx` | `/languages` | `GET /api/v2/languages` | `SYNTHETIC_DEMONSTRATION` | P1 | `PASS_WITH_LIMITATIONS` |
| `3:78` | Research & Evidence | `ResearchScreen.tsx` | `/research` | `GET /api/v2/research/evidence` | `PENDING_EVALUATION` / `UNAVAILABLE` | P0 | `PASS` |
| `3:83` / `3:14372–14781` | Guided Judge Demo (7 steps + 3 branches) | `GuidedDemoScreen.tsx` | `/demo` | Local data (`stories.ts`) | `SYNTHETIC_DEMONSTRATION` | P0 | `PASS` |
| `3:19759` / `23:11764` | Component Library & Motion | `Primitives.tsx`, `tokens.css`, `app.css` | Shared | None | Design system | P0 | `PASS` |
| `3:17984` | Responsive Layouts (1440/1280/768/390) | CSS media queries & mobile drawer | All routes | None | Responsive UI | P0 | `PASS` |
| `23:11819` / `3:20043` | Routes & Backend Boundaries | `viveka_v2_api.py`, `api.ts`, `v2.ts` | `/api/v2/*` | Real backend modules | Explicit provenance | P0 | `PASS` |
| `23:11851` | Demo Capture Plan | `V2-17-DEMO-CAPTURE-PLAN.md` | Docs | None | Recording guide | P0 | `PASS` |

Note: Design-time Figma prototype links (`90` frames, `192` actions) are translated into reusable state machines and React views rather than duplicated pages.
