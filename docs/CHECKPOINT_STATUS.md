# ConformaIndic — Day 2 Checkpoint Status Ledger

**Baseline commit:** `b94d4497addcef53033e114cee8504e3e24dbb3d`
**Global API Spend Ledger (Day 2):** **`0` new live API calls executed · `0` new credits consumed** (Day 1 retains its 1 verified live `kn-IN` Prism call).
**Frozen specs (`specs/`):** Unchanged byte-for-byte (`git diff specs/` empty).
**CP15 Activation State:** `APPROVED_PLAN_SHA256 = None` (`CANDIDATE_UNAPPROVED`, candidate digest `84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93`).

---

## CP17-R — Offline Live-Readiness Remediation & Verification

| Checkpoint | Status | Scope | Summary | API Calls / Credits |
|---|---|---|---|---|
| **CP17-R1 — Single-Call `--probe`** | `PASS` (offline) | `src/pilot.py`, `tests/test_cp17r_probe_and_ledger.py` | Implemented hard `1`-attempt, `0`-retry `--probe` mode (`kn-IN/11977`, full 60-intent vector, `request_key` dedup, `results/pilot_probe_receipt.json`). Zero live calls authorized. | 0 / 0 |
| **CP17-R2 — Pilot Ledger & URL/Redirect Hardening** | `PASS` (offline) | `prism_client.py`, `execution_lock.py`, `pilot.py` | Added shared `AccountExecutionLock` (`fcntl.flock`), ledger `.lock`, explicit `--init-ledger` + `.anchor.json` sidecar, `in_flight` no-auto-replay crash safety, `validate_sarvam_live_url()`, `follow_redirects=False`, HTTP `3xx` block. | 0 / 0 |
| **CP17-R3 — 8-Attempt Billing Checkpoints** | `PASS` (offline) | `src/pilot.py` | Added `--batch-max-new-attempts 8`, unresolved checkpoint block, 2dp balance close/resume, `--ack-sub-resolution-debit`, `> 5.00` credit stop, and complete removal of INR-vs-credit floor comparisons. | 0 / 0 |
| **CP17-R4 — Separate Exploratory Smoke Runner** | `PASS` (offline) | `exploratory_ledger.py`, `exploratory_smoke.py`, `tests/test_cp17r_exploratory_runner.py` | Isolated ledger (`results/exploratory_smoke_budget_ledger.json`), shared `AccountExecutionLock`, Phase 2 (`6`/`13`/`3.00`) & Phase 3 (`14`/`21`/`2.00`), DocAI `max_polls=6` pre-send hook, WAV/PDF validators, zero retries, secret scrubbing. | 0 / 0 |
| **CP17-R5/R6 — 8-Adapter Endpoint Security & DocAI Polling** | `PASS` (offline) | `src/conformaindic/integrations/*.py`, `tests/test_cp17r_endpoint_and_docai.py` | Strict HTTPS `api.sarvam.ai` allowlist + `follow_redirects=False` + HTTP `3xx` rejection across all 8 adapters; DocAI `SMOKE_MAX_POLLS=6`, `MAX_ALLOWED_POLLS=20`, `DocumentAIPollExhaustedError`, `before_http_request` hook. | 0 / 0 |
| **CP17-R7 — Fixtures & Speech Instructions** | `PARTIAL_EXPECTED` | `results/fixtures/`, `docs/CP17-R-FIXTURE-PROVENANCE.md` | 1-page PDF (`1,388` bytes, `ZERO_PII`, SHA-256 `e1bf057cd6c4a246e15af73997f9d6c1ad8083686c281c5ca7b2f98be4ef6b16`) ready. Speech WAVs (`kn-IN`, `or-IN`, `bn-IN`) remain **`BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`** (does not block offline remediation). | 0 / 0 |
| **CP17-R8 — Independent Offline Verification** | `PASS` | Full read-only audit | **`713 passed, 0 failed, 0 skipped, 0 warnings in 35.04s`**; network-blocked CP17-R run **`227 passed`** (`0` outbound sockets); all 5 CLI dry-runs exit `0`; `specs/` unchanged; `APPROVED_PLAN_SHA256 = None`. See [`CP17-R-INDEPENDENT-VERIFICATION.md`](CP17-R-INDEPENDENT-VERIFICATION.md). | 0 / 0 |
| **CP17-R9 — Deliverables & Desktop Handover ZIP** | `PASS` | Docs + sanitized archive | Published [`CP17-R-REMEDIATION-REPORT.md`](CP17-R-REMEDIATION-REPORT.md), [`CP17-R-INDEPENDENT-VERIFICATION.md`](CP17-R-INDEPENDENT-VERIFICATION.md), [`CP17-R-LIVE-EXECUTION-RUNBOOK.md`](CP17-R-LIVE-EXECUTION-RUNBOOK.md), updated [`CP17-LIVE-READINESS-PROPOSAL.md`](CP17-LIVE-READINESS-PROPOSAL.md), and sanitized `ConformaIndic-CP17R-Live-Readiness-Handover.zip`. **Zero live phases authorized.** | 0 / 0 |

