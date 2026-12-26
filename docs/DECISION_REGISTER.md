# ConformaIndic — Decision Register & Conflict Reconciliation

**Last updated:** 2026-12-26 (IST)
**Binding Precedence:** **`21 — Approval Record (2026-12-26)`** (provided via mandatory amendment; takes precedence over conflicting instructions in the Day 2 master engineering prompt and any earlier Day 2 docs). Note: the approval record text was provided in conversation and is not committed as a separate file inside frozen `specs/`.
**Frozen Parent Specs (preserved byte-for-byte):** [`specs/FINAL-execution-specification.md`](../specs/FINAL-execution-specification.md), [`specs/SPEC-AMENDMENT-statistical-and-deployment.md`](../specs/SPEC-AMENDMENT-statistical-and-deployment.md)

## 1. Mandatory Amendment — `21 — Approval Record (2026-12-26)`

| # | Binding Rule | Status | Code / Doc Mapping |
|---|---|---|---|
| **AR-1** | **A1 approved**; finalize against verified pilot response schema (`POST /v2/systemone`, 60 MASSIVE 1.1 intents). Include explicit acceptance tests **`A1-1` through `A1-7`**. | **IMPLEMENTED** | `validate_pilot_response_to_record()` (`probability.py`), `decide()` (`decision.py`), `tests/test_a1_acceptance.py` |
| **AR-2** | **Minimal A2 approved**; prioritize frozen protocol manifest and canonical artifact/receipt hashing. Verdict-recomputing verifier is **optional** and must not delay scientific core. | **IMPLEMENTED** | `build_frozen_p0_protocol_manifest()`, `CanonicalReceipt`, `build_canonical_receipt()`, `verify_canonical_receipt()` (`integrity.py`); optional `verify_artifact_bundle()` |
| **AR-3** | **A3 approved ONLY after pilot audit and before bulk inference.** Do not destabilize current pilot scaffold. | **DEFERRED** | `src/pilot.py` preserved (caps intact, stdlib-only, verified 60 intents); A3 runtime code NOT implemented |
| **AR-4** | Preserve existing **5% selective-risk certification target**, **7.5% held-out Wilson upper-bound criterion**, **conformal `α = 0.10` (APS primary, LAC comparator)**, and **coverage-recovery claim criteria** (`≥10 pp` in `≥2` Indic languages, paired-bootstrap 95% CI lower `>5 pp`, Wilson upper `≤7.5%`). | **IMPLEMENTED** | `src/conformaindic/science/p0_protocol.py`, `selective_risk.py`, `conformal.py`, `build_frozen_p0_protocol_manifest()` |
| **AR-5** | Do not silently change dataset taxonomy, partitions, statistical protocol, or frozen P0 architecture. | **ENFORCED** | `git diff specs/` empty; default P0 bundle locks 60 intents, 4 languages, `sarvam-prism`, `aps` primary / `lac` comparator |
| **AR-6** | **7-product integration** and **10-language app support** remain **proposed Day 2 objectives**, NOT authorization to expand frozen scientific scope. Prepare separate implementation plans for approval. | **SEPARATED** | [`PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md`](PROPOSAL_SEVEN_PRODUCT_INTEGRATIONS.md), [`PROPOSAL_TEN_LANGUAGE_EXPANSION.md`](PROPOSAL_TEN_LANGUAGE_EXPANSION.md) |
| **AR-7** | No additional live API calls, bulk scoring, purchases, top-ups, publishing, deployment, or direct source-code reuse. | **ENFORCED** | `0` live calls, `0` credits, `allow_live=False` on all adapters, no deployment |
| **AR-8** | Preserve pilot authorization limits of **48 calls / 5 credits**; these limits do **NOT** constitute permission to resume live execution without resolving current blockers and authorization requirements. | **ENFORCED** | `src/pilot.py` (`MAX_CALLS=48`, `MAX_CREDITS=5`), `p0_protocol.py`, `ProtocolManifest` |

## 2. Explicit A1 Acceptance Test Matrix (`A1-1` to `A1-7`)

| ID | Requirement Verified | Test Function (`tests/test_a1_acceptance.py`) |
|---|---|---|
| **A1-1** | Valid verified 60-intent pilot response converts cleanly to immutable `ProbabilityRecord` with canonical `raw_response_sha256` and exact separation of `p_top` vs `confidence` | `test_a1_1_valid_60_intent_pilot_response_to_record` |
| **A1-2** | Rejects malformed option sets, bool, `NaN`, `inf`, `-inf`, negative values, bad sum residual, winner/argmax mismatch, and bad `usage` | `test_a1_2_rejects_malformed_pilot_responses` |
| **A1-3** | Rejects raw `p_top` passed as rescaled `confidence` (distinct semantic contract) | `test_a1_3_separates_raw_p_top_from_rescaled_confidence` |
| **A1-4** | Pure deterministic `decide()` is repeatable and side-effect free (identical inputs → identical verdict, hashes, reason codes) | `test_a1_4_pure_deterministic_decide_is_repeatable` |
| **A1-5** | Default-escalate on missing/stale/mismatched/synthetic/exploratory/unsupported/translated/zero-accepted/unscreened inputs (never produces certified `ACCEPT`) | `test_a1_5_default_escalate_blocks_uncertified_accept` |
| **A1-6** | Certified `ACCEPT` (when every frozen P0 gate passes on held-out evidence) ALWAYS keeps `ExecutionAuthorization.can_execute_external_action is False` | `test_a1_6_accept_never_authorizes_external_execution` |
| **A1-7** | Verified Day 1 live sanitized Kannada (`kn-IN`, 18-scenario) record validates cleanly via `validate_pilot_response_to_record()` and defaults safely to `REVIEW` under uncertified/mismatched P0 contract | `test_a1_7_day1_live_kannada_record_validates_and_escalates` |

