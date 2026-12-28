# CP35 — Genuine Voice Agents & Content Studio Integration Report

> **Historical pre-execution snapshot:** Content Studio's single `15s` `en-IN → ta-IN` live REST run has since completed (**`LIVE_API_VERIFIED_WITH_LIMITATIONS`**). For current release status, copy-ready ninth-product recognition, and the Voice Agents live approval packet, see [`docs/CP35-CONTENT-STUDIO-CLOSURE.md`](CP35-CONTENT-STUDIO-CLOSURE.md) and [`docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`](CP35-RELEASE-AND-SUBMISSION-PACKAGE.md).

**Branch:** `cp35-product-integrations` (isolated branch off verified `cp34-release-candidate` `df30dec48c48b7f2aeef1a8235a0ba2f57985caa`)  
**Frozen baselines untouched:** `cp34-release-candidate` (`df30dec`), `cp34-day5-dec29-candidate` (`2ae5f7e`), `cp33-l-closure` (`0a29f88`), private `main` (`f450442f`).  
**External / billable actions executed:** **ZERO** (no live API calls, no purchases, no pushes, no deploys).

---

## 1. Feasibility Findings & Exact Product Status

| Product | Official Mechanism Verified | Offline Code Status | Live API Status | Official `+5` Credit Readiness |
| --- | --- | :---: | :---: | --- |
| **Voice Agents (Samvaad)** | Official `@sarvam/voice-agents-embed` widget (`Deploy with code`) + Tests API (`https://apps.sarvam.ai/api/evals/v1/{org_id}/{workspace_id}/test-suites`) + WebSockets/SDKs | **`VERIFIED`** | **`BLOCKED`** *(awaiting owner approval & manifest pin)* | Ready for single low-cost live Tests API run (~**`₹6.00` excl. GST** for 3 cases) OR widget ID embed once approved |
| **Content Studio (Dubbing)** | Official 6-step async REST API (`POST /dubbing/jobs`, `PUT {upload_url}`, `POST /start`, `GET /live-status`, `GET /export-status`, `GET {download_url}`), `editor_flow=false`, plus pronunciation dictionary support (`dict_id`) | **`VERIFIED`** | **`BLOCKED`** *(awaiting owner approval, manifest pin & 30-vs-60 min free-allowance check)* | Ready for single low-cost **15s** clip (~**`₹10.00` excl. GST**) or existing **98.8s** demo (~**`₹66.00` excl. GST**) once approved |
| **Indus Cowork** | Interactive workspace MCP consumer (no public app-to-Cowork client API) | **`NOT EXECUTED`** | **`NOT EXECUTED`** | Skipped — zero dummy wrapper |

> **Honest status rule:** Until an owner-approved live execution completes and produces real provider evidence, ConformaIndic **does NOT claim 10/10 recognized products**. Current verified count remains **8 recognized products / 7/7 live-smoke-verified runtime adapters**.

---

## 2. Priority 1 — Voice Agents Genuine Implementation

