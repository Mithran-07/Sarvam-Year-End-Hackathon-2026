# Candidate Frozen P0 Plan Review

> **STATUS: `CANDIDATE_UNAPPROVED` — `APPROVED_PLAN_SHA256 = None` (NOT ACTIVATED)**
> Generating this candidate plan does **NOT** approve the sample-size policy, does **NOT** enable empirical certification, and does **NOT** authorize live bulk evaluation.

## 1. Candidate Plan Artifact & Digests

- **Artifact:** [candidate_frozen_p0_plan.json](../results/candidate_frozen_p0_plan.json) (`utterance_free: true`, no raw utterances or PII)
- **Builder:** `build_candidate_frozen_p0_plan()` / `build_candidate_frozen_p0_plan_artifact()` in [massive.py](../src/conformaindic/data/massive.py)
- **Status:** `CANDIDATE_UNAPPROVED` (`CANDIDATE_UNAPPROVED_PENDING_OWNER_REVIEW`)
- **`p0_evidence.APPROVED_PLAN_SHA256`:** **`None`** (remains unset until explicit owner approval in a reviewed release)
- **Exact `candidate_plan_digest` (`plan.digest()`):** `84857fb055eaa609d49ccf7f4feb169a2a86c1e71bb848d5efd00a656859ef93`

### Bound Hashes

| Binding | SHA-256 | Notes |
|---|---|---|
| `prompt_sha256` (`prompt_spec_sha256`) | `78749a445130f4b26fdcb614c9c029f90f2b5ae6bc34efc4c6fb63194b019dc4` | Canonical JSON of `{"question_id": "intent", "instructions": "Classify the user utterance into the single best matching assistant intent.", "criteria": <60 intents>}` |
| `prism_client_prompt_sha256` | `9ee2cacb75084d6e584de2a7516ecf5a75861a190d408a2be0678c42409ddd08` | `prism_client.compute_request_hashes()` prompt-only hash (`{"question_id","instructions"}`) |
| `prism_client_request_contract_sha256` | `05511b3649e9d26c7a6e2e818055e099059f05ba6115893f50d1abd1453de576` | Combined model + prompt + criteria + option order hash |
| `taxonomy_sha256` | `8984221209d5c82bd33a9f84908611727e1c77cd79cec1d87d11b1a6d4a7014f` | `massive-1.1-intents-60` |
| `protocol_manifest_sha256` | `80547eb56f47b95449da4000f7cfece5e6879d34f0ca1d3b9d587b63745c759a` | Frozen P0 protocol manifest (`dataset_version="1.1"`, `calibration_version="candidate-unapproved-p0-v0"`) |
| `option3_manifest_sha256` | `a4d0809192aacce3981fd5ab4e9feef735de91d1a4a21510d9e4f9ef4c8d664f` | Cross-checked against `results/massive_1_1_option3_manifest.json` (`target_1000_1000`) |

> **Important hash convention note:** Before running bulk A3 collection, confirm whether `FrozenP0Plan.prompt_sha256` should bind the full bundle `prompt_spec_sha256` (current candidate default) or `prism_client_prompt_sha256` so every collected `ProbabilityRecord.provenance.prompt_sha256` matches byte-for-byte. Changing `prompt_sha256` changes `candidate_plan_digest`.

## 2. Option 3 Partition, Cluster & Intent Statistics

Constructed from MASSIVE 1.1 (`en-US`, `kn-IN`, `ta-IN`, `hi-IN`) under `option3_symmetric_strict` (`NFKC -> casefold -> strip Unicode P*/Cf -> whitespace collapse`), seeds `20261226` (cal), `20261227` (test), `20261228` (cal-A/cal-B split). Excluded: `57` cross-boundary components (`78` dev IDs, `83` test IDs), leaving `1,955` dev and `2,891` test IDs.

