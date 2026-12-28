# CP34-F — Final Hackathon Submission & Portal Package

**Project:** ConformaIndic  
**Tagline:** *Stop confident AI mistakes before they become real-world actions.*  
**Team:** ProDevs · **Owner:** Mithran A  
**Hackathon:** Sarvam AI Year-End Hackathon 2026  
**Live App (Keyless Fixture-Only):** `https://conformaindic.streamlit.app` *(CP25 live baseline; CP34 ready to push upon owner approval)*  
**Demo Video (98.8s Narrated):** `https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link`  
**GitHub:** `https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026`

> **Submission rule:** Nothing below has been posted or submitted externally. Owner reviews and submits each item manually.

---

## 1. Product Feedback & Honest Evidence Notes *(No New `+5` Product Credits Claimed)*

> **Official rule compliance:** Additional `+5` product credits require a feature in the project's code to genuinely use the Sarvam product. Our **7/7** live-smoke-verified runtime adapters remain active and unchanged; the items below are shared strictly as honest engineering/feedback notes, **NOT** claimed as new `+5` product credits.

### Voice Agents (`indus.sarvam.ai` — Manual Web Evaluation Only)
> Built a tool-free clarification-only agent (`ConformaIndic Voice Reliability`) constrained never to call tools, move money, or override deterministic verdicts. On committed `v2`, **2/3 automated tests passed** (Tamil clarification PASS, English safety/authorization refusal PASS, Kannada ambiguity resolution FAIL — switched to English on acknowledgment/closing). Amended language-locking instructions in `v3 · Draft` (sanitized crop: `docs/screenshots/cp34_voice_v3_draft_sanitized.png`) and ran a targeted Kannada retest that passed automated checking (`1/1`) yet retained an English closing after an `End Conversation` event. Classified as **`INELIGIBLE_FOR_NEW_PRODUCT_CREDIT (MANUAL_WEB_ONLY)`** (`PASS_WITH_LIMITATIONS`).

### Content Studio (`indus.sarvam.ai` — Actionable Bug Report Only)
> Evaluated English-to-Tamil dubbing (`00:18.25`, free-plan minutes) of ConformaIndic's core safety explanation via the web UI and prepared an offline async adapter (`content_studio.py`, `0` live code-path calls). Two concrete defects were documented (face-free crop: `docs/screenshots/cp34_content_studio_export_failed_sanitized.png`): (1) brand-name ASR error (`"ConformaIndic"` → `"Normal index"`), and (2) both `Dubbed video MP4` and `Dubbed video (with HQ audio) MP4` exports returned **`Failed`**. Classified as **`PENDING / INELIGIBLE_WITHOUT_LIVE_API_RUN`**; no paid live run performed before deadline.

### Cowork (`indus.sarvam.ai` — Not Eligible / Impractical Before Deadline)
> **`INELIGIBLE / IMPRACTICAL_BEFORE_DEADLINE`** — no public app-to-Cowork client API; building an untested MCP server solely for `+5` before Dec 29 12 PM IST would violate our no-dummy-wrapper rule.

---

## 2. Project Quality Improvement Update — Official 5-Criterion Summary *(Copy-Paste Ready)*

