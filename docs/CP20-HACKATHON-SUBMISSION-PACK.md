# CP20 — Hackathon Submission Pack & Shortest Secure Deployment Path

**Team:** ProDevs · **Track:** Open Initiative · **Hackathon:** Sarvam AI Year-End Hackathon 2026  
**Milestone target:** `Building` (functional scientific application + multi-product adapters + polished UI + reproducible evidence)  
**Submission / push status:** **`PREPARED_OFFLINE — NOT SUBMITTED, NOT PUSHED, NOT DEPLOYED`**

> [!IMPORTANT]
> **Truthfulness Rule:** Use **State A** values *only* until the owner explicitly authorizes and executes the 4 ready Phase 2 live checks (`p2-sarvam-105b`, `p2-mayura-hi-en`, `p2-bulbul-kn`, `p2-doc-ai-en`). Move to **State B** *only* after pasting actual sanitized live receipts. Never claim offline adapters are verified live integrations.

---

## 1. Hackathon Project Update Form Values

### State A — Verified Right Now (Safe & Honest Today)

- **Project Name:** `ConformaIndic`
- **Tagline:** `Language-Aware Selective Routing, Mondrian Conformal Uncertainty & Fail-Closed Decision Governance for Sarvam AI`
- **Current Stage / Milestone:** `Building` — Functional local 8-workflow Reliability Command Center (`CP18`), independently verified offline (`750/750` passing tests in private workspace; `744 passed, 0 failed, 6 skipped` in clean public checkout, network-blocked), `1` live exploratory product (`Sarvam Prism`: 32 clean MASSIVE 1.1 `train` calls + 1 Day-1 `kn-IN` call, non-certified), `6` additional ratified adapters offline-verified (`MockTransport`), `11` application languages (`4` primary benchmark + `7` exploratory).
- **Sarvam Products — Live Verified (Exploratory):** `Sarvam Prism` (`sarvam-prism`, `POST /v2/systemone`) — **32 canonical 60-intent MASSIVE 1.1 `train` pilot calls (`8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`: 6 unique + 2 repeats per locale) + `1` separate Day-1 18-scenario `kn-IN` smoke call = `33` total exploratory calls** (never pooled or certified). Per-locale breakdown: `kn-IN` = 8×60-intent + 1×18-scenario; `ta-IN`, `hi-IN`, `en-US` = 8×60-intent each; 7 exploratory application languages = 0 live calls.
- **Sarvam Products — Offline Adapter Verified (Live Pending Approval):** `Sarvam 105B` (`sarvam-105b`), `Mayura` (`mayura:v1`), `Bulbul v4 Flash` (`bulbul:v4-flash`), `Document AI` (`sarvam-vision-v1`), `Saaras v4` (`saaras:v4`, speech fixture pending), `Dictate` (`dictate-v1-2026-11-05`, `or-IN` split, speech fixture pending). *Token Factory excluded (audit-only).*
- **Languages Supported in App (11):** Kannada (`kn-IN`), Tamil (`ta-IN`), Hindi (`hi-IN`), English (`en-US` / `en-IN`), Telugu (`te-IN`), Malayalam (`ml-IN`), Bengali (`bn-IN` / MASSIVE `bn-BD`), Marathi (`mr-IN`), Gujarati (`gu-IN`), Punjabi (`pa-IN`), Odia (`od-IN` / Dictate `or-IN`). *Scientific benchmark scope remains `kn-IN`, `ta-IN`, `hi-IN`, `en-US` (unapproved / not yet held-out scored).*
- **Key Technical Evidence:**
  - `750 passed, 0 failed, 0 skipped, 0 warnings` in private workspace and `744 passed, 0 failed, 6 skipped, 0 warnings` in clean public checkout (network-blocked full offline suite, `AF_INET_CONNECT_ATTEMPTS=0`; all 6 clean-checkout skips are expected `skipif` guards for gitignored private data).
  - Figma-designed CP18 Streamlit Command Center verified across `1440×900`, `1280×800`, `768×1024`, and `390×844` (`0px` overflow, `0` console errors, `0` external CDN requests, crisp Indic glyphs).
  - Independent CP17-V audit reproduction (`PASS_WITH_LIMITATIONS` for offline pilot reproduction; `APPROVED_PLAN_SHA256 = None`).
  - Strict safety & governance: fail-closed `decide()`, routing-only receipts (`can_execute_external_action=False`), 105B non-override + `finish_reason="length"` rejection, Document AI prompt-injection quarantine (`DISABLED_DATA_ONLY`), `TRANSLATED_ROBUSTNESS_PATH` isolation, unsigned SHA-256 tamper verification.