**Per-Phase Authorization Status:** Phase 1A `READY_PENDING_OWNER_APPROVAL` · Phase 1B `READY_PENDING_PHASE_1A_AND_OWNER_APPROVAL` · Phase 2 `PARTIAL_READY_SPEECH_BLOCKED_PENDING_OWNER_APPROVAL` · Phase 3 `PARTIAL_READY_SPEECH_BLOCKED_PENDING_OWNER_APPROVAL` · Scientific blockers `OPEN` · Licensing/ToS blockers (`C-04`, `C-06`, DocAI 8-day retention) `OPEN`.

---

## CP15–CP17 Integrated Science, Verification & Live Readiness

| Checkpoint | Status | Scope | Summary | API Calls / Credits |
|---|---|---|---|---|
| **CP15 — Reviewed Codex Integration & Candidate Plan** | `PASS` | 19 Codex files + `massive.py` + `app_service.py` + `app.py` | Integrated Codex science/governance hardening (`0` conflicts, `0` weakened assertions). Preserved `APPROVED_PLAN_SHA256 = None`, mandatory `P0Calibration` replay in `decide()`, and fail-closed `verify_artifact_bundle()` (`STORED_VERDICT_MISMATCH` without replay). Generated utterance-free [`results/candidate_frozen_p0_plan.json`](../results/candidate_frozen_p0_plan.json) (`cal_a=500`, `cal_b=500`, `test=1000`, `1,975` groups, `0` cross-partition groups, `candidate_plan_digest=84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93`). Aligned `app_service.build_prompt_spec(TAXONOMY_ID_INTENTS_60)` with `pilot.py`'s `INTENT_60_INSTRUCTIONS`. Full suite: **`486 passed, 0 failed, 0 skipped, 0 warnings in 27.94s`** (`443` baseline + `35` `test_p0_science.py` + `8` `test_cp15_integration.py`). Reports: [`CP15-INTEGRATION-REPORT.md`](CP15-INTEGRATION-REPORT.md), [`CANDIDATE-P0-PLAN-REVIEW.md`](CANDIDATE-P0-PLAN-REVIEW.md). | 0 / 0 |
| **CP16 — Integrated Verification & Handover ZIP** | `PASS` | Full audit + Desktop ZIP | Independent read-only verification completed (`486 passed, 0 failed, 0 skipped, 0 warnings in 29.45s`; standalone `480 passed, 6 expected skips`; `10` CP16 UI screenshots; secret scan `CLEAN`; `158` links / `0` broken) and sanitized `ConformaIndic-Day2-Integrated-Handover.zip` verified. Report: [`CP16-INTEGRATED-VERIFICATION.md`](CP16-INTEGRATED-VERIFICATION.md). | 0 / 0 |
| **CP17 — Live Readiness Proposal & Updated Matrices** | `PASS` (superseded by CP17-R) | Proposal + 4 updated docs | Delivered [`CP17-LIVE-READINESS-PROPOSAL.md`](CP17-LIVE-READINESS-PROPOSAL.md) (updated in CP17-R9 to remove `1.5×` INR-vs-credit comparison and reference implemented probe/runner/lock/DocAI `max_polls=6`/PDF fixture/speech blockers). **0 live calls authorized.** | 0 / 0 |

