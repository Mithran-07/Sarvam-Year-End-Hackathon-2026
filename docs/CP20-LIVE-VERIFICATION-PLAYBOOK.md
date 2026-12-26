# CP20 — Live Verification Playbook (Ready 4 Products, Speech Fixtures & 7 Indic Checks)

**Status:** `PREPARED_OFFLINE — ZERO LIVE CALLS EXECUTED BY THIS PLAYBOOK`  
**`APPROVED_PLAN_SHA256`:** `None` (unset)  
**Separate Exploratory Ledger:** `results/exploratory_smoke_budget_ledger.json` (`sequence=1`, `phase2-6products`: `0/6` jobs, `0/13` HTTP, `0.00/3.00` detection-only credits; `phase3-10lang-exploratory`: `0/14` jobs, `0/21` HTTP, `0.00/2.00` detection-only credits).  
**Phase 1 Pilot Ledger (Untouched):** `33/48` (`15` reserve attempts unused — **never** used by Phase 2 or Phase 3).

> [!CAUTION]
> **Every command below requires explicit owner approval before execution.**  
> **NEVER** reuse an old dashboard balance reading. Supply your freshly refreshed **exact 2-decimal-place (`<X.XX>`)** Sarvam dashboard balance immediately before each live call.  
> **Estimated INR (excl. GST) and observed hackathon credits are strictly separate units** — no INR-to-credit conversion is assumed or inferred.

---

## 1. Immediate `OD-3` Auto-Top-Up Resolution & Owner Authorization Checklist

Before running ANY command in §§2–4, resolve **`OD-3` (`UNVERIFIED_SETTING_NOT_FOUND`)** by choosing **one** option below and pasting a signed response:

- **Option A — Confirmed OFF on dashboard:** Confirmed no auto-top-up toggle is enabled on Pay As You Go billing page and no payment method/auto-recharge is configured.
- **Option B — Written Sarvam support confirmation:** Sarvam support confirmed in writing that Pay As You Go without saved payment details hard-stops at zero balance.
- **Option C — Explicit dated owner risk-acceptance (unverified toggle fallback):** Acknowledging auto-top-up OFF cannot be UI-verified because no toggle exists, while keeping all compensating controls active (hard pre-send job/HTTP caps, `1` job per invocation, zero retries, mandatory 2dp dashboard balance checkpoint after every job, shared `AccountExecutionLock`, no concurrent account activity, immediate fail-closed stop on any anomaly).

### Copy-Pasteable Authorization Block (for Ready 4 Phase 2 Products)

```text
I explicitly authorize CP20 Phase 2 Ready-4 live smoke verification ONLY:
- Jobs authorized: p2-sarvam-105b, p2-mayura-hi-en, p2-bulbul-kn, p2-doc-ai-en (in order)
- Hard pre-send caps: 4 jobs / max 11 HTTP requests total (1 + 1 + 1 + 8), 0 retries
- Fresh 2dp Sarvam dashboard balance: <X.XX>
- OD-3 resolution selected: <Option A | Option B | Option C>
- Zero concurrent local or external activity sharing this Sarvam account
- Detection-only credit ceiling: 3.00 hackathon credits (post-request check only)
- INR estimates excl. GST are NOT equated to hackathon credits
- Bulbul output audio will NOT be published; Document AI uses zero-PII 1-page synthetic PDF only (8-day retention)
- Phase 1 reserve attempts (15) remain UNUSED; APPROVED_PLAN_SHA256 remains None
```

---

## 2. Individual Live Commands — 4 Ready Phase 2 Products (Dry-Run Verified)

All 4 commands below passed `dry_run=True` with `http_requests_sent=0` and `blocked_speech_jobs=[]`, `blocked_pdf_jobs=[]`. Run **one job at a time**, checking your refreshed 2dp dashboard balance **between every job**.

### Summary Table

| Order | Job ID | Product / Model | Endpoint | Locale | Max HTTP | Est. PAYG INR (excl. GST)* | Special Constraint |
| ---: | :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| 1 | `p2-sarvam-105b` | Sarvam 105B (`sarvam-105b`) | `POST /v2/chat/completions` | `en-IN` | **`1`** | `~₹0.011` | `reasoning_effort=null`, `max_tokens=220`, `temperature=0.2`, `finish_reason="length"` rejected |
| 2 | `p2-mayura-hi-en` | Mayura (`mayura:v1`) | `POST /translate` | `hi-IN → en-IN` | **`1`** | `~₹0.400` | `TRANSLATED_ROBUSTNESS_PATH` isolated from native benchmark |
| 3 | `p2-bulbul-kn` | Bulbul (`bulbul:v4-flash`) | `POST /text-to-speech` | `kn-IN` | **`1`** | `~₹0.600` | **Do NOT publish or redistribute output audio (`C-04`/`C-06`)** |
| 4 | `p2-doc-ai-en` | Document AI (`sarvam-vision-v1`) | `POST /doc-ai/v1/job/parse` | `en-IN` | **`8`** (`1`+`≤6` polls @ `2.0s`+`1`) | `~₹0.500` | Zero-PII 1-page PDF (`e1bf057c...f6b16`); **8-day server retention** |
| | **Ready-4 Total** | | | | **`11` HTTP max** | **`~₹1.511` excl. GST** | Detection-only limit: **`3.00` credits** |

