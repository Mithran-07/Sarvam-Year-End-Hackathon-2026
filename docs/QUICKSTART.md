# Viveka AI — Quick Start Guide

> **Public Offline Preview:** [`https://viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app) · **Playground:** [`https://viveka-ai-lyart.vercel.app/playground`](https://viveka-ai-lyart.vercel.app/playground) · **Demo Film (03:00):** [`Google Drive`](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing)
>
> Run Viveka AI V2 **completely offline** with zero API keys, zero live network requests, and zero cost. Live Sarvam access (Mode B) is separately gated behind owner activation and Upstash Redis durable budgets.

## Prerequisites

- **Python:** `3.11+`
- **Node.js:** `20+` (with `npm`; tested locally on Node `24.22.1`)
- **OS note:** POSIX `fcntl.flock` is used by `live_server.py` (macOS / Linux). Offline mode works across standard Python environments.

## 1. Clone & Install

```bash
git clone https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026.git
cd Sarvam-Year-End-Hackathon-2026

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd frontend
npm ci
npm run build
cd ..
```

## 2. Offline Mode (Recommended Default — Zero API Key)

Starts the Python adapter serving the built React frontend from `frontend/dist` and `/api/v2/*` offline routes:

```bash
env -u SARVAM_API_KEY \
  CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 \
  CONFORMAINDIC_SERVE_STATIC=1 \
  CONFORMAINDIC_ADAPTER_HOST=127.0.0.1 \
  CONFORMAINDIC_ADAPTER_PORT=8790 \
  PYTHONPATH=src python3 -B -m conformaindic.web_adapter
```

Open **`http://127.0.0.1:8790`**.

- Custom text not matching a curated fixture honestly returns `UNAVAILABLE` with `raw_top_probability: null`.
- Zero Sarvam API keys or outbound calls are used.

## 3. Frontend Development Server (Optional HMR)

With the offline Python adapter running on `127.0.0.1:8790`:

```bash
cd frontend
npm run dev
```

Vite serves the dev app on `http://localhost:5173`. Run typechecks and frontend unit tests with:

```bash
npm run typecheck
npm run test:unit
```

## 4. Offline CLI Demo & Test Suite

```bash
# 4-language CLI fixture demo
env -u SARVAM_API_KEY PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture

# Full Python offline regression suite
env -u SARVAM_API_KEY PYTHONPATH=src python3 -m pytest -q
```

## 5. Legacy Streamlit Demo (Preserved)

```bash
env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 PYTHONPATH=src streamlit run streamlit_app.py
```

## 6. Opt-In Authorized Live Mode (Loopback Only)

Requires explicit owner approval, a dedicated fresh JSONL ledger, and a valid `SARVAM_API_KEY`. Copy `.env.example` to `.env` or export environment variables securely (never commit real secrets).

```bash
CONFORMAINDIC_LIVE_MODE=1 \
CONFORMAINDIC_SERVE_STATIC=1 \
CONFORMAINDIC_ADAPTER_HOST=127.0.0.1 \
CONFORMAINDIC_ADAPTER_PORT=8795 \
LIVE_SESSION_LEDGER_PATH="/path/to/new_dedicated_ledger.jsonl" \
LIVE_GLOBAL_MAX_EST_INR="1.00" \
SARVAM_API_KEY="<your-key>" \
PYTHONPATH=src python3 -B -m conformaindic.live_server
```

- For non-loopback hosting (e.g., Render Free behind Vercel Hobby), `live_server.py` requires `CONFORMAINDIC_ALLOW_REMOTE_LIVE=1`, `LIVE_ACCESS_TOKEN` (≥ 16 characters), `LIVE_EXPIRES_AT_UTC`, finite positive `LIVE_GLOBAL_MAX_EST_INR`, and **either** `UPSTASH_REDIS_REST_URL` + `UPSTASH_REDIS_REST_TOKEN` (required on ephemeral Render Free) **or** `LIVE_SESSION_LEDGER_PATH` (disk-backed hosts only — never set both).
- Browser microphone capture (`Voice`) requires a secure context (`https://` or `http://localhost` / `127.0.0.1`).
- Document AI defaults to `max_doc_ai_calls=0` unless `LIVE_SESSION_MAX_DOC_AI_CALLS` is explicitly set.