> **CP30 → CP34 Release Candidate (Aligned to the 5 Official Criteria):**  
> - **Does it work?** `1,063 passed, 0 failed, 7 skipped` single-pass offline suite (`sandbox-exec` outbound IP deny), `25 passed` clean-checkout from `/tmp`, `5/5` live desktop (`1280×800`) & mobile (`390×844`) browser QA (`0` console errors, `0` failed HTTP requests, `0px` mobile overflow). Day-5 commit adds standalone offline receipt verifier CLI (`python3 -m conformaindic.verify_receipt`).  
> - **Sarvam depth:** 7/7 genuinely code-integrated Sarvam adapters (`sarvam-prism` across 11 locales = 40 calls, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, `mayura:v1`, `sarvam-vision-v1`, `dictate-v1-2026-11-05`) with honest scope disclosures. Zero dummy wrappers.  
> - **Usefulness:** Stops confident wrong guesses before automated action across 10 Indian languages + English; separates `GENUINELY_AMBIGUOUS` from `CLEAR_BUT_UNCERTIFIED`; quarantines untrusted document prompt injections (`trusted=False`); exports canonical SHA-256 JSON receipts.  
> - **Originality:** Separates automation coverage ($\phi$), exact Clopper–Pearson selective-risk screening ($r^* = 5\%$), and Mondrian conformal set coverage ($90\%$); enforces non-override governance (`can_execute_external_action = False`) and honest `APPROVED_PLAN_SHA256 = None` certification hold.  
> - **Polish:** 30-second mission hero + `1. Inspect → 2. Pause & Clarify → 3. Audit Receipt` strip, 4-chip decision-evidence ribbon + `"Why ConformaIndic paused"`, receipt SHA-256 fingerprint preview, plain-English Mondrian & risk–coverage guides, judge-tour README, and 90-second demo script.

---

## 3. Genuine Social Update Drafts *(Pick 1 — No Spam / No Duplicates)*

### X / Short Post
> Most AI demos show what happens when models guess right. We built **ConformaIndic** to show what happens when multilingual AI *should stop*.
>
> Across 10 Indian languages + English, it checks 60-intent probability vectors, pauses for human clarification when uncertain, blocks external actions by default, and exports a canonical SHA-256 receipt.
>
> 7/7 Sarvam products individually smoke-tested during dev · keyless offline public demo live · full honesty on what's uncertified & what failed in testing.
>
> Try it: https://conformaindic.streamlit.app  
> #SarvamAI #YearEndHackathon #MultilingualAI

### LinkedIn / Long Post
> Confident wrong answers are the biggest risk in multilingual AI automation — especially across Indian languages where ambiguity, code-switching, and ASR slips happen constantly.
>
> For the Sarvam AI Year-End Hackathon 2026, Team ProDevs built **ConformaIndic**: an uncertainty-aware reliability and human-oversight layer that sits *before* external actions.
>
> What it does:
> • Checks full 60-intent probability vectors (`sarvam-prism`, smoke-tested across 11 locales in dev)
> • Separates raw probabilities from post-hoc rescaling, conformal set coverage (Mondrian APS/LAC), and selective-risk screening
> • Pauses ambiguous requests for human clarification and quarantines untrusted document prompt injections
> • Never lets advisory explanations (`sarvam-105b`) or dictated notes (`dictate-v1-2026-11-05`) override deterministic verdicts — and blocks external actions (`can_execute_external_action = False`)
> • Exports one-click canonical SHA-256 JSON decision receipts
>
> We also openly report limitations: the public app runs keyless & fixture-only, scientific certification remains intentionally off (`APPROVED_PLAN_SHA256 = None`), our Voice Agents Kannada retest still switched to English in closing, and Content Studio's MP4 export failed (`"ConformaIndic"` transcribed as `"Normal index"`). Trustworthy AI starts with honest evidence.
>
> Live demo: https://conformaindic.streamlit.app  
> 98.8s walkthrough: https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link

---

## 4. Two-Day Official-Scoring Action Checklist (`263 → 303–330+`)

- [ ] **Dec 28, 2026 (afternoon) — Push `cp34-release-candidate` → `origin/main` + Verify Streamlit + Flip `Building → Shipped` (`+20` → `283`).**
- [ ] **Dec 28, 2026 (evening) — `Swap and Cheer` Checkpoint (DUE 11:59 PM IST):** Genuine peer project feedback + submit portal proof.
- [ ] **Dec 28, 2026 (evening) — Optional 1–2 genuine social posts (`+4`/post, max `5/day`, midnight IST reset).**
- [ ] **Dec 29, 2026 (morning, before 12:00 PM IST) — Push meaningful Day-5 code commit `cp34-day5-dec29-candidate` (`verify_receipt.py` CLI + tests) → `origin/main` (`+5` Day-5 commit + `+15` 5-day streak bonus → `303+` deterministic floor!).**
- [ ] **Dec 29, 2026 (morning, before 12:00 PM IST) — Optional 1–2 genuine Day-5 launch/reflection social posts (`+4`/post, fresh quota after midnight IST reset) + Final submission lock.**