*\*Published PAYG INR rates (excl. GST) tracked strictly separately from hackathon credits.*

### Job 1 — Sarvam 105B (`max 1 HTTP`, `0` retries)

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products \
  --single-job-id p2-sarvam-105b \
  --balance-before "<X.XX>" \
  --confirm-2dp-balance \
  --ack-detection-only-budget \
  --expected-no-concurrent-activity \
  --allow-live
```

### Job 2 — Mayura Translate (`max 1 HTTP`, `0` retries)

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products \
  --single-job-id p2-mayura-hi-en \
  --balance-before "<Y.YY>" \
  --confirm-2dp-balance \
  --ack-detection-only-budget \
  --expected-no-concurrent-activity \
  --allow-live
```

### Job 3 — Bulbul v4 Flash (`max 1 HTTP`, `0` retries — DO NOT PUBLISH AUDIO)

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products \
  --single-job-id p2-bulbul-kn \
  --balance-before "<Z.ZZ>" \
  --confirm-2dp-balance \
  --ack-detection-only-budget \
  --expected-no-concurrent-activity \
  --allow-live
```

### Job 4 — Document AI (`max 8 HTTP`, `max_polls=6`, `poll_interval_s=2.0`, `0` retries)

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products \
  --single-job-id p2-doc-ai-en \
  --pdf-en results/fixtures/synthetic_doc_en_1page.pdf \
  --balance-before "<W.WW>" \
  --confirm-2dp-balance \
  --ack-detection-only-budget \
  --expected-no-concurrent-activity \
  --allow-live
```

### Mandatory Post-Job Checkpoint Command (Run After Every Single Job Above)

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products \
  --balance-after "<NEW_EXACT_2DP_BALANCE>" \
  --ack-checkpoint \
  --ack-detection-only-budget
# Add --ack-sub-resolution-debit ONLY if observed debit is exactly 0.00 credits.
```

### Mandatory Stop Conditions (All Phase 2 & Phase 3 Jobs)

- Stop immediately on HTTP `401` / `402` / `403`, any `3xx` redirect, schema/validation error, `finish_reason="length"` (105B), guardrail override/guarantee rejection (105B), DocAI poll exhaustion (`>6` polls), transport/timeout error, or lock contention.
- Any ambiguous interrupted request remains **`CONSUMED`** in the ledger and is **never** automatically replayed.
- Halt phase immediately if cumulative observed deduction exceeds `3.00` credits (Phase 2) or `2.00` credits (Phase 3).

---

## 3. Blocked Speech Fixture Instructions — Kannada Saaras (`kn-IN`) & Odia Dictate (`or-IN`)

Both `p2-saaras-kn` and `p2-dictate-or` are currently **`BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`**. Full consent checklist & template live in [`docs/CP17-R-FIXTURE-PROVENANCE.md`](CP17-R-FIXTURE-PROVENANCE.md).

**Never** substitute chimes, tones, silence, wrong-language TTS, or unauthorized third-party recordings.

### Required Audio Spec (All Clips)
- `16 kHz`, **mono**, **16-bit PCM WAV** (`pcm_s16le`), duration `2.0–10.0s` (`≤ 10.0s`), size `≤ 1 MiB`.
- Zero PII, quiet room, recorded by the owner or a consenting fluent adult speaker.

### Scripts to Read Aloud

| Target Job | API Locale | Output Path | Native-Script Sentence |
| :--- | :--- | :--- | :--- |
| `p2-saaras-kn` (`saaras:v4`) | **`kn-IN`** | `results/fixtures/owner_speech_kn_in.wav` | `ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಏಳು ಗಂಟೆಗೆ ಅಲಾರಂ ಇಡು` |
| `p2-dictate-or` (`dictate-v1-2026-11-05`) | **`or-IN`** *(NOT `od-IN`)* | `results/fixtures/owner_speech_or_in.wav` | `ସମୀକ୍ଷକ ଟିପ୍ପଣୀ: ଏହା ଆଲାର୍ମ ଅନୁରୋଧ, ନିଶ୍ଚିତକରଣ ଆବଶ୍ୟକ।` |
| `p3-dictate-bn` *(optional Phase 3)* | **`bn-IN`** *(MASSIVE uses `bn-BD`)* | `results/fixtures/owner_speech_bn_in.wav` | `পর্যালোচকের নোট: এটি অ্যালার্ম অনুরোধ, নিশ্চিতকরণ প্রয়োজন।` |

### Convert, Check & Fingerprint

```bash
ffmpeg -i input_kn.m4a -t 10 -ac 1 -ar 16000 -c:a pcm_s16le results/fixtures/owner_speech_kn_in.wav
ffmpeg -i input_or.m4a -t 10 -ac 1 -ar 16000 -c:a pcm_s16le results/fixtures/owner_speech_or_in.wav
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,sample_rate,channels -of default=noprint_wrappers=1 results/fixtures/owner_speech_kn_in.wav results/fixtures/owner_speech_or_in.wav
shasum -a 256 results/fixtures/owner_speech_*.wav
```

*(Note: `results/fixtures/owner_speech_*.wav` are now gitignored so personal voice recordings are never committed.)*

### Commands Once Valid Recordings & Separate Approval Are Ready

```bash
# Saaras v4 Kannada (1 HTTP, 0 retries, ~₹0.082 excl. GST est.)
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products --single-job-id p2-saaras-kn \
  --audio-kn results/fixtures/owner_speech_kn_in.wav \
  --balance-before "<B.BB>" --confirm-2dp-balance --ack-detection-only-budget --expected-no-concurrent-activity --allow-live

