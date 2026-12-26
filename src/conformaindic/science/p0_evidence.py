"""Frozen P0 inputs and independent replay. Hashes bind local inputs, without authenticating origin."""

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Mapping, Sequence

from .probability import ProbabilityRecord, validate_p0_record
from .selective_risk import (
    SelectiveRiskScreeningResult, is_claim_eligible_record,
    screen_threshold_on_risk_partition, select_threshold_on_policy_partition,
)

INDIC_FAMILY = ("kn-IN", "ta-IN", "hi-IN")
PRIMARY_LOCALES = ("en-US", *INDIC_FAMILY)
INDIC_DELTA = 0.05 / 3
JOINT_DELTA = 0.05 / 4

# Pin the owner-approved full plan digest in a reviewed release after preregistration.
# A caller-supplied policy or approval flag cannot enable claims.
APPROVED_PLAN_SHA256: str | None = None


@dataclass(frozen=True)
class ParallelItem:
    record_id: str
    gold_label: str
    duplicate_group: str


@dataclass(frozen=True)
class FrozenP0Plan:
    prompt_sha256: str
    protocol_manifest_sha256: str
    cal_a: tuple[ParallelItem, ...]
    cal_b: tuple[ParallelItem, ...]
    test: tuple[ParallelItem, ...]
    min_cal_b_accepted: int
    min_test_accepted: int
    dataset_version: str = "1.1"
    model_id: str = "sarvam-prism"

    def digest(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()

    def validate(self) -> None:
        if self.dataset_version != "1.1" or self.model_id != "sarvam-prism":
            raise ValueError("Unexpected dataset or model")
        for value in (self.prompt_sha256, self.protocol_manifest_sha256):
            if not re.fullmatch("[0-9a-f]{64}", value):
                raise ValueError("Invalid plan hash")
        if tuple(map(len, (self.cal_a, self.cal_b, self.test))) != (500, 500, 1000):
            raise ValueError("Expected target tier of 500/500/1000")
        # Feasibility floors for zero errors. The pinned plan sets actual minima.
        for minimum, floor, size in ((self.min_cal_b_accepted, 80, 500),
                                     (self.min_test_accepted, 48, 1000)):
            if type(minimum) is not int or not floor <= minimum <= size:
                raise ValueError("Invalid accepted-count policy")
        seen_ids = set()
        groups = {}
        for partition in ("cal_a", "cal_b", "test"):
            items = getattr(self, partition)
            if not isinstance(items, tuple):
                raise ValueError("Expected immutable partition")
            for item in items:
                if not isinstance(item, ParallelItem):
                    raise ValueError("Expected frozen parallel item")
                if not re.fullmatch("0|[1-9][0-9]*", item.record_id) or item.record_id in seen_ids:
                    raise ValueError("Invalid or duplicate parallel ID")
                seen_ids.add(item.record_id)
                if not item.duplicate_group.strip() or groups.setdefault(item.duplicate_group, partition) != partition:
                    raise ValueError("Duplicate group crosses partitions")


@dataclass(frozen=True)
class P0Calibration:
    plan: FrozenP0Plan
    cal_a: Mapping[str, Sequence[ProbabilityRecord]]
    cal_b: Mapping[str, Sequence[ProbabilityRecord]]
    screenings: Mapping[str, SelectiveRiskScreeningResult]
    joint_four: bool = False

    def replay(
        self, test: Mapping[str, Sequence[ProbabilityRecord]] | None = None,
    ) -> dict[str, SelectiveRiskScreeningResult]:
        return _replay(self, test)


def joint_screening_supported(calibration: P0Calibration) -> bool:
    """Separate four-language claim, with no recovery or held-out inference."""
    if not calibration.joint_four or calibration.plan.digest() != APPROVED_PLAN_SHA256:
        return False
    try:
        results = calibration.replay()
    except (ValueError, TypeError, AttributeError, KeyError):
        return False
    return all(
        result.screening_status == "SCREENING_PASSED"
        and result.accepted_count >= calibration.plan.min_cal_b_accepted
        for result in results.values()
    )


def replay_p0_evidence(
    plan: FrozenP0Plan,
    cal_a: Mapping[str, Sequence[ProbabilityRecord]],
    cal_b: Mapping[str, Sequence[ProbabilityRecord]],
    test: Mapping[str, Sequence[ProbabilityRecord]],
    screenings: Mapping[str, SelectiveRiskScreeningResult],
    *,
    joint_four: bool = False,
) -> dict[str, SelectiveRiskScreeningResult]:
    """Replay all inputs, including English. A failed screen is a valid negative result."""
    return P0Calibration(plan, cal_a, cal_b, screenings, joint_four).replay(test)


def _replay(
    calibration: P0Calibration, test: Mapping[str, Sequence[ProbabilityRecord]] | None,
) -> dict[str, SelectiveRiskScreeningResult]:
    plan, cal_a, cal_b = calibration.plan, calibration.cal_a, calibration.cal_b
    screenings, joint_four = calibration.screenings, calibration.joint_four
    partitions = {"cal_a": cal_a, "cal_b": cal_b}
    if test is not None:
        partitions["test"] = test
    plan.validate()
    digest = plan.digest()
    requests = set()
    for partition, mapping in partitions.items():
        if set(mapping) != set(PRIMARY_LOCALES):
            raise ValueError("All four parallel locales required")
        expected = {i.record_id: i.gold_label for i in getattr(plan, partition)}
        for lang, rows in mapping.items():
            if len(rows) != len(expected) or {r.record_id for r in rows} != expected.keys():
                raise ValueError("Frozen partition membership mismatch")
            for row in rows:
                validate_p0_record(row)
                p = row.provenance
                if (row.partition != partition or row.language != lang
                        or row.gold_label != expected[row.record_id]
                        or not is_claim_eligible_record(row) or row.is_translated_input
                        or row.calibration_applied is not None or p.model_id != plan.model_id
                        or p.prompt_sha256 != plan.prompt_sha256 or p.provider != "sarvam-ai"
                        or not isinstance(p.request_id, str) or not p.request_id.strip()
                        or p.request_id != p.request_id.strip() or p.request_id in requests
                        or row.extra_metadata.get("dataset_version") != plan.dataset_version
                        or row.extra_metadata.get("protocol_manifest_sha256") != plan.protocol_manifest_sha256
                        or row.extra_metadata.get("p0_plan_sha256") != digest):
                    raise ValueError("Record evidence or binding mismatch")
                requests.add(p.request_id)
    family = PRIMARY_LOCALES if joint_four else INDIC_FAMILY
    if set(screenings) != set(family):
        raise ValueError("Screening family mismatch")
    results = {}
    for lang in family:
        selection = select_threshold_on_policy_partition(cal_a[lang], language=lang)
        result = screen_threshold_on_risk_partition(
            cal_b[lang], language=lang, threshold=selection.selected_threshold,
            policy_record_ids=selection.policy_record_ids,
            delta=JOINT_DELTA if joint_four else INDIC_DELTA,
        )
        supplied = screenings[lang]
        if (result.to_dict() != supplied.to_dict()
                or sorted(result.screen_record_ids) != sorted(supplied.screen_record_ids)
                or sorted(result.policy_record_ids) != sorted(supplied.policy_record_ids)):
            raise ValueError("Screening replay mismatch")
        results[lang] = result
    return results