---

## Day 2 Functional Product Engineering (P4–P5 — Multilingual Registry & Workflows A–G)

| Milestone | Status | Scope | Summary | API Calls / Credits |
|---|---|---|---|---|
| **P4 — 11-Language Registry & Fixtures** | `PASS` (pending verifier) | 10 Indian languages + English | Upgraded `src/conformaindic/data/languages.py` with native-script names, script families, internal locale IDs, explicit 7-product API mappings (`bn-IN`/`bn-BD`, `od-IN`/`or-IN`, `en-US`/`en-IN`), capability flags, strict live verification flags (`LIVE_SMOKE_VERIFIED` for `kn-IN` Prism only), and truthful limitations. Created `src/conformaindic/data/app_examples.py` with offline native-script utterances, localized UI strings, speech transcripts, doc extracts (+ injection demo), translation pairs, and dictation notes for all 11 languages. | 0 / 0 |
| **P5 — Streamlit Workflows A–G & Docs** | `PASS` (integrated in CP15) | `app_service.py`, `app.py`, docs | Implemented polished 8-tab Streamlit UI covering Workflows A (Text), B (Speech + confirmation gate + Bulbul), C (Document + injection scan + confirmation gate), D (Translate isolated `TRANSLATED_ROBUSTNESS_PATH`), E (Human Review + `DictateAdapter` with Odia `or-IN`), F (Research Dashboard with `SYNTHETIC DEMONSTRATION`, `NOT MEASURED` live metrics, and CP15 `Adj 98.3% CI Lower`), G (Artifact Verifier with `INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED` + CP15 replay-limitation banner), and Readiness & 11×7 Matrix. Added `tests/test_p4_p5_multilingual_app.py` (pre-CP15 slice: `30 passed in 2.87s`; full CP15 integrated suite: **`486 passed, 0 failed, 0 skipped, 0 warnings in 27.94s`**). Delivered [`CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md`](CONFORMAINDIC-PRODUCT-IMPLEMENTATION.md), [`CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md`](CONFORMAINDIC-LANGUAGE-CAPABILITY-MATRIX.md), and [`CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md`](CONFORMAINDIC-PRODUCT-INTERFACE-HANDOVER.md). | 0 / 0 |

---

## Independent Audit Remediation & Quality Audit (CP8–CP13)

