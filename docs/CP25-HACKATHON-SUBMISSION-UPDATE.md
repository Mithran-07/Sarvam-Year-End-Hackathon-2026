# CP25 — Hackathon Submission Portal Update (Copy-Paste Ready)

**Team:** ProDevs · **Track:** Open Initiative · **Hackathon:** Sarvam AI Year-End Hackathon 2026  
**Milestone:** `Building` — Functional multilingual reliability workbench with historical exploratory smoke verification across 7/7 ratified Sarvam products and a keyless public demo app.

> [!IMPORTANT]
> **Disclosure Guardrails:** Never describe exploratory smoke tests as scientific certification, never imply every product was tested in every language, never state unapproved comparative accuracy claims, and always distinguish **historical live API smoke verification** from the **keyless fixture-only public deployed app**.

---

## Copy-Pasteable Portal Fields

### Project Name
```text
ConformaIndic
```

### One-Line Tagline
```text
Language-Aware Selective Routing, Mondrian Conformal Uncertainty & Fail-Closed Decision Governance for Sarvam AI
```

### Live Demo URL (Keyless Fixture-Only Public App)
```text
https://conformaindic.streamlit.app
```

### Short Project Summary
```text
ConformaIndic is a statistical reliability and decision-governance workbench built around Sarvam AI's multilingual stack. Rather than treating raw confidence scores as trustworthy across languages, it separates automation coverage, selective risk (exact one-sided Clopper–Pearson screening on disjoint calibration splits), and Mondrian conformal set coverage (APS primary / LAC comparator), then enforces fail-closed ACCEPT / REVIEW / ABSTAIN routing with unsigned SHA-256 tamper checks and strict human-confirmation gates. The public deployed app at https://conformaindic.streamlit.app runs in strictly keyless fixture-only mode (zero live API calls, zero API keys stored), while historical exploratory live smoke verification has been completed across all 7 ratified Sarvam products (scoped to exact tested locales) and all 11 Prism application languages (10 Indian languages + English). Scientific certification remains intentionally disabled (APPROVED_PLAN_SHA256 = None) until held-out evaluation and owner approvals are finalized.
```

### Sarvam Products Integrated & Historically Smoke Verified (`7/7` Ratified — Exact Tested Locales Only)
```text
All 7 ratified Sarvam products have historical exploratory live API smoke verification (scoped strictly to the locales listed below — NOT every product tested in every language):

1. Sarvam Prism (sarvam-prism, POST /v2/systemone): 40 total exploratory calls — 39 canonical 60-intent calls (32 Phase 1 MASSIVE 1.1 train pilot across kn-IN, ta-IN, hi-IN, en-US + 7 Phase 3 exploratory across te-IN, ml-IN, bn-IN, mr-IN, gu-IN, pa-IN, od-IN) plus 1 separate Day-1 18-scenario kn-IN call (kept distinct; never pooled or certified). All 11/11 app languages smoke tested on Prism only.
2. Sarvam 105B (sarvam-105b, POST /v2/chat/completions): en-IN — 3 historical attempts (2 earlier failures preserved + 1 passed v2 with reasoning_effort="none", max_tokens=512). Advisory only; never overrides verdicts; finish_reason="length" rejected; pre-validation usage accounting preserved.
3. Saaras v4 (saaras:v4, POST /speech-to-text): kn-IN — 1 historical exploratory smoke call (owner-recorded non-native exploratory WAV, smoke only; requires_user_confirmation=True).
4. Bulbul v4 Flash (bulbul:v4-flash, POST /text-to-speech): kn-IN — 1 historical exploratory smoke call (ApprovedSpeechScript only; non-publication rule C-04 applies — generated audio is never published).
5. Mayura / Translate (mayura:v1, POST /translate): hi-IN -> en-IN — 1 historical exploratory smoke call on an isolated robustness path (TRANSLATED_ROBUSTNESS_PATH, is_translated_input=True).
6. Document AI / Sarvam Vision (sarvam-vision-v1, /doc-ai/v1/job/*): en-IN — 1 historical exploratory smoke job (1-page zero-PII synthetic PDF / 3 HTTP requests; wrapped as untrusted / trusted=False with prompt-injection quarantine; 8-day provider retention).
7. Dictate (dictate-v1-2026-11-05, POST /v2/dictate): or-IN (Odia split) — 1 historical exploratory smoke call (owner-recorded non-native exploratory WAV, smoke only; requires_user_confirmation=True; can_override_decision=False).

Out of scope in CP25: Token Factory remains excluded (audit-only); the remaining 4 Sarvam products outside the ratified 7-product target are not integrated; and 7 optional Phase 3 cross-product split jobs remain suspended at the execution boundary (SUSPENDED_OPTIONAL_OUT_OF_SCOPE_FOR_CP25).
```

