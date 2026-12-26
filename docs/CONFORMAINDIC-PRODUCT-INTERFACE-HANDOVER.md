# ConformaIndic — Product Interface Handover Document

**Author:** Antigravity Product Engineering (`@multilingual-app`, Agent D)  
**Scope:** Exact interfaces consumed by the product layer (`app_service.py`, `app.py`, `data/languages.py`, `data/app_examples.py`, `integrations/`) from Codex-owned scientific (`src/conformaindic/science/`) and governance (`src/conformaindic/governance/`) modules, plus requested non-breaking hooks for future reviewed integration.  
**Immutability Guarantee:** Zero bytes modified in `src/conformaindic/science/`, `src/conformaindic/governance/`, or `specs/`.

---

## 1. Consumed Interfaces from `src/conformaindic/science/`

| Module | Imported Symbols | How Product Layer Uses Them |
|---|---|---|
| `science.probability` | `ProbabilityRecord`, `ResponseProvenance`, `expected_rescaled_confidence`, `validate_probability_record` | Constructs validated `ProbabilityRecord` payloads in `app_service.py` for offline fixtures and cached Day 1 live `kn-IN` replay. Strictly separates raw `top_probability` from rescaled `confidence`. |
| `science.conformal` | `construct_prediction_set_from_quantile` | Generates clearly labelled **uncertified preview** LAC and APS prediction sets in Workflow A (never presented as calibrated coverage sets). |
| `science.baselines` | `UnconditionalTop1Baseline`, `GlobalThresholdBaseline`, `LanguageThresholdBaseline`, `TemperatureScaledThresholdBaseline`, `RawMondrianConformalBaseline`, `TemperatureScaledMondrianConformalBaseline` | Runs the deterministic **SYNTHETIC** baseline comparison table in Workflow F (`run_synthetic_evaluation_dashboard()`). |
| `science.calibration` | `apply_temperature_scaling` | Computes synthetic `kn-IN` Method B vs A probability-quality ablation and monotonicity audit input in Workflow F (explicitly disclosed as order-preserving, never top-1 re-ranking). |
| `science.metrics` | `EvidenceTag`, `compute_risk_coverage_curve` | Tags every offline/synthetic datum (`EvidenceTag.OFFLINE_FIXTURE`, `EvidenceTag.SYNTHETIC`) and renders synthetic risk–coverage curves in Workflow F. |
| `science.selective_risk` | `exact_screening_power`, `screen_multilingual_simultaneous` | Computes synthetic simultaneous Clopper–Pearson screening rows and powers the interactive Clopper–Pearson sample-size/power calculator in Workflow F. |
| `science.p0_protocol` | `check_monotonicity_b_vs_a`, `evaluate_p0_claim_bar` | Evaluates synthetic Method B vs A monotonicity and verifies frozen P0 claim bar always returns `claim_supported=False` on `EvidenceTag.SYNTHETIC`. |
| `science.synthetic` | `SYNTHETIC_DISCLAIMER`, `generate_synthetic_multilingual_dataset` | Produces the deterministic synthetic simulation dataset (`seed=20261226`) for Workflow F with explicit non-empirical disclaimers. |

### Observed Constraints Preserved
- `evaluate_p0_claim_bar()` requires canonical, distinct Indic languages (`kn-IN`, `ta-IN`, `hi-IN`) and strictly rejects `EvidenceTag.SYNTHETIC` from reaching `claim_supported=True`.
- `RawMondrianConformalBaseline` and `construct_prediction_set_from_quantile()` default to `method="aps"` (inclusive cumulative Romano et al. 2020), keeping `lac` as explicit comparator only.
- Temperature scaling (`T > 0`) is documented strictly as a probability-quality ablation (NLL/Brier/ECE), never accuracy improvement or top-1 re-ranking.

---

## 2. Consumed Interfaces from `src/conformaindic/governance/`

| Module | Imported Symbols | How Product Layer Uses Them |
|---|---|---|
| `governance.contracts` | `DecisionOutcome`, `DecisionResult`, `LanguagePolicyContract`, `StatisticalDecisionContract` | Constructs the honest frozen-P0 offline contract (4 primary languages, all `NOT_CERTIFIED`, `screening_upper_bound=1.0`, `conformal_method="aps"`, `risk_target=0.05`). Exploratory languages remain intentionally excluded so `decide()` returns `UNSUPPORTED_LANGUAGE -> REVIEW`. |
| `governance.decision` | `decide` | Pure fail-closed routing decision invoked in Workflows A–E and inside `build_default_artifact_bundle()`. Always returns `execution_authorization.can_execute_external_action = False`. |
| `governance.integrity` | `UNSIGNED_HASH_DISCLAIMER`, `ArtifactBundle`, `ProtocolManifest`, `StoredVerdictRecord`, `VerificationReport`, `build_artifact_bundle`, `build_canonical_receipt`, `build_frozen_p0_protocol_manifest`, `sha256_canonical`, `verify_artifact_bundle` | Powers Workflow G: builds default frozen P0 bundle, runs clean + 6 tamper scenarios, renders `INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED` / `INTERNAL_CONSISTENCY_FAILED` trust disclosure, and exposes unsigned canonical receipts. |

