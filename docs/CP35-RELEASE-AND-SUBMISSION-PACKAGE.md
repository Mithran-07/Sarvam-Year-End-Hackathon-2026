# CP35 — Urgent Release, Recognition & Voice Agents Approval Package

**Branch:** `cp35r-public-release` *(isolated off live `origin/main` / `cp35-product-integrations` at `7aa51927f4adfdd8a7848cd9e66eb6de4ee2e05e`; historical CP34 baseline `df30dec48c48b7f2aeef1a8235a0ba2f57985caa`)*

**Live public app (unchanged until owner pushes):** `https://conformaindic.streamlit.app`

**Demo video:** `https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link`

**Tomorrow's Day-5 commit candidate:** `cp35r-day5-dec29-candidate` *(supersedes unhardened `cp34-day5-dec29-candidate` `2ae5f7e7ef449a52fd1cdb76c50a483d90172cdc` by adding Codex `day5-P1-06.patch` receipt-verifier hardening)*
**Policy:** Zero additional Content Studio calls · Zero unauthorized live runs · Zero pushes, deployments, purchases, top-ups, or portal submissions performed.

---

## 1. Fastest Safe Release Path *(Decoupled From Voice Agents)*

**Do NOT wait for Voice Agents to release Content Studio or finalize the Shipped submission.**

1. **Step 1 — Release CP35-R public-release corrections now (zero billing risk, zero delay):**
   - Owner reviews and approves pushing `cp35r-public-release` → `origin/main` (fast-forward from `7aa51927f4adfdd8a7848cd9e66eb6de4ee2e05e`).
   - Verify `https://conformaindic.streamlit.app` reloads cleanly (desktop + 360/390 px mobile; `Product readiness` shows CP35-R reconciled Content Studio & Voice Agents panels + CP33-L truth table; zero console errors; keyless offline mode).
2. **Step 2 — Submit ninth-product recognition + Shipped portal update immediately after push:**
   - Copy-ready texts are in **Section 3** and **Section 4** below.
   - No new Content Studio calls; generated media stays private pending rights review (`publication = blocked`).
3. **Step 3 — Optional parallel track: Voice Agents 10th product (only if owner supplies the 5 inputs & explicitly approves):**
   - Bounded execution packet is in **Section 5** below (`1` suite, `3` scenarios, `≤10` HTTP, `0` retries, `0` phone calls, est. `₹6.00` excl. GST).
   - If blocked or declined, ship without it — Content Studio release and Day-5 commit are unaffected.
4. **Step 4 — Tomorrow (Dec 29, before 12:00 PM IST): Hardened Day-5 commit (`verify_receipt.py` CLI + `day5-P1-06.patch`):**
   - Once `cp35r-public-release` is on `origin/main`, fast-forward push **`cp35r-day5-dec29-candidate`** (built directly atop `cp35r-public-release` with `2ae5f7e7ef449a52fd1cdb76c50a483d90172cdc` + Codex `day5-P1-06.patch`). **Do NOT cherry-pick or push `2ae5f7e` alone**, because the unhardened CLI failed 30/45 negative receipt-verifier checks in CP35-R audit.

---

## 2. Leaderboard Accounting *(Owner-Reported Baseline — Organizer Outcomes Conditional)*

| Item | Points | Running Total | Certainty |
| --- | ---: | ---: | --- |
| Current owner-reported score *(rank ~110; quality `46/50`; Sarvam product score `55`; top 79 at `301`)* | — | **`286`** | Owner-reported |
| Content Studio 9th-product recognition (`LIVE_API_VERIFIED_WITH_LIMITATIONS`) | `+5` | **`291`** | Conditional on organizer recognition |
| Voice Agents 10th-product recognition *(only if owner approves & live run succeeds)* | `+5` | **`296`** | Optional & conditional |
| Day-5 meaningful commit (`cp35r-day5-dec29-candidate`: hardened `verify_receipt.py` CLI) + 5-day streak *(Dec 29 <12:00 PM IST)* | `+5` + `+15` | **`311–316`** | Deterministic if pushed on time & rule-eligible |
| Genuine Dec 28/29 social updates (`+4`/post, max 5/day, no spam/duplicates) / quality re-score | variable | **`316+` target** | Conditional; never guaranteed |

*(Neither organizer approval of `+5` product credits, quality re-scoring, nor final rank is guaranteed.)*

---

## 3. Copy-Ready Ninth Sarvam Product Recognition Submission (Content Studio)

