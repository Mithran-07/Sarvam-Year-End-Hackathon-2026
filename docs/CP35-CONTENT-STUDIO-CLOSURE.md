# CP35 — Content Studio Final Evidence Closure & Ninth Product Recognition

**Classification:** **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** *(single 15-second `en-IN → ta-IN` REST API execution completed; zero additional Content Studio API calls authorized)*  
**Privacy note:** Raw provider `job_id`, `export_id`, signed storage URLs, account credit balances, and generated media remain strictly private (`0600`, outside Git).

---

## 1. Execution & Billing Reconciliation Summary

| Check | Verified Outcome |
| --- | --- |
| **API workflow exercised** | Real 6-step async REST pipeline via `live_dubbing_15s.py` → `ContentStudioDubbingAdapter` (`POST /dubbing/jobs` → `PUT` exact AWS S3 host `saas-prod-studio-app.s3.amazonaws.com` → `POST /start` → `3 × GET /live-status` → `2 × GET /export-status` → `GET Tamil.mp4` + `GET Tamil.srt`) |
| **HTTP usage / retries** | **`10` requests** in the completed job plus **`1` earlier blocked attempt** (**`11 / 23`** total budget) · **`0`** automatic retries · **`1`** completed job (`49s` wall time) |
| **Source media** | `ConformaIndic-Checkpoint-2-Narrated.mp4` (`15.0s`, `h264 1920×1080`, `aac 48kHz 2ch`, SHA-256 `73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2`) |
| **Observed credit deduction** | **`0.00` credits** *(displayed dashboard precision — owner confirmed unchanged; not proof of zero fractional/future billing)* |
| **Free dubbing allowance consumed** | **Exactly `15` seconds** *(owner confirmed — first empirical observation that the free dubbing allowance covered **this specific** `en-IN → ta-IN` REST API job; does **not** guarantee universal future REST API coverage)* |
| **Output MP4 (`tamil_15s.mp4`, private)** | Valid container · `1,215,563` B · `15.000000s` (`duration_delta_s = 0.0`) · `h264 1920×1080` + `aac 44100Hz 2ch` · `mean_volume_db = -19.4` · `max_volume_db = -1.8` · `silence_ratio = 0.0` · `warnings = []` |
| **Output SRT (`tamil_15s.srt`, private)** | Valid UTF-8 Tamil SRT (`748` B, `srt_valid = true`, `srt_contains_tamil = true`, zero `"Normal index"` corruption, zero guarantee claims) |
| **Owner audio-quality review** | **`ACCEPTED_BY_OWNER`** *(owner listened to the dubbed Tamil MP4 and accepted audio quality)* |
| **Prior Attempt-1 hold** | Archived intact without deletion (blocked fail-closed on Azure-only allowlist before upload or `/start`; `0.00` credit / `0s` allowance impact) |

---

## 2. Preserved Automated Check Failure & Honest Limitations

The original automated `content_preservation.passed` result was **`false`** and is **preserved unchanged** (never rewritten to pass):

1. **Reference-script mismatch:** The automated checker compared the actual dubbed Tamil narration (*"recognize uncertainty and route risky decisions to human review… foundation for trustworthy multilingual AI… Seven Sarvam products and eleven Prism languages have been smoke tested"*) against the generic `briefing_15s` template string (*"no external action"*).
2. **Minor brand transliteration drift:** The Tamil SRT rendered **`"ConformaIndic"`** phonetically as **`"கன்ஃபார்மர் இண்டிக்"`** (*Conformer Indic*) instead of exact brand spelling — far better than CP33-L-C's `"Normal index"`, yet still a minor transliteration limitation.
3. **Single-clip scope:** Only **one** `15s` `en-IN → ta-IN` clip was live-verified (`0` bulk/multi-language claims).
4. **Prior web-editor export failure remains documented:** The interactive CP33-L-C web-editor preview failed both MP4 exports; REST API mode (`editor_flow=false`) exported cleanly here, without claiming the web-editor defect is resolved.
5. **Media-rights & publication hold:** `media_rights_review = "pending"`, `terminology_safety_review = "pending"`, and **`publication = "blocked"`** until separately approved.

---

## 3. Copy-Ready Ninth Sarvam Product Recognition Submission

> **Product:** Sarvam Content Studio — Dubbing API (`POST /dubbing/jobs`, `editor_flow=false`, `voice_cloning=false`, `voice_id="ishita"`)
>
> **Classification:** **`LIVE_API_VERIFIED_WITH_LIMITATIONS`** (genuine code integration + live execution)
>
> **Code References:** `src/conformaindic/integrations/content_studio.py` (exact-host S3 allowlist + job-ID persistence before URL check), `src/conformaindic/live_dubbing_15s.py` (fail-closed single-job runner; historical `worker_digest_15s = c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d` preserved pending owner re-pin of CP35-R hardening patches), `src/conformaindic/integrations/content_studio_workflow.py` (4-way distinction vs Saaras/Bulbul/Mayura + terminology verifier + export diagnostic), and `Product readiness` workbench UI (offline samples clearly separated from reported history and the original failed REST check).
>
> **Verified Live Evidence:** Executed **1** end-to-end `en-IN → ta-IN` REST API dubbing job (`10` requests after `1` earlier blocked attempt, **`11/23`** total HTTP budget, `0` retries, `49s` wall time) on our `15.0s` demo clip (`ConformaIndic-Checkpoint-2-Narrated.mp4`, SHA-256 `73af04e4252f50a65da936638595fa554c7b30f507c46297346bbe0a8fe5b4b2`). Received valid **`15.0s` Tamil MP4** (`h264/aac`, `-19.4 dB`, `0.0%` silence, owner audio-quality accepted) and valid **Tamil SRT** (`748` B, zero `"Normal index"` corruption, zero guarantee claims). Observed **`0.00` credit deduction at displayed dashboard precision** and **`15s` free dubbing allowance consumed** for this specific run only. The **`98.8s` demo dubbing plan remains unexecuted**.
>
> **Honest Limitations:** Single `15s` `en-IN → ta-IN` clip only (not multi-language or bulk verified; separate from the historical 7/7 smoke table); original automated content-preservation check flagged **`false`** and is preserved unchanged (generic reference-script mismatch + minor phonetic transliteration `"கன்ஃபார்மர் இண்டிக்"` instead of `"ConformaIndic"`); CP33-L-C web-editor dual-MP4 export failure remains unresolved for the editor UI; `media_rights_review = "pending"`, `terminology_safety_review = "pending"`, and generated media remains private (**`publication = blocked`**).
>
> **Why Distinct:** Full async video/audio/subtitle localization pipeline — distinct from `Saaras v4` (STT), `Bulbul v4 Flash` (TTS), and `Mayura` (text translation).

---

## 4. Immediate Next Track: Voice Agents (Independent)

- **Target:** Complete the **10th** genuine live-verified product using `live_voice.py` (`worker_sha256 = 8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace`, `3` cases, `≤10` HTTP, `0` retries, `0` phone calls, est. `₹6.00` excl. GST).
- **Exact 5 owner-supplied fields needed in a private `0600` JSON file:** `org_id`, `workspace_id`, `app_id`, committed integer `app_version` (with Kannada closing fix), and 64-hex `agent_configuration_sha256`.
