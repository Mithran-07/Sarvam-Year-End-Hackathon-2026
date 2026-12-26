# ConformaIndic science implementation

**Offline implementation complete. Empirical claims blocked pending approval.** The isolated source was initialized from the corrected archive with SHA-256 fd8907b5b2c0aa1e2f8d7a4fe86b873c7dd6bc9e124190882ab037066894740b. The handover contains only changed files. No live calls, spending, deployment, publication or primary workspace edits occurred.

## Changes

- C1 uses integer paired counts at the 10-point boundary, a strict 5-point lower endpoint, canonical ID order and group resampling. The old subtraction rejected 250/500 versus 200/500. The new comparison passes that boundary.
- C2 rechecks canonical vectors, normalization metadata, winner and top probability, including direct construction. The frozen pipeline binds the model, taxonomy, dataset, prompt and protocol.
- C3 requires raw cal-A and cal-B evidence, exact membership and selection replay, independently computed counts and CP bounds, and aligned held-out masks. P0 decisions require calibration replay. Summary-only diagnostics remain available. A failed replay is unsupported.
- C4 enforces APS/.10 for primary P0. Explicit LAC is labelled secondary so the existing synthetic dashboard remains usable.
- C5 uses the fixed three-language family and adjusted intervals. The four-language screen is a separate gate.
- C6 leaves the approved plan digest unset. The preregistration explains feasibility, power, dependence and pending policy choices.
- C7 adds 35 regression cases. The positive paths use in-memory test-only plan approval. They establish software behavior only.

## Test migration

The old test_f4_valid_two_indic_languages_with_cal_b_screening_passes_and_separates_wording used a four-option taxonomy with cal-A IDs only. The old test_held_out_wilson_criterion_and_claim_bar relied on screening summaries. Both expected a supported claim without complete evidence. They now assert unsupported status while retaining the original diagnostic checks. The partial-family tests check diagnostic_pass instead of treating incomplete evidence as qualification. The new complete fixtures verify two and three qualifying languages, a disjoint failure, and missing or inconsistent evidence. A1 determinism and execution-boundary tests retain their ACCEPT assertions using a replayed calibration. The mathematical acceptance suite is byte-identical to the archive.

## Verification

Python 3.14, isolated offline execution. Full pytest collection stopped at the missing Streamlit dependency in tests/test_app_and_service.py. Excluding that module, the temporary copy with four previously verified local MASSIVE files produced **414 passed, 1 skipped**. The Git-specific hygiene test requires a Git working tree. Separate runs passed all **49 mathematical cases across 43 IDs**, **39 statistical adversarial cases** and **35 new cases**. These counts overlap. The three application controller tests passed by direct invocation without the Streamlit import. AppTest remains unrun.

Reproduce from the integrated root with python -m pytest -q and the documented dependencies. For an environment without Streamlit, add --ignore=tests/test_app_and_service.py. Run tests/test_p0_science.py and tests/test_research5_math_acceptance.py separately for targeted checks.

## Remaining gates

Confirm the sample policy and the sampling assumptions, finalize Option 3 and freeze the parallel membership, groups and bindings. Pin the reviewed plan digest only after approval. Complete Streamlit and Git-dependent checks in the integration environment. Before bulk evaluation, address repeated replay cost and provide calibration inputs to bundle verification. No empirical measurements are available.

## Exact changed-file list

- CONFORMAINDIC-SCIENCE-IMPLEMENTATION.md
- CONFORMAINDIC-SCIENCE-INTERFACE-HANDOVER.md
- CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md
- src/conformaindic/governance/contracts.py
- src/conformaindic/governance/decision.py
- src/conformaindic/governance/integrity.py
- src/conformaindic/science/__init__.py
- src/conformaindic/science/baselines.py
- src/conformaindic/science/conformal.py
- src/conformaindic/science/metrics.py
- src/conformaindic/science/p0_evidence.py
- src/conformaindic/science/p0_protocol.py
- src/conformaindic/science/probability.py
- src/conformaindic/science/selective_risk.py
- tests/p0_fixtures.py
- tests/test_a1_acceptance.py
- tests/test_cp8_statistical_adversarial.py
- tests/test_p0_protocol_and_receipts.py
- tests/test_p0_science.py