| Checkpoint | Status | Findings / Scope | Summary | API Calls / Credits |
|---|---|---|---|---|
| **CP8 — Statistical & Governance Hardening** | `PASS` (pending CP12 verifier) | F1, F2, F3, F4, F5, F6, PV-7 | Canonical/distinct Indic language enforcement & frozen claim constants (F1); structural `SyntheticProbabilityRecord` separation & allowlists (F2); ID/partition/disjointness/mask validation (F3); mandatory independent `cal-B` CP screening conjunct (F4); fail-closed `decide()` contract/hash/allowlist/CP recomputation + PV-7 via `decide()` (F5); `method="aps"` primary default (F6). | 0 / 0 |
| **CP9 — Leakage Recount, Multiplicity & Pilot Plan** | `PASS_WITH_LIMITATIONS` (proposal only) | F7, F8, D14 | Read-only MASSIVE 1.1 recount reproduced `57` UF clusters / `78` dev / `83` test (`1,955` dev / `2,891` test remaining under Option 3; `punct_cf_strip` catches 1 extra direct `en-US` pair already transitively linked). Clean `train` pool `10,841/11,514`. D14 multiplicity pre-registration & F8 Diff A/B documented in [`CP9_LEAKAGE_RECOUNT_AND_MULTIPLICITY.md`](CP9_LEAKAGE_RECOUNT_AND_MULTIPLICITY.md) & [`CP9_PILOT_HARDENING_EXECUTION_PLAN.md`](CP9_PILOT_HARDENING_EXECUTION_PLAN.md). Frozen splits, `pilot.py`, and `prism_client.py` **not modified** pending approval. | 0 / 0 |
| **CP10 — Adapter Security & App Honesty** | `PASS` (pending CP12 verifier) | F9 | Closed injected real-`httpx.Client` / mounted-transport / duck-typed bypass in `enforce_live_gate()`; provenance strictly derived from gate (`MockTransport` -> `offline_fixture`, non-mock allowed -> `live_api`); pre-send attempt counting across all 7 adapter files (including `doc_ai` submit/poll/results); secret scrubbing (raw + URL-encoded + attrs/repr); Token Factory removed from active registry/exports/`app_service.py`/`app.py` (preserved live-blocked for audit only); Dictate added as `NOT_IMPLEMENTED / APPROVAL_PENDING`; 105B override regex tightened; routing-only & non-certifying labels reinforced. Adversarial suite in `tests/test_cp10_adapter_security_adversarial.py`. | 0 / 0 |
| **CP11 — Integrity Verifier & Hygiene G** | `PASS` (pending CP12 verifier) | F10, Hygiene G | `verify_artifact_bundle()` validates all security-relevant fields including `execution_authorization` and recomputed verdicts; discloses unsigned origin-unauthenticated trust model (`INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED`). `.gitignore` line 14 fixed `data/` -> `/data/` so `src/conformaindic/data/*.py` is trackable while raw `data/` and `.env` stay ignored. | 0 / 0 |
| **CP13 — Quality Audit & Approval Register** | `PASS` | Consolidated audit | Grounded internal readiness review (unmeasured live items explicitly marked `NOT MEASURED`; `44/50` is internal goal, not official score) and consolidated owner approval request (CP9 + CP10 + repo + live gates) written to [`CP13_QUALITY_AND_APPROVAL_REGISTER.md`](CP13_QUALITY_AND_APPROVAL_REGISTER.md). | 0 / 0 |

---

## Research 5 Reconciliation & Pilot Hardening (CP1–CP7)

**Audited snapshot:** `b94d4497addcef53033e114cee8504e3e24dbb3d` (Muse read-only audit) · **Current tree:** `HEAD = b94d449` + uncommitted Day 2 / Amendment 21 / Research 5 reconciliation changes (`0` edits to `specs/`).