## 3. Unresolved Conflicts & Open Decisions (No Silent Protocol Changes)

### C-01: MASSIVE 18 Scenarios vs 60 Intents
- Frozen P0 locks **60 intents** (`massive-1.1-intents-60`). Day 1 live smoke (`demo-kn-01`) used 18 scenarios (`massive-1.1-scenarios-18`). Both remain strictly separated by taxonomy ID and SHA-256 hash; `src/pilot.py` now carries the exact verified 60 MASSIVE 1.1 intent IDs. Confirm taxonomy for next live smoke/pilot.

### C-02: Dataset Sample Sizes & Partition Assignments
- Frozen `dev` (`2,033`/lang) → `cal-A`/`cal-B` (`500+500` target or `250+250` min); `test` (`2,974`/lang → `1,000` or `500`). Reusing `cal-B` for both Method A/B certification and Method C-TS conformal calibration requires strict reporting clarity. Lock exact tier after pilot throughput & debit measurement.

### C-03: Statistical Power at Retained 5% Selective-Risk Target (Exact `scipy` Math)

| Accepted `m` on `cal-B` | $\delta$ | $k_{\max}$ | $U(k_{\max}, m; \delta)$ | $U(k_{\max}+1, m; \delta)$ | Power ($R=1\%$) | Power ($R=2\%$) | Power ($R=3\%$) | Power ($R=4\%$) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 86 (min for `k=0`, Bonferroni) | 0.0125 | 0 | 0.0497 | — | 42.1% | 17.6% | 7.3% | 3.0% |
| 100 (min tier `250×40%`) | 0.0125 | 0 | 0.0429 | 0.0621 | 36.6% | **13.3%** | 4.8% | 1.7% |
| 150 | 0.0125 | 1 | 0.0418 | 0.0531 | 55.7% | 19.6% | 5.8% | 1.6% |
| 200 (target tier `500×40%`) | 0.0125 | 3 | 0.0479 | 0.0554 | 85.8% | **43.1%** | **14.7%** | 4.0% |
| 300 | 0.0125 | 6 | 0.0467 | 0.0513 | 96.7% | 60.6% | 20.3% | 4.3% |
| 500 | 0.0125 | 14 | 0.0494 | 0.0519 | 100.0% | 91.9% | 46.4% | 10.0% |
| 59 (min for `k=0`, per-lang) | 0.0500 | 0 | 0.0495 | — | 55.3% | 30.4% | 16.6% | 9.0% |
| 100 | 0.0500 | 1 | 0.0466 | 0.0616 | 73.6% | 40.3% | 19.5% | 8.7% |
| 200 | 0.0500 | 4 | 0.0452 | 0.0518 | 94.8% | 62.9% | 28.1% | 9.5% |
| 500 | 0.0500 | 16 | 0.0482 | 0.0506 | 100.0% | 97.4% | 66.6% | 21.6% |

- At the retained 5% target, `NOT_CERTIFIED` is a likely, scientifically honest outcome at `250` or `500` `cal-B` items unless true accepted error is very low ($\le 1\%$). No silent relaxation of the 5% target or 7.5% Wilson criterion is permitted.

### C-04: API Spending, Dictate Distinctness & Token Factory Status
- Day 1 single-call debit (`₹0.001612` excl. GST est.) fell below `0.01` dashboard display granularity; `1 credit = ₹1` is verified for paid subscriptions only, NOT for the hackathon credit pool.
- **Research 6 Reconciliation:** Target 7 products (proposed outside frozen P0) = **Prism, 105B, Saaras, Bulbul, Mayura, Document AI, and Dictate** (`NOT_IMPLEMENTED` pending explicit authorization; separate points eligibility for Dictate vs Saaras remains organizer-dependent). **Token Factory (`clef` / `glm5.3-flash`) is OPTIONAL / EXCLUDED** from the 7-product target (existing adapter preserved live-blocked).
- **Failed-request billing:** Dictate/Voice Agents non-billing rules verified; general API rule (Prism/105B/Saaras/Bulbul/Mayura/DocAI) remains **UNRESOLVED** — count every send & retry against caps.

### C-05: MASSIVE 1.1 Language Availability Gap (Proposed 10-Indic Expansion)
- Real MASSIVE 1.1 audit confirms 7/11 proposed app languages exist (`en-US`, `kn-IN`, `ta-IN`, `hi-IN`, `te-IN`, `ml-IN`, and **`bn-BD`**); **`mr-IN`, `gu-IN`, `pa-IN`, and `od-IN` are ABSENT**. See [`PROPOSAL_TEN_LANGUAGE_EXPANSION.md`](PROPOSAL_TEN_LANGUAGE_EXPANSION.md).

### C-06: Hackathon IP, Commercial Audio Licensing & Benchmark Publication Terms
- CC BY 4.0 attribution required for MASSIVE 1.1 (raw data excluded from git). Sarvam ToS, Bulbul audio licensing, and Hackathon 2026 IP/benchmark publication terms require owner review prior to public release.