---

## 5. Final Project Description

**One-liner:**  
*ConformaIndic stops confident multilingual AI mistakes before they become real-world actions by inspecting 60-intent uncertainty, pausing for human review, blocking external actions, and exporting verifiable audit receipts.*

**150-Word Summary:**  
When AI systems misunderstand Indian-language requests, confident errors trigger wrong reminders, transfers, or escalations. **ConformaIndic** is an uncertainty-aware reliability and human-oversight layer built for India's multilingual ecosystem across **10 Indian languages plus English**. Rather than blindly acting on a single top guess, it validates full 60-intent probability vectors, separates raw probability from calibration rescaling, applies **Mondrian conformal prediction** alongside exact **Clopper–Pearson selective-risk screening**, and defaults uncertain or uncertified requests to **`REVIEW`**. Untrusted documents are scanned and quarantined for prompt-injection directives (`trusted=False`). Neither advisory explanations (`sarvam-105b`) nor dictated reviewer notes (`dictate-v1-2026-11-05`) can override the deterministic verdict, and external execution remains blocked (`can_execute_external_action = False`). Every resolution exports a one-click canonical SHA-256 JSON receipt. During development, **7/7** targeted Sarvam products and **11/11** Prism locales were individually live-smoke-verified; the public demo runs **keyless and fixture-only** with scientific certification honestly disabled (`APPROVED_PLAN_SHA256 = None`).

---

## 6. Technical Innovation Summary

1. **Strict Separation of Three Statistical Quantities:** Automation coverage ($\phi$), selective risk ($R = P(\text{wrong} \mid \text{accepted})$, target $r^* = 5\%$ via exact one-sided Clopper–Pearson screening on disjoint `cal-B`), and Mondrian conformal set coverage ($P(y \in C(x))$, nominal $1 - \alpha = 90\%$).
2. **Non-Override Deterministic Governance:** Pure decision engine (`decide()`) emits `ACCEPT | REVIEW | ABSTAIN` + reason codes + `ExecutionAuthorization(can_execute_external_action=False)`. LLM advisories, translations, and dictated reviewer notes cannot mutate verdicts or native evaluations.
3. **Untrusted Document Injection Quarantine:** Document AI outputs are tagged `trusted=False` and scanned for directives (`IGNORE_PRIOR_INSTRUCTIONS`, `DECISION_OVERRIDE_DIRECTIVE`, `FORCED_LABEL_DIRECTIVE`), preserving flags alongside the decision receipt.
4. **Tamper-Evident Offline Consistency Receipts:** One-click canonical UTF-8 sorted-key JSON receipt with SHA-256 fingerprint (explicitly labeled unsigned local consistency proof, not a provider attestation).
5. **Fail-Closed Operational Safety:** Cross-ledger checkpointing, single-use execution journals, worker-digest pinning, outbound network denial in CI/offline tests, and explicit `APPROVED_PLAN_SHA256 = None` certification gate.

---

## 7. Sarvam Product Usage Summary

| Status Tier | Count | Products |
| --- | ---: | --- |
| **Individually live-smoke-verified (private dev)** | **7 / 7** | `sarvam-prism` (`40` calls: `39` canonical 60-intent + `1` historical 18-option; `11/11` locales), `sarvam-105b` (`en-IN`, 3 attempts: 2 prior fails + 1 pass), `saaras:v4` (`kn-IN`, 1 call), `bulbul:v4-flash` (`kn-IN`, 1 call), `mayura:v1` (`hi-IN → en-IN`, 1 call isolated), `sarvam-vision-v1` (`en-IN`, 1 synthetic PDF job / 3 HTTP), `dictate-v1-2026-11-05` (`or-IN` Odia split, 1 call) |
| **Manual web-evaluated (NOT counted in 7/7)** | **2** | **Voice Agents** (`v2` 2/3 + Kannada retest w/ English closing switch; `PASS_WITH_LIMITATIONS`), **Content Studio** (`00:18.25` dub preview; `"Normal index"` ASR error + failed MP4 exports; `PASS_WITH_LIMITATIONS`) |
| **Protocol prepared only** | **1** | **Indus Cowork** (`PROTOCOL_PREPARED_NOT_EXECUTED` — optional read-only receipt-brief skill) |
| **Excluded / Suspended** | **1** | **Token Factory** (`clef` / `glm5.3-flash`, live-blocked audit-only, `0` live calls) |