| Checkpoint | Status | Summary | API Calls / Credits |
|---|---|---|---|
| **CP1 — Exact Revision & Reconciliation** | `PASS` | Mapped every finding (`P01`–`P15`, `03`–`08`, `10`) to current working-tree evidence in [`RESEARCH5_RECONCILIATION.md`](RESEARCH5_RECONCILIATION.md). Classified each `RESOLVED` / `PARTIALLY_RESOLVED` / `OPEN` / `NOT_APPLICABLE`. | 0 / 0 |
| **CP2 — Independent Math Tests** | `PASS` | Reconciled exact count (`06` has **43** rows vs `"37"` cited in `01`). Fixed genuine Romano et al. APS inclusive-cumulative score bug (`CF-3`/`CF-4`/`CF-5`), added `PV-8` duplicate-key JSON rejection & `CF-8`/`CP-10`/`LK-1..3`/`LK-9..10` guards. All 43 tests pass verbatim in `tests/test_research5_math_acceptance.py` ([`INDEPENDENT_MATH_TEST_REPORT.md`](INDEPENDENT_MATH_TEST_REPORT.md)). | 0 / 0 |
| **CP3 — Pilot Hardening Proposal** | `PASS_WITH_LIMITATIONS` | All 8 controls analyzed & exact proposed unified diffs for `prism_client.py` and `pilot.py` presented in [`PILOT_HARDENING_PROPOSAL.md`](PILOT_HARDENING_PROPOSAL.md). **Not applied yet** pending owner approval (preserves scaffold & defers full A3). | 0 / 0 |
| **CP4 — Scientific Claim Correction** | `PASS` | Audited all `temperature`/`re-rank`/`Method B` text across `src/`, `docs/`, `README.md`. Corrected `p0_protocol.py` wording; clarified 5-way distinction (accuracy vs calibration vs selective acceptance vs risk–coverage vs conformal sets) in `calibration.py`, `baselines.py`, `app.py`, `README.md`. | 0 / 0 |
| **CP5 — Dataset Leakage Proposal** | `PASS_WITH_LIMITATIONS` | Computed exact union-find cross-boundary duplicate clusters on real MASSIVE 1.1 (`57` clusters: `78` `dev` IDs, `83` `test` IDs; `0` intents lost; `1,955` `dev` / `2,891` `test` remaining). Options 1–3 documented in [`DATASET_LEAKAGE_RESOLUTION_PROPOSAL.md`](DATASET_LEAKAGE_RESOLUTION_PROPOSAL.md). No frozen partition modified. | 0 / 0 |
| **CP6 — Research 6 Reconciliation** | `PASS_WITH_LIMITATIONS` | Approved 7-product target recorded as **Prism, 105B, Saaras, Bulbul, Mayura, Document AI, Dictate** (`NOT_IMPLEMENTED` pending auth). **Token Factory** reclassified **optional/excluded** (existing adapter preserved live-blocked). ToS §10.5(a) benchmark HOLD & Discord-blocked IP rules recorded. | 0 / 0 |
| **CP7 — Verification** | `PASS` | Actual observed results recorded in turn summary: **`pytest`: 156 passed, 0 failed, 0 skipped**; demo CLI OK; pilot dry run OK (`36 <= 48`); `git diff specs/` empty; secret scan clean; doc links clean. | 0 / 0 |

---

## Mandatory Amendment — `21 — Approval Record (2026-12-26)`
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Reconciled Day 2 deliverables to `21 — Approval Record (2026-12-26)`:
  1. Finalized **A1** against the verified 60-intent pilot schema via `validate_pilot_response_to_record()` and explicit acceptance tests **`A1-1` through `A1-7`** (`tests/test_a1_acceptance.py`).
  2. Extended **Minimal A2** with `build_frozen_p0_protocol_manifest()`, `CanonicalReceipt`, `build_canonical_receipt()`, and `verify_canonical_receipt()`; marked optional verdict-recomputing verifier (`verify_artifact_bundle`) as non-blocking.
  3. Preserved **A3** deferred pending pilot audit; `src/pilot.py` scaffold caps (`48 calls / 5 credits`) intact (not permission to resume live execution).
  4. Added `src/conformaindic/science/p0_protocol.py` preserving the **5%** selective-risk target, **7.5%** held-out Wilson upper-bound criterion, **conformal `α=0.10` (`aps` primary / `lac` comparator)**, coverage-recovery claim bar (`≥10 pp` in `≥2` Indic langs, CI lower `>5 pp`, Wilson upper `≤7.5%`), Method B vs A monotonicity margins, and post-hoc Bonferroni helper.
  5. Re-aligned `app_service.py` / `app.py` default frozen P0 contract to **60 intents & 4 primary languages ONLY** (exploratory languages automatically trigger `UNSUPPORTED_LANGUAGE` → `REVIEW`).
  6. Separated 7-product integration & 10-language expansion into standalone proposal plans: [`PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md`](PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md) and [`PROPOSAL_TEN_LANGUAGE_EXPANSION.md`](PROPOSAL_TEN_LANGUAGE_EXPANSION.md).