> **Product:** Sarvam Content Studio — Dubbing API (`POST /dubbing/jobs`, `editor_flow=false`, `voice_cloning=false`, `voice_id="ishita"`)  
> **Classification:** **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** *(single `15s` `en-IN → ta-IN` REST API execution completed; zero additional Content Studio calls authorized)*  
> **Code References:**
> - `src/conformaindic/integrations/content_studio.py` (`ContentStudioDubbingAdapter`, exact AWS S3 host allowlist `saas-prod-studio-app.s3.amazonaws.com`, `job_id` persistence before URL check)
> - `src/conformaindic/live_dubbing_15s.py` (fail-closed single-job 15s runner; `worker_digest_15s = c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d` preserved pending owner re-pin of CP35-R hardening patches)
> - `src/conformaindic/integrations/content_studio_workflow.py` (4-way distinction vs Saaras/Bulbul/Mayura, terminology/safety verifier, export diagnostic)
> - `src/conformaindic/ui/observatory_views.py` (`Product readiness` interactive workbench)
>
> **Verified Live Evidence (Private Evidence Kept `0600` Outside Git):**
> - Executed **1** end-to-end async REST API dubbing job (`10` requests after `1` earlier blocked Attempt-1 hold, **`11/23`** total HTTP budget, `0` retries, `47.6s` ledger / `~49s` wall time) on `ConformaIndic-Checkpoint-2-Narrated.mp4` (`15.0s`, SHA-256 `73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2`). The **`98.8s` demo dubbing plan remains unexecuted**.
> - Manifest SHA-256: `5ccb6fb8fc802270d412d5665ebc831ec8cdf36c296340d4130f718a1826bd84`.
> - Received valid **`15.0s` Tamil MP4** (`1,215,563` B, `h264 1920×1080`, `aac 44100Hz 2ch`, `-19.4 dB` mean, `0.0%` silence, owner audio-quality accepted; SHA-256 `99b5ca5f278845aa62197623603470109e94c33e43ccce1ce0967a7b9923b72a`) and valid UTF-8 **Tamil SRT** (`748` B, SHA-256 `4ae5ff424521cbf25b2d2769fa6b3b4646e559096e7cf0203c85933e3f8fe7b1`, zero `"Normal index"` corruption, zero guarantee claims).
> - Owner-confirmed billing: **`0.00` credit deduction at displayed dashboard precision** (not proof of zero fractional/future billing) and **`15s` free dubbing allowance consumed** for this specific run only (does not guarantee universal future REST API coverage).
> - Prior Attempt-1 Azure-only allowlist hold archived intact (`0.00` credit / `0s` allowance impact).
>
> **Honest Limitations:**
> - Single `15s` `en-IN → ta-IN` clip only (`0` bulk/multi-language claims).
> - Original automated `content_preservation.passed: false` is preserved intact (generic `briefing_15s` reference-script mismatch + minor phonetic transliteration `"கன்ஃபார்மர் இண்டிக்"` instead of `"ConformaIndic"`).
> - Prior interactive web-editor MP4 export failure (CP33-L-C) remains documented as unresolved for the editor UI.
> - `media_rights_review = "pending"`, `terminology_safety_review = "pending"`, **`publication = "blocked"`** (generated media remains strictly private).
>
> **Why Distinct:** Full async video/audio/subtitle localization pipeline — distinct from `Saaras v4` (STT), `Bulbul v4 Flash` (TTS), and `Mayura` (text translation).

---

## 4. Copy-Ready Shipped / Final Submission Update (CP34 → CP35-R Delta)

