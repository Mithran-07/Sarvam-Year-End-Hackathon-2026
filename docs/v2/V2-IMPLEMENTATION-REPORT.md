# Viveka AI V2 — Implementation Report

- **Branch:** `feature/viveka-ai-v2-frontend`
- **Worktree:** `<isolated-worktree>`
- **Base Commit:** `c3db65ed39351c004becc80863105bc679a83cae` (`cp35r-public-release`)
- **Design Source:** Authoritative Figma V2 file `sjMGZPICG0WJg9WKjAEK1d` (90 top-level frames inspected read-only)
- **Status:** `PASS_WITH_LIMITATIONS` (offline local build verified; **not pushed, not deployed, zero live API calls**)

## Completed Modules

- **Design System & App Shell (`tokens.css`, `app.css`, `Primitives.tsx`, `AppShell.tsx`):** Exact 4-facet Viveka AI V logo SVG, Navy/Emerald/Mint/Ivory palette, semantic non-color decision pills (`Accept`, `Clarify`, `Escalate`), Light/Dark theme switch, accessible Explore dropdown, mobile drawer, skip link, keyboard focus outlines, ErrorBoundary.
- **Landing Page (`HomeScreen.tsx`, `DemoPosterModal.tsx`):** Hero optical prism with 4-language interactive selector, scenario switcher (`Transfer`, `Travel`, `Support`), dark Product Demo band with honest footage-pending 16:9 poster modal & planned transcript outline, flagship ₹10,000 story banner, Explore bento, 4 scientific pillars, footer lockup.
- **AI Playground (`PlaygroundScreen.tsx`):** Dual-path backend integration (`POST /api/v2/playground/analyze`) supporting clearly labeled synthetic V2 scenarios, real validated offline backend fixtures via `app_service.run_workbench`, and strict `UNAVAILABLE` handling for unmatched custom text (zero fabricated scores). Displays candidate probabilities, expandable technical metadata, 3 independent policy evaluations, and local clarification preference turn.
- **Playable Stories (`StoriesScreen.tsx`, `stories.ts`):** Data-driven story engine with 6-scene flagship *The ₹10,000 Misunderstanding* (Play/Pause, Prev/Next, Restart, chapters, 1×/1.5×/2× speed, English/தமிழ்/Off captions, Fullscreen, all 3 branching outcomes). Library clearly marks the 5 additional stories as `Preview only · Planned`.
- **Interactive Lab (`LabScreen.tsx`):** All 6 laboratory tabs wired to `/api/v2/lab/*` — Confidence Threshold (exact 159-item / 49-accepted Tamil histogram, `risk: null` when `accepted == 0`), Temperature Scaling (real Python `scale_probabilities_temperature`), Conformal Prediction (real Python `conformal.py` APS quantile & prediction set), Mondrian APS (4 independent groups, zero pooling), Risk–Coverage curve (undefined points omitted), and Independent Policy Comparison.
- **3D Showcase (`ShowcaseScreen.tsx`, `ShowcaseScene3D.tsx`):** Lazy-loaded Three.js WebGL optical study with 5 conceptual stages (Prism, Probabilities, Calibration, Prediction set, Decisions), drag orbit, zoom, pause/resume, reset, reduced-motion handling, WebGL detection, and 2D fallback.
- **Language Explorer (`LanguagesScreen.tsx`):** Native-script comparison for Tamil, Hindi, Kannada, and English + Compare All view, explicit native-speaker review pending flags, zero cross-language ranking claims.
- **Viveka Voice (`VoiceScreen.tsx`):** All 7 gated preview states (preview, permission, listening, preparing, audio unavailable, transcription failure, scripted transcript ready) with zero live mic capture/upload and text fallback.
- **Research & Evidence (`ResearchScreen.tsx`):** Real protocol constants from `p0_protocol.py` & `p0_evidence.py`, sanitized Sarvam product registry table, explicit provenance tags, and references.
- **Guided Judge Demo (`GuidedDemoScreen.tsx`):** 7-step interactive walkthrough (~2½ min target) with progress bar, branching outcomes, skip to evidence, restart, exit, and Explore independently.
- **Backend Adapter (`src/conformaindic/viveka_v2_api.py` + `web_adapter.py` mount):** Offline-only `/api/v2/*` extension preserving all existing `/api/*` endpoints, scientific modules, worker digests, and holds.

## Local Startup Instructions

```bash
cd <isolated-worktree>/frontend && npm run build && cd ..
env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 CONFORMAINDIC_SERVE_STATIC=1 \
  CONFORMAINDIC_STATIC_DIR=frontend/dist PYTHONPATH=src \
  /opt/anaconda3/bin/python3 -m conformaindic.web_adapter
```

Open `http://127.0.0.1:8787` (zero external network calls, zero live API keys).
