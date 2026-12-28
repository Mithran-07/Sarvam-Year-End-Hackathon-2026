# CP29-A — Content Studio Accessibility Integration (Offline Phase A)

**Status:** **`OFFLINE_PREPARED_NOT_LIVE_VERIFIED`**  
*(This optional expansion is prepared offline only. It is **NOT** counted among the 7 individually smoke-verified products, is **NOT** a completed or recognized Content Studio integration, and has executed **0** live API calls.)*

**Hard Gates Active:**
- `APPROVED_DUBBING_MANIFEST_SHA256 = None` (CLI flags alone cannot authorize live execution)
- `APPROVED_PLAN_SHA256 = None` (scientific certification remains disabled)
- `HARD_MAX_CALLS = 48` (frozen P0 scientific pilot cap remains completely untouched)
- `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY = 1` blocks live dispatch in public/fixture mode

---

## 1. Verified Source Video Input

- **File:** `ConformaIndic-7Product-Demo.mp4`
- **SHA-256:** `80b0530b18a3cf62b61e9652c3f1fb7d3f98ace50ad3e7b445ba0bb130006d81`
- **Size:** `9,216,171` bytes (`8.79 MiB`)
- **Duration:** `98.800` seconds → **`99` whole seconds** for billing estimate
- **Streams:** `h264` `1920×1080` @ `30 FPS` + `aac` `48,000 Hz` mono (`1` ch)

---

## 2. Exact Confirmed REST Endpoints & Wire Schemas (`https://api.sarvam.ai`)

Implemented directly over `httpx` (matching all 7 existing adapters; zero new SDK dependency).

| Step | Method & URL | Auth Header | Wire Payload / Behavior |
| --- | --- | --- | --- |
| 1. Create Job | `POST /dubbing/jobs` | `api-subscription-key` | Verified REST keys only: `job_name`, `original_filename`, `src_lang="en-IN"`, `target_langs=["ta-IN"]`, `num_speakers=1`, `voice_cloning=false`, `voice_id="ishita"`, `pace_preset="normal"`, `editor_flow=false`, `export_options=["video", "srt"]` |
| 2. Upload Media | `PUT {upload_url}` | **NO API key** | `Content-Type: video/mp4`, `x-ms-blob-type: BlockBlob`, raw MP4 bytes. Host allowlisted strictly to `https://*.blob.core.windows.net` or `api.sarvam.ai`; SAS query string always redacted from logs/errors/receipts |
| 3. Start Job | `POST /dubbing/jobs/{job_id}/start` | `api-subscription-key` | Transitions job to `in_progress` |
| 4. Poll Live Status | `GET /dubbing/jobs/{job_id}/live-status` | `api-subscription-key` | Stops immediately on terminal `completed`, `partial_failure`, or `failed` |
| 5. Export Status | `GET /dubbing/jobs/{job_id}/export-status?limit=5` | `api-subscription-key` | Source of truth for downloads (`data.exports[]`); checks `status == "completed"` and signed `download_url` |
| 6. Download Assets | `GET {download_url}` | API key ONLY if host is `api.sarvam.ai` | Downloads Tamil MP4 (`video`) + Tamil subtitles (`srt`) privately to gitignored `results/dubbing/` |

**Hard-locked configuration safety:**
- `voice_cloning=False` and `num_speakers=1` enforced (multi-speaker jobs force cloning and silently ignore `voice_id`).
- `editor_flow=False` enforced (`editor_flow=True` doubles the provider rate and suppresses auto-export).
- `voice_id="ishita"` normalized lowercase; final acceptance of `"ishita"` remains subject to official live API validation (invalid values return `400 InvalidInputError`).
- `follow_redirects=False` on every request.

---

## 3. Complete Proposed Request-Count Breakdown (`23` Max, `0` Retries)

| Operation | Max HTTP Requests | Stop Condition |
| --- | :---: | --- |
| `POST /dubbing/jobs` | `1` | Abort on non-2xx, missing `job_id`, or unsafe `upload_url` |
| `PUT {upload_url}` | `1` | Abort on non-2xx; never create a duplicate job |
| `POST /dubbing/jobs/{job_id}/start` | `1` | Abort on non-2xx; never re-start |
| `GET /dubbing/jobs/{job_id}/live-status` | `16` | Stop on terminal status; preserve `job_id` on exhaustion |
| `GET /dubbing/jobs/{job_id}/export-status?limit=5` | `2` | Allows 1 follow-up poll while export finalizes |
| `GET {download_url}` (`video` + `srt`) | `2` | Abort on non-2xx or invalid container |
| **Total Proposed Ceiling** | **`23`** | **1 job max, 0 automatic retries, fail-closed** |

---

