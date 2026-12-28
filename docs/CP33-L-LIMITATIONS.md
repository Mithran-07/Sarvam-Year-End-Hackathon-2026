# CP33-L — Consolidated Limitations & Missing Evidence Register

**Overall Status:** **`PASS_WITH_LIMITATIONS`**

---

## 1. Technical, Platform & Quality Limitations

| Area | Limitation | Impact | Status |
| --- | --- | --- | --- |
| **Scientific Certification** | `APPROVED_PLAN_SHA256 = None`; `0/11` certified languages; no held-out benchmark executed. | All requests return `REVIEW`/`ABSTAIN`; `can_execute_external_action = False`. | Open (owner gate) |
| **Public Runtime Scope** | Public app runs strictly keyless fixture-only (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`). | Custom unseen queries display `Unavailable in offline demo`. | Intentional safety posture |
| **Voice Agents — Language Consistency** | `v2` Kannada test switched to English post-clarification; targeted retest closing message remained in English despite automated `1/1` pass. | Cannot claim complete Kannada conversational consistency. | Open (`CP33-L-B`) |
| **Voice Agents — Termination Attribution** | Origin of `End Conversation` event and English closing message in targeted retest cannot be established offline (agent vs. platform vs. evaluator). | Recorded strictly as `UNKNOWN`. | Open (`CP33-L-B`) |
| **Voice Agents — Retest Scope & Version** | Targeted Kannada retest is not a full 3-test regression; exact committed version (`v3` vs `v4` draft) unestablished offline. | Tamil & English baseline tests not re-verified on amended prompt. | Open (`CP33-L-B`) |
| **Content Studio — ASR Error** | English ASR misrecognized `"ConformaIndic"` as `"Normal index"`, propagating into Tamil translation. | Misleading brand term in generated dub. | Open (`CP33-L-C`) |
| **Content Studio — Export Failure** | Both `Dubbed video MP4` and `Dubbed video (with HQ audio) MP4` displayed **`Failed`**. | Job `Completed` preview does NOT deliver an exportable MP4 asset. | Open (`CP33-L-C`) |
| **Content Studio — Subjective Review** | Owner positive preview rating is subjective, not an independent bilingual linguistic audit. | Pronunciation/accuracy claims cannot be generalized. | Open (`CP33-L-C`) |
| **Billing Precision** | Rounded credit displays, 2-decimal dashboard precision, and empty Usage dashboard cannot rule out sub-resolution or delayed charges. | Exact zero actual cost is never claimed. | Open (`CP33-L-A/B/C`) |
| **Retention Disclosure** | Prism-specific retention not displayed in dashboard; Voice Agents retention observed as 24 months; Document AI 8 days. | Restrict live tests to non-sensitive synthetic text. | Accepted for CP33-L-A only |
| **Human Usability Testing** | Uncoached protocol exists (`docs/CP33-P-USABILITY-PROTOCOL.md`) but has not been run with real external participants. | Marked `NOT_EXECUTED`. | Open |
| **Licensing & Media Rules** | Root `LICENSE` pending hackathon IP clarification (`OD-6`); Bulbul audio non-publication (`C-04`); MASSIVE 1.1 CC BY 4.0 attribution. | Preserve notices and withhold root `LICENSE`. | Open (external terms) |

---

## 2. Explicit `MISSING_EVIDENCE` Items (Never Reconstructed or Fabricated)

| Evidence ID | Missing Artifact | Current Fallback |
| --- | --- | --- |
| `EV-PRISM-06` | Refreshed Sarvam dashboard screenshot after CP33-L-A | Owner-reported `0.00` credit delta recorded with precision caveat |
| `EV-VOICE-02` | `v2` committed Voice Agent 3-test screenshots and raw transcripts | Owner-reported `2/3` result + offline regression fixture `V2_KANNADA_SWITCH_FIXTURE` |
| `EV-VOICE-03` | Targeted Kannada retest version-tagged screenshot, raw transcript, and event log | Owner-reported `1/1` pass + English closing caveat + `UNKNOWN` attribution |
| `EV-STUDIO-02` | Content Studio `Completed` dashboard & `30m 00s → 29m 42s` allowance screenshot; exported MP4/SRT | Owner-reported observation; exports honestly marked `Failed` |
| `EV-STUDIO-03` | Nov 29 – Dec 28, 2026 Usage dashboard screenshot & billing invoice | Owner-reported empty Usage view & rounded credit caveat |
