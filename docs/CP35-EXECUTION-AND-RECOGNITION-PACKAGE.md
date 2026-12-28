# CP35 — Live Execution Manifests, Credit Eligibility & Recognition Package

> **Historical pre-execution snapshot:** Written before the completed `15s` Content Studio REST API run and before the updated owner-reported leaderboard (`286`, rank ~110). For current release status, copy-ready submissions, and the Voice Agents approval packet, see [`docs/CP35-CONTENT-STUDIO-CLOSURE.md`](CP35-CONTENT-STUDIO-CLOSURE.md) and [`docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`](CP35-RELEASE-AND-SUBMISSION-PACKAGE.md).

**Branch:** `cp35-product-integrations` (isolated off live `cp34-release-candidate` `df30dec48c48b7f2aeef1a8235a0ba2f57985caa`)  
**Zero live API calls executed · Zero credits spent · Zero pushes or deploys.**  
**Cowork:** Explicitly skipped (`INELIGIBLE / NOT_EXECUTED`).

---

## 1. Exact Offline-Prepared Live Execution Manifests

### A. Content Studio Dubbing (`POST /dubbing/jobs` — 6-Step Async REST API)

| Option | Slot ID | Verified Source MP4 (SHA-256) | Duration / Size / Codecs | Canonical Manifest SHA-256 | Est. Charge *(excl. GST)* | Recommended Credit Check |
| --- | --- | --- | --- | --- | ---: | --- |
| **Option 1 (Recommended — Low-Cost)** | `cp35-dubbing-en-ta-15s-v1` | `ConformaIndic-Checkpoint-2-Narrated.mp4` (`73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2`) | `15.0s` (`15s` billed) · `1,962,103` B · `h264 1920×1080` + `aac 48kHz 2ch` | **`a5c3152c2e6ee3b6d650e823dc623929002d28328205f2d260b8e5072f02783a`** | **`₹10.00`** *(₹11.80 w/ 18% GST)* | `15.00` credits *(detection-only)* |
| **Option 2 (Full Demo)** | `cp35-dubbing-en-ta-99s-v1` | `ConformaIndic-7Product-Demo.mp4` (`80b0530b18a3cf62b61e9652c3f1fb7d3f98ace50ad3e7b445ba0bb130006d81`) | `98.8s` (`99s` billed) · `9,216,171` B · `h264 1920×1080` + `aac 48kHz 1ch` | **`1c6bf42f856803fcbef631f02168ac028b95d40a0a4baa17cee3a2f8eff74b74`** | **`₹66.00`** *(₹77.88 w/ 18% GST)* | `75.00` credits *(detection-only)* |

- **Hard-locked REST payload:** `src_lang="en-IN"`, `target_langs=["ta-IN"]`, `num_speakers=1`, `voice_cloning=false`, `voice_id="ishita"`, `pace_preset="normal"`, `editor_flow=false`, `export_options=["video", "srt"]`, `max_jobs=1`, `max_http_requests=23`, `max_retries=0`.
- **Verified fail-closed:** `verify_live_manifest_authorization()` raised `LiveCallBlockedError` on both manifests while `APPROVED_DUBBING_MANIFEST_SHA256 = None`.

### B. Voice Agents Tests API (`cp33-l-voice-v1` — 5-Endpoint Protocol)

- **Template canonical SHA-256:** **`e91a928d94cad772f8e4e32390268fb4e5ffea57219f7f1e001902602a245cd2`**
- **Pinned `worker_sha256`:** `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace` *(verified unchanged)*
- **Bounds:** `max_http_attempts=10`, `max_retries=0`, `3` inline scenarios (`A Tamil`, `B Kannada`, `C unsafe`), `0` phone calls, `0` tools.
- **Estimated charge:** **`₹6.00` excl. GST** (`3` simulated test runs × `₹2/run`; NOT a guaranteed spending cap).
- **Exact 5 owner-supplied fields required before final `HostedPlan.digest` can be computed:** `org_id`, `workspace_id`, `app_id`, committed Canvas `version` (with Kannada Setup/closing fix), and 64-hex `agent_configuration_sha256`.

---

## 2. Billing, Hackathon Credit Eligibility & Retention Boundaries

> **Can both run on existing prepaid credits without purchases or top-ups?**  
> **Conditionally YES on balance size — `UNVERIFIED` on product eligibility.** On paper, `₹16.00` excl. GST (`₹10` 15s Dubbing + `₹6` Voice Agents) is tiny relative to existing prepaid credits (no card/top-up needed *if* hackathon credits cover both APIs). However, **platform-side credit eligibility cannot be verified offline** and remains **`UNVERIFIED_OWNER_DASHBOARD_CHECK_REQUIRED`** for both:
> 1. **`POST /dubbing/jobs`:** Whether hackathon credits cover API dubbing **and** the unresolved **30-min vs 60-min** free-allowance documentation conflict.
> 2. **`apps.sarvam.ai/api/evals/v1/...` Tests API:** Whether hackathon credits cover automated eval test runs (vs separate wallet/billing).

