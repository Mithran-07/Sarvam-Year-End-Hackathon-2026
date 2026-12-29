# Viveka AI — Known Limitations & Future Work

## 1. Current Limitations (Verified & Open)

### Scientific & Calibration Limitations
1. **Zero empirical certification:** `APPROVED_PLAN_SHA256 = None` (`0/11` certified languages). No held-out benchmark evaluation has been executed.
2. **Live calibration unavailable:** Live responses return `Calibrated: Unavailable` and default to `REVIEW`. Temperature scaling and conformal prediction sets in `/lab` and `/showcase` are **synthetic illustrations**, not measured guarantees.
3. **Human confirmation ≠ correctness:** Recording a user's clarification choice preserves intent separately without certifying that the underlying model prediction is correct.
4. **No provider revision pinning:** Sarvam Prism responses do not expose an immutable model-weight revision ID.

### Language & Usability Limitations
5. **Draft Indic UI translations:** Tamil, Hindi, and Kannada copy in `frontend/src/lib/i18n.ts` is draft localization awaiting native-speaker review. Some secondary Story prose and Lab/Research table headers remain English.
6. **Subset live language coverage:** Only `sarvam-prism` has historical smoke checks across all `11/11` locales. Other live adapters were tested in specific single locales or small subsets (`en-US`, `ta-IN`, `kn-IN`, `od-IN`, `hi-IN`).
7. **Non-native exploratory audio:** Historical Saaras and Dictate smoke WAVs were owner-recorded non-native speech clips, not native-speaker ASR benchmarks.
8. **Human usability & Safari retest pending:** `docs/CP34-HUMAN-USABILITY.md` is `NOT_EXECUTED`; owner Safari Private Browsing & live mic (`audio/mp4`) acceptance remains pending.

### Provider, Integration & Quota Limitations
9. **Quota & budget constraints:** Live calls rely on finite local ledgers and Sarvam's external quotas; Sarvam's public API exposes **no programmatic balance query endpoint**.
10. **Document AI defaults to disabled:** `max_doc_ai_calls=0` by default; documents are retained by Sarvam for **8 days**; only non-sensitive synthetic fixtures should be uploaded in testing.
11. **Bulbul non-publication rule (`C-04`):** Generated Bulbul TTS audio must not be published or redistributed publicly without explicit clearance.
12. **Content Studio defects:** Web-editor preview failed both MP4 exports; the isolated `15s` REST API job passed owner audio review but **failed the automated preservation check** (reference-script mismatch + minor phonetic brand transliteration), keeping `publication = blocked`.
13. **Voice Agents Kannada regression:** Manual Indus `v2` simulation scored `2/3`; the targeted Kannada retest still ended with an English closing (`End Conversation` origin unknown). Zero live Tests API runs executed.

### Release, Hosting & IP Limitations
14. **Live Mode B separately gated:** Public offline preview ([`viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app)), Playground ([`/playground`](https://viveka-ai-lyart.vercel.app/playground)), and the 03:00 demo film ([Google Drive](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing)) are published. Render Free (`https://viveka-ai-v2.onrender.com`) currently runs Mode A offline-only; live Mode B remains disabled pending Redis ledger integrity verification and explicit owner activation. Free-tier Render instances sleep after ~15 min inactivity (~30–60 s cold start) and Upstash Free archives inactive DBs after ~30 days.
15. **Root `LICENSE` withheld:** Pending owner confirmation of Sarvam ToS and hackathon IP rules (`C-06` / `OD-6`).
16. **Repository binary weight:** Tracked assets total ~`88 MB` due to historical full-resolution story PNGs and visual-audit diff archives.

## 2. Future Work (Explicitly Separate from Completed Scope)

- Freeze and execute an owner-approved held-out benchmark (Amazon MASSIVE 1.1 parallel splits across `en-US`, `kn-IN`, `ta-IN`, `hi-IN`, zero duplicate leakage).
- Fit and certify per-language selective thresholds (`cal-A` → `cal-B`) and Mondrian APS conformal sets with paired-bootstrap confidence intervals.
- Complete native-speaker review and full translation coverage for all Indic screens, Story bodies, and Lab tables.
- Complete owner review & gated Mode B live judge-access activation (if approved) using verified Upstash Redis Free atomic Lua ledger.
- Re-run Voice Agents Tests API with localized closing enforcement and re-evaluate Content Studio terminology preservation (`dict_id`).
- Add automated WCAG / VoiceOver accessibility checks and optimize legacy PNG archives.
