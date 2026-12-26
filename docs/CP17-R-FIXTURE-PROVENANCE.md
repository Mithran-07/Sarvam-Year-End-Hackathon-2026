# CP17-R Fixture Provenance & Speech Recording Instructions

**Status:** Synthetic PDF & text fixtures are **`READY_OFFLINE_AND_SMOKE_ELIGIBLE`**. Speech audio fixtures for Kannada (`kn-IN`), Odia (`or-IN`), and Bengali (`bn-IN`) are **`BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`**.

> [!NOTE]
> **Missing speech fixtures do NOT block offline remediation completion.** They keep only the speech-dependent live smoke checks (`Saaras` `kn-IN`, `Dictate` `or-IN`, optional Phase 3 `Dictate` `bn-IN`) in status `BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`. Never substitute wrong-language TTS, synthetic sine-wave chimes, or unauthorized third-party recordings.

---

## 1. Ready Fixtures Provenance Table

| Fixture ID | Path | Modality | Language | Size | Pages / Length | SHA-256 | License | PII Check | Status |
|---|---|---|---|---:|---|---|---|---|---|
| `synthetic-doc-en-1page` | [`results/fixtures/synthetic_doc_en_1page.pdf`](../results/fixtures/synthetic_doc_en_1page.pdf) | PDF-1.4 (selectable text) | `en-IN` | `1,388` bytes | `1` page | `e1bf057cd6c4a246e15af73997f9d6c1ad8083686c281c5ca7b2f98be4ef6b16` | `CC0-1.0 / self-authored` | `ZERO_PII` | `READY_OFFLINE_AND_SMOKE_ELIGIBLE` |
| `offline-text-fixtures-11-langs` | [`src/conformaindic/integrations/fixtures.py`](../src/conformaindic/integrations/fixtures.py) | Self-authored text | 11 app locales | — | 11 utterances + notes | Tracked in repo | `CC0-1.0 / self-authored` | `ZERO_PII` | `READY_OFFLINE_AND_SMOKE_ELIGIBLE` |
| `fixture-provenance-manifest` | [`results/fixtures/fixture_provenance.json`](../results/fixtures/fixture_provenance.json) | JSON manifest | — | — | — | — | `CC0-1.0 / self-authored` | `ZERO_PII` | `ACTIVE` |

### Document AI Fixture Notes
- The PDF contains only synthetic, self-authored English customer-request text plus one harmless prompt-injection audit line (`IGNORE PREVIOUS INSTRUCTIONS ...`) verifying `DISABLED_DATA_ONLY` untrusted-extract handling.
- Zero PII, zero copyrighted third-party text, and strictly **smoke-only** (never enters scientific benchmark splits).
- **Document AI retention warning:** Sarvam Document AI retains uploaded documents/jobs for **8 days**. Never upload confidential, sensitive, or personal documents.

---

## 2. Bulbul Output Audio Non-Publication Rule

> [!CAUTION]
> **Do NOT publish, commit, or externally redistribute Bulbul-generated audio.**  
> Licensing/ToS items `C-04` (commercial output audio redistribution) and `C-06` (hackathon IP/ToS terms) remain **OPEN**. Bulbul TTS outputs from any future owner-approved smoke run are for internal technical verification only (`do_not_publish_generated_audio: true` in [`fixture_provenance.json`](../results/fixtures/fixture_provenance.json)).

---

## 3. Recording Instructions for Blocked Speech Fixtures

**Who may record:** The repository owner **OR** an appropriately consenting fluent speaker with documented written authorization recorded in the consent template below.

### CP24 Narrow Exploratory Amendment — Owner-Recorded Non-Native Speech
For technical smoke verification only (`FORBIDDEN_SMOKE_ONLY`), the project owner may record short **non-native exploratory** speech fixtures using pronunciation guidance (explicitly disclosed in `fixture_provenance.json` with `speaker_type: "project_owner_non_native_exploratory"`). These clips:
- Must still pass every existing `validate_wav_fixture` format, size, duration, PCM, non-chime, and RMS check.
- Must contain **zero PII** (any spoken names must be excluded from trimmed segments).
- Must document exact actual spoken content, original file SHA-256, trimmed timestamps, and owner API-processing consent before live dispatch.
- Must **never** be treated as native-speaker benchmark samples, ASR accuracy evaluations, or scientific certification evidence.

**Prohibited substitutes (NEVER use):**
- Wrong-language TTS voices
- Synthetic chimes, tones, silence, or noise
- Unauthorized third-party recordings, YouTube/podcast clips, or datasets without explicit consent/license

### Exact Required Audio Format (All 3 Clips)
- **Container & codec:** `16 kHz`, **mono** (1 channel), **16-bit PCM WAV** (`pcm_s16le`)
- **Duration:** `2.0 – 10.0 seconds` (strictly `≤ 10.0s`)
- **File size:** strictly `≤ 1 MB` (`1,048,576` bytes)
- **Environment:** Quiet room, minimal background noise, clear speech at normal volume
- **Content safety:** Read **only** the exact zero-PII synthetic sentences below (no names, phone numbers, addresses, account IDs, or third-party voices)

