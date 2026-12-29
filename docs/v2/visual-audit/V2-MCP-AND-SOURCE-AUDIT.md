# Viveka AI V2 — Figma MCP Capability & Original Source Audit

- **Date:** December 28, 2026
- **Figma File:** `sjMGZPICG0WJg9WKjAEK1d` (15 pages verified via `get_metadata`)
- **Worktree:** `<isolated-worktree>` (`feature/viveka-ai-v2-frontend` @ `a0aa611`)
- **Reference PNGs:** `NEW SARVAM/` (`90/90` unique SHA-256 PNGs matching canvas `0:1` 1-for-1; two identical local copies exist — both untouched)

## 1. Original Frontend Source Code Availability

- **Status:** `NOT_FOUND` on disk. No Figma-exported React/HTML/CSS application ZIP was located.
- `Downloads/Untitled Scene 12-28 14_40_44.zip` contains 3 MP4 video clips only.
- **Code Connect (`get_code_connect_map` on `3:43`):** Returned `{}` (no repository Code Connect mappings configured).

## 2. Figma MCP Capabilities & Extracted Design Data (Verified Live)

`62` Figma MCP tool definitions are available in this workspace (signed in and verified read-only):

- **15 Top-Level Pages Confirmed:**
  - `3:20191` — `00 — Product overview and design direction`
  - `3:18978` — `01 — Brand identity and logo system`
  - `3:19758` — `02 — Design tokens and component library`
  - `3:5308` — `03 — Landing page`
  - `3:5773` — `04 — AI Playground`
  - `3:6823` — `05 — Playable Stories`
  - `3:8852` — `06 — Interactive Lab`
  - `3:10857` — `07 — 3D Showcase`
  - `3:12885` — `08 — Voice Experience`
  - `3:13849` — `09 — Language Explorer`
  - `3:14286` — `10 — Research and Evidence`
  - `3:15191` — `11 — Guided Judge Demo`
  - `3:17983` — `12 — Mobile and tablet layouts` (**`32` responsive frames** — `1280`, `768`, and `390`px)
  - `0:1` — `13 — Interaction prototypes` (**`90` desktop frames** matching `NEW SARVAM/` 1-for-1)
  - `3:20042` — `14 — Developer handoff and implementation annotations`
- **Prototype Interactions (`get_interaction_context` on `3:43`):** `41/41` interactions extracted (navigation, hover/press variants, `SET_VARIABLE_MODE` scenario tabs, decision previews).
- **Motion Context (`get_motion_context` recursive on `3:43`):** Exact `2800ms` once-loop timeline cohort extracted:
  - `3:87` (*Prism • optical study*): `rotateX: [0, 4, 0]`, `rotateY: [0, -9, 0]` (`2.8s`, `easeInOut`)
  - `3:545` (*Input streams*): `opacity: [0.65, 1, 1]`
  - `3:547 / 3:549 / 3:551 / 3:553` (stream nodes): staggered `x: [0, 0, 12, 0, 0]` pulses.
- **Dedicated Original Dark-Mode Prism Asset Discovered (`3:15381`):**
  - **File:** `prism-optical-study-dark.png` (`1024×1024` RGB, corners `(1,11,20)` — contains the **exact rasterized emerald caustic ripple mesh and concentric rings**!)
  - **Logo:** `viveka-prism-dark.svg` (exact 4-facet dark-mode vector mark).

## 3. Implementation Method Matrix (Priority A → D)

| Component | Method Used | Rationale |
| --- | --- | --- |
| Logo & Decision Icons (`4-facet V`, `accept/clarify/escalate`, `spectrum`) | **Priority B** (exact Figma SVG assets) | Exact geometry preserved locally |
| Light-mode Hero Prism & Story/Poster Artwork | **Priority B** (exact Figma PNG assets) | Zero substitutions |
| Dark-mode Hero Prism (`3:15381`) | **Priority B — READY TO SWAP** | Previously keyed from Light PNG (`a0aa611`); dedicated original `prism-optical-study-dark.png` now downloaded from MCP and ready to integrate upon owner approval |
| Header, Hero Layout, Pathways, Section 01 | **Priority B/C** (exact `get_design_context` properties) | Exact `92px` header, `73/77px` `Inter`, `494×494` prism, SVG curves |
| Backend API (`/api/v2/*`), Lab Math, Security & Holds | Existing Python backend preserved untouched | `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`, all 4 worker digests match |
| Remaining 8 Screens (Playground, Stories, Lab, etc.) | **Priority B/C + PNG regression** | Next wave after First Acceptance Checkpoint approval |
