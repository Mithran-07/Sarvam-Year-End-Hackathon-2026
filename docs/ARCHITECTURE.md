# Viveka AI — System Architecture

> Source-verified directly from `feature/viveka-ai-v2-frontend` (`b816ec1`). No databases, queues, or microservices are invented.

<p align="center">
  <img src="../assets/release/viveka-architecture.svg" alt="Viveka AI System Architecture" width="100%" />
</p>

## 1. Component Layers

| Component | Path | Responsibility |
| --- | --- | --- |
| **React 19 + Vite Frontend** | `frontend/src/` | SPA routing (`/` → `/demo`), `EN`/`TA`/`HI`/`KN` UI copy (`i18n.ts`), light/dark themes (`tokens.css`, `app.css`), bundled OFL WOFF2 fonts, `AbortController`-managed typed client (`lib/api.ts`). |
| **Offline HTTP Adapter** | `src/conformaindic/web_adapter.py` | Python `ThreadingHTTPServer`. Forces `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, strips `SARVAM_API_KEY`, emits CSP + `Permissions-Policy: microphone=()`, serves `frontend/dist` and `/api/v2/*` offline routes. |
| **Opt-In Live HTTP Server** | `src/conformaindic/live_server.py` | Separate entrypoint enabling `/api/v2/live/*` only when `CONFORMAINDIC_LIVE_MODE=1`. Adds pre-body auth check, constant-time `hmac.compare_digest`, per-IP auth-failure throttle, sliding-window rate limiter, bounded concurrency semaphore, `Permissions-Policy: microphone=(self)`, opt-in HSTS, and fail-closed non-loopback remote-bind guard. |
| **V2 Offline API Layer** | `src/conformaindic/viveka_v2_api.py` | Thin adapter connecting React screens to `app_service`, `science/`, `data/`, and `governance/` with explicit provenance tags (`SYNTHETIC_DEMONSTRATION`, `OFFLINE_FIXTURE_NOT_LIVE_API`, `PENDING_EVALUATION`, `UNAVAILABLE`). |
| **V2 Live Orchestrator** | `src/conformaindic/viveka_live.py` | Consent-gated, non-retrying live orchestration for `sarvam-prism`, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, and `sarvam-vision-v1` with durable `fcntl.flock` JSONL pre-send reservations and sanitized error reporting. |
| **Governance & Receipts** | `src/conformaindic/governance/` | Pure deterministic `decide()` (`ACCEPT | REVIEW | ABSTAIN`), typed `ExecutionAuthorization(can_execute_external_action=False)`, and canonical UTF-8 sorted-key SHA-256 receipts (`integrity.py`, unsigned local consistency only). |
| **Scientific Engine** | `src/conformaindic/science/` | Probability validation, scalar temperature scaling (`calibration.py`), Mondrian APS/LAC conformal sets (`conformal.py`), Clopper–Pearson/Wilson selective-risk screening (`selective_risk.py`), synthetic Lab simulations (`synthetic.py`), protocol constants (`p0_protocol.py`, `p0_evidence.py`). |
| **Sarvam Provider Adapters** | `src/conformaindic/integrations/` | Typed `httpx` clients + offline mock fixtures for 7 smoke-verified adapters plus `content_studio*.py`, `voice_agents*.py`, `voice_agent_bridge.py`, and excluded audit-only `token_factory.py`. |
| **Legacy Streamlit UI (Preserved)** | `streamlit_app.py`, `src/conformaindic/ui/` | Earlier CP18–CP35 Streamlit prototype preserved intact for historical reference and regression tests. |
| **Private Prism Handoff UI** | `private_prism_app.py`, `src/conformaindic/private_demo/` | Air-gapped offline draft/receipt export-import UI; live execution button permanently disabled in UI. |

## 2. Frontend Routes (`frontend/src/App.tsx`)

| Route | Screen | Mode |
| --- | --- | --- |
| `/` | `HomeScreen` | Light/dark hero, optical study prism, outcome preview |
| `/playground` | `PlaygroundScreen` | Offline fixtures, synthetic scenarios, Document AI extract, gated live Prism + 105B |
| `/stories` | `StoriesLibraryScreen` | Story library |
| `/stories/transfer` | `FlagshipStoryScreen` | Immersive 6-scene Tamil ₹10,000 branching story |
| `/lab` | `LabScreen` | Threshold, Temperature, Conformal, Mondrian APS, Risk–coverage, Policies |
| `/showcase` | `ShowcaseScreen` | 5-stage optical prism showcase |
| `/voice` | `VoiceScreen` | Scripted offline preview & gated live Voice loop |
| `/languages` | `LanguagesScreen` | 11-locale capability matrix |
| `/research` | `ResearchScreen` | Frozen protocol constants, DOIs, limitations |
| `/demo` | `GuidedDemoScreen` | Immersive 2.5-minute guided judge tour |

## 3. Verified API Endpoints

### Offline V2 Routes (`viveka_v2_api.py`)
- `GET /api/v2/capabilities` — Runtime mode, provenance, offline fixture counts
- `GET /api/v2/scenarios` — Curated scenarios & fixtures
- `GET /api/v2/languages` — 11-locale capability registry
- `GET /api/v2/research/evidence` — Protocol constants & product registry
- `GET /api/v2/stories/transfer` · `POST /api/v2/stories/transfer/step` — Branching story state
- `POST /api/v2/playground/analyze` · `POST /api/v2/playground/clarify`
- `POST /api/v2/receipt/verify` · `POST /api/v2/history/restore`
- `POST /api/v2/voice/transcribe` · `POST /api/v2/voice/respond` *(scripted offline)*
- `POST /api/v2/lab/{threshold,temperature,conformal,risk-coverage,policies}` · `GET /api/v2/lab/mondrian`

### Gated Live V2 Routes (`live_server.py` + `viveka_live.py`)
- `GET /api/v2/live/capabilities` — Shared-locked remaining caps, affordability & retention policy
- `POST /api/v2/live/playground/analyze` · `POST /api/v2/live/playground/clarify`
- `POST /api/v2/live/voice/transcribe` · `POST /api/v2/live/voice/synthesize`
- `POST /api/v2/live/document/extract` *(default `max_doc_ai_calls=0` unless explicitly authorized)*

### Legacy / Supporting Routes (`web_adapter.py`)
- `GET /api/{health,bootstrap,audio/sample,evidence,readiness,design-system}`
- `POST /api/{evaluate,clarify,voice/intake,document/intake,translate/preview,dictate/note}`

## 4. Persistence & Hosting Status

- **Persistence:** Local file-based JSONL ledger guarded by POSIX `fcntl.flock` + `fsync`, plus browser-side `localStorage` (theme, UI locale) and `sessionStorage` (up to 20 verified unsigned receipts).
- **No external infra:** No Postgres, SQLite server, Redis, Kafka, Celery, or cloud microservice cluster exists.
- **Hosting (Pending CP44):** Final public HTTPS reverse proxy, hosting provider, and persistent ledger volume details will be recorded after CP44 completes.