| Partition | Items | Unique IDs | Connected Groups | Singletons | Pairs (size=2) | Observed Intents | Missing vs 60-Intent Taxonomy | IDs SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `cal_a` | 500 | 500 | 495 | 490 | 5 | 57 / 60 | `audio_volume_other`, `cooking_query`, `music_dislikeness` | `20b9a02d931cff5eda448a3f246dedc8e00afd2dff905e0a93b0085c473af67e` |
| `cal_b` | 500 | 500 | 496 | 492 | 4 | 58 / 60 | `audio_volume_other`, `general_greet` | `f35e0557364638c42e2fd158eaaf53df2466bc595fc49f334cfc79857dff3a62` |
| `test` | 1,000 | 1,000 | 984 | 968 | 16 | 58 / 60 | `cooking_query`, `general_greet` | `c4105a72ab358a0090f800e0099d90bbd98187d377c355f4c70f006789289b8a` |
| **Combined** | **2,000** | **2,000** | **1,975** | **1,950** | **25** | — | **0 cross-partition groups** | — |

- `cal_ab_max_intent_imbalance`: **`1`** (near-exact intent balance while keeping every connected component intact).
- Canonical IDs: decimal MASSIVE strings matching `0|[1-9][0-9]*` (no prefixes, no leading zeros), sorted lexicographically by `record_id`.
- Group IDs: deterministic utterance-free connected-component identifiers (`grp-<min_numeric_id>`) including singletons.

## 3. Proposed Sample-Size Policy (PENDING OWNER REVIEW)

From [CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md](CONFORMAINDIC-SCIENTIFIC-PREREGISTRATION.md):

| Parameter | Candidate Value | Alternative | Basis (Planning Point Only) |
|---|---:|---:|---|
| `min_cal_b_accepted` | **`363`** | `353` (3-Indic-only) | First `m` with exact Clopper–Pearson screening power >= 0.80 at true risk 0.02 (`delta=0.0125` for 4-lang joint -> 363; `delta=0.05/3` for 3-Indic -> 353). Requires 72.6% / 70.6% acceptance from 500 `cal_b` items. |
| `min_test_accepted` | **`750`** | — | Held-out Wilson 95% upper bound `<= 0.075` passes with probability `0.8011` at true risk `0.05` (`k_max=42`). |
| Mathematical floors (0 errors) | `80` / `48` | `86` (4-lang joint) | Zero-error floors only — insufficient for realistic error rates. |

**Note:** Neither `363`/`353` nor `750` is owner-approved. The 500+500 tier (`250` `cal_b`) cannot reach either proposed family minimum.

## 4. Independence, Validity & Remaining Pre-Approval Caveats

1. **Binomial i.i.d. assumption:** Exact Clopper–Pearson screening requires independent, identically distributed accepted errors under the frozen threshold. Exchangeability alone does not establish binomial independence.
2. **Duplicate clusters & correlated errors:** Across the `2,000` sampled items there are `25` size-2 connected duplicate pairs (`5` in `cal_a`, `4` in `cal_b`, `16` in `test`). Repeated utterances can induce correlated errors. Cluster bootstrap (`groups=...`) addresses recovery-difference uncertainty only — not CP or Wilson validity.
3. **Intent stratification & missing strata:** Raw `dev` and `test` each observe `59/60` intents; stratified whole-component sampling leaves `57` in `cal_a`, `58` in `cal_b`, and `58` in `test`. Stratification alters the target mixture relative to simple random sampling, and absent strata must be reported explicitly while preserving all 60 output options.
4. **Unsigned hash trust model:** All SHA-256 digests establish local internal consistency only and do **not** authenticate origin.
5. **Certified bundle replay limitation:** `verify_artifact_bundle()` currently lacks a `P0Calibration` injection interface and therefore fails closed on stored certified P0 `ACCEPT` verdicts.
6. **Replay cost before bulk execution:** `decide()` replays full raw `cal_a` + `cal_b` calibration on every call; plan a reviewed immutable cache before bulk evaluation.

## 5. Explicit Non-Activation Statement

`src/conformaindic/science/p0_evidence.py` keeps **`APPROVED_PLAN_SHA256: str | None = None`**. Until the project owner reviews and explicitly approves:
- the sample-size minima (`363`/`353` cal-B, `750` test),
- the i.i.d. / stratification / cluster-dependence justification,
- the canonical `prompt_sha256` convention, and
- the finalized `calibration_version` & `protocol_manifest_sha256`,

all empirical P0 claims remain **BLOCKED (`UNAPPROVED_SAMPLE_POLICY` / `P0_CALIBRATION_REPLAY_REQUIRED`)**.