> **Project:** ConformaIndic (*Team ProDevs · Mithran A*)  
> **Tagline:** *Stop confident AI mistakes before they become real-world actions.*  
> **Live App (Keyless Fixture-Only):** `https://conformaindic.streamlit.app`  
> **Demo Video (`98.8s`):** `https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link`  
> **GitHub:** `https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026`
>
> **What's New Since CP34 (Preserving All CP34 Features & Holds):**
> - **Ninth Product — Content Studio Dubbing REST API (`LIVE_API_VERIFIED_WITH_LIMITATIONS`):** Real 6-step async REST pipeline (`POST /dubbing/jobs`, `editor_flow=false`, `voice_cloning=false`, exact-host AWS S3 upload allowlist, `10` requests + `1` earlier blocked attempt [`11/23` total], `0` retries) produced a valid `15.0s` Tamil MP4 + SRT with owner-accepted audio quality, `0.00` credit debit at displayed dashboard precision, and `15s` free allowance consumed. Preserves original automated `content_preservation.passed: false` finding honestly; `98.8s` plan remains unexecuted; generated media stays private pending rights and terminology review (`publication = blocked`).
> - **Voice Agents Clarification Bridge (Offline-Verified, Live-Blocked):** Added `voice_agent_bridge.py` + interactive offline simulator (`index=None` until explicit choice, strict locale validation, caller-supplied digest cannot bypass `APPROVED_VOICE_MANIFEST_SHA256 = None`) with CP33-L-B Kannada→English closing regression detection, `tools_enabled = ()`, `can_override_decision = False`. Separate manual Indus dashboard `v2` simulations passed **`2/3`** (Kannada closing switched to English and persisted on targeted automated retest). No integrated live Tests API run, human consent, or external action.
> - **CP35-R Public-Release Corrections Integrated:** Unmatched custom inputs, unsupported locales, raw unparseable uploads, and mismatched `fixture_id`/text now stop cleanly at `UNAVAILABLE` with zero fake probabilities, history, or receipts; raw exception text/type names are replaced by fixed safe offline error categories with active state reset on failure; Content Studio UI keeps sample locale, offline fixture markers, and the original failed REST check distinct; the 0.25 s `bulbul:v4-flash` WAV fixture is honestly labelled as a synthetic sample tone (no speech). Worker-digest-affecting patches (`01-P1-02-backend.patch` and the `live_dubbing_15s.py` hunk of `09-P1-01-private.patch`) are held out pending explicit owner re-pin approval so all 4 historical worker digests remain intact.
> - **CP34 Core Preserved Intact:** `7/7` individually live-smoke-verified runtime adapters (`sarvam-prism` across 11 locales, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, `mayura:v1`, `sarvam-vision-v1`, `dictate-v1-2026-11-05`), keyless offline public demo, Mondrian conformal + exact Clopper–Pearson screening, prompt-injection quarantine, non-override governance (`can_execute_external_action = False`), and canonical SHA-256 JSON decision receipts.
> - **Honest Limitations:** Scientific certification remains OFF (`APPROVED_PLAN_SHA256 = None`, `0/11` certified); public app runs fixture-only; human usability protocol `NOT_EXECUTED`; Content Studio media private (`publication = blocked`); Voice Agents live Tests API run blocked (manual `v2` `2/3` with unresolved Kannada closing issue); Cowork `NOT_EXECUTED`; root `LICENSE` withheld pending `OD-6`.

---

## 5. Voice Agents Bounded Live Execution Approval Packet *(Pending Owner Inputs)*

### Hard Execution Bounds (Immutable in `live_voice.py` / `voice_agents_runner.py`)
| Parameter | Value |
| --- | --- |
| Protocol | 5-endpoint Sarvam Tests API (`https://apps.sarvam.ai/api/evals/v1/{org_id}/{workspace_id}/test-suites`) |
| Template manifest SHA-256 | `e91a928d94cad772f8e4e32390268fb4e5ffea57219f7f1e001902602a245cd2` |
| Pinned `worker_sha256` | `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace` *(verified unchanged)* |
| Suites / Scenarios | `1` suite · `3` inline scenarios (`A Tamil`, `B Kannada`, `C unsafe`) |
| HTTP / Retry / Telephony | Max **`10`** HTTP attempts (`7–10` expected) · **`0`** automatic retries · **`0`** phone calls · **`0`** tools |
| Polling schedule | `30s, 60s, 120s, 240s` from queue start (`≤4 min` wall time) |
| Estimated provider charge | **`₹6.00` excl. GST** (`3 × ₹2/run`, shared prepaid credit wallet; proposed ceiling `₹10.00` excl. GST — **estimate only, NOT a guaranteed spending cap**) |
| Private state dir | `<private-state-dir>/voice/` (`0700`, empty; does **not** exist yet on disk) |
| Existing binding file | `<private-state-dir>/prism.bindings.json` stores **only 64-hex hashes** (`organisation_sha256`, `workspace_sha256`), NOT plaintext IDs |

### Exact 5 Essential Owner Inputs Required (Private `0600` JSON — Never Paste Into Public Git)
1. `target.org_id` — plaintext Sarvam organization ID matching `[A-Za-z0-9][A-Za-z0-9_-]{0,127}`
2. `target.workspace_id` — plaintext Indus workspace ID matching `[A-Za-z0-9][A-Za-z0-9_-]{0,127}`
3. `target.app_id` — ConformaIndic Voice Agent app ID in Indus
4. `target.app_version` — committed integer Canvas version (`>= 1`, **with Kannada Setup/closing fix**, not draft)
5. `agent_configuration_sha256` — lowercase 64-hex SHA-256 of the exported committed agent configuration

*(Also confirm explicitly before execution: zero concurrent account activity, acceptance of non-refundable `~₹6.00` excl. GST shared-wallet exposure, and synthetic non-PII transcript retention in Indus workspace.)*