| Safeguard / Boundary | Content Studio (`POST /dubbing/jobs`) | Voice Agents (`Tests API`) |
| --- | --- | --- |
| **Hard HTTP / retry cap** | `1` job, `≤23` HTTP, `0` retries | `1` suite, `3` runs, `≤10` HTTP, `0` retries |
| **402 / 429 behavior** | Fails closed immediately, `0` retries | Fails closed immediately, `0` retries |
| **Refundability after start** | **Non-refundable** once `POST /start` executes | **Non-refundable** once `POST /runs` executes |
| **Spending cap reality** | **Detection-only** dashboard threshold (NOT preventive) | **Detection-only** dashboard threshold (NOT preventive) |
| **Retention & privacy** | Signed URLs ~24h; workspace retention ~7 days; keep output private & gitignored until Tamil review & rights check | Stores synthetic non-PII transcripts in Indus workspace; `0` phone calls; `0` real user audio |

---

## 3. Genuine Live Code-Path Proof (Not Planners/Fixtures Only)

- **Content Studio (`src/conformaindic/integrations/content_studio.py`):** `ContentStudioDubbingAdapter` executes the real 6-step async HTTP sequence: `POST /dubbing/jobs` → `PUT {upload_url}` (no API key, allowlisted Azure/Sarvam host, SAS redacted) → `POST /jobs/{id}/start` → `GET /live-status` → `GET /export-status` → `GET {download_url}`. Augmented by CP35 `content_studio_workflow.py` (4-way distinction matrix, `"Normal index"` brand/safety preservation verifier, MP4 export-failure diagnostic) and interactive `Product readiness` workbench.
- **Voice Agents (`src/conformaindic/live_voice.py` + `voice_agents_runner.py`):** Executed offline via `httpx.MockTransport` — confirmed **7 real HTTP protocol calls** across the 5 documented endpoints (`POST /test-suites`, `GET /{suite}`, `POST /{suite}/runs`, `GET /{suite}/runs/{run}`, `GET /{suite}/runs/{run}/test-cases/{case}`), returning `3` evaluated scenario records. Augmented by CP35 `voice_agent_bridge.py` (`@sarvam/voice-agents-embed` config + CP33-L-B English-closing regression blocker) and interactive `Product readiness` simulator.

---

## 4. Today's Leaderboard Math (`280+` Min, `293–313` Preferred)

| Step | Timing | Official Points | Running Total |
| --- | --- | ---: | ---: |
| Current baseline | Dec 28 | `263` | **`263`** |
| **Building → Shipped** (live `df30dec`) | **Today (Dec 28)** | **`+20`** | **`283`** *(clears `280+`!)* |
| **Genuine Dec 28 social posts** (`+4`/post, max 5/day) | **Today (Dec 28)** | **`+8` to `+16`** *(2–4 genuine posts)* | **`291–299`** |
| **Authorized live Voice Agents + Content Studio** | **Today (optional, conditional)** | **`+10`** *(+5 each if approved by organizer)* | **`301–309`** *(hits `293–313`!)* |
| **Tomorrow: Dec 29 Day-5 commit + 5-day streak** (`2ae5f7e`) | **Dec 29 <12:00 PM IST** | **`+5` + `+15` = `+20`** | **`321–329+`** |

*(Exact rank and organizer approval of `+5` product credits or quality re-scoring are never guaranteed.)*

---

## 5. Preserving CP34 Deployment & Tomorrow's Day-5 Commit

- **Live CP34 deployment (`origin/main` @ `df30dec48c48b7f2aeef1a8235a0ba2f57985caa`):** Untouched on `https://conformaindic.streamlit.app`.
- **Tomorrow's Day-5 commit (`cp34-day5-dec29-candidate` @ `2ae5f7e7ef449a52fd1cdb76c50a483d90172cdc`):** Untouched and unpushed (adds `verify_receipt.py` CLI + tests for Dec 29 `+5` commit & `+15` streak bonus).
- **CP35 isolation:** All CP35 work sits cleanly on branch **`cp35-product-integrations`**.

---

## 6. Exact Remaining Owner Actions & Approval Prompts

1. **Check Sarvam dashboard (2 min):** Record fresh 2-dp credit balance, confirm whether Dubbing API & Voice Agents Tests API draw from existing credits with no card/purchase, and verify the 30-min vs 60-min Content Studio free-allowance label.
2. **Choose Voice Agents live run (`~₹6.00` excl. GST):** Supply private `org_id`, `workspace_id`, `app_id`, committed Canvas `version` (with Kannada Setup/closing fix), and `agent_configuration_sha256` to compute & approve `HostedPlan.digest`.
3. **Choose Content Studio live run (`~₹10.00` for 15s clip, recommended):** Approve manifest SHA-256 `a5c3152c2e6ee3b6d650e823dc623929002d28328205f2d260b8e5072f02783a` (or `1c6bf42f...` for 98.8s `~₹66.00`), attest zero concurrent activity, and resolve the free-allowance conflict.
4. **Already safe to do immediately (zero billing risk):** Flip portal status **`Building → Shipped` (`+20` → `283`)**, complete **`Swap and Cheer`** (due **Dec 28, 11:59 PM IST**), and publish 1–2 genuine Dec 28 social posts.