- **Files changed:** `src/conformaindic/science/probability.py`, `src/conformaindic/science/p0_protocol.py`, `src/conformaindic/science/__init__.py`, `src/conformaindic/governance/integrity.py`, `src/conformaindic/governance/__init__.py`, `src/conformaindic/app_service.py`, `src/conformaindic/app.py`, `docs/PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md`, `docs/PROPOSAL_TEN_LANGUAGE_EXPANSION.md`, `docs/DECISION_REGISTER.md`, `docs/DAY2_EXECUTION_PLAN.md`, `docs/RESEARCH_PROVENANCE.md`, `docs/PROJECT_QUALITY_AUDIT.md`, `docs/CHECKPOINT_STATUS.md`, `README.md`, `tests/test_a1_acceptance.py`, `tests/test_p0_protocol_and_receipts.py`.
- **Tests passed / failed / skipped:** Final `pytest -q` recorded in turn summary (0 failed, 0 skipped; includes all 47 Day 1 tests + `A1-1`..`A1-7` + P0 protocol/receipt tests).
- **Known limitations:** Live API calls remain blocked (0 calls / 0 credits); `21 — Approval Record` text was provided in conversation (not stored in frozen `specs/`); 6/7 products and 7 exploratory languages remain unapproved proposed expansions.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Approval of separate expansion plans, pilot blocker resolution + live spend authorization (`48 calls / 5 credits` limits are NOT live-run permission), C-01..C-06.
- **Next checkpoint readiness:** Ready for owner review.

---

## D2-CP0 — Repository and Research Reconciliation
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Inspected repo, tests, frozen specs, and Day 1 live evidence; verified live unauthenticated `GET https://api.sarvam.ai/v2/models` catalog, official `docs.sarvam.ai/*.md` specs, and MASSIVE 1.1 metadata; computed exact Clopper–Pearson screening power table; created reconciliation docs.
- **Files changed:** `docs/DAY2_EXECUTION_PLAN.md`, `docs/DECISION_REGISTER.md`, `docs/RESEARCH_PROVENANCE.md`, `docs/CHECKPOINT_STATUS.md`.
- **Tests passed / failed / skipped:** Baseline `pytest -q`: **47 passed, 0 failed, 0 skipped**.
- **Evidence:** Live public `/v2/models` JSON (14 models), official endpoint docs, `scipy.stats.beta`/`binom` power math.
- **Known limitations:** External docs ("Scientific research package", "Research 4 audit package", "Research 4 acceptance-test matrix") not bundled in-repo; Token Factory eligibility unverified; 4/11 app languages absent from MASSIVE 1.1.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Conflicts C-01..C-06 in [`docs/DECISION_REGISTER.md`](DECISION_REGISTER.md).
- **Next checkpoint readiness:** Ready (completed).

## D2-CP1 — Scientific Intelligence Engine
- **Status:** `PASS`
- **Implemented functionality:** Modular model-agnostic engine under `src/conformaindic/science/`: strict `ProbabilityRecord` & `ResponseProvenance`, numerically stable probability-based scalar temperature scaling with clipping tracking, Mondrian split conformal (`lac`, `aps`, optional `raps`) with finite-sample quantile, insufficient-sample handling, preserved empty/multi-label sets & C-TS leakage guard, exact Clopper–Pearson selective-risk screening & Bonferroni 4-language simultaneous design + power calculator, 6 baseline/candidate methods, metrics (accuracy, coverage, accepted error, set coverage/size, Brier, NLL, equal-mass ECE, risk–coverage curve, AURC, Wilson CI, paired bootstrap), `EvidenceTag`, and deterministic synthetic generator.
- **Files changed:** `pyproject.toml`, `requirements.txt`, `src/conformaindic/science/*.py`, `tests/test_science_engine.py`.
- **Tests passed / failed / skipped:** Verified within full regression suite (see D2-CP6).
- **Evidence:** Fixed synthetic logit argmax edge case caught by strict validator; empirical synthetic conformal coverage verified for LAC and APS across all 4 primary languages.
- **Known limitations:** Synthetic simulations validate code correctness only — not Sarvam Prism benchmark evidence.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Partition allocation / statistical power trade-off at 5% target (C-02, C-03).
- **Next checkpoint readiness:** Ready (completed).

