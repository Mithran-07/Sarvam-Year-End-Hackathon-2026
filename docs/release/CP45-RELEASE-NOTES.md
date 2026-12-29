# Proposed GitHub Release Notes — CP45

- **Proposed Release Title:** `Viveka AI — Intelligence with Judgment | Sarvam Hackathon Release`
- **Proposed Version Tag:** `v2.0.0-rc1` *(no tag exists in repo today; final `v2.0.0` recommended once CP43 + CP44 are reconciled)*
- **Target Base Revision:** `b816ec1` (`feature/viveka-ai-v2-frontend`) + CP45 docs commit *(do not publish or tag without explicit owner approval)*

---

## Overview

**Viveka AI** (*formerly ConformaIndic*) is a multilingual AI reliability workbench built for India's languages during the **Sarvam AI Year-End Hackathon 2026** by **Mithran A (Team ProDevs, solo developer)**.

Rather than treating high confidence as correctness, Viveka AI exposes full 60-intent probability distributions, separates raw probabilities from rescaled decisiveness, triggers grounded clarification when intents compete, attaches non-overriding advisory explanations, quarantines untrusted document extracts, and blocks unauthorized external actions (`can_execute_external_action = False`).

## Highlights

- **Viveka AI V2 Web Experience:** React 19 + TypeScript + Vite frontend featuring Home, Multilingual Playground, Document AI Extract Review, Viveka Voice, 6-scene Tamil ₹10,000 Branching Story, Interactive Reliability Lab, 5-stage Optical Prism Showcase, Language Explorer, Guided Judge Demo, and Research Disclosures.
- **Bundled Multilingual Typography & Themes:** Local SIL OFL `Inter` and `Noto Sans` (`Tamil`, `Devanagari`, `Kannada`) WOFF2 fonts with light/dark modes and zero runtime font CDN calls.
- **Live-Hardened Python Backend:** Opt-in `live_server.py` with pre-body constant-time token auth, per-IP brute-force throttling, sliding-window rate limits, bounded concurrency, durable `UpstashRedisLedger` atomic Lua micro-INR budgets (Render Free) or `fcntl.flock` JSONL ledger (local/disk-backed), finite INR spend ceilings, and fail-closed remote-bind guards.
- **Offline-First Default:** Keyless `web_adapter.py` mode runs zero API calls and honestly returns `UNAVAILABLE` for unmatched custom input.

## Sarvam AI Integration Summary

- **V2 Live-Wired & Historically Verified (5):** `sarvam-prism`, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, `sarvam-vision-v1` (default cap `0`).
- **Offline Adapters / Separate Evidence (3):** `mayura:v1` (isolated preview), `dictate-v1-2026-11-05` (`od-IN → or-IN` split), Content Studio Dubbing REST (`1` isolated `15s` job; `publication = blocked`).
- **Experimental / Excluded (3):** Voice Agents (offline bridge; manual Indus `v2` `2/3`), Token Factory (audit-only, `0` live calls), Indus Cowork (not integrated).

## Verified Evidence (Prior Checkpoints)

- Python regression (CP41 base `b816ec1`): `1,209 passed, 7 skipped` (`60.47s`)
- Frontend unit tests & build (CP41/CP42): `11/11` passed, `tsc --noEmit && vite build` clean
- Headless Chrome journeys (CP42): `14/14` passed across 7 routes × 4 viewports (`0` overflow, `0` console errors, `0` external requests)
- Historical live runs (exhausted & frozen ledgers): CP40-L (`8/8 HTTP 200`), CP41-P (`11/11 ops HTTP 200`)

## Known Limitations

- Empirical scientific certification remains **OFF** (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages).
- Stories and Reliability Lab curves are **synthetic illustrations**, not empirical benchmarks.
- Draft Indic UI translations await native-speaker review; human usability study is `NOT_EXECUTED`.
- Root `LICENSE` is withheld pending owner confirmation of Sarvam ToS and hackathon IP rules (`C-06` / `OD-6`).
- **Public Application URL (Offline Preview):** [`https://viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app) · Playground: [`https://viveka-ai-lyart.vercel.app/playground`](https://viveka-ai-lyart.vercel.app/playground)
- **Backend URL (Mode A Offline-Only):** [`https://viveka-ai-v2.onrender.com`](https://viveka-ai-v2.onrender.com) — hosted on **Vercel Hobby + Render Free + Upstash Redis Free** (Mode B live access remains separately gated / not activated).
- **Demo Film URL (03:00 · 1080p):** [`https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing`](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing)

## Quick Start (Offline, Zero API Keys)

```bash
git clone https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026.git
cd Sarvam-Year-End-Hackathon-2026
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 CONFORMAINDIC_SERVE_STATIC=1 \
  CONFORMAINDIC_ADAPTER_HOST=127.0.0.1 CONFORMAINDIC_ADAPTER_PORT=8790 \
  PYTHONPATH=src python3 -B -m conformaindic.web_adapter
```