- **Module:** `src/conformaindic/integrations/voice_agent_bridge.py` *(zero edits to worker-hashed `voice_agents*.py` or `live_voice.py`)*
- **UI:** `Advanced workspace → Product readiness → CP35 Interactive Voice Agents Clarification Workflow`
- **Features delivered:**
  1. Fail-closed `build_voice_embed_config()` modeling `@sarvam/voice-agents-embed` & Tests API — disables live embed/dispatch whenever `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `SARVAM_VOICE_AGENT_WIDGET_ID` is unset, or `APPROVED_VOICE_MANIFEST_SHA256 is None`.
  2. Multilingual clarification turn engine (`ta-IN`, `kn-IN`, `en-IN`) supporting both **ambiguous clarification** and **unsafe financial transfer refusal**.
  3. **CP33-L-B Kannada→English closing regression fix:** `enforce_localized_closing()` validates every closing turn against Unicode script rules (blocks unexpected English closing during Kannada/Tamil sessions with `CLOSING_LANGUAGE_REGRESSION_BLOCKED`), and `validate_canvas_setup_locale()` explicitly flags Indus Canvas `Setup: English` root-cause mismatch.
  4. Hard safety invariants: `tools_enabled = ()`, `can_override_decision = False`, `external_execution = False`, canonical SHA-256 session transcript digest.

---

## 3. Priority 2 — Content Studio Genuine Implementation

- **Module:** `src/conformaindic/integrations/content_studio_workflow.py` *(zero edits to `content_studio.py`)*
- **UI:** `Advanced workspace → Product readiness → CP35 Content Studio Educational Dubbing Workbench`
- **Features delivered:**
  1. Explicit 4-way **Product Distinction Matrix** clearly separating Content Studio (`POST /dubbing/jobs`) from Saaras v4 (STT), Bulbul v4 Flash (TTS), and Mayura (text translation).
  2. Cost-bounded `build_educational_dubbing_plan()` supporting **15s Safety Briefing (~`₹10.00` excl. GST — recommended low-cost live test)** and existing verified **98.8s Demo (~`₹66.00` excl. GST)** with `editor_flow=False`, `voice_cloning=False`, `num_speakers=1`, `max_jobs=1`, `max_http_requests=23`, `max_retries=0`.
  3. **Terminology, Uncertainty & Safety Preservation Verifier (`verify_dubbing_content_preservation`):** Catches the CP33-L-C `"ConformaIndic" → "Normal index"` ASR defect, missing clarification/uncertainty statements, missing `"no external action"` disclosures, and prohibited guarantee claims (`"100% accurate"`, `"auto-executed"`, etc.).
  4. **MP4 Export-Failure Diagnostic Handler (`diagnose_dubbing_export_result`):** Properly classifies dual-MP4 failure vs partial `srt`/audio success, prohibits auto-retry, notes `editor_flow=false` REST API vs web-editor difference as a testable hypothesis (never claiming the export bug is fixed without live evidence), and enforces `requires_human_language_review = True`.

---

## 4. Exact Owner Approval Gate for Optional Live Verification (`~₹16` Total excl. GST)

If you want to upgrade **Voice Agents** and **Content Studio** from `OFFLINE_VERIFIED / LIVE_BLOCKED` to genuine live code-path evidence (**`8 → 10`** potential recognized products, **`+10` pts** conditional on organizer review), approve either or both explicitly:

1. **Option A — Voice Agents Live Tests API (`~₹6.00` excl. GST, 3 cases, max 10 HTTP, 0 retries):**
   - Provide: committed Canvas version, `org_id` / `workspace_id` (private env only), confirmation of zero concurrent activity, and explicit approval to pin `APPROVED_VOICE_MANIFEST_SHA256`.
   - Command template (run ONLY after approval, never commit secrets):
     `env -u CONFORMAINDIC_PUBLIC_OFFLINE_ONLY PYTHONPATH=src python3 -m conformaindic.live_voice --help` *(requires provisioned private manifest & approval pin)*
2. **Option B — Content Studio 15s Clip Live Dubbing (`~₹10.00` excl. GST, 1 job, max 23 HTTP, 0 retries):**
   - Provide: a 15-second H.264/AAC educational MP4 clip (or approve `demo_99s` at `~₹66.00` excl. GST), dashboard verification resolving the 30-min vs 60-min free-allowance docs conflict, confirmation of zero concurrent activity, and explicit approval to pin `APPROVED_DUBBING_MANIFEST_SHA256`.
3. **Recommended fallback if tight on time before Dec 29 12:00 PM IST:**
   - Keep `cp34-release-candidate` (`df30dec`, already live) + `cp34-day5-dec29-candidate` (`2ae5f7e`) for the **`+40` deterministic Shipped + Day-5 commit + 5-day streak points** (`263 → 303+`) without risking billable debugging before deadline.

---

## 5. Preserved Safety Holds & Immutability

- `APPROVED_PLAN_SHA256 = None` · `HARD_MAX_CALLS = 48`
- `APPROVED_DUBBING_MANIFEST_SHA256 = None` · `APPROVED_VOICE_MANIFEST_SHA256 = None`
- `approval_pins.* = None` · `can_execute_external_action = False`
- Root `LICENSE` withheld pending `OD-6`
- Worker digests verified unchanged (`22d194a1...`, `8703bc8c...`).