## 4. Billing, Cost & Free-Allowance Discrepancy (Pre-Live Gate)

- **Separate Ledger Required:** CP29-A uses a dedicated persistent ledger (`results/content_studio_dubbing_ledger.json`, `.anchor.json`, `results/content_studio_dubbing_attempts.jsonl`) + shared `AccountExecutionLock` + cross-ledger pending-checkpoint checks. The frozen **`HARD_MAX_CALLS = 48`** scientific pilot cap and existing Phase 2/3 ledgers remain completely untouched.
- **Estimated Provider Charge (NOT a guaranteed spending ceiling):** At the documented Pay-As-You-Go API rate of ₹40/min/language billed per whole second (`editor_flow=false`), `98.8s` → `99` whole seconds = **`₹66.00` excl. GST** (`₹77.88` if 18% GST applies on purchased top-ups). Actual billed debit depends on provider tier, taxes, and eligibility.
- **Proposed Credit Threshold (NOT a preventive spending control):** **`75.00` credits** is a proposed manual **detection-only** threshold observed at 2dp dashboard resolution before/after execution. It cannot hard-prevent a server-side debit during an in-flight job.
- **Account & Credit Eligibility:** Standard `SARVAM_API_KEY` authentication (`api-subscription-key`). Whether this account's hackathon credits cover Dubbing API calls remains **unverified**.
- **UNRESOLVED Free-Allowance Documentation Conflict:** Sarvam docs reference **both** a *"30 minutes"* promotional offer **and** a *"60 minutes"* Content Studio free allowance. `verify_live_manifest_authorization()` **blocks live dispatch** until `free_allowance_conflict_resolved=True` is explicitly attested after dashboard verification.

---

## 5. Failure, Interruption, Resume & Retention Rules

- **`402 insufficient_quota_error` / `429 rate_limit_exceeded_error`:** Fail closed immediately, **0 automatic retries**.
- **No refunding mid-run cancel:** Once `POST /dubbing/jobs/{job_id}/start` runs, treat the single-job charge as committed (`DELETE` removes assets only; credits are non-refundable).
- **Interrupted / unfinished jobs:** `ContentStudioDubbingLedger` records `remote_job_id` and blocks duplicate `POST /dubbing/jobs` creation (`DubbingDuplicateJobBlockedError`). Subsequent polling requires an explicit `DubbingResumeManifest` specifying `remote_job_id`, `remaining_http_budget`, and owner approval statement.
- **Retention & publication:** Signed download URLs expire (~24h); job storage retention is workspace-configured (~7 days typical). Any future Tamil dubbed output MUST stay **private and gitignored** under `results/dubbing/` until commercial redistribution rights and Tamil quality review are completed.

---

## 6. Output Quality Verification Plan

1. **Automated checks (`validate_dubbed_output_media`):** MP4 `ftyp` signature, `ffprobe` video/audio stream check, duration tolerance (`source_duration_s ± 5.0s`), **`ffmpeg` audio silence detection** (`silencedetect=noise=-40dB:d=2.0,volumedetect` flagging `mean_volume_db < -50.0` or `silence_ratio > 0.85`), and UTF-8 Tamil SRT timestamp + Unicode (`\u0B80-\u0BFF`) verification.
2. **Mandatory human Tamil-language quality review (`requires_human_tamil_review=True`):** Pronunciation/pacing intelligibility, audio-visual alignment across all 10 scenes, technical accuracy (no fabricated reliability/certification claims), disclosure accuracy, and rights review prior to any publication.

---

## 7. Pre-Live Approval Template (NOT Authorized Now)

> *"I authorize ONE live Sarvam Content Studio dubbing job (`cp29a-dubbing-en-ta-v1`) using manifest SHA-256 `[EXACT MANIFEST SHA-256]` bound to `ConformaIndic-7Product-Demo.mp4` (`80b0530b18a3cf62b61e9652c3f1fb7d3f98ace50ad3e7b445ba0bb130006d81`, `98.8s`), `src_lang="en-IN"`, `target_langs=["ta-IN"]`, `voice_cloning=false`, `voice_id="ishita"`, `editor_flow=false`, `export_options=["video", "srt"]`. Fresh dashboard balance: `[EXACT 2DP BALANCE]` credits; zero concurrent Sarvam activity; 30-min vs 60-min free-allowance conflict resolved on dashboard: `[YES + OBSERVED STATUS]`. I authorize the dedicated ledger (`max_jobs=1`, `max_http_requests=23`, `0` retries, detection-only threshold `75.00` credits; estimated charge `₹66.00` excl. GST — not a guaranteed ceiling), separate from the frozen 48-call pilot cap, accept non-refundable job commitment after `/start`, and require private gitignored output storage until human Tamil review and redistribution rights are confirmed."*