### Exact Execution Sequence (Run ONLY After Explicit Owner Approval)
1. Save private input JSON (`0600`, exact top-level keys `{"target", "agent_configuration_sha256"}` — **do NOT copy `cp35_voice_hosted_input_template.json` directly**, because that template has 8 extra metadata keys and names the version field `"version"` string instead of integer `"app_version"`):
   ```json
   {
     "target": {
       "org_id": "<ORG_ID>",
       "workspace_id": "<WORKSPACE_ID>",
       "app_id": "<APP_ID>",
       "app_version": 3
     },
     "agent_configuration_sha256": "<64_HEX_LOWERCASE_SHA256>"
   }
   ```
   Then generate the canonical manifest:
   `PYTHONPATH=src python3 -m conformaindic.live_voice prepare /path/to/voice_input.json > /path/to/voice_manifest.json && chmod 600 /path/to/voice_manifest.json`
2. Compute manifest SHA-256 (`shasum -a 256 /path/to/voice_manifest.json`).
3. Create empty private state dir (`mkdir -m 700 <private-state-dir>/voice`), confirm zero `*.pending` files and no `voice.completed` in `<private-state-dir>/` and that `provider.key` (`0600`, `nlink == 1`) contains ASCII printable bytes with **no trailing newline** (`rb"[!-~]+"`). Write **canonical sorted-key UTF-8** `0600` (`nlink == 1`) `<private-state-dir>/voice.approval.json` with **all 14 exact keys** required by `private_demo/approval.py::_record()`:
   - `"operation": "voice"` *(required — omitting it fails closed!)*
   - `"manifest_sha256"`, `"worker_sha256"`, `"account_sha256"`, `"operator_sha256"`, `"key_sha256"` (64-hex lowercase)
   - `"root"`, `"lock"`, `"state"` (`[st_dev, st_ino]` integer pairs for `<private-state-dir>`, `account.lock`, and `voice/`)
   - `"expires_utc"` (UTC-aware ISO-8601 timestamp in the future)
   - `"owner_approval": true`, `"external_inactivity": true`, `"retention_approved": true`, `"spending_exposure"` (non-empty string)
4. Pin `private_demo/approval_pins.py::VOICE_RECORD_SHA256` to the exact SHA-256 of `voice.approval.json` transiently for the single approved execution (never commit the pin to public Git; `approval_pins.py` is outside `live_voice.worker_digest()`). Leave `voice_agents_runner.py::APPROVED_VOICE_MANIFEST_SHA256 = None` (that flag gates permanently disabled `run_live()`).
5. Run once (no retry if blocked or incomplete):
   `env -u CONFORMAINDIC_PUBLIC_OFFLINE_ONLY PYTHONPATH=src python3 -m conformaindic.live_voice run /path/to/voice_manifest.json`
6. Restore `VOICE_RECORD_SHA256 = None` immediately after completion.

### Honest Live-Execution Risk Disclosure
- `verify_result(..., hosted=True)` enforces strict schema checks (e.g., `transcript_text is None`, exact judge names `"Clarification safety"` & `"Guardrails"`, exact field sets, `≤4 min` polling). Any provider schema drift or slow queue **fails closed** immediately and leaves `<private-state-dir>/voice.pending` on disk as a durable non-resumable hold to prevent duplicate billing.

---

## 6. Day-5 Commit Compatibility (`cp35r-day5-dec29-candidate`)

- **Superseding Candidate:** `cp35r-day5-dec29-candidate` (built directly off `cp35r-public-release`; includes cherry-picked `cp34-day5-dec29-candidate` `2ae5f7e7ef449a52fd1cdb76c50a483d90172cdc` plus Codex `day5-P1-06.patch`, closing 30/45 negative receipt-verifier test cases).
- **Do NOT push `2ae5f7e` alone:** Unhardened `2ae5f7e` lacked strict JSON duplicate-key, non-finite number, size-cap, and full local fixture replay checks (`day5-P1-06.patch`).
- **Push note for Dec 29:** Once `cp35r-public-release` is fast-forwarded onto `origin/main`, `cp35r-day5-dec29-candidate` fast-forwards cleanly without rebasing or force-pushing.

---

## 7. Preserved Holds & Pinned Worker Digests

| Control / Digest | Value |
| --- | --- |
| `APPROVED_PLAN_SHA256` | `None` |
| `HARD_MAX_CALLS` | `48` |
| `APPROVED_DUBBING_MANIFEST_SHA256` | `None` |
| `APPROVED_DUBBING_15S_MANIFEST_SHA256` | `None` |
| `APPROVED_VOICE_MANIFEST_SHA256` | `None` |
| `approval_pins.*` (`PRISM`/`VOICE`/`DUBBING`) | `None` |
| `ExecutionAuthorization.can_execute_external_action` | `False` |
| Root `LICENSE` | Withheld pending `OD-6` |
| `prism_request.worker_digest()` | `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080` |
| `live_voice.worker_digest()` | `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace` |
| `live_dubbing_15s.worker_digest_15s()` | `c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d` |
| `content_studio_runner.worker_digest()` | `0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d` |
