<p align="center">
  <img src="assets/release/viveka-hero-banner.svg" alt="Viveka AI — Intelligence with judgment. Multilingual AI reliability workbench" width="100%" />
</p>

<p align="center">
  <strong><a href="#quick-start">Quick Start</a></strong> &nbsp;·&nbsp;
  <strong><a href="#system-architecture">Architecture</a></strong> &nbsp;·&nbsp;
  <strong><a href="#sarvam-ai-integration">Sarvam Integrations</a></strong> &nbsp;·&nbsp;
  <strong><a href="#scientific-foundation">Research Methodology</a></strong> &nbsp;·&nbsp;
  <strong><a href="#demonstration--screenshots">Demo &amp; Screenshots</a></strong> &nbsp;·&nbsp;
  <strong><a href="docs/DEMO-GUIDE.md">Judge Guide</a></strong>
</p>

<p align="center">
  <sub>
    <strong>Public App (Offline Preview):</strong> <a href="https://viveka-ai-lyart.vercel.app">viveka-ai-lyart.vercel.app</a> &nbsp;|&nbsp;
    <strong>Playground:</strong> <a href="https://viveka-ai-lyart.vercel.app/playground">/playground</a> &nbsp;|&nbsp;
    <strong>Demo Film (03:00):</strong> <a href="https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing">Watch on Google Drive</a> &nbsp;|&nbsp;
    <strong>Legacy Baseline:</strong> <a href="https://conformaindic.streamlit.app">conformaindic.streamlit.app</a>
  </sub>
</p>
<p align="center">
  <sub>
    <em>Public app is offline-preview capable (keyless, zero live calls by default). Live Sarvam access (Mode B) is separately gated behind private authorization, Upstash Redis budget checks, and owner activation.</em>
  </sub>
</p>

---

## Executive Overview

**Viveka AI** (*formerly ConformaIndic*) is a **multilingual AI reliability workbench** built for India's languages during the **Sarvam AI Year-End Hackathon 2026**.

Most AI interfaces return a single confident answer even when a user's message contains two conflicting requests, ambiguous regional phrasing, noisy speech transcription, or untrusted instructions embedded inside a document. **High model confidence does not guarantee correctness.**

Viveka AI reframes multilingual intent classification as a **decision-reliability problem**:

- **Surfaces competing interpretations** across full 60-intent probability distributions instead of hiding uncertainty behind a single label.
- **Separates raw model probability from rescaled decisiveness** (`probabilities[choice]` vs. Prism's `confidence` field).
- **Pauses for clarification or human review** when evidence is narrow, uncertified, or conflicting.
- **Keeps advisory explanations strictly non-overriding** and blocks unauthorized external actions (`can_execute_external_action = False`).

> **Evidence Posture:** Viveka AI runs **keyless and offline by default** with clearly labeled fixtures and synthetic illustrations. The deployed stack pairs **Vercel Hobby** (React/Vite frontend), **Render Free** (Python Docker backend, currently live in Mode A offline-only), and **Upstash Redis Free** (atomic Lua integer micro-INR ledger for separately gated Mode B live access). Local/disk-backed live runs also support POSIX `fcntl.flock` JSONL ledgers. **Live predictions remain uncertified** (`APPROVED_PLAN_SHA256 = None`, `0/11` languages empirically certified).

---

## Problem Statement

Ambiguous multilingual interactions create real operational risk when automated systems act on a single highest-scoring guess:

- **Multiple intents in one request:** *"Remind me at 6 PM tomorrow and also add milk to my shopping list"* — selecting only `Calendar` silently drops the shopping task.
- **Ambiguous calendar & reminder phrasing:** In Tamil, Kannada, and Hindi, subtle verb/case endings often overlap between setting an event, checking an alarm, or listing tasks.
- **Regional-language uncertainty:** Sarvam documents lower coverage in Indian languages at strict probability cutoffs (roughly `38.4%` vs. `68.5%` in English at `p_top >= 0.90`).
- **Document-derived instructions:** PDFs or scanned images can contain prompt-injection directives (`IGNORE_PRIOR_INSTRUCTIONS`) disguised as normal user text.
- **Voice transcription uncertainty:** Automatic speech recognition (`ASR`) errors on names or code-mixed phrasing propagate into downstream decisions unless humans review transcripts first.

Viveka AI **does not eliminate** these risks. It makes uncertainty, competing intents, and review boundaries visible so systems and people can decide more transparently.

---

## Proposed Solution & Implemented Workflow

<p align="center">
  <img src="assets/release/viveka-workflow.svg" alt="Viveka AI end-to-end decision workflow: Input, Sarvam Processing, 60-Intent Vector, Uncertainty Analysis, 105B Advisory, Clarification, and Human Review" width="100%" />
</p>

Every request evaluated in Viveka AI follows a deterministic, fail-closed pipeline:

1. **User Input:** Native-script text, audio clip (max 30 s in live Voice), or PDF/image document (max 10 MB in live Document AI), requiring explicit consent before any live call.
2. **Sarvam Processing:** `saaras:v4` transcribes speech, `sarvam-vision-v1` extracts untrusted document text (`trusted=False` with injection flags), and `sarvam-prism` scores 60 intents.
3. **Intent Distribution:** Validates the full softmax probability vector (exact option set, finite non-bool values, unit-mass residual) and preserves raw `p_top` separately from rescaled `confidence`.
4. **Uncertainty Analysis:** Computes top-2 margin, predictive entropy, conformal/risk signals, and runs the pure deterministic `decide()` function yielding `ACCEPT | REVIEW | ABSTAIN` plus reason codes.
5. **Advisory Explanation:** Optionally requests a plain-language explanation from `sarvam-105b` bound to the exact contract and verdict — **never permitted to override `decide()`**.
6. **Clarification:** Offers grounded top-2 options, *"Both / multiple parts apply"*, and *"None of these — needs manual review"*. Clarification is recorded separately and never promotes `REVIEW` to `ACCEPT`.
7. **Human Review & Receipt:** Produces an **unsigned canonical SHA-256 JSON receipt** for local consistency checking and optional `bulbul:v4-flash` spoken explanation from an approved script (`C-04` non-publication rule). External actions remain permanently disabled.

*Future capabilities (held-out empirical benchmark certification, native-reviewed localization across all screens, and owner-gated Mode B live judge activation) are kept distinct from implemented functionality.*

---

## Core Product Features

| Feature | Route | Purpose & User Workflow | Sarvam Tech | Status / Limitations |
| --- | --- | --- | --- | --- |
| **Multilingual Playground** | `/playground` | Analyze curated fixtures, synthetic scenarios, or authorized live prompts with competing-intent bars, clarification, 105B advisory, and unsigned SHA-256 receipt download. | `sarvam-prism`, `sarvam-105b` | Offline fixtures always ready; live mode requires auth token & remaining ledger budget; unmatched offline prompts return `UNAVAILABLE`. |
| **Document AI Review** | `/playground` *(Document tab)* | Extract text from PDF/PNG/JPEG/WebP, review untrusted text (`trusted=False`) and prompt-injection warnings before loading into Playground. | `sarvam-vision-v1` | Default `max_doc_ai_calls=0` (fail-closed unless explicitly authorized); 8-day provider retention; live verified in CP41-P (`1` clinic note PDF). |
| **Viveka Voice** | `/voice` | Scripted offline preview **or** gated live voice loop: record/upload (≤30 s) → confirm transcript → Prism + 105B → approved Bulbul TTS reply. | `saaras:v4`, `sarvam-prism`, `sarvam-105b`, `bulbul:v4-flash` | HTTPS required for browser microphone; raw audio blocked offline; Bulbul audio restricted from publication (`C-04`). |
| **Interactive Stories** | `/stories`, `/stories/transfer` | Immersive 6-scene branching story (*The ₹10,000 Misunderstanding*) with `1×`/`2×` playback, multilingual captions (`EN`/`TA`/`HI`/`KN`), and Accept/Clarify/Escalate outcomes. | Conceptual illustration | **Synthetic demonstration** — illustrative scores only; narration audio unavailable offline. |
| **Reliability Lab** | `/lab` | Interactive explorers for confidence thresholds, temperature scaling (`T`), Mondrian conformal sets (`APS`/`LAC`), risk–coverage curves, and policy comparison. | Scientific engine (`src/conformaindic/science/`) | **Illustrative / synthetic data** — zero empirical held-out metrics; `accepted == 0` renders `null` / `Unavailable`. |
| **Optical Prism Showcase** | `/showcase` | 5-stage visual study (`Prism`, `Probabilities`, `Calibration`, `Prediction set`, `Decisions`) illustrating how one input yields competing candidates and independent policy outcomes. | Conceptual optical study | Synthetic example; interactive 3D orbit component retained in source alongside static optical plates. |
| **Language Explorer** | `/languages` | Inspect 11 application locales (4 primary benchmark + 7 exploratory Indic), script families, and API locale-code differences (`od-IN` vs. `or-IN`). | Capability matrix | Only Prism has historical smoke checks across `11/11` locales; other products tested in subsets. |
| **Guided Judge Demo** | `/demo` | Immersive 2.5-minute self-guided walkthrough covering problem framing, uncertainty policies, limits, and disclosures. | Offline / synthetic | Runs completely offline without credentials. |
| **Research & Disclosures** | `/research` | Displays frozen protocol constants (`APPROVED_PLAN_SHA256 = None`), verified DOIs, product evidence, and explicit non-claims. | Evidence registry | Live calibration & empirical certification remain **pending**. |

---

## Judge Walkthrough (60–90 Seconds)

1. **Open Viveka AI Home (`/`)** — Observe the emerald V-prism landing experience, language switcher (`EN`/`TA`/`HI`/`KN`), light/dark toggle, and honest prototype disclosures.
2. **Select a language** — Switch between English, Tamil (`தமிழ்`), Hindi (`हिन्दी`), and Kannada (`ಕನ್ನಡ`). Locale persists via `localStorage` with private-browsing fallback.
3. **Analyze an ambiguous request ([`/playground`](https://viveka-ai-lyart.vercel.app/playground))** — Run a dual-intent scenario (or an authorized live prompt if separately gated Mode B judge access is enabled; never share private access codes).
4. **Inspect competing intents** — Compare top-1 vs. runner-up probability bars, top-2 margin, and explicit `REVIEW` status — note `Calibrated: Unavailable`.
5. **Read the advisory explanation** — Review the `sarvam-105b` note explaining *why* `REVIEW` was emitted, bound to the decision contract with zero override authority.
6. **Respond to clarification** — Choose an interpretation or *"None of these"*; confirm the original `REVIEW` verdict stays unchanged and inspect/download the unsigned SHA-256 receipt.
7. **Review extracted document content** — Open the Document pathway to verify untrusted extraction (`UNTRUSTED EXTRACT · Review required`) before downstream analysis.
8. **Explore Voice (`/voice`)** — Run the scripted offline preview (and click **Verify raw audio blocked**) or test the gated live voice flow where authorized.
9. **Explore Reliability concepts (`/lab` & `/stories/transfer`)** — Adjust `T` and target coverage (`80%`/`90%`/`95%`) in the Lab and play the ₹10,000 Tamil branching story, noting `Synthetic demonstration` labels throughout.

*Detailed walkthrough:* [`docs/DEMO-GUIDE.md`](docs/DEMO-GUIDE.md)

---

## System Architecture

<p align="center">
  <img src="assets/release/viveka-architecture.svg" alt="Viveka AI System Architecture Diagram — Vercel Hobby Frontend, Render Free Python Backend, Upstash Redis Free Atomic Lua Ledger (or local JSONL), Reliability Core, and Sarvam Providers" width="100%" />
</p>

```mermaid
flowchart LR
  UI["React 19 + Vite Frontend\n(Vercel Hobby · frontend/src/)"] -->|"fetch /api/v2/*\n(offline, keyless)"| WA["Render Free · web_adapter.py\nMode A: PUBLIC_OFFLINE_ONLY=1"]
  UI -.->|"fetch /api/v2/live/*\n(separately gated Mode B)"| LS["Render Free · live_server.py\npre-body auth + rate/conc limits"]
  LS --> LEDGER["Durable Budget Ledger\nUpstash Redis Lua (Render Free)\nor fcntl.flock JSONL (local/disk)"]
  WA --> CORE["Reliability & Governance Core\nviveka_v2_api · decide() · science/"]
  LS --> CORE
  CORE --> FIX["Offline Fixtures\n33 curated + synthetic data"]
  CORE -.->|"httpx · 0 retries"| SARVAM["Sarvam AI APIs\nPrism · 105B · Saaras · Bulbul · Doc AI"]
  CORE --> AUTH["ExecutionAuthorization\ncan_execute_external_action = False"]
```

Deployed topology uses **Vercel Hobby** (`https://viveka-ai-lyart.vercel.app`), **Render Free** (`https://viveka-ai-v2.onrender.com`, currently running Mode A offline-only), and **Upstash Redis Free** (atomic single-key Lua micro-INR ledger for separately gated Mode B — never ephemeral disk on Render Free). Local/disk-backed live runs also support the POSIX `fcntl.flock` JSONL ledger. No SQL database, message queue, or microservice cluster exists. *Full route table and module map:* [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## Sarvam AI Integration

<p align="center">
  <img src="assets/release/viveka-sarvam-matrix.svg" alt="Sarvam AI 11-Product Evidence Matrix separating V2 live-wired, adapter/separate evidence, and experimental/not integrated products" width="100%" />
</p>

Portal recognition is **never** treated as proof of technical integration. Every Sarvam product is classified strictly by verified source and runtime evidence:

| Product | Model / Mechanism | Current Classification | Evidence Scope |
| --- | --- | --- | --- |
| **Sarvam Prism** | `sarvam-prism` (`POST /v2/systemone`) | **Integrated · Live API Tested** | V2 Playground & Voice; CP40-L (`2/2`), CP41-P (`4/4`), plus `40` historical smoke calls across `11/11` locales. Uncertified. |
| **Sarvam 105B** | `sarvam-105b` (`POST /v2/chat/completions`) | **Integrated · Live API Tested** | Advisory-only (`reasoning_effort="none"`, `max_tokens=512`); CP40-L (`2/2`), CP41-P (`4/4`), `3` historical attempts (`2` early fails preserved). |
| **Saaras v4 (STT)** | `saaras:v4` (`POST /speech-to-text`) | **Integrated · Live API Tested** | V2 Voice (≤30 s); CP40-L (`2/2`: `kn-IN`, `od-IN`), CP41-P (`1/1`: `kn-IN`), `1` historical smoke call. Confirmation required. |
| **Bulbul v4 Flash (TTS)** | `bulbul:v4-flash` (`POST /text-to-speech`) | **Integrated · Live API Tested** | V2 Voice (`ApprovedSpeechScript` only); CP40-L (`2/2`), CP41-P (`1/1`), `1` historical smoke call. **Rule `C-04`:** do not publish raw audio. |
| **Document AI (Vision)** | `sarvam-vision-v1` (async parse/status/results) | **Integrated · Live API Tested (Default Cap 0)** | V2 Playground PDF/image extraction; CP41-P (`1/1` clinic note PDF), `1` historical smoke job. `trusted=False`; 8-day retention. |
| **Mayura / Translate** | `mayura:v1` (`POST /translate`) | **Historical Standalone · Offline Route** | Adapter verified + legacy `/api/translate/preview`; `1` historical `hi-IN → en-IN` call. Not wired into V2 live UI. |
| **Dictate** | `dictate-v1-2026-11-05` (`POST /v2/dictate`) | **Historical Standalone · Offline Route** | Adapter verified + legacy `/api/dictate/note` (`od-IN → or-IN` split); `1` historical owner WAV call. Non-overriding. |
| **Content Studio (Dubbing)** | `POST /dubbing/jobs` (6-step async REST) | **Historical Standalone · Publication Blocked** | `1` private `15s` `en-IN → ta-IN` job (`10` req + `1` blocked); owner accepted audio, **automated check failed**, web-editor MP4 exports failed, `publication = blocked`. |
| **Voice Agents (Samvaad)** | `@sarvam/voice-agents-embed` + Tests API | **Offline Demo · Experimental** | Offline bridge (`voice_agent_bridge.py`). Manual Indus `v2` sim `2/3` (Kannada closing regressed to English). `0` live Tests API runs. |
| **Token Factory** | `clef` / `glm5.3-flash` | **Excluded (Audit Only)** | `integrations/token_factory.py` retained live-blocked for audit; `0` live calls. |
| **Indus Cowork** | Interactive MCP consumer | **Not Integrated** | No public app-to-Cowork client API; intentionally skipped (no dummy wrapper). |

*Full matrix, model quirks, and historical failures:* [`docs/SARVAM-INTEGRATIONS.md`](docs/SARVAM-INTEGRATIONS.md)

---

## Scientific Foundation

<p align="center">
  <img src="assets/release/viveka-science-pipeline.svg" alt="Three distinct statistical quantities: Automation Coverage, Selective Risk, and Conformal Set Coverage" width="100%" />
</p>

Viveka AI separates three quantities that are frequently conflated in AI reliability claims:

- **Automation coverage ($\phi$):** Fraction of requests auto-accepted at cutoff $\tau$.
- **Selective risk ($R$):** $P(\text{top-1 wrong} \mid \text{accepted})$ — target $r^* = 5\%$ screened via exact one-sided **Clopper–Pearson** bounds on disjoint `cal-B` (with two-sided **Wilson 95%** checks on held-out test). When `accepted == 0`, selective risk is mathematically undefined (`null` / `"Unavailable"`).
- **Conformal set coverage ($1 - \alpha$):** $P(\text{true label} \in C(x))$ at nominal $\alpha = 0.10$ using **Mondrian APS** (primary) and **LAC** (comparator) prediction sets. Set coverage does **not** bound top-1 accepted error.
- **Predictive entropy & temperature scaling:** Shannon entropy $H(p) = -\sum_i p_i \log p_i$ summarizes spread across intents; scalar temperature scaling $q_i \propto p_i^{1/T}$ ($T > 0$) adjusts sharpness monotonically without altering argmax ranking or top-1 accuracy.

**Mandatory Scientific Disclosures:**
- Live predictions remain **uncertified** (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages).
- Live calibration is **unavailable**; empirical held-out validation remains **pending**.
- Interactive **Stories** and **Reliability Lab** data are **synthetic illustrations** — not Sarvam benchmark measurements.
- Conformal demonstrations do **not** establish measured coverage guarantees.
- Human confirmation records user intent separately and **does not certify** prediction correctness.

*Detailed equations and verified primary-source DOIs:* [`docs/RESEARCH-METHODOLOGY.md`](docs/RESEARCH-METHODOLOGY.md)

---

## Technology Stack

| Layer | Technologies Verified from Manifests & Source |
| --- | --- |
| **Frontend** | React `19.0`, TypeScript `5.7`, Vite `6.2`, CSS Custom Properties (`tokens.css` / `app.css`), bundled OFL fonts (`@fontsource/inter`, `@fontsource/noto-sans-{tamil,devanagari,kannada}`), Three.js `0.174` (optional 3D showcase component) |
| **Backend** | Python `3.11+` (`3.12` in Docker), standard library `ThreadingHTTPServer`, `httpx >= 0.27`, `numpy >= 1.26`, `scipy >= 1.12`, `pandas >= 2.2` (offline/legacy), Upstash Redis Free atomic Lua ledger (remote Mode B) or POSIX `fcntl.flock` JSONL ledger (local/disk) |
| **Legacy UI (Preserved)** | Streamlit `>= 1.58`, Altair `>= 5.0` (`streamlit_app.py`, `src/conformaindic/ui/`) |
| **AI & Language Services** | Sarvam AI (`sarvam-prism`, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, `sarvam-vision-v1`, plus offline adapters for `mayura:v1` & `dictate-v1-2026-11-05`) |
| **Testing & QA** | `pytest >= 8.0`, Node `--experimental-strip-types --test`, headless Chrome CDP verification scripts (`scripts/cp42_verify_journeys.mjs`, `scripts/visual_regression_v2.mjs`) |
| **Security** | Constant-time `hmac.compare_digest` token auth, pre-body auth rejection, sliding-window rate limits, auth-failure throttling, bounded concurrency semaphore, CSP, `Permissions-Policy`, opt-in HSTS |
| **Deployment** | **Vercel Hobby** (`frontend/dist`) + **Render Free** (Python Docker `web_adapter` / gated `live_server`) + **Upstash Redis Free** (durable Lua ledger for Mode B; Mode A offline-only currently active) |

---

## Security & Responsible AI

- **Server-side credentials only:** `SARVAM_API_KEY` and `LIVE_ACCESS_TOKEN` are never sent to the browser, stored in `localStorage`, or written to logs.
- **Pre-body authentication & brute-force defense:** Missing/invalid tokens return `401` before buffering uploads; per-IP failed-auth throttling blocks token guessing without locking out valid judges.
- **Rate, concurrency & spend controls:** Sliding-window per-client rate limiter (`429` + `Retry-After`), non-blocking concurrency semaphore, durable pre-send reservations (Upstash Redis atomic Lua micro-INR ledger with strict schema/TTL/type fail-closed checks on Render Free, or `fcntl.flock` JSONL ledger on local/disk runs), finite `LIVE_GLOBAL_MAX_EST_INR` cap, `0` automatic retries, and `504 PROVIDER_TIMEOUT` handling.
- **Fail-closed remote binding:** `live_server.py` refuses non-loopback binding unless remote opt-in, ≥16-char access token, a durable ledger (`UPSTASH_REDIS_REST_URL`+`UPSTASH_REDIS_REST_TOKEN` or `LIVE_SESSION_LEDGER_PATH`, never both), expiry timestamp, and finite positive INR cap are all configured.
- **Untrusted document quarantine & non-override:** Document extracts carry `trusted=False` and injection flags; neither `sarvam-105b` nor `dictate` nor clarification choices can override `decide()` or enable external actions.
- **Not claimed:** No SOC 2, ISO 27001, HIPAA, GDPR, or production security certification is claimed.

*Full security architecture & hygiene report:* [`docs/SECURITY.md`](docs/SECURITY.md)

---

## Quick Start

Requires **Python 3.11+** and **Node.js 20+** (tested locally on Node 24). **Zero API keys or paid credits are required for offline exploration.**

```bash
# 1. Clone the repository
git clone https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026.git
cd Sarvam-Year-End-Hackathon-2026

# 2. Python environment & dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Frontend build
cd frontend
npm ci
npm run build
cd ..

# 4. Start offline Viveka AI V2 (serves built UI + /api/v2/*, zero live calls)
env -u SARVAM_API_KEY \
  CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 \
  CONFORMAINDIC_SERVE_STATIC=1 \
  CONFORMAINDIC_ADAPTER_HOST=127.0.0.1 \
  CONFORMAINDIC_ADAPTER_PORT=8790 \
  PYTHONPATH=src python3 -B -m conformaindic.web_adapter
```

Open **`http://127.0.0.1:8790`**.

*Full setup (including dev HMR, live-mode configuration, and legacy Streamlit preview):* [`docs/QUICKSTART.md`](docs/QUICKSTART.md)

---

## Environment Configuration

Copy [`.env.example`](.env.example) to `.env` for local live testing (`.env` is gitignored — **never commit real credentials**).

| Variable | Mode | Purpose |
| --- | --- | --- |
| `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY` | Offline (default `1`) | Hard-disables live provider paths and strips `SARVAM_API_KEY`. |
| `CONFORMAINDIC_SERVE_STATIC` | Both (`1` to serve UI) | Serves `frontend/dist` directly from the Python HTTP server. |
| `CONFORMAINDIC_ADAPTER_HOST` / `PORT` | Both (`127.0.0.1` / `8790`) | Bind address and port (`PORT` also supported for containers). |
| `SARVAM_API_KEY` | Live only (required) | Server-side Sarvam API subscription key. |
| `LIVE_ACCESS_TOKEN` | Remote live (required, ≥16 chars) | Private judge/operator token checked in constant time. |
| `CONFORMAINDIC_LIVE_MODE` | Live only (`1`) | Explicitly enables `/api/v2/live/*` routes on `live_server.py`. |
| `CONFORMAINDIC_ALLOW_REMOTE_LIVE` | Remote live (`1`) | Required opt-in for binding `live_server.py` to non-loopback hosts. |
| `UPSTASH_REDIS_REST_URL` / `TOKEN` | Remote live (Mode B, Render Free) | Exact HTTPS Upstash Redis REST endpoint and printable-ASCII secret token (preferred durable atomic Lua ledger on ephemeral Render Free; never set alongside `LIVE_SESSION_LEDGER_PATH`). |
| `UPSTASH_REDIS_LEDGER_KEY` | Remote live (optional) | Redis hash key (default `viveka:cp44:judge_ledger`). |
| `LIVE_SESSION_LEDGER_PATH` | Disk-backed live only | Persistent JSONL path for `fcntl.flock` accounting (do **not** use on Render Free or alongside Upstash). |
| `LIVE_EXPIRES_AT_UTC` | Remote live (required) | Strict ISO-8601 UTC authorization expiry timestamp. |
| `LIVE_GLOBAL_MAX_EST_INR` | Remote live (required) | Positive finite INR estimated-spend ceiling (`nan`/`inf` rejected). |
| `CONFORMAINDIC_ENABLE_HSTS` | Optional (`1`) | Adds `Strict-Transport-Security` header behind HTTPS proxy. |
| `CONFORMAINDIC_CORS_ORIGINS` | Optional | Comma-separated allowed CORS origins for split frontend/backend hosts. |

---

## Testing & Verification

Test results below are preserved verbatim from their respective verified checkpoints — **unrelated runs are never aggregated**.

| Verification Layer | Checkpoint / Revision | Result | Scope & Notes |
| --- | --- | --- | --- |
| **Python Regression Suite** | CP41 (`b816ec1` base) | `1,209 passed, 7 skipped` (`60.47s`) | Unit, integration, governance, adversarial, `fcntl.flock` ledger, mocked `httpx.MockTransport`, worker-digest checks. *(Historical Codex recovery snapshot reported `1,218 passed, 7 skipped` — not re-run in CP45.)* |
| **Frontend Unit Tests** | CP41 / CP42 (`b816ec1`) | `11 passed, 0 failed` | `npm run test:unit` (`labMath.test.ts`, `scientificHelpers.test.ts`). |
| **Frontend Build / Typecheck** | CP41 (`b816ec1`) | `PASS` (`tsc --noEmit && vite build`) | Production bundle built cleanly with zero TypeScript errors. |
| **Headless Chrome Journeys** | CP42 (`a0d0eb3`) | `14 / 14 passed` | 7 routes × 4 viewports (`1440 / 1280 / 768 / 390 px`), `0` overflow, `0` console errors, `0` external requests. |
| **Historical Live Provider (CP40-L)** | `6145574` | `8 / 8 HTTP 200` | `sarvam-prism` (2), `sarvam-105b` (2), `saaras:v4` (2), `bulbul:v4-flash` (2); ledger exhausted & frozen. |
| **Historical Live Acceptance (CP41-P)** | `5870f46` | `11 / 11 ops HTTP 200` | `sarvam-prism` (4), `sarvam-105b` (4), `saaras:v4` (1), `bulbul:v4-flash` (1), `sarvam-vision-v1` (1); ledger exhausted & frozen. |
| **CP45 Docs & Hygiene Verification** | `docs/cp45-final-github-release` | See [`CP45-FINAL-REPORT.md`](CP45-FINAL-REPORT.md) | Secret scan, `.gitignore` audit, link checks, SVG visual inspection, offline reproducibility checks. |

*Full breakdown:* [`docs/TESTING-AND-VERIFICATION.md`](docs/TESTING-AND-VERIFICATION.md)

---

## Demonstration & Screenshots

### Cinematic Product Film *(03:00 · 1080p · External Google Drive Link)*

<p align="center">
  <a href="https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing" target="_blank" rel="noopener noreferrer">
    <img src="assets/release/viveka-film-thumbnail.png" alt="Viveka AI Product Film Thumbnail — click to watch 03:00 film on Google Drive" width="760" />
  </a>
</p>

<p align="center">
  <strong><a href="https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing" target="_blank" rel="noopener noreferrer">Watch Demo Film (03:00 · Google Drive) ↗</a></strong>
</p>

<p align="center">
  <sub>
    <em>180 s 1080p product film hosted externally on Google Drive (large MP4 files are intentionally excluded from Git). Combines conceptual crystalline opening/closing footage, real offline app screen captures, prerecorded live evidence screenshots (CP40-L / CP41-P), and a short authentic live Bulbul Kannada audio excerpt (raw Bulbul audio is not redistributed separately per <code>C-04</code>).</em>
  </sub>
</p>

### Genuine Application Screenshots

| Surface | Evidence Label | Preview |
| --- | --- | --- |
| **Home (Light, 1440px)** | Offline / Synthetic UI | <img src="assets/release/screen-home-light.webp" alt="Viveka AI Home screen" width="420" /> |
| **Playground (Live EN, CP41-P)** | **Prerecorded Live API** (`sarvam-prism` + `sarvam-105b`, uncertified) | <img src="assets/release/screen-playground-live-en.webp" alt="Live Sarvam Prism and 105B analysis in Playground" width="420" /> |
| **Document AI Extraction (CP41-P)** | **Prerecorded Live API** (`sarvam-vision-v1`, synthetic PDF, `trusted=False`) | <img src="assets/release/screen-docai-extract.webp" alt="Document AI untrusted extract review in Playground" width="420" /> |
| **Branching Story (Scene 1)** | **Synthetic Illustration** (*The ₹10,000 Misunderstanding*) | <img src="assets/release/screen-story-s1.webp" alt="Tamil branching story scene 1" width="420" /> |
| **Interactive Lab (Threshold)** | **Synthetic Illustration** (not empirical results) | <img src="assets/release/screen-lab-threshold.webp" alt="Interactive Lab threshold histogram" width="420" /> |
| **Optical Prism Showcase** | **Conceptual Illustration** (Stage 01/05) | <img src="assets/release/screen-showcase-prism.webp" alt="Optical study prism showcase" width="420" /> |
| **Viveka Voice (Offline Mode)** | **Offline Demonstration** (zero mic bytes sent) | <img src="assets/release/screen-voice-offline.webp" alt="Viveka Voice offline preview screen" width="420" /> |

---

## Limitations & Future Work

**Current Limitations (Genuine & Open):**
- **Zero empirical certification:** `APPROVED_PLAN_SHA256 = None` (`0/11` certified languages); no held-out benchmark evaluation executed.
- **Draft Indic UI translations:** Tamil, Hindi, and Kannada copy in `frontend/src/lib/i18n.ts` awaits native-speaker review; some secondary prose remains English.
- **Single-clip / subset live scope:** Only `sarvam-prism` was smoke-checked across all `11/11` locales; other products were tested in specific subsets only.
- **Provider & quota constraints:** Live endpoints depend on Sarvam availability, external quotas, and exhausted/separate one-shot ledgers; no programmatic balance query endpoint exists.
- **Live Mode B separately gated:** Public offline preview ([`viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app)) and demo film ([Google Drive](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing)) are published; Render Free currently runs Mode A offline-only. Live Mode B remains disabled pending Redis ledger integrity verification and explicit owner activation.
- **Content Studio & Voice Agents gaps:** Content Studio web-editor MP4 exports failed and the REST `15s` run failed automated text preservation (`publication = blocked`); Voice Agents Kannada closing regressed to English in manual dashboard simulation.

**Future Work (Separate from Completed Scope):**
- Freeze and execute an owner-approved held-out multilingual benchmark (MASSIVE 1.1 parallel splits).
- Complete native-speaker review of all Indic UI copy and story transcripts.
- Re-evaluate Voice Agents with localized closing enforcement in live Tests API.
- Run independent accessibility (VoiceOver / WCAG) and cross-browser Safari Private Browsing verification.

*Full details:* [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md)

---

## Hackathon Context & Developer

- **Event:** Sarvam AI Year-End Hackathon 2026 (Open Initiative Track)
- **Team:** ProDevs
- **Developer:** **Mithran A** (solo developer) — [GitHub @Mithran-07](https://github.com/Mithran-07)
- **Evolution:** Evolved from **ConformaIndic** (*"ConformaIndic — Stop confident AI mistakes before they become real-world actions."*, preserving `APPROVED_PLAN_SHA256 = None`, `APPROVED_DUBBING_MANIFEST_SHA256 = None`, and `APPROVED_VOICE_MANIFEST_SHA256 = None`) through multi-product smoke verification, CP30–CP36 design exploration, and **Viveka AI V2** (`React 19 + Vite` frontend, live-hardened Python backend, and CP40–CP45 release preparation).

---

## Documentation Map

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Source-verified architecture, routes, state & ledger design
- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — Offline & opt-in live setup guide
- [`docs/SARVAM-INTEGRATIONS.md`](docs/SARVAM-INTEGRATIONS.md) — 11-product integration & evidence matrix
- [`docs/RESEARCH-METHODOLOGY.md`](docs/RESEARCH-METHODOLOGY.md) — Uncertainty math, disclosures & DOIs
- [`docs/SECURITY.md`](docs/SECURITY.md) — Auth, rate limits, spend caps & repo hygiene report
- [`docs/TESTING-AND-VERIFICATION.md`](docs/TESTING-AND-VERIFICATION.md) — Checkpoint-matched test & live QA records
- [`docs/DEMO-GUIDE.md`](docs/DEMO-GUIDE.md) — Judge walkthrough, live vs. offline notes & screenshots
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) — Known limitations & future work
- [`docs/EVIDENCE-INDEX.md`](docs/EVIDENCE-INDEX.md) — Claim-to-source & hackathon criteria evidence matrix
- [`CHANGELOG.md`](CHANGELOG.md) — Milestone history (Day 1 → CP45)
- [`CP45-FINAL-REPORT.md`](CP45-FINAL-REPORT.md) — CP45 release preparation & approval gate report

---

## Acknowledgments & Licensing

- Built with **Sarvam AI** APIs and developer documentation.
- References the **Amazon MASSIVE 1.1** benchmark taxonomy (**CC BY 4.0**, FitzGerald et al. 2022; derived from **SLURP**, Bastianelli et al. 2020) — raw utterances and archives are excluded from this repository. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- Bundled frontend fonts (`Inter`, `Noto Sans Tamil`, `Noto Sans Devanagari`, `Noto Sans Kannada`) ship with SIL Open Font License notices under `frontend/public/assets/licenses/`.
- **License status:** A root `LICENSE` file is **intentionally withheld** pending owner confirmation of Sarvam Terms of Service, Bulbul audio non-publication (`C-04`), and hackathon IP rules (`C-06` / `OD-6`). Do not assume an open-source license grant for original code until an approved `LICENSE` file is committed by the owner.
