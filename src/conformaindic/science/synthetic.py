"""Deterministic synthetic multilingual dataset structurally separated from empirical evidence.

Models conservative Indic-language probabilities (underconfident, lower raw p_top
than English at similar accuracy) for offline engine testing and UI simulation ONLY.
Never reported as Sarvam benchmark evidence, and structurally barred from reaching
`SCREENING_PASSED` or `claim_supported=True`.

Trust-boundary note:
Structural Python record types and local unsigned provenance tags prevent accidental
or API-level promotion of synthetic/fixture data into empirical claims or screening
certificates. Local unsigned provenance does NOT defend against a malicious producer
with local code or filesystem access who deliberately fabricates raw empirical payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal

import numpy as np

from conformaindic.scenarios import SCENARIO_CRITERIA
from conformaindic.science.probability import (
    ProbabilityRecord,
    ProbabilityValidationError,
    ResponseProvenance,
    expected_rescaled_confidence,
    validate_probability_record,
)

SYNTHETIC_TAXONOMY_ID = "massive-1.1-scenarios-18"
SYNTHETIC_PROVIDER_ID = "conformaindic-synthetic-generator"
SYNTHETIC_MODEL_ID = "synthetic-simulator-v1"
SYNTHETIC_DISCLAIMER = (
    "SYNTHETIC SIMULATION ONLY — generated deterministically in Python for software "
    "verification and illustrative curves. NOT live Sarvam Prism output or benchmark data."
)
SYNTHETIC_PROVENANCE_TRUST_NOTE = (
    "Local unsigned provenance and structural Python record types prevent accidental or "
    "API-level promotion of synthetic/fixture records into empirical screening certificates "
    "or benchmark claims, but do NOT defend against a malicious producer with local code or "
    "file access who fabricates empirical ProbabilityRecord payloads."
)


@dataclass(frozen=True)
class SyntheticProbabilityRecord(ProbabilityRecord):
    """Structurally distinct probability record for synthetic simulation data ONLY.

    Instances of this type are explicitly excluded from empirical screening certification
    and claim-bearing P0 evaluation even if a caller attaches a forged `HELD_OUT_EVAL` tag.
    """

    is_synthetic_simulation: Literal[True] = True
    evidence_category: Literal["synthetic_simulation"] = "synthetic_simulation"

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.is_synthetic_simulation is not True:
            raise ProbabilityValidationError(
                "SyntheticProbabilityRecord must enforce is_synthetic_simulation=True."
            )
        if self.evidence_category != "synthetic_simulation":
            raise ProbabilityValidationError(
                "SyntheticProbabilityRecord must enforce evidence_category='synthetic_simulation'."
            )
        if self.provenance.source_kind != "synthetic":
            raise ProbabilityValidationError(
                "SyntheticProbabilityRecord requires provenance.source_kind == 'synthetic'; "
                f"got {self.provenance.source_kind!r}."
            )
        merged_meta = dict(self.extra_metadata)
        merged_meta["synthetic_generator"] = True
        merged_meta["evidence_category"] = "synthetic_simulation"
        object.__setattr__(self, "extra_metadata", MappingProxyType(merged_meta))

    def to_dict(self) -> dict[str, Any]:
        payload = super().to_dict()
        payload["record_type"] = "SyntheticProbabilityRecord"
        payload["is_synthetic_simulation"] = True
        payload["evidence_category"] = self.evidence_category
        return payload

    @classmethod
    def from_probability_record(cls, record: ProbabilityRecord) -> SyntheticProbabilityRecord:
        """Wrap an already-validated synthetic `ProbabilityRecord` as `SyntheticProbabilityRecord`."""
        if not isinstance(record, ProbabilityRecord):
            raise ProbabilityValidationError("record must be a ProbabilityRecord instance.")
        if record.provenance.source_kind != "synthetic":
            raise ProbabilityValidationError(
                "Cannot convert non-synthetic record into SyntheticProbabilityRecord "
                f"(source_kind={record.provenance.source_kind!r})."
            )
        return cls(
            record_id=record.record_id,
            language=record.language,
            taxonomy_id=record.taxonomy_id,
            expected_options=record.expected_options,
            probabilities=record.probabilities,
            raw_probability_sum=record.raw_probability_sum,
            sum_residual=record.sum_residual,
            top_label=record.top_label,
            top_probability=record.top_probability,
            rescaled_confidence=record.rescaled_confidence,
            expected_rescaled_confidence=record.expected_rescaled_confidence,
            confidence_discrepancy=record.confidence_discrepancy,
            provenance=record.provenance,
            gold_label=record.gold_label,
            partition=record.partition,
            is_translated_input=record.is_translated_input,
            calibration_applied=record.calibration_applied,
            extra_metadata=record.extra_metadata,
        )


@dataclass(frozen=True)
class SyntheticDataset:
    cal_a: list[SyntheticProbabilityRecord]
    cal_b: list[SyntheticProbabilityRecord]
    test: list[SyntheticProbabilityRecord]
    disclaimer: str = SYNTHETIC_DISCLAIMER
    trust_boundary_note: str = SYNTHETIC_PROVENANCE_TRUST_NOTE


def generate_synthetic_multilingual_dataset(
    *,
    seed: int = 20261226,
    n_cal_a_per_lang: int = 180,
    n_cal_b_per_lang: int = 180,
    n_test_per_lang: int = 240,
    languages: tuple[str, ...] = ("en-US", "kn-IN", "ta-IN", "hi-IN"),
) -> SyntheticDataset:
    """Generate deterministic disjoint `cal_a`, `cal_b`, and `test` synthetic records."""
    rng = np.random.default_rng(seed)
    options = list(SCENARIO_CRITERIA.keys())
    k = len(options)

    # Language profiles: (true_accuracy, temp_distortion > 1 means conservative/underconfident).
    profiles: dict[str, tuple[float, float]] = {
        "en-US": (0.89, 1.05),
        "hi-IN": (0.86, 1.45),
        "kn-IN": (0.83, 1.75),
        "ta-IN": (0.82, 1.85),
    }

    def _make_partition(partition_name: str, count_per_lang: int) -> list[SyntheticProbabilityRecord]:
        rows: list[SyntheticProbabilityRecord] = []
        for lang in languages:
            acc, underconf_t = profiles.get(lang, (0.80, 1.80))
            for idx in range(count_per_lang):
                gold_idx = int(rng.integers(0, k))
                is_correct = bool(rng.random() < acc)
                if is_correct:
                    win_idx = gold_idx
                    margin = float(rng.uniform(2.8, 5.2))
                else:
                    other = int(rng.integers(0, k - 1))
                    win_idx = other if other < gold_idx else other + 1
                    margin = float(rng.uniform(0.8, 3.0))

                logits = rng.normal(0.0, 0.45, size=k)
                logits[win_idx] = float(np.max(logits)) + margin
                # Apply underconfidence scaling (T > 1 flattens probabilities like conservative Prism).
                scaled_logits = logits / underconf_t
                scaled_logits -= np.max(scaled_logits)
                probs = np.exp(scaled_logits)
                probs /= np.sum(probs)

                prob_dict = {options[j]: float(probs[j]) for j in range(k)}
                p_top = prob_dict[options[win_idx]]
                conf = expected_rescaled_confidence(p_top, k)
                rec_id = f"syn-{partition_name}-{lang}-{idx:04d}"

                validated = validate_probability_record(
                    record_id=rec_id,
                    language=lang,
                    taxonomy_id=SYNTHETIC_TAXONOMY_ID,
                    expected_options=options,
                    probabilities=prob_dict,
                    reported_winner=options[win_idx],
                    rescaled_confidence=conf,
                    gold_label=options[gold_idx],
                    partition=partition_name,
                    provenance=ResponseProvenance(
                        source_kind="synthetic",
                        provider=SYNTHETIC_PROVIDER_ID,
                        model_id=SYNTHETIC_MODEL_ID,
                        request_id=f"req-{rec_id}",
                        timestamp_utc="2026-12-26T00:00:00+00:00",
                        input_tokens=0,
                        output_tokens=0,
                        latency_s=0.0,
                    ),
                    extra_metadata={
                        "synthetic_generator": True,
                        "evidence_category": "synthetic_simulation",
                    },
                )
                rows.append(SyntheticProbabilityRecord.from_probability_record(validated))
        return rows

    return SyntheticDataset(
        cal_a=_make_partition("cal_a", n_cal_a_per_lang),
        cal_b=_make_partition("cal_b", n_cal_b_per_lang),
        test=_make_partition("test", n_test_per_lang),
    )
