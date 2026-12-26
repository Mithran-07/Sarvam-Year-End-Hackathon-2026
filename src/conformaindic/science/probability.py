"""Model-agnostic validated probability records and response provenance (A1 foundation)."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Literal, Mapping, Sequence

from conformaindic.validation import (
    MAX_CHOICE_OPTIONS,
    MIN_CHOICE_OPTIONS,
    PrismValidationError,
    ValidatedChoiceDecision,
    validate_choice_response,
)

SourceKind = Literal["live_api", "cached_live", "held_out_eval", "offline_fixture", "synthetic"]
VALID_SOURCE_KINDS: frozenset[str] = frozenset(
    {"live_api", "cached_live", "held_out_eval", "offline_fixture", "synthetic"}
)
DEFAULT_SUM_TOLERANCE = 1e-3
DEFAULT_TIE_TOLERANCE = 1e-9
DEFAULT_CONFIDENCE_TOLERANCE = 1e-2


class ProbabilityValidationError(ValueError):
    """Raised when a probability vector or provenance record fails strict validation."""


def _is_finite_real(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def expected_rescaled_confidence(top_probability: float, num_options: int) -> float:
    """Compute Sarvam-style rescaled decisiveness `(p_top - 1/K) / (1 - 1/K)` clamped to [0, 1]."""
    if num_options < 2:
        raise ProbabilityValidationError(f"num_options must be >= 2; got {num_options}.")
    raw = (top_probability - (1.0 / num_options)) / (1.0 - (1.0 / num_options))
    return min(1.0, max(0.0, raw))


def _canonical_id_hash(values: Sequence[str]) -> str:
    payload = json.dumps(sorted(values), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class ResponseProvenance:
    """Immutable provenance attached to every validated probability record."""

    source_kind: SourceKind
    provider: str
    model_id: str
    request_id: str | None = None
    timestamp_utc: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_s: float | None = None
    raw_response_sha256: str | None = None
    prompt_sha256: str | None = None
    transcript_provenance: dict[str, Any] | None = None
    document_provenance: dict[str, Any] | None = None
    translation_provenance: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.source_kind not in VALID_SOURCE_KINDS:
            raise ProbabilityValidationError(
                f"Invalid source_kind {self.source_kind!r}; expected one of {sorted(VALID_SOURCE_KINDS)}."
            )
        if not isinstance(self.provider, str) or not self.provider.strip():
            raise ProbabilityValidationError("provenance.provider must be a non-empty string.")
        if not isinstance(self.model_id, str) or not self.model_id.strip():
            raise ProbabilityValidationError("provenance.model_id must be a non-empty string.")
        if self.input_tokens is not None and (not _is_strict_int(self.input_tokens) or self.input_tokens < 0):
            raise ProbabilityValidationError("provenance.input_tokens must be a non-negative int.")
        if self.output_tokens is not None and (not _is_strict_int(self.output_tokens) or self.output_tokens < 0):
            raise ProbabilityValidationError("provenance.output_tokens must be a non-negative int.")
        if self.latency_s is not None and (not _is_finite_real(self.latency_s) or float(self.latency_s) < 0.0):
            raise ProbabilityValidationError("provenance.latency_s must be a non-negative finite number.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_kind": self.source_kind,
            "provider": self.provider,
            "model_id": self.model_id,
            "request_id": self.request_id,
            "timestamp_utc": self.timestamp_utc,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "latency_s": self.latency_s,
            "raw_response_sha256": self.raw_response_sha256,
            "prompt_sha256": self.prompt_sha256,
            "transcript_provenance": self.transcript_provenance,
            "document_provenance": self.document_provenance,
            "translation_provenance": self.translation_provenance,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ResponseProvenance:
        if not isinstance(data, Mapping):
            raise ProbabilityValidationError("provenance must be a mapping.")
        return cls(
            source_kind=data["source_kind"],
            provider=data["provider"],
            model_id=data["model_id"],
            request_id=data.get("request_id"),
            timestamp_utc=data.get("timestamp_utc"),
            input_tokens=data.get("input_tokens"),
            output_tokens=data.get("output_tokens"),
            latency_s=data.get("latency_s"),
            raw_response_sha256=data.get("raw_response_sha256"),
            prompt_sha256=data.get("prompt_sha256"),
            transcript_provenance=data.get("transcript_provenance"),
            document_provenance=data.get("document_provenance"),
            translation_provenance=data.get("translation_provenance"),
        )


@dataclass(frozen=True)
class ProbabilityRecord:
    """Strictly validated, immutable probability record separating raw p_top from confidence."""

    record_id: str
    language: str
    taxonomy_id: str
    expected_options: tuple[str, ...]
    probabilities: Mapping[str, float]
    raw_probability_sum: float
    sum_residual: float
    top_label: str
    top_probability: float
    rescaled_confidence: float | None
    expected_rescaled_confidence: float
    confidence_discrepancy: float | None
    provenance: ResponseProvenance
    gold_label: str | None = None
    partition: str | None = None
    is_translated_input: bool = False
    calibration_applied: dict[str, Any] | None = None
    extra_metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.record_id, str) or not self.record_id.strip():
            raise ProbabilityValidationError("record_id must be a non-empty string.")
        if not isinstance(self.language, str) or not self.language.strip():
            raise ProbabilityValidationError("language must be a non-empty string.")
        if not isinstance(self.taxonomy_id, str) or not self.taxonomy_id.strip():
            raise ProbabilityValidationError("taxonomy_id must be a non-empty string.")
        if not isinstance(self.provenance, ResponseProvenance):
            raise ProbabilityValidationError("provenance must be a ResponseProvenance instance.")
        if not isinstance(self.probabilities, MappingProxyType):
            object.__setattr__(self, "probabilities", MappingProxyType(dict(self.probabilities)))
        if not isinstance(self.extra_metadata, MappingProxyType):
            object.__setattr__(self, "extra_metadata", MappingProxyType(dict(self.extra_metadata)))
        if self.taxonomy_id == "massive-1.1-intents-60":
            validate_p0_record(self)
        if self.gold_label is not None and self.gold_label not in self.expected_options:
            raise ProbabilityValidationError(
                f"gold_label {self.gold_label!r} is not in expected_options."
            )

    @property
    def is_correct(self) -> bool | None:
        if self.gold_label is None:
            return None
        return self.top_label == self.gold_label

    @property
    def num_options(self) -> int:
        return len(self.expected_options)

    def ranked_options(self) -> list[tuple[str, float]]:
        """Return `(option, probability)` sorted deterministically by `(-prob, option)`."""
        return sorted(self.probabilities.items(), key=lambda kv: (-kv[1], kv[0]))

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "language": self.language,
            "taxonomy_id": self.taxonomy_id,
            "expected_options": list(self.expected_options),
            "probabilities": {k: float(self.probabilities[k]) for k in self.expected_options},
            "raw_probability_sum": self.raw_probability_sum,
            "sum_residual": self.sum_residual,
            "top_label": self.top_label,
            "top_probability": self.top_probability,
            "rescaled_confidence": self.rescaled_confidence,
            "expected_rescaled_confidence": self.expected_rescaled_confidence,
            "confidence_discrepancy": self.confidence_discrepancy,
            "provenance": self.provenance.to_dict(),
            "gold_label": self.gold_label,
            "partition": self.partition,
            "is_translated_input": self.is_translated_input,
            "calibration_applied": self.calibration_applied,
            "extra_metadata": dict(self.extra_metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProbabilityRecord:
        if not isinstance(data, Mapping):
            raise ProbabilityValidationError("ProbabilityRecord payload must be a mapping.")
        try:
            provenance = ResponseProvenance.from_dict(data["provenance"])
            record = validate_probability_record(
                record_id=data["record_id"],
                language=data["language"],
                taxonomy_id=data["taxonomy_id"],
                expected_options=data["expected_options"],
                probabilities=data["probabilities"],
                provenance=provenance,
                reported_winner=data.get("top_label"),
                rescaled_confidence=data.get("rescaled_confidence"),
                gold_label=data.get("gold_label"),
                partition=data.get("partition"),
                is_translated_input=bool(data.get("is_translated_input", False)),
                calibration_applied=data.get("calibration_applied"),
                extra_metadata=data.get("extra_metadata") or {},
            )
        except KeyError as exc:
            raise ProbabilityValidationError(f"Missing required ProbabilityRecord field: {exc}") from None
        if record.taxonomy_id == "massive-1.1-intents-60":
            for name in ("top_label", "top_probability"):
                if name in data and data[name] != getattr(record, name):
                    raise ProbabilityValidationError(f"Inconsistent serialized {name}")
            if ("raw_probability_sum" in data) != ("sum_residual" in data):
                raise ProbabilityValidationError("Incomplete normalization metadata")
            if "raw_probability_sum" in data and "sum_residual" in data:
                record = replace(record, raw_probability_sum=data["raw_probability_sum"],
                                 sum_residual=data["sum_residual"])
        return record


def validate_p0_record(record: ProbabilityRecord) -> None:
    """Recheck direct and deserialized P0 records at scientific boundaries."""
    from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_criteria

    labels = get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60)
    if (record.taxonomy_id != TAXONOMY_ID_INTENTS_60 or len(record.expected_options) != 60
            or set(record.expected_options) != labels.keys() or record.probabilities.keys() != labels.keys()):
        raise ProbabilityValidationError("Expected canonical 60-intent taxonomy")
    values = record.probabilities
    if (any(not _is_finite_real(v) or not 0 <= v <= 1 for v in values.values())
            or abs(math.fsum(values.values()) - 1.0) > 1e-12
            or not _is_finite_real(record.raw_probability_sum)
            or abs(record.raw_probability_sum - 1.0) > DEFAULT_SUM_TOLERANCE
            or not _is_finite_real(record.sum_residual)
            or record.sum_residual != abs(record.raw_probability_sum - 1.0)):
        raise ProbabilityValidationError("Invalid P0 probabilities or normalization")
    winner = min(values, key=lambda label: (-values[label], label))
    if (record.top_label != winner or not _is_finite_real(record.top_probability)
            or record.top_probability != values[winner]):
        raise ProbabilityValidationError("Inconsistent P0 winner or top probability")


def validate_probability_record(
    *,
    record_id: str,
    language: str,
    taxonomy_id: str,
    expected_options: Sequence[str],
    probabilities: Mapping[str, Any],
    provenance: ResponseProvenance,
    reported_winner: str | None = None,
    rescaled_confidence: float | None = None,
    gold_label: str | None = None,
    partition: str | None = None,
    is_translated_input: bool = False,
    calibration_applied: dict[str, Any] | None = None,
    extra_metadata: Mapping[str, Any] | None = None,
    sum_tolerance: float = DEFAULT_SUM_TOLERANCE,
    tie_tolerance: float = DEFAULT_TIE_TOLERANCE,
    confidence_tolerance: float = DEFAULT_CONFIDENCE_TOLERANCE,
) -> ProbabilityRecord:
    """Validate and normalize a probability vector into an immutable `ProbabilityRecord`."""
    if not isinstance(record_id, str) or not record_id.strip():
        raise ProbabilityValidationError("record_id must be a non-empty string.")
    if not isinstance(language, str) or not language.strip():
        raise ProbabilityValidationError("language must be a non-empty string.")
    if not isinstance(taxonomy_id, str) or not taxonomy_id.strip():
        raise ProbabilityValidationError("taxonomy_id must be a non-empty string.")
    if not isinstance(provenance, ResponseProvenance):
        raise ProbabilityValidationError("provenance must be a ResponseProvenance instance.")
    if not _is_finite_real(sum_tolerance) or float(sum_tolerance) < 0.0:
        raise ProbabilityValidationError("sum_tolerance must be a non-negative finite number.")

    if taxonomy_id == "massive-1.1-intents-60" and (
        sum_tolerance != DEFAULT_SUM_TOLERANCE or tie_tolerance != DEFAULT_TIE_TOLERANCE
        or confidence_tolerance != DEFAULT_CONFIDENCE_TOLERANCE
    ):
        raise ProbabilityValidationError("P0 tolerances are frozen")
    option_tuple = tuple(expected_options)
    if not (MIN_CHOICE_OPTIONS <= len(option_tuple) <= MAX_CHOICE_OPTIONS):
        raise ProbabilityValidationError(
            f"expected_options must have {MIN_CHOICE_OPTIONS}..{MAX_CHOICE_OPTIONS} entries; "
            f"got {len(option_tuple)}."
        )
    if any(not isinstance(opt, str) or not opt for opt in option_tuple):
        raise ProbabilityValidationError("All expected_options must be non-empty strings.")
    expected_set = set(option_tuple)
    if len(expected_set) != len(option_tuple):
        raise ProbabilityValidationError("expected_options must not contain duplicates.")

    if not isinstance(probabilities, Mapping):
        raise ProbabilityValidationError("probabilities must be a mapping.")
    actual_keys = set(probabilities.keys())
    if actual_keys != expected_set:
        missing = sorted(expected_set - actual_keys)
        extra = sorted(str(k) for k in (actual_keys - expected_set))
        raise ProbabilityValidationError(f"Option key mismatch: missing={missing}, extra={extra}.")

    raw_floats: dict[str, float] = {}
    for opt in option_tuple:
        val = probabilities[opt]
        if not _is_finite_real(val):
            raise ProbabilityValidationError(
                f"Probability for {opt!r} must be a finite numeric value (got {val!r})."
            )
        fval = float(val)
        if fval < 0.0:
            raise ProbabilityValidationError(
                f"Negative probability rejected for {opt!r}: {fval!r}."
            )
        if fval > 1.0:
            raise ProbabilityValidationError(
                f"Probability exceeds 1.0 for {opt!r}: {fval!r}."
            )
        raw_floats[opt] = 0.0 if fval == 0.0 else fval

    total = math.fsum(raw_floats.values())
    residual = abs(total - 1.0)
    if total <= 0.0 or residual > float(sum_tolerance):
        raise ProbabilityValidationError(
            f"Probabilities must sum to 1 within {sum_tolerance}; got {total:.8f} (residual={residual:.8f})."
        )

    normalized = {opt: (0.0 if raw_floats[opt] == 0.0 else raw_floats[opt] / total) for opt in option_tuple}
    max_prob = max(normalized.values())
    deterministic_top = sorted(normalized.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]

    if reported_winner is not None:
        if not isinstance(reported_winner, str) or reported_winner not in normalized:
            raise ProbabilityValidationError(
                f"reported_winner {reported_winner!r} is not in expected_options."
            )
        if normalized[reported_winner] + tie_tolerance < max_prob:
            raise ProbabilityValidationError(
                f"reported_winner {reported_winner!r} (p={normalized[reported_winner]:.6f}) "
                f"disagrees with argmax (max_p={max_prob:.6f})."
            )
        top_label = reported_winner
    else:
        top_label = deterministic_top

    top_probability = normalized[top_label]
    expected_conf = expected_rescaled_confidence(top_probability, len(option_tuple))

    parsed_conf: float | None = None
    conf_discrepancy: float | None = None
    if rescaled_confidence is not None:
        if not _is_finite_real(rescaled_confidence):
            raise ProbabilityValidationError(
                f"rescaled_confidence must be a finite numeric value; got {rescaled_confidence!r}."
            )
        parsed_conf = float(rescaled_confidence)
        if parsed_conf < 0.0 or parsed_conf > 1.0:
            raise ProbabilityValidationError(
                f"rescaled_confidence out of [0, 1]: {parsed_conf!r}."
            )
        conf_discrepancy = abs(parsed_conf - expected_conf)
        if conf_discrepancy > confidence_tolerance:
            raise ProbabilityValidationError(
                f"rescaled_confidence={parsed_conf:.6f} disagrees with formula "
                f"{expected_conf:.6f} (diff={conf_discrepancy:.6f} > tol={confidence_tolerance})."
            )

    if gold_label is not None and gold_label not in expected_set:
        raise ProbabilityValidationError(f"gold_label {gold_label!r} is not in expected_options.")

    return ProbabilityRecord(
        record_id=record_id,
        language=language,
        taxonomy_id=taxonomy_id,
        expected_options=option_tuple,
        probabilities=MappingProxyType(normalized),
        raw_probability_sum=total,
        sum_residual=residual,
        top_label=top_label,
        top_probability=top_probability,
        rescaled_confidence=parsed_conf,
        expected_rescaled_confidence=expected_conf,
        confidence_discrepancy=conf_discrepancy,
        provenance=provenance,
        gold_label=gold_label,
        partition=partition,
        is_translated_input=bool(is_translated_input),
        calibration_applied=dict(calibration_applied) if calibration_applied is not None else None,
        extra_metadata=MappingProxyType(dict(extra_metadata or {})),
    )


def from_validated_choice_decision(
    decision: ValidatedChoiceDecision,
    *,
    record_id: str,
    language: str,
    taxonomy_id: str,
    provenance: ResponseProvenance,
    gold_label: str | None = None,
    partition: str | None = None,
    is_translated_input: bool = False,
    extra_metadata: Mapping[str, Any] | None = None,
) -> ProbabilityRecord:
    """Convert a Day 1 `ValidatedChoiceDecision` into a governance-ready `ProbabilityRecord`."""
    return validate_probability_record(
        record_id=record_id,
        language=language,
        taxonomy_id=taxonomy_id,
        expected_options=list(decision.probabilities.keys()),
        probabilities=decision.probabilities,
        provenance=provenance,
        reported_winner=decision.winner,
        rescaled_confidence=decision.confidence,
        gold_label=gold_label,
        partition=partition,
        is_translated_input=is_translated_input,
        extra_metadata=extra_metadata,
    )


def _canonical_response_sha256(raw_response: Any) -> str:
    payload = json.dumps(
        raw_response,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _resolve_default_options_for_taxonomy(taxonomy_id: str) -> tuple[str, ...]:
    from conformaindic.data.taxonomy import (
        TAXONOMY_ID_INTENTS_60,
        TAXONOMY_ID_SCENARIOS_18,
        get_taxonomy_criteria,
    )

    if taxonomy_id in (TAXONOMY_ID_INTENTS_60, TAXONOMY_ID_SCENARIOS_18):
        return tuple(get_taxonomy_criteria(taxonomy_id).keys())
    raise ProbabilityValidationError(
        f"expected_options must be supplied for non-default taxonomy_id {taxonomy_id!r}."
    )


def validate_pilot_response_to_record(
    raw_response: Any,
    *,
    record_id: str,
    language: str,
    taxonomy_id: str = "massive-1.1-intents-60",
    question_id: str = "intent",
    expected_options: Sequence[str] | None = None,
    expected_model: str = "sarvam-prism",
    source_kind: SourceKind = "cached_live",
    provider: str = "sarvam-ai",
    request_id: str | None = None,
    timestamp_utc: str | None = None,
    latency_s: float | None = None,
    prompt_sha256: str | None = None,
    gold_label: str | None = None,
    partition: str | None = None,
    is_translated_input: bool = False,
    sum_tolerance: float = DEFAULT_SUM_TOLERANCE,
    tie_tolerance: float = DEFAULT_TIE_TOLERANCE,
    confidence_tolerance: float = DEFAULT_CONFIDENCE_TOLERANCE,
    extra_metadata: Mapping[str, Any] | None = None,
) -> ProbabilityRecord:
    """Validate a raw `POST /v2/systemone` pilot response directly into an A1 `ProbabilityRecord`.

    Enforces the verified Sarvam Prism pilot wire schema (`validate_choice_response`):
    exact model, `answers[question_id].type == "choice"`, exact option set (defaults
    to verified 60 MASSIVE 1.1 intents or 18 scenarios), finite non-bool probabilities
    summing to `1 ± 1e-3`, winner/argmax consistency, separated raw `top_probability`
    vs rescaled `confidence`, and strict `usage.input_tokens > 0` / `output_tokens == 0`.
    """
    options = (
        tuple(expected_options)
        if expected_options is not None
        else _resolve_default_options_for_taxonomy(taxonomy_id)
    )
    try:
        decision = validate_choice_response(
            raw_response,
            question_id=question_id,
            expected_options=options,
            expected_model=expected_model,
            sum_tolerance=sum_tolerance,
            tie_tolerance=tie_tolerance,
            confidence_tolerance=confidence_tolerance,
        )
    except PrismValidationError as exc:
        raise ProbabilityValidationError(str(exc)) from None

    try:
        raw_sha256 = _canonical_response_sha256(raw_response)
    except (TypeError, ValueError) as exc:
        raise ProbabilityValidationError(f"Raw pilot response is not canonically serializable: {exc}") from None

    resolved_req_id = request_id
    if resolved_req_id is None and isinstance(raw_response, Mapping):
        body_req = raw_response.get("request_id")
        if isinstance(body_req, str) and body_req.strip():
            resolved_req_id = body_req.strip()

    provenance = ResponseProvenance(
        source_kind=source_kind,
        provider=provider,
        model_id=decision.model,
        request_id=resolved_req_id,
        timestamp_utc=timestamp_utc,
        input_tokens=decision.usage.input_tokens,
        output_tokens=decision.usage.output_tokens,
        latency_s=latency_s,
        raw_response_sha256=raw_sha256,
        prompt_sha256=prompt_sha256,
    )
    return from_validated_choice_decision(
        decision,
        record_id=record_id,
        language=language,
        taxonomy_id=taxonomy_id,
        provenance=provenance,
        gold_label=gold_label,
        partition=partition,
        is_translated_input=is_translated_input,
        extra_metadata=extra_metadata,
    )


def loads_strict_unique_json(raw_json: str | bytes) -> Any:
    """Parse JSON while rejecting duplicate object keys at any nesting depth (PV-8 / P15)."""
    def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise ProbabilityValidationError(f"Duplicate JSON key detected: {key!r}.")
            obj[key] = value
        return obj

    text = raw_json.decode("utf-8") if isinstance(raw_json, (bytes, bytearray)) else raw_json
    if not isinstance(text, str):
        raise ProbabilityValidationError(f"Expected JSON str or bytes; got {type(raw_json).__name__}.")
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicates)
    except ProbabilityValidationError:
        raise
    except (ValueError, TypeError) as exc:
        raise ProbabilityValidationError(f"Invalid JSON payload: {exc}") from None


def validate_pilot_response_json(raw_json: str | bytes, **kwargs: Any) -> ProbabilityRecord:
    """Parse raw JSON with strict duplicate-key rejection, then validate into `ProbabilityRecord`."""
    parsed = loads_strict_unique_json(raw_json)
    return validate_pilot_response_to_record(parsed, **kwargs)