## D2-CP2 — Approved Research 4 Mechanisms (A1 + Minimal A2; A3 Deferred)
- **Status:** `PASS`
- **Implemented functionality:** **A1** (`src/conformaindic/governance/contracts.py`, `decision.py`): `StatisticalDecisionContract`, pure deterministic default-escalate `decide()`, `ACCEPT`/`REVIEW`/`ABSTAIN`, reason codes, evidence references, and hard `ExecutionAuthorization(can_execute_external_action=False)`. **Minimal A2** (`integrity.py`): frozen `ProtocolManifest`, canonical JSON + SHA-256 hashes, binding checks, Clopper–Pearson recomputation, and independent verdict-recomputing `verify_artifact_bundle()` with explicit unsigned-hash disclaimer. **A3 Collection Ledger intentionally NOT implemented** (`DEFERRED_PENDING_PILOT_AUDIT`).
- **Files changed:** `src/conformaindic/governance/*.py`, `tests/test_governance_a1_a2.py`.
- **Tests passed / failed / skipped:** Verified within full regression suite (see D2-CP6).
- **Evidence:** Full negative-test catalogue (missing/stale/mismatched/synthetic/exploratory/unsupported/translated/empty-set) and tamper detection (modified artifact, changed taxonomy, changed threshold, flipped verdict, stale expiry, missing provenance).
- **Known limitations:** Unsigned SHA-256 hashes do not provide signatures, origin authentication, or complete tamper resistance; A3 deferred pending pilot audit.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Pilot audit completion prior to implementing A3.
- **Next checkpoint readiness:** Ready (completed).

## D2-CP3 — Seven-Product Integration Engineering
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Isolated typed adapters for all 7 Sarvam products under `src/conformaindic/integrations/` (`prism`, `sarvam_105b`, `token_factory`, `saaras`, `bulbul`, `translate`, `doc_ai`), shared fail-closed live-call lock (`allow_live=False`), secret scrubbing, zero silent retries, deterministic fixtures (including real PCM WAV chime & prompt-injection doc), and status registry separating readiness from live verification.
- **Files changed:** `src/conformaindic/integrations/*.py`, `tests/test_integrations_7products.py`, `docs/SARVAM_PRODUCT_INTEGRATIONS.md`, `docs/API_AUTHORIZATION_PROPOSAL.md`.
- **Tests passed / failed / skipped:** Verified within full regression suite (see D2-CP6).
- **Evidence:** Live unauthenticated `/v2/models` + official endpoint specs; mock-transport happy/failure/401/402/403/injection/base64/legacy-model tests.
- **Known limitations:** Only **Sarvam Prism** has 1 live verified call (Day 1). The other 6 products are `OFFLINE_ADAPTER_VERIFIED` / `LIVE_PENDING_APPROVAL`. Token Factory separate hackathon scoring eligibility is **UNVERIFIED**.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** [`docs/API_AUTHORIZATION_PROPOSAL.md`](API_AUTHORIZATION_PROPOSAL.md) (Phase A 9 calls + Phase B 36-call pilot; ≤5-credit cap).
- **Next checkpoint readiness:** Ready (completed).