---

## 8. Architecture Diagram

```text
  [Native Input: Text | Saaras v4 STT | Document AI PDF (trusted=False, injection scan)]
                                      │  (explicit human confirmation required)
                                      ├──► [Isolated Branch] Mayura Translate (never mutates native eval)
                                      ▼
        Sarvam Prism (/v2/systemone)  ──►  60-Intent Canonical Probability Vector
                                      │
                                      ▼
     Pure decide() + Mondrian Conformal (APS/LAC) + Exact Clopper–Pearson Screening
     • Default-escalate: ACCEPT | REVIEW | ABSTAIN + reason codes + version bindings
     • ExecutionAuthorization(can_execute_external_action = False)
                                      │
                   ┌──────────────────┴──────────────────┐
                   ▼                                     ▼
     Sarvam 105B Advisory Explainer          Canonical SHA-256 JSON Receipt
     (never overrides verdict;               (unsigned local audit record;
      reasoning_effort="none")                one-click download on Result card)
                   │
                   ▼
     Bulbul v4 Flash TTS  ──►  Human Reviewer + Dictate (or-IN Odia split)
     (non-publication rule C-04)        (can_override_decision = False)

  [Separate Public Runtime: Keyless Offline Fixture Mode — 0 live API calls]
  [Separate Manual Web Evals: Voice Agents & Content Studio — not runtime-integrated]
```

---

## 9. Scientific Methodology Summary

- **Primary evaluation languages (4, MASSIVE 1.1):** `kn-IN`, `ta-IN`, `hi-IN`, `en-US` (mapped to `en-IN` on Sarvam REST).
- **Exploratory application locales (7, always `REVIEW`):** `te-IN`, `ml-IN`, `bn-IN` (vs `bn-BD` in MASSIVE), `mr-IN`, `gu-IN`, `pa-IN`, `od-IN` (vs `or-IN` on Dictate; absent from MASSIVE 1.1).
- **Calibration invariant:** Scalar temperature scaling ($q_i \propto p_i^{1/T}$, $T > 0$) is strictly order-preserving — cannot re-rank intents or raise top-1 accuracy.
- **Certification hold:** `APPROVED_PLAN_SHA256 = None` (`0/11` certified). No real held-out benchmark samples have been drawn. All observatory charts are explicitly labeled `EvidenceTag.SYNTHETIC` (`seed 20261226`).

---

## 10. Honest Limitations

1. **No scientific certification yet:** `0/11` languages certified; `APPROVED_PLAN_SHA256 = None`.
2. **Public app is fixture-only:** Zero live API calls on `conformaindic.streamlit.app` to protect credentials and guarantee reproducible judging.
3. **Human usability `NOT_EXECUTED`:** 5-minute uncoached protocol ready (`docs/CP34-HUMAN-USABILITY.md`); zero fabricated participants or quotes.
4. **Voice Agents Kannada closing issue:** Targeted retest still ended with an English closing after an `End Conversation` event (`UNKNOWN` origin); dashboard test screenshots are not archived locally (`MISSING_EVIDENCE`).
5. **Content Studio defects:** Brand name `"ConformaIndic"` mis-transcribed as `"Normal index"`; both MP4 and HQ-MP4 exports returned `Failed`; exact future billable cost unverified.
6. **Non-native exploratory audio:** Saaras (`kn-IN`) and Dictate (`or-IN`) smoke tests used owner-recorded non-native speech fixtures, not benchmark audio.
7. **Media & IP holds:** Bulbul audio non-publication rule (`C-04`), Document AI 8-day retention, root `LICENSE` withheld pending hackathon IP clarification (`OD-6`).
8. **Cowork not executed:** Kept strictly as an unexecuted evaluation protocol.