### Languages Covered (`11/11` on Prism Only)
```text
10 Indian languages + English (all 11 smoke tested historically on Sarvam Prism only):
- 4 primary scientific evaluation languages (MASSIVE 1.1; not yet held-out scored/certified): Kannada (kn-IN), Tamil (ta-IN), Hindi (hi-IN), English (en-US / REST en-IN).
- 7 exploratory-only application languages (always default to REVIEW): Telugu (te-IN), Malayalam (ml-IN), Bengali (bn-IN; MASSIVE uses bn-BD), Marathi (mr-IN), Gujarati (gu-IN), Punjabi (pa-IN), Odia (od-IN on REST APIs / or-IN on Dictate).
```

### Architecture & Safety Highlights
```text
- Clear statistical separation: automation coverage vs. selective risk (target r* = 5%, Clopper–Pearson screening on disjoint cal-B) vs. Mondrian conformal set coverage (alpha = 0.10, APS primary / LAC comparator).
- Fail-closed governance: pure decide() engine with strict contract/hash validation, routing-only receipts (ExecutionAuthorization.can_execute_external_action = False), and unsigned SHA-256 tamper verification (disclosing internal consistency only — origin unauthenticated).
- Hardened Sarvam integrations: 105B default reasoning_effort="none" and non-override guardrail; Document AI untrusted extraction & prompt-injection quarantine (DISABLED_DATA_ONLY); Mayura translation robustness isolation; Odia od-IN/or-IN locale split enforcement; human confirmation gates on speech and document workflows.
- Premium accessible workbench: Figma-aligned Streamlit 1.58 UI across 8 workflows (Text, Speech, Document, Translate, Review + Dictate, Language lab, Evidence & policy, Product readiness), verified across desktop and mobile viewports with zero external CDN requests.
- Privacy & offline reproducibility: Public checkout strips SARVAM_API_KEY, excludes private logs/audio/datasets via .gitignore, and degrades gracefully with a calm missing-private-evidence notice (while failing closed on tampered artifacts).
```

### Honest Limitations & Non-Certification Disclosures
```text
- Public Demo vs. Historical Smoke: The live public app at https://conformaindic.streamlit.app runs strictly keyless fixture-only execution (zero live API calls, zero API keys, zero credit spend). Historical live smoke verification was conducted separately in private exploratory runs.
- Not Scientifically Certified: APPROVED_PLAN_SHA256 remains None. No held-out benchmark scoring has been executed, no certified ACCEPT claims are made, and no comparative accuracy claims are asserted.
- Locale Scope: Only Sarvam Prism was smoke tested across all 11 languages. The other 6 products were smoke tested in the specific single locales listed above — not across all 11 languages.
- Exploratory Speech Fixtures: Saaras (kn-IN) and Dictate (or-IN) smoke checks used owner-recorded non-native exploratory WAVs strictly for API integration verification — never for ASR accuracy claims.
- Licensing & Open Items: Root LICENSE remains pending owner review of Sarvam AI ToS / Hackathon IP (C-06 / OD-6). Bulbul-generated audio is not published or redistributed (C-04). Document AI retains uploads for 8 days (synthetic zero-PII PDFs only).
```

### Short Update Post (Ready to Share)
```text
Updated ConformaIndic (CP25): all 7/7 ratified Sarvam products now have historical exploratory live API smoke verification (scoped to exact tested locales — not every product in every language), including all 11/11 app languages on Sarvam Prism (40 total exploratory calls: 39 canonical 60-intent + 1 separate Day-1 18-scenario). Try the keyless fixture-only workbench at https://conformaindic.streamlit.app (zero live API calls, zero keys exposed). Scientific certification stays intentionally off (APPROVED_PLAN_SHA256 = None) until held-out scoring and owner approvals land; root LICENSE remains pending IP/ToS clarification.
```
