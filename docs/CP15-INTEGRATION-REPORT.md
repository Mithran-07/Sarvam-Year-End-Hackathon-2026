# CP15 Reviewed Integration Report

**Status:** Offline integration **COMPLETE**. Empirical claims remain **BLOCKED** (`APPROVED_PLAN_SHA256 = None`). Zero live API calls, zero credits spent, zero git commits/pushes, zero edits to `specs/` or `<WORKSPACE_PARENT>/Sarvam-Codex`.

## 1. Snapshot & Input Archives

| Artifact | Path | SHA-256 | Files |
|---|---|---|---|
| Pre-CP15 recoverable snapshot | Local pre-CP15 recoverable snapshot (excluded from public repo) | `8a4a8c6c1b0d2fb84520b62692830947ff76af00706bc139ba55f1df5a608d51` | 96 (excluding `.git/`, `data/`, `.venv/`, `__pycache__/`, `.env`, `*.zip`) |
| Codex Science Handover ZIP | Local handover archive (excluded from public repo) | `69343a1e0a4da698deef75e31a2eb09568e3ef7dec6d5cd117224db4b392764b` | 19 |
| Antigravity Product Handover ZIP | Local handover archive (excluded from public repo) | `862cc56147b88254d13f5e64043b0a9453c8c053b2fd780442a0c79bfadb1b84` | 120 |

## 2. Codex 19-File Review & Integration Table

All 19 files from `ConformaIndic-Codex-Science-Handover.zip` were diff-inspected before integration and applied cleanly without touching any Antigravity product, language, dataset, pilot, or integration modules.

| # | Handover File | Workspace Target | Action | Diff Summary |
|---|---|---|---|---|
| 1 | `CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md` | `docs/CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md` | Added | Codex science C1–C7 summary |
| 2 | `CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md` | `docs/CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md` | Added | Frozen inputs, replay, and approval contract |
| 3 | `CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md` | `docs/CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md` | Added | Sample policy, multiplicity, and feasibility bounds |
| 4 | `src/conformaindic/governance/contracts.py` | same | Replaced | +5 lines: enforces APS / `alpha=0.10` for `massive-1.1-intents-60` / `sdc-p0*` |
| 5 | `src/conformaindic/governance/decision.py` | same | Replaced | +69 lines: `_verify_p0_calibration`, mandatory `P0Calibration` replay, `APPROVED_PLAN_SHA256` binding, translated-input P0 isolation |
| 6 | `src/conformaindic/governance/integrity.py` | same | Replaced | +7 lines: manifest APS / `alpha=0.10` invariant; `verify_artifact_bundle()` recomputes via `decide()` without `p0_calibration`, failing closed on stored certified P0 verdicts |
| 7 | `src/conformaindic/science/__init__.py` | same | Replaced | +8 lines: exports `FrozenP0Plan`, `P0Calibration`, `ParallelItem`, `replay_p0_evidence`, `joint_screening_supported` |
| 8 | `src/conformaindic/science/baselines.py` | same | Replaced | +42 lines: P0 metadata/partition binding check; `secondary: bool | None = None` on conformal baselines (explicit LAC labelled `Secondary`) |
| 9 | `src/conformaindic/science/conformal.py` | same | Replaced | +13 lines: `secondary=False` on `MondrianConformalCalibrator.fit`; enforces APS/`0.10`, `cal_a`/`cal_b`, and cal-B-only temperature-scaled P0 conformal fit |
| 10 | `src/conformaindic/science/metrics.py` | same | Replaced | +10 lines: duplicate-group cluster bootstrap support (`groups: Sequence[str] | None = None`) |
| 11 | `src/conformaindic/science/p0_evidence.py` | same | Added | 169 lines: `APPROVED_PLAN_SHA256: str | None = None`, `ParallelItem`, `FrozenP0Plan`, `P0Calibration`, `replay_p0_evidence`, `joint_screening_supported` |
| 12 | `src/conformaindic/science/p0_protocol.py` | same | Replaced | +70 net lines: integer 10pp boundary (`10 * gain >= n`), Bonferroni-adjusted `98.333%` paired CI + `descriptive_ci_95`, `diagnostic_pass` vs `qualifies`, `evidence_blocker`, full raw replay |
| 13 | `src/conformaindic/science/probability.py` | same | Replaced | +38 lines: `validate_p0_record()` rechecking canonical 60-intent vectors, normalization residuals, winner/top probability, and frozen tolerances |
| 14 | `src/conformaindic/science/selective_risk.py` | same | Replaced | +7 lines: frozen joint 4-language risk/FWER enforcement and cross-locale cal-A/cal-B overlap rejection |
| 15 | `tests/p0_fixtures.py` | same | Added | Shared test-only 500/500/1000 complete & monkeypatched-approved fixtures |
| 16 | `tests/test_a1_acceptance.py` | same | Replaced | A1 determinism & execution-boundary tests updated to supply `P0Calibration` replay and assert fail-closed rejection without it |
| 17 | `tests/test_cp8_statistical_adversarial.py` | same | Replaced | Incomplete/summary-only fixtures assert `diagnostic_pass` and `claim_supported=False` (`MISSING_FROZEN_PLAN`) |
| 18 | `tests/test_p0_protocol_and_receipts.py` | same | Replaced | Summary-only screening check asserts `claim_supported=False` (`MISSING_FROZEN_PLAN`) while keeping `diagnostic_pass` check |
| 19 | `tests/test_p0_science.py` | same | Added | 35 new Codex regression cases (software behavior only; test-only monkeypatched approval) |

## 3. Conflict & Resolution Register