# Dictate Odia (1 HTTP, 0 retries, or-IN, ~₹0.083 excl. GST est.)
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase2-6products --single-job-id p2-dictate-or \
  --audio-or results/fixtures/owner_speech_or_in.wav \
  --balance-before "<C.CC>" --confirm-2dp-balance --ack-detection-only-budget --expected-no-concurrent-activity --allow-live
```

---

## 4. Phase 3 — Exploratory Verification of 7 Remaining Indian Languages (Separate Phase)

Uses the isolated `phase3-10lang-exploratory` slice in `results/exploratory_smoke_budget_ledger.json` (hard caps: `14` jobs / `21` HTTP; detection-only limit: `2.00` credits). All 7 Prism jobs below passed `dry_run=True` (`http_requests_sent=0`).

> **Scientific Boundary:** These 7 languages are **exploratory application checks only** — never certified, never entering the frozen 4-language (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) scientific benchmark.

### 7 Ready Exploratory Prism Calls (`7` HTTP total, `~₹0.035` excl. GST est.)

Run each individually with `--balance-after` checkpoint confirmation between jobs (same pattern as §2, changing `--phase phase3-10lang-exploratory` and `--single-job-id`):

| Job ID | Locale | In MASSIVE 1.1? | Max HTTP | Est. INR (excl. GST) |
| :--- | :--- | :--- | ---: | :--- |
| `p3-prism-te` | `te-IN` (Telugu) | Yes | 1 | `~₹0.005` |
| `p3-prism-ml` | `ml-IN` (Malayalam) | Yes | 1 | `~₹0.005` |
| `p3-prism-bn` | `bn-IN` (Bengali) | `bn-BD` split | 1 | `~₹0.005` |
| `p3-prism-mr` | `mr-IN` (Marathi) | Absent | 1 | `~₹0.005` |
| `p3-prism-gu` | `gu-IN` (Gujarati) | Absent | 1 | `~₹0.005` |
| `p3-prism-pa` | `pa-IN` (Punjabi) | Absent | 1 | `~₹0.005` |
| `p3-prism-od` | `od-IN` (Odia) | Absent | 1 | `~₹0.005` |

```bash
# Template (substitute <JOB_ID> and refreshed <BALANCE>):
PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py \
  --phase phase3-10lang-exploratory \
  --single-job-id "<JOB_ID>" \
  --balance-before "<BALANCE>" \
  --confirm-2dp-balance \
  --ack-detection-only-budget \
  --expected-no-concurrent-activity \
  --allow-live
```

### Optional Locale-Split Checks in Phase 3 (Separate Authorization)

- Ready without speech fixtures: `p3-translate-bn`, `p3-bulbul-od` *(do NOT publish audio)*, `p3-translate-od`, `p3-doc-ai-od` (`--pdf-en`, `max_http=8`, 8-day retention).
- Blocked pending speech fixtures: `p3-dictate-bn` (`--audio-bn`), `p3-saaras-od` (`--audio-or`), `p3-dictate-or` (`--audio-or`).