- **Screenshots Available:** `docs/screenshots/desktop_1440_analyze.png`, `desktop_1440_language_lab.png`, `desktop_1440_evidence_policy.png`, `desktop_1440_product_readiness.png`, `mobile_390_analyze.png`.
- **Short Update Post (Copy-Paste Ready, State A):**
  > Shipped **ConformaIndic CP18 — Reliability Command Center**: a local-first, Figma-aligned Streamlit workbench spanning 8 workflows, 11 application languages (10 Indian languages + English), and 7 Sarvam product adapters (Prism live-smoke explored on 32 canonical 60-intent MASSIVE 1.1 `train` calls [`8` each across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`] + 1 separate Day-1 18-scenario `kn-IN` call = 33 total, never pooled/certified; 105B, Mayura, Bulbul, Document AI, Saaras, and Dictate offline-verified with MockTransport). Verified offline tests and responsive browser QA at `1440px`, `1280px`, `768px`, and `390px`. Scientific certification remains intentionally disabled (`APPROVED_PLAN_SHA256 = None`) until held-out calibration and owner approvals land.

### State B — Post-Phase-2-Ready-4 Template (FILL ONLY AFTER LIVE RECEIPTS)

- **Newly Live-Verified Exploratory Products (`0` retries, `≤11` HTTP):**
  - `Sarvam 105B`: `<STATUS / request_id kept private / tokens / finish_reason / guardrail_flags>`
  - `Mayura (hi-IN → en-IN)`: `<STATUS / path_tag=TRANSLATED_ROBUSTNESS_PATH>`
  - `Bulbul v4 Flash (kn-IN)`: `<STATUS / char_count / audio_sha256 — audio NOT published>`
  - `Document AI (en-IN, 1-page synthetic PDF)`: `<STATUS / polls / injection_flags>`
- **Observed Exploratory Credit Delta (Detection-Only):** `<Δ credits from 2dp dashboard readings>` *(never equated to INR estimates)*.
- **Still Pending Speech Fixtures:** `Saaras v4` (`kn-IN`) & `Dictate` (`or-IN`).

---

## 2. Shortest Secure Path Toward Public Deployment

### Recommended Tonight — Tier 1 Static / Offline Streamlit App (Zero Secret Exposure)

Deploy **offline fixture mode** with **zero `SARVAM_API_KEY`**, **zero live API calls**, **zero credit exposure**, and **zero private `results/` files**:

1. **Resolve `OD-6` + redaction list** ([`docs/CP20-PUBLIC-RELEASE-REVIEW.md`](CP20-PUBLIC-RELEASE-REVIEW.md) §2): withhold or redact the `12` docs containing exact balances / recorded request IDs before pushing to GitHub.
2. **Owner-approved push** of the sanitized repo candidate (contains `src/`, `tests/`, `requirements.txt`, `.streamlit/config.toml`, `docs/screenshots/`, `README.md`, safe `results/` manifests/PDF; `.gitignore` blocks all private logs/ledgers/keys).
3. **Deploy on Streamlit Community Cloud** (or Hugging Face Spaces — Streamlit SDK):
   - Entrypoint: `src/conformaindic/app.py`
   - Secrets configured: **NONE** (no `SARVAM_API_KEY` needed!)
   - Env var: `PYTHONPATH=src` (or install package via `pyproject.toml`)
   - Behavior: all 8 workflows run cleanly using labeled offline fixtures; private cached pilot panel fails closed gracefully (`MISSING`, zero metrics, no CP17-V badge) because `results/pilot_attempts.jsonl` is gitignored — zero private data leaks!
4. **Verify live URL** in browser: confirm `0` console errors, `0` secrets, `0` external API calls, clear `Offline workbench` & `Certification off` badges, responsive mobile view.
5. **Attach live URL + 5-minute demo video** (following [`docs/CP18-DEMO-RUNBOOK.md`](CP18-DEMO-RUNBOOK.md)) to the hackathon update form.

### Tier 2 — Live Serverless API Proxy (Deferred / Blocked)

**NOT recommended tonight.** Requires `OD-3` resolved, `OD-6` ToS/IP clearance, server-side key isolation, per-IP rate limiting, hard daily call ceiling, and fallback-to-cached replay. Remains `BLOCKED`.