| ID | Area | Finding | Resolution |
|---|---|---|---|
| INT-01 | `FrozenP0Plan` & `ParallelItem` | Option 3 manifests existed without a `FrozenP0Plan` builder or utterance-free candidate plan artifact. | Added `build_candidate_frozen_p0_plan()` and `build_candidate_frozen_p0_plan_artifact()` in [massive.py](../src/conformaindic/data/massive.py) (exported in [data/__init__.py](../src/conformaindic/data/__init__.py)) and generated [candidate_frozen_p0_plan.json](../results/candidate_frozen_p0_plan.json). `APPROVED_PLAN_SHA256` remains `None`. |
| INT-02 | Prompt hash / instruction mismatch | `app_service.build_prompt_spec(TAXONOMY_ID_INTENTS_60)` reused `SCENARIO_INSTRUCTIONS` ("...virtual-assistant scenario.") instead of `pilot.py`'s canonical 60-intent instruction ("...assistant intent."). Also, `prism_client.compute_request_hashes()` hashes `{"question_id","instructions"}` separately from criteria, whereas `app_service` / `governance` hashes `{"question_id","instructions","criteria"}`. | Aligned `build_prompt_spec(TAXONOMY_ID_INTENTS_60)` in [app_service.py](../src/conformaindic/app_service.py) with `INTENT_60_INSTRUCTIONS` matching `src/pilot.py`. Recorded both `prompt_spec_sha256` and `prism_client_prompt_sha256` / `prism_client_request_contract_sha256` transparently inside `results/candidate_frozen_p0_plan.json`. |
| INT-03 | `P0Calibration` replay in `decide()` & `verify_artifact_bundle()` | Codex tightened certified P0 `decide()` to require `P0Calibration` replay bound to `APPROVED_PLAN_SHA256`. `verify_artifact_bundle()` intentionally has no `p0_calibration` injection interface. | Preserved fail-closed behavior unchanged. Stored certified P0 `ACCEPT` verdicts fail `verify_artifact_bundle()` with `STORED_VERDICT_MISMATCH` (`P0_CALIBRATION_REPLAY_REQUIRED` on replay). Added explicit CP15 replay-limitation banner in Workflow G of [app.py](../src/conformaindic/app.py) and reason-code explanations in [app_service.py](../src/conformaindic/app_service.py). Verified in `tests/test_cp15_integration.py`. |
| INT-04 | Synthetic dashboard CI labels & APS/LAC | `p0_protocol.py` changed `ci_lower_pp` from 95% to Bonferroni-adjusted `98.333%` (`1 - 0.05/3`) and added `descriptive_ci_95`. `RawMondrianConformalBaseline(method="lac")` now auto-labels `Secondary`. | Updated Workflow F table header in [app.py](../src/conformaindic/app.py) from `Boot 95% CI Lower` to `Adj 98.3% CI Lower`, added `Desc 95% CI Lower` and `evidence_blocker` caption, and added `0.05/3` (3-Indic Bonferroni, `m>=353`) + default `m=363` to the CP power calculator. Secondary LAC comparator remains usable and explicitly labelled. |
| INT-05 | Option 3 duplicate-group mapping | `FrozenP0Plan` requires a non-empty `duplicate_group` for every item including singletons and canonical decimal IDs without prefixes/leading zeros. | Assigned deterministic utterance-free connected-component group IDs (`grp-<min_numeric_id>`) over `cal_a ∪ cal_b ∪ test` under `normalize_utterance_strict`. Confirmed `1,975` groups across `2,000` items (`25` pairs, `1,950` singletons), `0` cross-partition groups. |
| INT-06 | Existing Antigravity test compatibility | Checked all pre-existing tests immediately after copying Codex's 19 files. | **0 conflicts / 0 failures** across all 443 existing tests + 35 new Codex tests (**478 passed** immediately prior to adding CP15 integration tests). Zero assertions weakened. |
| INT-07 | `data/massive.py` lazy import | Initial draft imported `build_frozen_p0_protocol_manifest` from `conformaindic.governance.contracts` instead of `conformaindic.governance`. | Fixed import to `from conformaindic.governance import build_frozen_p0_protocol_manifest, sha256_canonical`. |

## 4. Boundary & Verification Summary

- `src/conformaindic/science/p0_evidence.py`: `APPROVED_PLAN_SHA256` is strictly `None`.
- `specs/`: untouched (`git diff specs/` empty).
- `<WORKSPACE_PARENT>/Sarvam-Codex`: untouched.
- Post-integration verification results (exact commands run after adding `tests/test_cp15_integration.py`):
  - `pytest -vv --tb=short`: **`486 passed, 0 failed, 0 skipped, 0 warnings in 27.94s`** (`443` baseline + `35` Codex `test_p0_science.py` + `8` new `test_cp15_integration.py`).
  - `PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture`: **`exit=0`** (4 locales rendered cleanly, `certified=False`).
  - `python3 src/pilot.py --balance-before 100.00 --dry-run`: **`exit=0`** (`32 calls`, `prior=1`, `reserve=15`, `cap 48`, `Dry run: no calls made.`).
  - `git diff specs/`: **`0` bytes**.
  - Independent audit & Desktop handover packaging: `@verifier` in `docs/CP16-INTEGRATED-VERIFICATION.md`.
- Note on empirical status: **All held-out benchmark metrics remain `NOT MEASURED`.** `0/4` primary languages and `0/7` exploratory languages are empirically certified. Only `sarvam-prism` has `1` historical Day 1 `kn-IN` smoke call; products 2–7 remain offline-verified only.