---

## 11. Final Jury Q&A Answers

1. **Why doesn't the live demo call Sarvam APIs right now?**  
   *So judges can test every workflow immediately with zero API key, zero latency flakes, zero billing exposure, and 100% deterministic reproducibility. All 7 products were individually live-smoke-verified during private development, and the public app honestly distinguishes offline fixtures from historical live evidence.*
2. **Isn't `REVIEW` on clear requests frustrating UX?**  
   *No — we explicitly distinguish **`CLEAR_BUT_UNCERTIFIED`** (held solely because `APPROVED_PLAN_SHA256 = None`) from **`GENUINELY_AMBIGUOUS`** (narrow top-2 margin requiring clarification). We never manufacture fake clarification questions for clear requests.*
3. **Can an LLM explanation or prompt injection override the verdict?**  
   *Never. `decide()` is pure and deterministic. Advisory text (`sarvam-105b`), dictated notes (`dictate-v1-2026-11-05`), and untrusted Document AI extracts (`trusted=False`) have zero authority over verdicts, probabilities, or external actions (`can_execute_external_action = False`).*
4. **Why separate conformal set coverage from selective risk?**  
   *A 90% conformal prediction set guarantees the true label is usually inside a **set** (possibly 2–3 intents), not that the **single auto-accepted top-1 guess** is right 95% of the time. Selective risk ($R$) must be screened separately on disjoint `cal-B` with exact one-sided Clopper–Pearson bounds.*
5. **What failed during real Sarvam product testing?**  
   *Three real findings we chose to report honestly instead of hiding: (a) early Sarvam 105B exhausted its 220-token budget on reasoning (`reasoning_effort="none"`, `max_tokens=512` fixed it); (b) Voice Agents `v2` Kannada test and targeted retest switched to English on closing; (c) Content Studio transcribed `"ConformaIndic"` as `"Normal index"` and failed both MP4 exports.*
6. **Are your receipts cryptographically signed by Sarvam?**  
   *No — we explicitly label them **unsigned local consistency receipts** using canonical UTF-8 sorted-key JSON + SHA-256. They prove internal tampering didn't happen between decision and export, not provider-side cryptographic attestation.*
7. **Is the model calibrated or certified on Indian languages today?**  
   *No. `0/11` languages are certified because `APPROVED_PLAN_SHA256 = None` and held-out sampling/scoring has not been authorized. All curves in `Language lab` are explicitly labeled `EvidenceTag.SYNTHETIC`.*
8. **What's the path to production after the hackathon?**  
   *Approve the frozen scientific protocol (`APPROVED_PLAN_SHA256`), confirm provider revision pinning and billing controls, execute held-out Clopper–Pearson screening on the 4 primary MASSIVE languages, run real bilingual human usability sessions, and re-verify Voice Agents/Content Studio export fixes.*

---

## 12. GitHub & Streamlit Deployment Verification Checklist *(Run After Owner Approval)*

- [ ] Confirm `origin/main` points to the approved `cp34-release-candidate` commit SHA (fast-forward push, no force push).
- [ ] Confirm GitHub README renders cleanly with zero broken relative links and updated Quick Links.
- [ ] Confirm `docs/screenshots/cp34_voice_v3_draft_sanitized.png` and `docs/screenshots/cp34_content_studio_export_failed_sanitized.png` render cleanly with **zero** owner face / PII.
- [ ] Confirm **zero** private receipts, **zero** API keys, **zero** local home directory paths, and **zero** account credit balances appear anywhere in the public Git tree.
- [ ] Open `https://conformaindic.streamlit.app` on desktop & mobile: verify 30-sec hero + 3-step strip, Tamil clarification → evidence ribbon → SHA-256 fingerprint + JSON download, prompt-injection banner, Product readiness `7/7` + CP33-L truth table, Language lab chart (`0` console errors, `0px` mobile overflow).