### Observed Strict Invariants
- `decide()` enforces exact Clopper–Pearson recomputation (`k`, `m`, `delta`, `screening_record_ids_sha256`), non-placeholder hashes/versions, timezone-aware UTC expiry timestamps, and explicit evidence allowlists (`CERTIFIABLE_RECORD_SOURCE_KINDS`, `CERTIFIABLE_POLICY_EVIDENCE_TAGS`).
- `verify_artifact_bundle()` detects altered `execution_authorization`, altered contracts/thresholds/taxonomy/calibration, flipped stored verdicts, post-expiry timestamps, and missing provenance.
- Unsigned SHA-256 verification verifies **internal consistency only — origin is unauthenticated**.

---

## 3. Consumed Interfaces from `src/conformaindic/data/` & `src/conformaindic/integrations/`

- **`data.taxonomy`:** `MASSIVE_18_SCENARIO_CRITERIA`, `MASSIVE_60_INTENTS`, `TAXONOMY_ID_INTENTS_60`, `TAXONOMY_ID_SCENARIOS_18`, `get_taxonomy_criteria`, `get_taxonomy_sha256`.
- **`data.languages` (owned by Agent D):** `APP_LANGUAGES`, `LANGUAGE_BY_CODE`, `PRIMARY_LANGUAGE_CODES`, `EXPLORATORY_LANGUAGE_CODES`, `ProductLanguageMapping`, `ProductCapabilityFlags`, `ProductLiveStatus`, `resolve_language`, `sarvam_locale_for`, `language_capability_matrix_rows`.
- **`data.app_examples` (owned by Agent D):** `APP_EXAMPLES_BY_CODE`, `get_app_example`, `get_sample_utterances_map`, `get_localized_ui_strings`, `get_doc_fixture_blocks`, `get_translation_pair`, `get_dictation_fixture_example`.
- **`integrations.*`:** `PRODUCT_REGISTRY`, `PrismDecisionAdapter`, `Sarvam105BAdapter`/`ExplanationRequest`/`AdvisoryExplanation`/`parse_chat_explanation_response`, `SaarasSTTAdapter`/`TranscriptionRequest`/`TranscriptResult`/`parse_stt_response`, `BulbulTTSAdapter`/`ApprovedSpeechScript`/`SpeechSynthesisResult`/`parse_tts_response`, `TranslateAdapter`/`TranslationRequest`/`TranslationResult`/`parse_translate_response`, `DocumentAIAdapter`/`DocumentParseRequest`/`UntrustedDocumentExtract`/`parse_doc_ai_results`, and `DictateAdapter`/`DictateRequest`/`DictateResponse`/`ReviewerDictationNote`/`build_reviewer_dictation_note` *(wired to exact signatures posted by `@integrations-eng` in #24)*.

---

## 4. Requested Non-Breaking Hooks for Future Codex Integration (Not Blocking)

These are optional, strictly additive hooks recommended for a later reviewed PR with Codex — **none are required today**:

1. **Optional `confirmation_metadata` dict on `ResponseProvenance`:** Currently speech/document user-confirmation gating is strictly enforced in `app_service.py` and `app.py` (unconfirmed input cannot route to `decide()`). Adding an optional `user_confirmation: dict[str, Any] | None = None` field to `ResponseProvenance` would allow downstream audit verifiers to inspect confirmation timestamps/checksums directly on stored records.
2. **Optional `human_review_note` reference slot on `CanonicalReceipt.metadata`:** Workflow E stores structured `ReviewerDictationNote` objects beside (never overriding) the `DecisionResult`. A documented metadata schema key (e.g., `reviewer_note_sha256`) would standardize attaching human-review audit hashes to unsigned receipts without altering verdict hashing.
3. **Optional empirical vs synthetic dashboard loader contract:** Once real held-out MASSIVE 1.1 evaluation completes under approved bulk collection, a typed JSON artifact schema (`EmpiricalDashboardArtifact`) exported by `science/` would let Workflow F switch cleanly from `SYNTHETIC DEMONSTRATION` to verified held-out tables while keeping `NOT MEASURED` / `SYNTHETIC` badges unambiguous for unmeasured slices.
4. **Canonical `en-US` vs `en-IN` & `bn-IN` vs `bn-BD` provenance note:** When live pilot/bulk records are collected via Sarvam APIs, explicitly recording both `benchmark_locale` (MASSIVE 1.1) and `api_locale` (Sarvam BCP-47) on `ResponseProvenance` will eliminate any ambiguity during post-hoc cross-locale audits.

---

## 5. Compatibility Confirmation Checklist

- [x] `src/conformaindic/science/` unchanged (0 bytes edited)
- [x] `src/conformaindic/governance/` unchanged (0 bytes edited)
- [x] `specs/` unchanged (0 bytes edited)
- [x] `app_service.py` passes all strict `StatisticalDecisionContract` & `decide()` invariants
- [x] Exploratory languages never injected into certified contracts
- [x] Token Factory excluded from active product UI & service pathways
- [x] Zero live API calls, zero credits, unsigned trust model disclosed verbatim
