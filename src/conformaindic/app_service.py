"""Headless application controller for ConformaIndic local UI (P4 + P5).

Testable without Streamlit. Zero live API calls are executed by this module.
All offline fixtures and synthetic demonstrations are explicitly separated from
verified empirical evidence, and exploratory languages never receive certified ACCEPT.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from conformaindic.baseline import (
    normalized_entropy,
    predictive_entropy,
    top_two_margin,
)
from conformaindic.data.app_examples import (
    CuratedFixtureExample,
    get_app_example,
    get_curated_fixture_examples,
    get_dictation_fixture_example,
    get_doc_fixture_blocks,
    get_localized_ui_strings,
    get_sample_utterances_map,
    get_translation_pair,
    match_curated_fixture_example,
)
from conformaindic.data.languages import (
    APP_LANGUAGES,
    EXPLORATORY_LANGUAGE_CODES,
    PRIMARY_LANGUAGE_CODES,
    language_capability_matrix_rows,
    resolve_language,
    sarvam_locale_for,
)
from conformaindic.data.taxonomy import (
    MASSIVE_18_SCENARIO_CRITERIA,
    MASSIVE_60_INTENTS,
    TAXONOMY_ID_INTENTS_60,
    TAXONOMY_ID_SCENARIOS_18,
    get_taxonomy_criteria,
)
from conformaindic.governance.contracts import (
    DecisionOutcome,
    DecisionResult,
    LanguagePolicyContract,
    StatisticalDecisionContract,
)
from conformaindic.governance.decision import decide
from conformaindic.governance.integrity import (
    ArtifactBundle,
    ProtocolManifest,
    StoredVerdictRecord,
    VerificationReport,
    build_artifact_bundle,
    build_canonical_receipt,
    build_frozen_p0_protocol_manifest,
    sha256_canonical,
    verify_artifact_bundle,
)
from conformaindic.integrations.bulbul import (
    ApprovedSpeechScript,
    SpeechSynthesisResult,
    parse_tts_response,
)
from conformaindic.integrations.common import sha256_bytes
from conformaindic.integrations.dictate import (
    DictateAdapter,
    DictateRequest,
    DictateResponse,
    ReviewerDictationNote,
    build_reviewer_dictation_note,
)
from conformaindic.integrations.doc_ai import (
    UntrustedDocumentExtract,
    parse_doc_ai_results,
)
from conformaindic.integrations.fixtures import (
    fixture_bulbul_response,
    fixture_doc_ai_results,
    fixture_saaras_response,
    fixture_sarvam_105b_response,
    fixture_translate_response,
    make_dictate_mock_client,
)
from conformaindic.integrations.registry import PRODUCT_REGISTRY
from conformaindic.integrations.saaras import (
    TranscriptResult,
    TranscriptionRequest,
    parse_stt_response,
)
from conformaindic.integrations.sarvam_105b import (
    AdvisoryExplanation,
    ExplanationRequest,
    parse_chat_explanation_response,
)
from conformaindic.integrations.translate import (
    TranslationRequest,
    TranslationResult,
    parse_translate_response,
)
from conformaindic.scenarios import (
    DEMO_EXAMPLES,
    OFFLINE_FIXTURE_RESPONSES,
    SCENARIO_INSTRUCTIONS,
    SCENARIO_QUESTION_ID,
)
from conformaindic.science.baselines import (
    GlobalThresholdBaseline,
    LanguageThresholdBaseline,
    RawMondrianConformalBaseline,
    TemperatureScaledMondrianConformalBaseline,
    TemperatureScaledThresholdBaseline,
    UnconditionalTop1Baseline,
)
from conformaindic.science.calibration import apply_temperature_scaling
from conformaindic.science.conformal import construct_prediction_set_from_quantile
from conformaindic.science.metrics import (
    EvidenceTag,
    compute_risk_coverage_curve,
)
from conformaindic.science.p0_protocol import (
    check_monotonicity_b_vs_a,
    evaluate_p0_claim_bar,
)
from conformaindic.science.probability import (
    ProbabilityRecord,
    ResponseProvenance,
    expected_rescaled_confidence,
    validate_probability_record,
)
from conformaindic.science.selective_risk import (
    exact_screening_power,
    screen_multilingual_simultaneous,
)
from conformaindic.science.synthetic import (
    SYNTHETIC_DISCLAIMER,
    generate_synthetic_multilingual_dataset,
)
from conformaindic.validation import validate_choice_response

DEFAULT_NOW_UTC = "2026-12-26T12:00:00+00:00"
DEFAULT_EXPIRES_UTC = "2026-12-30T00:00:00+00:00"
_OFFLINE_MOCK_TOKEN = "offline-mock-transport-token"

# Backward-compatible utterance mapping sourced from the 11-language app_examples module.
SAMPLE_UTTERANCES: dict[str, dict[str, str]] = get_sample_utterances_map()

REASON_CODE_EXPLANATIONS: dict[str, str] = {
    # Active reason codes emitted by conformaindic.governance.decision.decide()
    "INVALID_OR_MISSING_PROBABILITY_RECORD": (
        "Input probability record was missing or failed structural normalization checks; "
        "no label can be recommended (ABSTAIN)."
    ),
    "MISSING_OR_INVALID_CONTRACT": (
        "No valid StatisticalDecisionContract was supplied; escalating to REVIEW."
    ),
    "INVALID_P0_PROBABILITY_RECORD": (
        "P0 requires a canonical 60-intent probability vector with valid normalization metadata "
        "and consistent top_label / top_probability."
    ),
    "TAXONOMY_HASH_MISMATCH": (
        "Contract taxonomy SHA-256 does not match the expected canonical taxonomy hash."
    ),
    "MISSING_P0_EVIDENCE_BINDING": (
        "Record is missing required frozen P0 binding metadata (primary locale, dataset_version=1.1, "
        "protocol_manifest_sha256, or non-empty provider request_id)."
    ),
    "INVALID_P0_DECISION_INPUT": (
        "Primary P0 decisioning rejects post-hoc scaled records and calibration/train/pilot rows "
        "to prevent data leakage."
    ),
    "MISSING_PROVENANCE": (
        "Record provenance metadata (provider, model_id, or source_kind) is missing or incomplete."
    ),
    "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT": (
        "Offline fixture or synthetic evidence is structurally barred from producing certified ACCEPT."
    ),
    "MODEL_VERSION_MISMATCH": (
        "Response model_id does not match the contract model_id."
    ),
    "MISSING_PROMPT_HASH_PROVENANCE": (
        "Record provenance is missing prompt_sha256 binding."
    ),
    "PROMPT_HASH_MISMATCH": (
        "Prompt SHA-256 does not match the frozen contract prompt hash."
    ),
    "TAXONOMY_ID_MISMATCH": (
        "Record taxonomy_id does not match the contract taxonomy_id."
    ),
    "PROTOCOL_MANIFEST_MISMATCH": (
        "Contract protocol_manifest_sha256 does not match the expected frozen manifest."
    ),
    "MISSING_CONTRACT_EXPIRY": (
        "Contract expires_utc is missing; failing closed to REVIEW."
    ),
    "MISSING_EVALUATION_TIMESTAMP": (
        "Evaluation timestamp now_utc is missing; cannot verify contract freshness."
    ),
    "STALE_CALIBRATION_CONTRACT": (
        "Contract expiry timestamp has passed; re-calibration is required before routing."
    ),
    "EVALUATION_BEFORE_CONTRACT_CREATION": (
        "Evaluation timestamp precedes the contract created_utc timestamp."
    ),
    "INVALID_TIMESTAMP_FORMAT": (
        "Contract or evaluation timestamp is not a valid timezone-aware ISO-8601 UTC string."
    ),
    "UNSUPPORTED_LANGUAGE": (
        "This language is outside the frozen 4-language P0 contract (either exploratory or "
        "unsupported). Exploratory and unsupported languages can NEVER receive certified ACCEPT."
    ),
    "P0_CALIBRATION_REPLAY_REQUIRED": (
        "Certified P0 decisions require full raw cal-A and cal-B P0Calibration replay bound to "
        "APPROVED_PLAN_SHA256 (currently None). Summary-only contracts cannot certify ACCEPT."
    ),
    "P0_PRIMARY_REQUIRES_RAW_PROBABILITIES": (
        "Primary P0 certification requires native unscaled probabilities (temperature=None)."
    ),
    "INVALID_P0_THRESHOLD": (
        "P0 threshold must lie on the frozen 0.30..0.99 (0.01 step) calibration grid."
    ),
    "INVALID_P0_SCREENING_DELTA": (
        "P0 screening delta must match the frozen Bonferroni family significance level "
        "(0.05/3 for the 3-Indic family or 0.0125 for the 4-language joint gate)."
    ),
    "INSUFFICIENT_CONFORMAL_CALIBRATION": (
        "Conformal calibration sample count is below the minimum required for valid prediction sets."
    ),
    "EXPLORATORY_OR_UNVERIFIED_LANGUAGE": (
        "Exploratory or unverified languages cannot receive certified ACCEPT decisions."
    ),
    "TRANSLATED_INPUT_NOT_CERTIFIED_UNDER_NATIVE_POLICY": (
        "Input passed through Mayura/Translate on the isolated TRANSLATED_ROBUSTNESS_PATH. "
        "Native-language statistical policies cannot certify translated inputs."
    ),
    "LANGUAGE_RISK_SCREENING_NOT_CERTIFIED": (
        "This language has not yet completed held-out live Clopper-Pearson selective-risk screening. "
        "Decisions safely escalate to REVIEW."
    ),
    "MISSING_OR_INVALID_SCREENING_EVIDENCE_BINDING": (
        "Language policy is missing a valid SHA-256 screening_record_ids_sha256 evidence binding."
    ),
    "INVALID_SCREENING_COUNTS": (
        "Screening accepted/error counts are missing or inconsistent; failing closed to REVIEW."
    ),
    "SCREENING_ZERO_ACCEPTED_OBSERVATIONS": (
        "Zero held-out observations were accepted in risk screening (m=0), so selective risk "
        "upper bound is 1.0 and certification is blocked."
    ),
    "INVALID_SCREENING_DELTA": (
        "Screening significance level delta is outside the permitted FWER bound."
    ),
    "CLAIMED_SCREENING_BOUND_MISMATCH": (
        "Claimed Clopper-Pearson upper bound does not match independent recomputation."
    ),
    "RECOMPUTED_SCREENING_BOUND_EXCEEDS_RISK_TARGET": (
        "Independently recomputed Clopper-Pearson upper bound exceeds the frozen 5% risk target."
    ),
    "INVALID_CONFORMAL_POLICY_PARAMETERS": (
        "Conformal policy quantile, sample count, or method failed invariant verification."
    ),
    "EMPTY_CONFORMAL_PREDICTION_SET": (
        "Calibrated conformal prediction set was empty; abstaining safely (ABSTAIN)."
    ),
    "BELOW_SCREENED_PROBABILITY_THRESHOLD": (
        "Raw top-1 probability p_top is below the screened selective-risk threshold."
    ),
    "CERTIFIED_SCREENING_THRESHOLD_MET": (
        "All governance, provenance, and selective-risk screening invariants passed; "
        "routing-only ACCEPT (still does NOT authorize external actions)."
    ),
    # Legacy aliases retained for UI/test backward compatibility
    "LANGUAGE_NOT_CERTIFIED": (
        "Legacy alias for LANGUAGE_RISK_SCREENING_NOT_CERTIFIED: primary language has not yet "
        "completed held-out live Clopper-Pearson risk screening."
    ),
    "CALIBRATION_NOT_READY": (
        "Legacy alias: no live held-out calibration threshold is bound for this contract yet."
    ),
    "EXPIRED_CONTRACT": (
        "Legacy alias for STALE_CALIBRATION_CONTRACT: contract expiry timestamp has passed."
    ),
}


class UserConfirmationRequiredError(ValueError):
    """Raised when unconfirmed speech/document input attempts to route to Prism/decide()."""


def explain_decision_plain_language(decision: DecisionResult, language_code: str) -> list[str]:
    """Return human-readable explanations for ACCEPT / REVIEW / ABSTAIN outcomes."""
    spec = resolve_language(language_code)
    lines: list[str] = []
    if decision.outcome == DecisionOutcome.ACCEPT:
        lines.append(
            "ACCEPT (routing-only): Meets all statistical screening invariants — "
            "still does NOT authorize external actions."
        )
    elif decision.outcome == DecisionOutcome.REVIEW:
        lines.append(
            f"REVIEW (human escalation): '{decision.recommended_label or 'none'}' is shown "
            "as a suggestion only and routed to a human reviewer before any action."
        )
    else:
        lines.append(
            "ABSTAIN (no recommendation): Input or contract validation failed closed; "
            "no label is recommended."
        )
    if spec.tier == "exploratory_application":
        lines.append(
            f"{spec.name} ({spec.code}) is an exploratory application language and "
            "can NEVER receive empirical certification claims."
        )
    elif spec.tier == "unsupported":
        lines.append(
            f"{spec.code} is unsupported/unverified and strictly escalates to REVIEW."
        )
    for code in decision.reason_codes:
        if code in REASON_CODE_EXPLANATIONS:
            lines.append(f"{code}: {REASON_CODE_EXPLANATIONS[code]}")
    return lines


def build_prompt_spec(taxonomy_id: str) -> dict[str, Any]:
    if taxonomy_id == TAXONOMY_ID_SCENARIOS_18:
        question_id = SCENARIO_QUESTION_ID
        instructions = SCENARIO_INSTRUCTIONS
    else:
        question_id = "intent"
        instructions = "Classify the user utterance into the single best matching assistant intent."
    return {
        "question_id": question_id,
        "instructions": instructions,
        "criteria": get_taxonomy_criteria(taxonomy_id),
    }


def build_default_artifact_bundle(
    *,
    taxonomy_id: str = TAXONOMY_ID_INTENTS_60,
    now_utc: str = DEFAULT_NOW_UTC,
) -> tuple[ArtifactBundle, StatisticalDecisionContract, ProtocolManifest]:
    """Build honest frozen-P0 offline ArtifactBundle (4 primary languages, ALL NOT_CERTIFIED)."""
    prompt_spec = build_prompt_spec(taxonomy_id)
    taxonomy_obj = {"taxonomy_id": taxonomy_id, "criteria": get_taxonomy_criteria(taxonomy_id)}
    prompt_sha = sha256_canonical(prompt_spec)
    tax_sha = sha256_canonical(taxonomy_obj)

    if taxonomy_id == TAXONOMY_ID_INTENTS_60:
        manifest = build_frozen_p0_protocol_manifest(
            prompt_sha256=prompt_sha,
            taxonomy_sha256=tax_sha,
            calibration_version="uncalibrated-p0-v0",
            dataset_version="1.1-uncollected-offline",
        )
    else:
        manifest = ProtocolManifest(
            protocol_version="conformaindic-day1-scenario-diagnostic-v1",
            model_id="sarvam-prism",
            prompt_sha256=prompt_sha,
            taxonomy_id=taxonomy_id,
            taxonomy_sha256=tax_sha,
            dataset_name="Amazon MASSIVE 1.1",
            dataset_version="1.1-uncollected-offline",
            dataset_license="CC-BY-4.0",
            primary_languages=PRIMARY_LANGUAGE_CODES,
            exploratory_languages=(),
            risk_target=0.05,
            conformal_alpha=0.10,
            conformal_primary_method="aps",
            simultaneous_fwer=0.05,
            master_seed=20261226,
            algorithm_version="conformaindic-science-0.2.0",
            calibration_version="uncalibrated-p0-v0",
        )
    manifest_sha = sha256_canonical(manifest.to_dict())

    # Frozen P0 contract covers ONLY the 4 primary benchmark languages.
    # Exploratory/additional languages remain outside the contract so decide() returns
    # UNSUPPORTED_LANGUAGE -> REVIEW automatically.
    cal_langs: dict[str, dict[str, Any]] = {}
    policies: dict[str, LanguagePolicyContract] = {}
    for spec in APP_LANGUAGES:
        if spec.code not in PRIMARY_LANGUAGE_CODES:
            continue
        cal_langs[spec.code] = {
            "tier": spec.tier,
            "threshold": None,
            "screening_status": "NOT_CERTIFIED",
            "screening_upper_bound": 1.0,
            "screening_delta": 0.0125,
            "screening_accepted_count": 0,
            "screening_error_count": 0,
            "conformal_quantile": None,
            "conformal_n_cal": 0,
            "conformal_sufficient": False,
            "temperature": None,
            "evidence_tag": EvidenceTag.OFFLINE_FIXTURE.value,
        }
        policies[spec.code] = LanguagePolicyContract(
            language=spec.code,
            tier=spec.tier,
            threshold=None,
            screening_status="NOT_CERTIFIED",
            screening_upper_bound=1.0,
            screening_delta=0.0125,
            screening_accepted_count=0,
            screening_error_count=0,
            conformal_quantile=None,
            conformal_n_cal=0,
            conformal_sufficient=False,
            temperature=None,
            evidence_tag=EvidenceTag.OFFLINE_FIXTURE.value,
        )

    calibration_artifact = {
        "model_id": "sarvam-prism",
        "taxonomy_id": taxonomy_id,
        "dataset_version": manifest.dataset_version,
        "calibration_version": manifest.calibration_version,
        "note": "No live held-out calibration collected yet. All 4 frozen P0 language groups start NOT_CERTIFIED.",
        "languages": cal_langs,
    }
    cal_sha = sha256_canonical(calibration_artifact)

    contract = StatisticalDecisionContract(
        contract_version="sdc-p0-v0.2-offline",
        protocol_manifest_sha256=manifest_sha,
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha,
        taxonomy_id=taxonomy_id,
        taxonomy_sha256=tax_sha,
        dataset_version=manifest.dataset_version,
        algorithm_version=manifest.algorithm_version,
        calibration_version=manifest.calibration_version,
        calibration_sha256=cal_sha,
        created_utc="2026-12-26T00:00:00+00:00",
        expires_utc=DEFAULT_EXPIRES_UTC,
        risk_target=0.05,
        conformal_alpha=0.10,
        conformal_method="aps",
        simultaneous_fwer=0.05,
        language_policies=policies,
    )

    sample_rec = _build_fixture_record(
        language="kn-IN",
        taxonomy_id=taxonomy_id,
        prompt_sha256=prompt_sha,
        utterance=SAMPLE_UTTERANCES["kn-IN"]["text"],
        is_translated=False,
    )
    sample_verdict = decide(
        sample_rec,
        contract,
        now_utc=now_utc,
        expected_taxonomy_sha256=tax_sha,
        expected_prompt_sha256=prompt_sha,
        expected_protocol_manifest_sha256=manifest_sha,
    )
    stored = (
        StoredVerdictRecord(
            record_dict=sample_rec.to_dict(),
            stored_verdict=sample_verdict.to_dict(),
            evaluated_at_utc=now_utc,
        ),
    )
    bundle = build_artifact_bundle(
        manifest=manifest,
        taxonomy=taxonomy_obj,
        prompt=prompt_spec,
        calibration_artifact=calibration_artifact,
        contract=contract,
        stored_verdicts=stored,
    )
    return bundle, contract, manifest


def load_day1_live_kannada_record(repo_root: Path | None = None) -> dict[str, Any] | None:
    """Load sanitized Day 1 live Kannada record if present locally (gitignored)."""
    root = repo_root or Path(__file__).resolve().parents[2]
    smoke_path = root / "results" / "live_day1_smoke.json"
    raw_path = root / "results" / "live_day1_raw_sanitized.json"
    if not smoke_path.is_file() or not raw_path.is_file():
        return None
    try:
        smoke = json.loads(smoke_path.read_text(encoding="utf-8"))
        raw = json.loads(raw_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {"smoke": smoke, "raw": raw}


def prepare_speech_intake(
    language_code: str,
    *,
    audio_bytes: bytes | None = None,
    filename: str | None = None,
    transcript_override: str | None = None,
) -> TranscriptResult:
    """Workflow B Step 1: produce offline Saaras v4 transcript preview before user confirmation."""
    lang_spec = resolve_language(language_code)
    ex = get_app_example(language_code)
    stt_lang = sarvam_locale_for(language_code, "saaras") if lang_spec.tier != "unsupported" else "unknown"
    raw_bytes = audio_bytes if audio_bytes else b"RIFFfixture-wav-bytes"
    fname = filename or ex.speech_filename
    transcript_text = (transcript_override or "").strip() or ex.speech_transcript
    req = TranscriptionRequest(
        audio_bytes=raw_bytes,
        filename=fname,
        language_code=stt_lang,
    )
    return parse_stt_response(
        fixture_saaras_response(transcript_text, stt_lang),
        request=req,
        latency_s=0.0,
    )


def prepare_document_intake(
    language_code: str,
    *,
    file_bytes: bytes | None = None,
    filename: str | None = None,
    include_injection: bool = False,
    custom_text: str | None = None,
) -> UntrustedDocumentExtract:
    """Workflow C Step 1: extract untrusted Document AI preview + injection scan before confirmation."""
    lang_spec = resolve_language(language_code)
    doc_lang = sarvam_locale_for(language_code, "doc_ai") if lang_spec.tier != "unsupported" else "en-IN"
    fname = filename or (
        f"ticket_injection_{language_code.replace('-', '_')}.pdf"
        if include_injection
        else f"ticket_{language_code.replace('-', '_')}.pdf"
    )
    cleaned_custom = (custom_text or "").strip()
    ex = get_app_example(language_code)
    fixture_title_line = ex.doc_body_lines[0].strip() if ex.doc_body_lines else ""
    if cleaned_custom and cleaned_custom != fixture_title_line:
        blocks = [line.strip() for line in cleaned_custom.splitlines() if line.strip()]
    else:
        blocks = get_doc_fixture_blocks(language_code, include_injection=include_injection)
    doc_sha = sha256_bytes(file_bytes) if file_bytes else sha256_bytes("\n".join(blocks).encode("utf-8"))
    raw_doc = fixture_doc_ai_results(
        filename=fname,
        language=doc_lang,
        blocks=blocks,
    )
    return parse_doc_ai_results(
        raw_doc,
        filename=fname,
        language=doc_lang,
        document_sha256=doc_sha,
    )


def get_sidechannel_translation(
    *,
    language_code: str,
    fixture_id: str | None = None,
    original_text: str = "",
) -> dict[str, Any]:
    """Return a pure, non-mutating offline Mayura fixture translation for preview only.

    Never mutates evaluation records, reason codes, or receipts, and never substitutes
    Example 1's translation for another curated fixture or unmatched custom text.
    """
    lang_spec = resolve_language(language_code)
    source_lang = (
        sarvam_locale_for(language_code, "translate")
        if lang_spec.tier != "unsupported"
        else language_code
    )
    base: dict[str, Any] = {
        "available": False,
        "translated_text": None,
        "source_language": source_lang,
        "target_language": "en-IN",
        "model": "mayura:v1",
        "is_fixture": True,
        "mutates_evaluation": False,
        "note": "",
    }
    if language_code == "en-US":
        base["note"] = "Already in English."
        return base

    matched: CuratedFixtureExample | None = None
    cleaned_text = original_text.strip()
    cleaned_fid = (fixture_id or "").strip()
    if cleaned_text:
        matched = match_curated_fixture_example(language_code, cleaned_text)
    elif cleaned_fid:
        examples = get_curated_fixture_examples(language_code)
        matched = next((ex for ex in examples if ex.fixture_id == cleaned_fid), None)

    if matched is not None and matched.english_translation:
        base["available"] = True
        base["translated_text"] = matched.english_translation
        base["note"] = (
            f"Offline Mayura fixture translation for {matched.fixture_id} "
            "(side-channel preview only; does not alter evaluation or receipt)."
        )
        return base

    base["note"] = (
        "Offline Mayura translation is unavailable for unmatched custom text "
        "(live translation API is disabled in offline mode)."
    )
    return base


def prepare_dictation_review_note(
    decision: DecisionResult,
    language_code: str,
    *,
    audio_bytes: bytes | None = None,
    filename: str | None = None,
    note_override: str | None = None,
    confirmed_by_reviewer: bool = False,
    reviewer_label_suggestion: str | None = None,
    contract_version: str | None = None,
    fixture_id: str | None = None,
) -> ReviewerDictationNote:
    """Workflow E: build Dictate-assisted reviewer note on REVIEW/ABSTAIN cases offline.

    Maps Odia strictly to `or-IN` (via `sarvam_locale_for(..., "dictate")`), Bengali to
    `bn-IN`, and English to `en-IN`. Never overrides the statistical decision or grants
    external execution authority.
    """
    if decision.outcome not in (DecisionOutcome.REVIEW, DecisionOutcome.ABSTAIN):
        raise ValueError(
            f"Reviewer dictation notes apply strictly to REVIEW or ABSTAIN decisions, "
            f"got {decision.outcome.value!r}."
        )
    lang_spec = resolve_language(language_code)
    dictate_lang = (
        sarvam_locale_for(language_code, "dictate")
        if lang_spec.tier != "unsupported"
        else "en-IN"
    )
    fx = get_dictation_fixture_example(language_code, fixture_id=fixture_id)
    note_text = (note_override or "").strip() or str(fx["note_text"])
    raw_bytes = audio_bytes if audio_bytes else b"RIFFfixture-dictate-wav-bytes"
    fname = filename or str(fx["filename"])

    mock_client = make_dictate_mock_client(
        note_text,
        dictate_lang,
        text=note_text,
        audio_duration_s=4.2,
    )
    adapter = DictateAdapter(
        api_key=_OFFLINE_MOCK_TOKEN,
        allow_live=False,
        http_client=mock_client,
    )
    req = DictateRequest(
        audio_bytes=raw_bytes,
        filename=fname,
        language_code=dictate_lang,
        duration_s=4.2,
    )
    dictation_resp: DictateResponse = adapter.dictate(req)
    return build_reviewer_dictation_note(
        dictation_resp,
        bound_decision_outcome=decision.outcome.value,
        note_text=note_text,
        confirmed_by_reviewer=confirmed_by_reviewer,
        reviewer_label_suggestion=reviewer_label_suggestion or str(fx["suggested_label"]),
        contract_version=contract_version,
    )


def _build_fixture_record(
    *,
    language: str,
    taxonomy_id: str,
    prompt_sha256: str,
    utterance: str,
    is_translated: bool,
    curated_fixture: CuratedFixtureExample | None = None,
    transcript_prov: dict[str, Any] | None = None,
    doc_prov: dict[str, Any] | None = None,
    translation_prov: dict[str, Any] | None = None,
) -> ProbabilityRecord:
    options = list(get_taxonomy_criteria(taxonomy_id).keys())
    ex = get_app_example(language)
    hint = ex.scenario_hint
    is_default_example = curated_fixture is None or curated_fixture.fixture_id.endswith("-default-01")

    if taxonomy_id == TAXONOMY_ID_SCENARIOS_18:
        day1_match = next((d for d in DEMO_EXAMPLES if d.locale == language), None)
        if day1_match is not None and not is_translated and is_default_example:
            raw_resp = OFFLINE_FIXTURE_RESPONSES[day1_match.example_id]
            validated = validate_choice_response(
                raw_resp,
                question_id=SCENARIO_QUESTION_ID,
                expected_options=options,
            )
            return validate_probability_record(
                record_id=f"fixture-{language}-{day1_match.example_id}",
                language=language,
                taxonomy_id=taxonomy_id,
                expected_options=options,
                probabilities=validated.probabilities,
                reported_winner=validated.winner,
                rescaled_confidence=validated.confidence,
                is_translated_input=is_translated,
                provenance=ResponseProvenance(
                    source_kind="offline_fixture",
                    provider="conformaindic-offline-fixture",
                    model_id="sarvam-prism",
                    request_id=f"fixture-{day1_match.example_id}",
                    timestamp_utc=DEFAULT_NOW_UTC,
                    input_tokens=validated.usage.input_tokens,
                    output_tokens=0,
                    latency_s=0.0,
                    prompt_sha256=prompt_sha256,
                    transcript_provenance=transcript_prov,
                    document_provenance=doc_prov,
                    translation_provenance=translation_prov,
                ),
            )
        if curated_fixture is not None:
            winner = curated_fixture.scenario_hint if curated_fixture.scenario_hint in options else options[0]
            runner_up = (
                curated_fixture.runner_up_scenario
                if curated_fixture.runner_up_scenario in options and curated_fixture.runner_up_scenario != winner
                else ("datetime" if winner != "datetime" else "calendar")
            )
            p_top = curated_fixture.p_top_18
            p_second = curated_fixture.p_second_18
        else:
            winner = hint if hint in options else options[0]
            runner_up = "datetime" if winner != "datetime" else "calendar"
            p_top = 0.72 if language in PRIMARY_LANGUAGE_CODES else 0.64
            p_second = 0.16
    else:
        if curated_fixture is not None:
            winner = curated_fixture.intent_hint if curated_fixture.intent_hint in options else options[0]
            runner_up = (
                curated_fixture.runner_up_intent
                if curated_fixture.runner_up_intent in options and curated_fixture.runner_up_intent != winner
                else (options[0] if winner != options[0] else options[1])
            )
            p_top = curated_fixture.p_top_60
            p_second = curated_fixture.p_second_60
        else:
            winner = ex.intent_hint if ex.intent_hint in options else options[0]
            runner_up = options[0] if winner != options[0] else options[1]
            p_top = 0.68 if language in PRIMARY_LANGUAGE_CODES else 0.58
            p_second = 0.15

    rest = [o for o in options if o not in (winner, runner_up)]
    each = max(0.0, (1.0 - p_top - p_second) / len(rest))
    probs = {o: each for o in options}
    probs[winner] = p_top
    probs[runner_up] = p_second
    total = sum(probs.values())
    probs = {k: v / total for k, v in probs.items()}
    conf = expected_rescaled_confidence(probs[winner], len(options))

    return validate_probability_record(
        record_id=f"fixture-{language}-{taxonomy_id}",
        language=language,
        taxonomy_id=taxonomy_id,
        expected_options=options,
        probabilities=probs,
        reported_winner=winner,
        rescaled_confidence=conf,
        is_translated_input=is_translated,
        provenance=ResponseProvenance(
            source_kind="offline_fixture",
            provider="conformaindic-offline-fixture",
            model_id="sarvam-prism",
            request_id=f"fixture-req-{language}",
            timestamp_utc=DEFAULT_NOW_UTC,
            input_tokens=420 if taxonomy_id == TAXONOMY_ID_SCENARIOS_18 else 980,
            output_tokens=0,
            latency_s=0.0,
            prompt_sha256=prompt_sha256,
            transcript_provenance=transcript_prov,
            document_provenance=doc_prov,
            translation_provenance=translation_prov,
        ),
        extra_metadata={"utterance_preview": utterance[:160]},
    )


@dataclass(frozen=True)
class WorkbenchResult:
    mode_label: str
    input_pathway: str
    language_code: str
    language_name: str
    native_name: str
    language_tier: str
    in_massive_1_1: bool
    taxonomy_id: str
    effective_text: str
    record: ProbabilityRecord
    decision: DecisionResult
    contract: StatisticalDecisionContract
    entropy_nats: float
    normalized_entropy: float
    top_two_margin: float
    lac_preview_set: tuple[str, ...]
    aps_preview_set: tuple[str, ...]
    localized_ui: dict[str, str]
    plain_explanations: tuple[str, ...]
    transcript: TranscriptResult | None = None
    document: UntrustedDocumentExtract | None = None
    translation: TranslationResult | None = None
    advisory_explanation: AdvisoryExplanation | None = None
    speech: SpeechSynthesisResult | None = None
    reviewer_dictation_note: ReviewerDictationNote | None = None
    notes: tuple[str, ...] = ()
    fixture_match_status: str = "MATCHED_CURATED_FIXTURE"
    fixture_id: str | None = None
    fixture_label: str | None = None
    native_text: str | None = None


def run_workbench(
    *,
    input_pathway: Literal[
        "text",
        "voice_fixture",
        "document_fixture",
        "document_injection_fixture",
    ] = "text",
    language_code: str = "kn-IN",
    text_input: str = "",
    taxonomy_id: str = TAXONOMY_ID_SCENARIOS_18,
    use_cached_day1_live: bool = False,
    enable_translate: bool = False,
    enable_105b_explanation: bool = True,
    enable_bulbul_audio: bool = False,
    speech_confirmed: bool = True,
    document_confirmed: bool = True,
    uploaded_audio_bytes: bytes | None = None,
    uploaded_audio_filename: str | None = None,
    uploaded_doc_bytes: bytes | None = None,
    uploaded_doc_filename: str | None = None,
    reviewer_dictation_enabled: bool = False,
    reviewer_dictation_confirmed: bool = False,
    reviewer_note_override: str | None = None,
    fixture_id: str | None = None,
    now_utc: str = DEFAULT_NOW_UTC,
) -> WorkbenchResult:
    """Execute one complete offline workbench pass across Workflows A–E."""
    lang_spec = resolve_language(language_code)
    bundle, contract, manifest = build_default_artifact_bundle(
        taxonomy_id=taxonomy_id, now_utc=now_utc
    )
    notes: list[str] = []

    pair = get_translation_pair(language_code)
    requested_fx: CuratedFixtureExample | None = None
    if fixture_id:
        requested_fx = next(
            (fx for fx in get_curated_fixture_examples(language_code) if fx.fixture_id == fixture_id),
            None,
        )
    base_text = text_input.strip() or (
        requested_fx.utterance if requested_fx is not None else pair["source_text"]
    )

    transcript_res: TranscriptResult | None = None
    doc_res: UntrustedDocumentExtract | None = None
    translation_res: TranslationResult | None = None
    effective_text = base_text

    if input_pathway == "voice_fixture":
        if not speech_confirmed:
            raise UserConfirmationRequiredError(
                "Speech transcript must be explicitly confirmed by the user before routing to Prism/decide()."
            )
        transcript_res = prepare_speech_intake(
            language_code,
            audio_bytes=uploaded_audio_bytes,
            filename=uploaded_audio_filename,
            transcript_override=text_input.strip() or None,
        )
        effective_text = transcript_res.transcript
        notes.append("Saaras v4 STT ran in OFFLINE FIXTURE mode (user-confirmed transcript).")
    elif input_pathway in ("document_fixture", "document_injection_fixture"):
        if not document_confirmed:
            raise UserConfirmationRequiredError(
                "Document extract must be explicitly confirmed by the user before routing to Prism/decide()."
            )
        doc_res = prepare_document_intake(
            language_code,
            file_bytes=uploaded_doc_bytes,
            filename=uploaded_doc_filename,
            include_injection=(input_pathway == "document_injection_fixture"),
            custom_text=text_input.strip() or None,
        )
        effective_text = doc_res.sanitized_text
        if doc_res.injection_flags:
            notes.append(
                f"Document AI security scanner flagged embedded instructions: {list(doc_res.injection_flags)}. "
                "Treated strictly as inert data (DISABLED_DATA_ONLY)."
            )
        else:
            notes.append(
                "Document AI Parse ran in OFFLINE FIXTURE mode (user-confirmed untrusted extract)."
            )

    is_translated = False
    pre_translate_text = effective_text
    if enable_translate and lang_spec.tier != "unsupported":
        src_code = sarvam_locale_for(language_code, "translate")
        if src_code != "en-IN":
            pre_matched = match_curated_fixture_example(language_code, pre_translate_text)
            if pre_matched is None and requested_fx is not None and not text_input.strip():
                pre_matched = requested_fx
            if pre_matched is not None and pre_matched.english_translation:
                t_req = TranslationRequest(
                    text=effective_text[:950],
                    source_language_code=src_code,
                    target_language_code="en-IN",
                    model="mayura:v1",
                )
                translation_res = parse_translate_response(
                    fixture_translate_response(pre_matched.english_translation, src_code),
                    request=t_req,
                    latency_s=0.0,
                )
                effective_text = translation_res.translated_text
                is_translated = True
                notes.append(
                    f"Mayura Translate ran in isolated TRANSLATED_ROBUSTNESS_PATH for {pre_matched.fixture_id}; "
                    "native ACCEPT blocked."
                )
            else:
                notes.append(
                    "Offline Mayura fixture cannot translate arbitrary custom text; "
                    "original native text preserved without substituting another fixture's translation."
                )
        else:
            notes.append(
                "Input is already en-IN; translation skipped (native-language path preserved)."
            )

    def _resolve_offline_fixture_selection() -> tuple[CuratedFixtureExample, str, str, str]:
        if is_translated and translation_res is not None:
            matched = match_curated_fixture_example(language_code, pre_translate_text)
        else:
            matched = match_curated_fixture_example(language_code, effective_text)
        if matched is None and input_pathway in ("document_fixture", "document_injection_fixture") and text_input.strip() == "":
            matched = get_curated_fixture_examples(language_code)[0]
        if matched is not None:
            return matched, "MATCHED_CURATED_FIXTURE", matched.fixture_id, matched.label
        default_fx = get_curated_fixture_examples(language_code)[0]
        notes.append(
            "Public Fixture-Only Demo: custom text was NOT scored by Sarvam Prism "
            "(live inference disabled). Probabilities shown belong to the default "
            "curated fixture, not an independent evaluation of your input."
        )
        return default_fx, "UNMATCHED_CUSTOM_TEXT_FALLBACK", default_fx.fixture_id, default_fx.label

    mode_label = "OFFLINE_FIXTURE_MODE"
    fixture_match_status = "MATCHED_CURATED_FIXTURE"
    fixture_id: str | None = None
    fixture_label: str | None = None
    record: ProbabilityRecord
    if (
        use_cached_day1_live
        and language_code == "kn-IN"
        and taxonomy_id == TAXONOMY_ID_SCENARIOS_18
        and not is_translated
    ):
        cached = load_day1_live_kannada_record()
        if cached is not None:
            raw_body = cached["raw"]["body"]
            validated = validate_choice_response(
                raw_body,
                question_id=SCENARIO_QUESTION_ID,
                expected_options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
            )
            record = validate_probability_record(
                record_id="day1-live-demo-kn-01",
                language="kn-IN",
                taxonomy_id=TAXONOMY_ID_SCENARIOS_18,
                expected_options=list(MASSIVE_18_SCENARIO_CRITERIA.keys()),
                probabilities=validated.probabilities,
                reported_winner=validated.winner,
                rescaled_confidence=validated.confidence,
                provenance=ResponseProvenance(
                    source_kind="cached_live",
                    provider="sarvam-ai",
                    model_id=validated.model,
                    request_id=cached["raw"].get("request_id_header"),
                    timestamp_utc=cached["raw"].get("utc_timestamp"),
                    input_tokens=validated.usage.input_tokens,
                    output_tokens=validated.usage.output_tokens,
                    latency_s=float(cached["raw"].get("latency_s", 0.0)),
                    prompt_sha256=manifest.prompt_sha256,
                ),
            )
            mode_label = "CACHED_DAY1_LIVE_KANNADA_SINGLE_CALL"
            fixture_match_status = "CACHED_DAY1_LIVE"
            fixture_id = "day1-live-demo-kn-01"
            fixture_label = "Cached Day 1 live Kannada (18-scenario, n=1)"
            notes.append(
                "Loaded sanitized Day 1 live Kannada Prism output (n=1 qualitative check; NOT benchmark certified)."
            )
        else:
            selected_fx, fixture_match_status, fixture_id, fixture_label = _resolve_offline_fixture_selection()
            record = _build_fixture_record(
                language=language_code,
                taxonomy_id=taxonomy_id,
                prompt_sha256=manifest.prompt_sha256,
                utterance=effective_text,
                is_translated=is_translated,
                curated_fixture=selected_fx,
                transcript_prov=transcript_res.to_provenance() if transcript_res else None,
                doc_prov=doc_res.to_provenance() if doc_res else None,
                translation_prov=translation_res.to_provenance() if translation_res else None,
            )
            notes.append("Local Day 1 live cache file not found; fell back cleanly to offline fixture.")
    else:
        selected_fx, fixture_match_status, fixture_id, fixture_label = _resolve_offline_fixture_selection()
        record = _build_fixture_record(
            language=language_code,
            taxonomy_id=taxonomy_id,
            prompt_sha256=manifest.prompt_sha256,
            utterance=effective_text,
            is_translated=is_translated,
            curated_fixture=selected_fx,
            transcript_prov=transcript_res.to_provenance() if transcript_res else None,
            doc_prov=doc_res.to_provenance() if doc_res else None,
            translation_prov=translation_res.to_provenance() if translation_res else None,
        )

    decision = decide(
        record,
        contract,
        now_utc=now_utc,
        expected_taxonomy_sha256=manifest.taxonomy_sha256,
        expected_prompt_sha256=manifest.prompt_sha256,
        expected_protocol_manifest_sha256=sha256_canonical(manifest.to_dict()),
    )

    h_nats = predictive_entropy(record.probabilities)
    h_norm = normalized_entropy(record.probabilities)
    margin = top_two_margin(record.probabilities)

    # Illustrative uncertified preview sets (never passed off as calibrated quantiles).
    aps_preview = construct_prediction_set_from_quantile(record.probabilities, 0.90, method="aps")
    lac_preview = construct_prediction_set_from_quantile(record.probabilities, 0.35, method="lac")

    advisory: AdvisoryExplanation | None = None
    if enable_105b_explanation:
        exp_lang = sarvam_locale_for(language_code, "sarvam_105b") if lang_spec.tier != "unsupported" else "en-IN"
        exp_req = ExplanationRequest(
            utterance_excerpt=effective_text[:400],
            language_code=exp_lang,
            decision=decision,
            contract=contract,
        )
        advisory = parse_chat_explanation_response(
            fixture_sarvam_105b_response(
                contract_version=contract.contract_version,
                outcome=decision.outcome.value,
                recommended_label=decision.recommended_label,
                top_probability=decision.top_probability,
                reason_codes=decision.reason_codes,
                language_code=exp_req.language_code,
            ),
            expected_model="sarvam-105b",
            request=exp_req,
            latency_s=0.0,
            source_kind="offline_fixture",
        )
        notes.append(
            "Sarvam 105B explanation ran in OFFLINE FIXTURE mode; strictly advisory and cannot override the statistical verdict."
        )

    speech: SpeechSynthesisResult | None = None
    if enable_bulbul_audio:
        tts_lang = sarvam_locale_for(language_code, "bulbul") if lang_spec.tier != "unsupported" else "en-IN"
        script = (
            ApprovedSpeechScript.from_advisory_explanation(advisory, language_code=tts_lang)
            if advisory is not None
            else ApprovedSpeechScript.from_decision_result(decision, language_code=tts_lang)
        )
        speech = parse_tts_response(
            fixture_bulbul_response(),
            script=script,
            model="bulbul:v4-flash",
            speaker="shubh_enhi_ads",
            codec="wav",
            latency_s=0.0,
            evidence_source_kind="offline_fixture",
        )

    reviewer_note: ReviewerDictationNote | None = None
    if reviewer_dictation_enabled and decision.outcome in (
        DecisionOutcome.REVIEW,
        DecisionOutcome.ABSTAIN,
    ):
        reviewer_note = prepare_dictation_review_note(
            decision,
            language_code,
            note_override=reviewer_note_override,
            confirmed_by_reviewer=reviewer_dictation_confirmed,
            contract_version=contract.contract_version,
            fixture_id=fixture_id,
        )
        notes.append(
            f"Dictate reviewer note prepared offline ({reviewer_note.dictation.language_code}); "
            "cannot override statistical verdict or authorize external actions."
        )

    notes.append(
        "NON-CERTIFYING DEMONSTRATION: Routing-only output; does NOT authorize external actions."
    )

    return WorkbenchResult(
        mode_label=mode_label,
        input_pathway=input_pathway,
        language_code=language_code,
        language_name=lang_spec.name,
        native_name=lang_spec.native_name,
        language_tier=lang_spec.tier,
        in_massive_1_1=lang_spec.in_massive_1_1,
        taxonomy_id=taxonomy_id,
        effective_text=effective_text,
        record=record,
        decision=decision,
        contract=contract,
        entropy_nats=h_nats,
        normalized_entropy=h_norm,
        top_two_margin=margin,
        lac_preview_set=lac_preview,
        aps_preview_set=aps_preview,
        localized_ui=get_localized_ui_strings(language_code),
        plain_explanations=tuple(explain_decision_plain_language(decision, language_code)),
        transcript=transcript_res,
        document=doc_res,
        translation=translation_res,
        advisory_explanation=advisory,
        speech=speech,
        reviewer_dictation_note=reviewer_note,
        notes=tuple(notes),
        fixture_match_status=fixture_match_status,
        fixture_id=fixture_id,
        fixture_label=fixture_label,
        native_text=pre_translate_text,
    )


def run_tamper_verification_scenarios() -> list[dict[str, Any]]:
    """Run clean + 6 tamper scenarios through the independent A2 verifier."""
    base_bundle, _contract, _manifest = build_default_artifact_bundle()

    def _clone(b: ArtifactBundle) -> ArtifactBundle:
        return ArtifactBundle(
            manifest=copy.deepcopy(b.manifest),
            taxonomy=copy.deepcopy(b.taxonomy),
            prompt=copy.deepcopy(b.prompt),
            calibration_artifact=copy.deepcopy(b.calibration_artifact),
            contract=copy.deepcopy(b.contract),
            artifact_hashes=copy.deepcopy(b.artifact_hashes),
            stored_verdicts=copy.deepcopy(b.stored_verdicts),
        )

    scenarios: list[tuple[str, ArtifactBundle, str]] = [
        ("Clean Unmodified Bundle", _clone(base_bundle), DEFAULT_NOW_UTC),
    ]

    b1 = _clone(base_bundle)
    b1.calibration_artifact["note"] = "silently altered note"
    scenarios.append(("Tamper 1: Modified Calibration Artifact", b1, DEFAULT_NOW_UTC))

    b2 = _clone(base_bundle)
    first_tax_key = next(iter(b2.taxonomy["criteria"].keys()))
    b2.taxonomy["criteria"][first_tax_key] = "Altered label definition"
    scenarios.append(("Tamper 2: Changed Taxonomy Definition", b2, DEFAULT_NOW_UTC))

    b3 = _clone(base_bundle)
    b3.contract["language_policies"]["kn-IN"]["threshold"] = 0.50
    scenarios.append(("Tamper 3: Changed Policy Threshold", b3, DEFAULT_NOW_UTC))

    b4 = _clone(base_bundle)
    sv = b4.stored_verdicts[0]
    flipped = copy.deepcopy(sv.stored_verdict)
    flipped["outcome"] = "ACCEPT"
    flipped["is_certified_accept"] = True
    b4 = ArtifactBundle(
        manifest=b4.manifest,
        taxonomy=b4.taxonomy,
        prompt=b4.prompt,
        calibration_artifact=b4.calibration_artifact,
        contract=b4.contract,
        artifact_hashes=b4.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(sv.record_dict, flipped, sv.evaluated_at_utc),),
    )
    scenarios.append(("Tamper 4: Flipped Stored Verdict (REVIEW -> ACCEPT)", b4, DEFAULT_NOW_UTC))

    b5 = _clone(base_bundle)
    scenarios.append(
        ("Tamper 5: Stale Calibration (Post-Expiry Timestamp)", b5, "2027-01-15T00:00:00+00:00")
    )

    b6 = _clone(base_bundle)
    sv6 = b6.stored_verdicts[0]
    no_prov = copy.deepcopy(sv6.record_dict)
    no_prov["provenance"] = {}
    b6 = ArtifactBundle(
        manifest=b6.manifest,
        taxonomy=b6.taxonomy,
        prompt=b6.prompt,
        calibration_artifact=b6.calibration_artifact,
        contract=b6.contract,
        artifact_hashes=b6.artifact_hashes,
        stored_verdicts=(StoredVerdictRecord(no_prov, sv6.stored_verdict, sv6.evaluated_at_utc),),
    )
    scenarios.append(("Tamper 6: Missing Record Provenance", b6, DEFAULT_NOW_UTC))

    outputs: list[dict[str, Any]] = []
    for label, bundle, eval_ts in scenarios:
        rep: VerificationReport = verify_artifact_bundle(bundle, now_utc=eval_ts)
        outputs.append(
            {
                "scenario": label,
                "passed": rep.passed,
                "integrity_status": rep.integrity_status,
                "integrity_message": rep.integrity_message,
                "codes": list(rep.summary_codes),
                "verdicts_matched": f"{rep.verdicts_matched}/{rep.verdicts_checked}",
                "issues": [i.message for i in rep.issues],
            }
        )
    return outputs


def run_synthetic_evaluation_dashboard() -> dict[str, Any]:
    """Run all scientific baselines on deterministic SYNTHETIC data (never live benchmarks)."""
    ds = generate_synthetic_multilingual_dataset(
        seed=20261226,
        n_cal_a_per_lang=180,
        n_cal_b_per_lang=180,
        n_test_per_lang=220,
    )
    tag = EvidenceTag.SYNTHETIC

    top1 = UnconditionalTop1Baseline().evaluate(ds.test, evidence_tag=tag)
    g90 = GlobalThresholdBaseline(fixed_threshold=0.90).fit_and_evaluate(ds.test, evidence_tag=tag)
    lang_a = LanguageThresholdBaseline().fit_and_evaluate(
        ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag, min_accepted=50
    )
    ts_b = TemperatureScaledThresholdBaseline().fit_and_evaluate(
        ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag, min_accepted=50
    )
    raw_aps = RawMondrianConformalBaseline(alpha=0.10, method="aps").fit_and_evaluate(
        ds.cal_a + ds.cal_b, ds.test, evidence_tag=tag
    )
    raw_lac = RawMondrianConformalBaseline(alpha=0.10, method="lac").fit_and_evaluate(
        ds.cal_a + ds.cal_b, ds.test, evidence_tag=tag
    )
    cts_lac = TemperatureScaledMondrianConformalBaseline(alpha=0.10, method="lac").fit_and_evaluate(
        ds.cal_a, ds.cal_b, ds.test, evidence_tag=tag
    )
    sim_screen = screen_multilingual_simultaneous(ds.cal_a, ds.cal_b, min_accepted=50)

    baseline_rows = [
        run.overall.to_dict()
        for run in (top1, g90, lang_a, ts_b, raw_aps, raw_lac, cts_lac)
    ]
    ts_rows = [res.to_dict() for res in (ts_b.temperature_results or {}).values()]
    screening_rows = [res.to_dict() for res in sim_screen.simultaneous_results.values()]

    curves: dict[str, list[dict[str, float | int]]] = {}
    for lang in PRIMARY_LANGUAGE_CODES:
        lr = [r for r in ds.test if r.language == lang]
        c = compute_risk_coverage_curve(lr)
        step = max(1, len(c.points) // 45)
        sampled = c.points[::step]
        if c.points[-1] != sampled[-1]:
            sampled = sampled + (c.points[-1],)
        curves[lang] = [
            {"language": lang, "coverage": p.coverage, "selective_risk": p.selective_risk}
            for p in sampled
        ]

    power_rows = [
        exact_screening_power(m, r, delta=0.0125)
        for m in (100, 150, 200, 250, 300, 400, 500)
        for r in (0.01, 0.02, 0.03)
    ]

    # Frozen P0 claim-bar check (always claim_supported=False on SYNTHETIC data!).
    indic_langs = ("kn-IN", "ta-IN", "hi-IN")
    eval_by_lang = {l: [r for r in ds.test if r.language == l] for l in indic_langs}
    acc_a_by_lang = {
        l: [
            (
                lang_a.thresholds.get(l) is not None
                and r.top_probability >= float(lang_a.thresholds[l])  # type: ignore[arg-type]
            )
            for r in eval_by_lang[l]
        ]
        for l in indic_langs
    }
    acc_90_by_lang = {
        l: [r.top_probability >= 0.90 for r in eval_by_lang[l]]
        for l in indic_langs
    }
    p0_claim_report = evaluate_p0_claim_bar(
        eval_by_lang,
        acc_a_by_lang,
        acc_90_by_lang,
        evidence_tag=tag,
        n_resamples=500,
    )

    kn_raw = eval_by_lang["kn-IN"]
    kn_temp = (ts_b.temperature_results or {})["kn-IN"].temperature
    kn_scaled = [apply_temperature_scaling(r, kn_temp)[0] for r in kn_raw]
    kn_acc_a = acc_a_by_lang["kn-IN"]
    kn_tau_b = ts_b.thresholds.get("kn-IN")
    kn_acc_b = [(kn_tau_b is not None and r.top_probability >= float(kn_tau_b)) for r in kn_scaled]
    monotonicity_kn = check_monotonicity_b_vs_a(
        kn_raw, kn_scaled, method_a_accepted=kn_acc_a, method_b_accepted=kn_acc_b
    )

    not_measured_live_metrics = [
        {"metric": "Held-out 60-intent top-1 accuracy (4 primary langs)", "status": "NOT MEASURED", "notes": "Awaiting approved live bulk scoring"},
        {"metric": "Held-out cal-B Clopper-Pearson selective risk (<=5%)", "status": "NOT MEASURED", "notes": "0/4 primary languages screen-certified"},
        {"metric": "Held-out test Wilson 95% UB (<=7.5%)", "status": "NOT MEASURED", "notes": "Awaiting approved live bulk scoring"},
        {"metric": "Coverage recovery vs fixed 0.90 (>=10pp in >=2 Indic langs)", "status": "NOT MEASURED", "notes": "Synthetic simulation does NOT count"},
        {"metric": "Mondrian conformal empirical set coverage (APS alpha=0.10)", "status": "NOT MEASURED", "notes": "Awaiting live held-out calibration"},
        {"metric": "Exploratory 7-Indic empirical accuracy/risk", "status": "NOT MEASURED", "notes": "Outside frozen P0; 4 langs absent from MASSIVE 1.1"},
        {"metric": "Live latency/cost across products 2-7 (105B/Saaras/Bulbul/Translate/DocAI/Dictate)", "status": "NOT MEASURED", "notes": "0 live calls executed"},
    ]

    return {
        "disclaimer": SYNTHETIC_DISCLAIMER,
        "evidence_tag": tag.value,
        "baseline_rows": baseline_rows,
        "ts_rows": ts_rows,
        "screening_rows": screening_rows,
        "p0_claim_report": p0_claim_report.to_dict(),
        "monotonicity_audit_kn": monotonicity_kn.to_dict(),
        "risk_coverage_curves": curves,
        "power_rows": power_rows,
        "not_measured_live_metrics": not_measured_live_metrics,
        "primary_benchmark_languages": list(PRIMARY_LANGUAGE_CODES),
        "exploratory_languages": list(EXPLORATORY_LANGUAGE_CODES),
        "language_matrix": language_capability_matrix_rows(),
        "n_cal_a": len(ds.cal_a),
        "n_cal_b": len(ds.cal_b),
        "n_test": len(ds.test),
        "n_intents_available": len(MASSIVE_60_INTENTS),
        "products": [p.to_dict() for p in PRODUCT_REGISTRY],
    }


def build_default_manifest_receipt() -> dict[str, Any]:
    """Build a Minimal A2 canonical receipt for the default frozen P0 calibration artifact."""
    bundle, _contract, manifest = build_default_artifact_bundle()
    receipt = build_canonical_receipt(
        receipt_id="rcpt-p0-cal-artifact-v0",
        artifact_kind="calibration_artifact",
        protocol_manifest=manifest,
        payload=bundle.calibration_artifact,
        created_utc=DEFAULT_NOW_UTC,
        source_kind="offline_fixture",
        metadata={
            "note": "Unsigned canonical SHA-256 receipt; uncalibrated offline P0 placeholder.",
            "execution_authorization": "ROUTING_ONLY_NO_EXTERNAL_EXECUTION_AUTHORIZATION",
            "can_execute_external_action": False,
            "trust_model": "UNSIGNED_INTERNAL_CONSISTENCY_ONLY_NOT_ORIGIN_AUTHENTICATED",
            "certification_status": "NON_CERTIFYING_OFFLINE_DEMONSTRATION",
        },
    )
    return receipt.to_dict()
