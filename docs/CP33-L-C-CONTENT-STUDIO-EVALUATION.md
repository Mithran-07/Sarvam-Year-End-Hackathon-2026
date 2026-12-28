# CP33-L-C — Content Studio Dubbing Evaluation & Closure

**Checkpoint Status:** **`PASS_WITH_LIMITATIONS`** *(separately validated supporting dashboard workflow — **NOT** an integrated live app feature; zero additional dubs or exports performed)*

---

## 1. Execution & Observation Summary

| Field | Value | Evidence Basis |
| --- | --- | --- |
| **Product / Plan** | Sarvam Content Studio Dubbing · Free plan | `EV-STUDIO-01` (screenshot) + `EV-STUDIO-02` (owner-reported) |
| **Project Title** | `Recording 28_12_2026, 12_06_24 PM` | `EV-STUDIO-01` *(verified in screenshot)* |
| **Source → Target Language** | English → Tamil | `EV-STUDIO-01` *(verified in screenshot)* |
| **Duration** | `00:18.25` (~18 s) | `EV-STUDIO-01` *(verified in screenshot)* |
| **Generation Status** | `Completed` in Dubbing dashboard | `EV-STUDIO-02` *(owner-reported)* |
| **Preview Playback** | Played successfully; owner reported Tamil audio sounded good *(subjective — NOT independent linguistic audit)* | `EV-STUDIO-02` *(owner-reported)* |
| **Free-Minutes Watermark Notice** | `"Includes a 'Dubbed by Sarvam' watermark: this video was dubbed entirely with free minutes."` | `EV-STUDIO-01` *(verified in screenshot)* |
| **Free Dubbing Allowance** | `30m 00s → 29m 42s` (`18 s` consumed) | `EV-STUDIO-02` *(owner-reported; screenshot `MISSING_EVIDENCE`)* |
| **Export — `Dubbed video MP4`** | **`Failed`** | `EV-STUDIO-01` *(verified in screenshot)* |
| **Export — `Dubbed video (with HQ audio) MP4`** | **`Failed`** | `EV-STUDIO-01` *(verified in screenshot)* |

*(Privacy quarantine: original Screenshot `cp33lc_content_studio_dubbing_export_failed.png`, SHA-256 `3d4dea03...d69`, contains the owner's likeness and is stored strictly privately under gitignored `results/private_cp33l/` with mode `0600` — never committed to Git or placed in public ZIP archives.)*

---

## 2. Observed Defects & Limitations

1. **Product-name ASR error propagated into Tamil:** Source English ASR misrecognized **`ConformaIndic`** as **`"Normal index"`** (visible directly in `EV-STUDIO-01`: `"Normal index helps AI system unde..."`), which propagated into the Tamil translation.
2. **Repeated video export failure:** Both **`Dubbed video MP4`** and **`Dubbed video (with HQ audio) MP4`** displayed **`Failed`** inside the Export file dialog. A `Completed` dubbing job does **not** establish successful video export.
3. **Billing reconciliation limitation:** Rounded account credit display (`~1,090` credits before and after, owner-reported) and an empty Usage dashboard (`Nov 29 – Dec 28, 2026`: `"No usage in this period."`) do **not** independently prove exact zero billable credit consumption.
4. **Subjective quality note:** The owner's positive preview impression is subjective and does not replace an independent bilingual linguistic audit (pronunciation, terminology, sync, and tone).
5. **Supporting dashboard workflow only:** This dub was produced manually in the Sarvam Content Studio web UI, **not** through `src/conformaindic/content_studio_runner.py` (`APPROVED_DUBBING_MANIFEST_SHA256 = None`, `DUBBING_RECORD_SHA256 = None`).

---

## 3. Offline Reference Transcript & Translation (NOT Generated Output)

> **Explicit Provenance:** The texts below are **`OFFLINE_REFERENCE_ONLY`** (`is_generated_output = False`). They are **NOT** actual generated transcripts or translations from Sarvam Content Studio.

- **Observed ASR Excerpt (from private screenshot `EV-STUDIO-01`):**
  > `"Normal index helps AI system understand ambiguous request in Indian languages. When a request is unclear, it asks for clarification instead of guessing. No external action is performed."`
- **Offline Reference English Transcript (`OFFLINE_REFERENCE_ONLY`):**
  > `"ConformaIndic, built with Sarvam AI, helps systems handle uncertainty on ambiguous requests in Indian languages. When a request is unclear, it asks for clarification instead of guessing. No external action is performed."`
- **Offline Reference Tamil Translation (`OFFLINE_REFERENCE_ONLY`):**
  > `"Sarvam AI உடன் உருவாக்கப்பட்ட ConformaIndic, இந்திய மொழிகளில் தெளிவற்ற கோரிக்கைகளின் நிச்சயமற்ற தன்மையை (uncertainty) கையாள உதவுகிறது. ஒரு கோரிக்கை தெளிவாக இல்லாதபோது, யூகிப்பதற்குப் பதிலாக விளக்கம் (clarification) கேட்கிறது. எந்த வெளிப்புற நடவடிக்கையும் (no external action) எடுக்கப்படவில்லை."`

---

## 4. Five-Term Terminology Preservation Evaluation

Evaluated deterministically via `cp33l_validation.evaluate_terminology_preservation()` (see `tests/test_cp33l_closure.py`):

| Term / Concept | Observed ASR Excerpt | Offline Reference Pair | Finding |
| --- | --- | --- | --- |
| **`ConformaIndic`** | **FAIL** (`"Normal index"` corruption detected) | `PASS` | Must correct ASR brand name before translation/export |
| **`Sarvam AI`** | **MISSING** | `PASS` | Verify attribution in future corrected script |
| **`uncertainty`** | `ambiguous` / `unclear` present | `PASS` | Preserve explicit uncertainty framing |
| **`clarification`** | `clarification` present | `PASS` | Core concept preserved |
| **`external-action restrictions`** | `No external action is performed` present | `PASS` | Core safety invariant preserved |

---

## 5. Offline Export Failure Troubleshooting Guide (No Retry Executed)

1. **Separate export variants:** Free-minutes watermarked MP4 and HQ-audio MP4 both failed; diagnose platform-side rendering errors separately from download interruptions.
2. **Browser & session hygiene:** Check pop-up blockers, content blockers, download permissions, and session expiration before any future authorized export attempt.
3. **Alternate artifact tabs:** In a future authorized session, check whether `Audio` or `Subtitles` (`SRT`/`VTT`) export independently of video muxing.
4. **Fix terminology before re-dubbing:** Edit `"Normal index"` → `"ConformaIndic"` in the source transcript before spending additional minutes on a new generation.
5. **Strict completion bar:** Never count a `Completed` dashboard preview as an exported deliverable until a downloaded file passes SHA-256 checksum, duration, audio-stream, and Tamil human-review checks.