## D2-CP4 — Dataset and Multilingual Preparation
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Exact 60 MASSIVE 1.1 intents & 18 scenarios (`taxonomy.py`), updated `src/pilot.py` `INTENTS` (replacing placeholders, keeping caps & stdlib-only intact), 11-language registry with `od-IN`/`or-IN` service mapping (`languages.py`), and MASSIVE 1.1 verifier + leakage-resistant duplicate-grouped split builder (`massive.py`). Downloaded & audited the **real** 40.25 MB CC BY 4.0 MASSIVE 1.1 archive into gitignored `data/massive-1.1/`.
- **Files changed:** `src/conformaindic/data/*.py`, `src/pilot.py`, `tests/test_dataset_and_multilingual.py`, `results/massive_1_1_audit.json` (utterance-free aggregates), `docs/MASSIVE_DATASET_AUDIT.md`.
- **Tests passed / failed / skipped:** Verified within full regression suite (see D2-CP6).
- **Evidence:** Real archive audit returned `issues: []`, exact `11,514 / 2,033 / 2,974` splits, exact 60 intents / 18 scenarios, aligned IDs & labels, and **discovered 24–30 normalized-utterance `dev∩test` overlaps in Indic languages** (`kn-IN: 26`, `ta-IN: 24`, `hi-IN: 30`, `en-US: 5`).
- **Known limitations:** `mr-IN`, `gu-IN`, `pa-IN`, and `od-IN` are absent from MASSIVE 1.1; Bengali uses `bn-BD` in MASSIVE vs `bn-IN` in Sarvam; rare intents have `min_dev=2`, `min_test=1`.
- **API calls and credits consumed:** **0 / 0** (public dataset download only).
- **Decisions requiring owner approval:** Tier lock (`1,000+1,000` vs `500+500` vs expanded `cal-B`) and C-01 taxonomy choice for pilot.
- **Next checkpoint readiness:** Ready (completed).

## D2-CP5 — Functional Local Application
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Headless `src/conformaindic/app_service.py` + 4-tab Streamlit app `src/conformaindic/app.py` (Decision Workbench with text/voice/document/injection pathways, 11+1 language selector, taxonomy switch, Day 1 cached live Kannada replay, Altair probability chart, LAC/APS preview sets, Sarvam 105B advisory note, Bulbul WAV playback; Contract & Artifact Verifier with 6 tamper scenarios; Research Evaluation Dashboard with synthetic simulation, baseline/TS tables, risk-coverage curves, and Clopper–Pearson power calculator; 7-Product Integrations status matrix).
- **Files changed:** `src/conformaindic/app_service.py`, `src/conformaindic/app.py`, `tests/test_app_and_service.py`.
- **Tests passed / failed / skipped:** `AppTest` renders all 4 tabs with zero exceptions on Python 3.14 / Streamlit 1.58.
- **Evidence:** Headless unit tests + `streamlit.testing.v1.AppTest`.
- **Known limitations:** Local offline mode only (0/4 languages screen-certified, no fabricated accepts); public deployment deferred pending separate approval.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Separate publish approval before public deployment.
- **Next checkpoint readiness:** Ready (completed).

## D2-CP6 — Project-Quality Audit
- **Status:** `PASS_WITH_LIMITATIONS`
- **Implemented functionality:** Honest 5-dimension internal quality rubric (`41.0/50` offline vs `44/50` target, clearly stating gap comes from unapproved live calls & held-out benchmark), full regression suite, secret scan, frozen-spec diff check, doc consistency check, and pre-deployment/demo-recording readiness checklist.
- **Files changed:** `docs/PROJECT_QUALITY_AUDIT.md`, `README.md`, `docs/CHECKPOINT_STATUS.md`.
- **Tests passed / failed / skipped:** Final `pytest -v` output recorded in turn summary (0 failed, 0 skipped).
- **Evidence:** Clean `git diff specs/`, zero secret hits, clean offline CLI demos, utterance-free `results/massive_1_1_audit.json`.
- **Known limitations:** 6/7 Sarvam products live calls pending approval; held-out MASSIVE 1.1 Prism evaluation pending pilot + A3 ledger + bulk approval; IP/ToS/publication review (C-06) open.
- **API calls and credits consumed:** **0 / 0**.
- **Decisions requiring owner approval:** Phase A + Phase B API authorization, C-01..C-06, A3 implementation timing, deployment approval.
- **Next checkpoint readiness:** Ready for owner review and Day 3 approved live pilot / benchmark execution.