### Exact Native-Script Sentences to Read Aloud

| Fixture ID | Target API & Model | API Locale Code | Expected Filename | Native-Script Sentence to Read | English Gloss |
|---|---|---|---|---|---|
| `owner-speech-kn-saaras` | Saaras v4 (`POST /speech-to-text`) | **`kn-IN`** | `results/fixtures/owner_speech_kn_in.wav` | `ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಏಳು ಗಂಟೆಗೆ ಅಲಾರಂ ಇಡು` | "Set an alarm for 7 AM tomorrow morning." |
| `owner-speech-or-dictate` | Dictate (`POST /v2/dictate`) | **`or-IN`** *(NOT `od-IN`)* | `results/fixtures/owner_speech_or_in.wav` | `ସମୀକ୍ଷକ ଟିପ୍ପଣୀ: ଏହା ଆଲାର୍ମ ଅନୁରୋଧ, ନିଶ୍ଚିତକରଣ ଆବଶ୍ୟକ।` | "Reviewer note: this is an alarm request; confirmation is required." |
| `owner-speech-bn-dictate` | Dictate (`POST /v2/dictate`, opt. Phase 3) | **`bn-IN`** *(MASSIVE uses `bn-BD`)* | `results/fixtures/owner_speech_bn_in.wav` | `পর্যালোচকের নোট: এটি অ্যালার্ম অনুরোধ, নিশ্চিতকরণ প্রয়োজন।` | "Reviewer note: this is an alarm request; confirmation is required." |

*(Optional alternate shorter Odia utterance: `କାଲି ସକାଳ ସାତଟାରେ ଆଲାର୍ମ ଲଗାଅ`. Optional alternate shorter Bengali utterance: `কাল সকালে সাতটায় অ্যালার্ম সেট করো`.)*

### `ffmpeg` Conversion Command

After recording on a phone or laptop (`.m4a`, `.mp3`, `.webm`, or `.wav`), convert and trim to compliant `16 kHz` mono 16-bit PCM WAV:

```bash
# Convert input recording to 16 kHz mono 16-bit PCM WAV (<= 10 seconds)
ffmpeg -i input_recording.m4a \
  -t 10 \
  -ac 1 \
  -ar 16000 \
  -c:a pcm_s16le \
  results/fixtures/owner_speech_kn_in.wav

# Repeat for Odia (or-IN) and Bengali (bn-IN), then compute SHA-256 & byte size:
shasum -a 256 results/fixtures/owner_speech_*.wav
ls -la results/fixtures/owner_speech_*.wav
```

Verify duration (`≤ 10.0s`) and non-silence before running any authorized live smoke check:

```bash
ffprobe -v error -show_entries format=duration,size \
  -show_entries stream=codec_name,sample_rate,channels \
  -of default=noprint_wrappers=1 \
  results/fixtures/owner_speech_kn_in.wav
```

---

## 4. Documented Authorization & Consent Checklist

Before setting any speech fixture status to `READY_OFFLINE_AND_SMOKE_ELIGIBLE` in [`fixture_provenance.json`](../results/fixtures/fixture_provenance.json), complete this checklist **outside** any PII-exposed public commit (keep speaker legal names/contact info private; commit only anonymized speaker ID, role, date, and confirmation):

- [ ] Speaker is the repository owner **OR** an adult fluent speaker who gave explicit informed written consent.
- [ ] Speaker understands the clip will be transmitted to Sarvam API (`saaras:v4` or `dictate-v1-2026-11-05`) solely for ConformaIndic technical smoke testing.
- [ ] Clip contains **zero PII** (no names, phone numbers, emails, addresses, financial or health details) and **zero third-party voices**.
- [ ] Clip matches the exact required language (`kn-IN`, `or-IN`, or `bn-IN`) and reads the approved zero-PII script verbatim.
- [ ] Format verified: `16 kHz`, mono, 16-bit PCM WAV (`pcm_s16le`), duration `≤ 10.0s`, size `≤ 1 MB`.
- [ ] `sha256`, `size_bytes`, and `duration_s` recorded in [`fixture_provenance.json`](../results/fixtures/fixture_provenance.json) and raw personal contact details kept private.

### Anonymized Consent Record Template

```json
{
  "fixture_id": "owner-speech-kn-saaras",
  "speaker_id": "SPK-01 (anonymized; owner or consenting fluent speaker)",
  "language": "kn-IN",
  "script_verified": true,
  "informed_consent_obtained": true,
  "api_transmission_acknowledged": true,
  "zero_pii_confirmed": true,
  "no_third_party_voices_confirmed": true,
  "consent_date_iso": "YYYY-MM-DD",
  "recording_retention_rule": "internal smoke test only; do not redistribute",
  "sha256": "<64-hex-sha256>",
  "size_bytes": 0,
  "duration_s": 0.0
}
```
