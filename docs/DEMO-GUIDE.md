# Viveka AI — Judge Demo Guide & Screenshot Catalog

## 1. Quick Evaluation Modes

| Mode | Access | Network / Credentials | What Judges See |
| --- | --- | --- | --- |
| **Offline Public Exploration** | [`https://viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app) · [`/playground`](https://viveka-ai-lyart.vercel.app/playground) (or local `http://127.0.0.1:8790`) | **Zero API key, zero live calls** | Curated 33-fixture Playground, Story, Lab, Showcase, Languages, Research, Guided Demo, scripted Voice preview. Unmatched custom prompts honestly return `UNAVAILABLE`. |
| **Authorized Live Mode (Separately Gated)** | Same Vercel UI paired with `https://viveka-ai-v2.onrender.com` *(currently live in Mode A offline-only; Mode B not yet activated)* | Server-side `SARVAM_API_KEY` + private `LIVE_ACCESS_TOKEN` *(never published in README)* + Upstash Redis Free durable ledger | Real `sarvam-prism`, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, and (if explicitly enabled) `sarvam-vision-v1` under strict atomic Lua budgets. |

> **Architecture note:** Deployed public hosting uses **Vercel Hobby** (React/Vite frontend), **Render Free** (Python Docker backend, Mode A offline-only by default), and **Upstash Redis Free** (atomic Lua integer micro-INR ledger for separately gated Mode B). Local/disk-backed runs also support POSIX `fcntl.flock` JSONL ledgers.

## 2. Step-by-Step Walkthrough (9 Steps)

1. **Open Home (`/`):** Inspect the emerald V-prism landing experience, dark/light toggle, and prototype disclosures.
2. **Select a Language:** Switch header locale between `EN`, `தமிழ்`, `हिन्दी`, and `ಕನ್ನಡ`. Confirm persistence across page reload.
3. **Open Playground (`/playground`):** Select an ambiguous multi-intent request (e.g., *"Cancel my Friday dentist appointment and order pizza tonight"* or *"Remind me at 6 PM and add milk"*).
4. **Inspect Competing Intents:** Review full probability bars (`top-1` vs. runner-up), top-2 margin, `Decision: REVIEW`, and `Calibrated: Unavailable`.
5. **Read Sarvam 105B Advisory:** Confirm the explanation describes *why* `REVIEW` was triggered without overriding the verdict.
6. **Respond to Clarification:** Pick one of the top-2 options, *"Both / multiple parts apply"*, or *"None of these — needs manual review"*. Verify `REVIEW` remains intact and inspect/download the unsigned SHA-256 JSON receipt.
7. **Review Document AI Extraction:** Switch to the `Document (PDF / Image)` tab (when enabled in live mode) or inspect `UNTRUSTED EXTRACT · Review required` evidence (`wfC1_doc_ai_extracted.png`) before loading extracted text into Playground.
8. **Explore Voice (`/voice`):** In offline mode, run **Start preview** and click **Verify raw audio blocked** to see fail-closed behavior. In authorized HTTPS live mode, record ≤30 s → confirm transcript → run Prism + 105B → play approved Bulbul reply.
9. **Explore Reliability Lab (`/lab`) & Story (`/stories/transfer`):** Play *The ₹10,000 Misunderstanding* (`1×`/`2×`, captions `EN`/`TA`/`HI`/`KN`, Accept/Clarify/Escalate branches) and adjust `T` and target coverage (`80%`/`90%`/`95%`) in the Lab — all clearly labeled **`Synthetic demonstration`**.

## 3. Product Demo Film *(03:00 · 1080p · External Google Drive Link)*

<p align="center">
  <a href="https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing" target="_blank" rel="noopener noreferrer">
    <img src="../assets/release/viveka-film-thumbnail.png" alt="Viveka AI Product Film Thumbnail — click to watch on Google Drive" width="680" />
  </a>
</p>

- **Public Demo Film:** [`https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing`](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing) (`180 s` `1080p`, hosted externally on Google Drive; large MP4 masters are intentionally excluded from Git).
- **Also accessible in-app:** The Home page **Watch Demo** button opens this external Google Drive link directly without adding automatic network requests on offline page load; the local poster remains available as an optional thumbnail preview.
- **Labeling distinction:** The film combines conceptual crystalline opening/closing footage, real offline app screen captures, prerecorded live evidence screenshots (CP40-L/CP41-P), and a short authentic live Bulbul Kannada audio excerpt (raw Bulbul audio is not redistributed separately per `C-04`).

## 4. Genuine Screenshot Inventory & Evidence Labels

| File | Viewport / Mode | Evidence Category |
| --- | --- | --- |
| `assets/release/screen-home-light.webp` | Home (`1280×800` webp from `1440px`) | **Offline / Synthetic UI** |
| `assets/release/screen-playground-live-en.webp` | Playground EN (CP41-P) | **Prerecorded Live API** (`sarvam-prism` + `sarvam-105b`, uncertified) |
| `assets/release/screen-docai-extract.webp` | Document AI extract (CP41-P) | **Prerecorded Live API** (`sarvam-vision-v1`, synthetic PDF, `trusted=False`) |
| `assets/release/screen-story-s1.webp` | Story Scene 1 (Tamil) | **Synthetic Illustration** |
| `assets/release/screen-lab-threshold.webp` | Interactive Lab (Threshold) | **Synthetic Illustration** |
| `assets/release/screen-showcase-prism.webp` | Optical Prism Showcase (`01/05`) | **Conceptual Illustration** |
| `assets/release/screen-voice-offline.webp` | Viveka Voice (offline) | **Offline Demonstration** (zero mic bytes sent) |

Additional historical captures reside in `docs/v2/cp40-live-evidence/`, `docs/v2/cp41p-live-evidence/`, `docs/v2/visual-audit/runs/`, and `docs/screenshots/` (legacy Streamlit UI & sanitized Indus crops).
