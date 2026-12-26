"""Version-bound statistical decision contracts and outcomes (Research 4 A1 / CP8 F5)."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from types import MappingProxyType
from typing import Any, Literal, Mapping

from conformaindic.science.conformal import ConformalMethod
from conformaindic.science.probability import ProbabilityRecord, ResponseProvenance
from conformaindic.science.selective_risk import classify_record_evidence_category
from conformaindic.science.synthetic import SyntheticProbabilityRecord

LanguageTier = Literal["primary_benchmark", "exploratory_application", "unsupported"]
ContractScreeningStatus = Literal["SCREENING_PASSED", "NOT_CERTIFIED"]

FROZEN_RISK_TARGET: float = 0.05
FROZEN_MAX_SCREENING_DELTA: float = 0.05
ALLOWED_LANGUAGE_TIERS: frozenset[str] = frozenset(
    {"primary_benchmark", "exploratory_application", "unsupported"}
)
ALLOWED_SCREENING_STATUSES: frozenset[str] = frozenset(
    {"SCREENING_PASSED", "NOT_CERTIFIED"}
)
ALLOWED_CONFORMAL_METHODS: frozenset[str] = frozenset({"aps", "lac"})

# Explicit evidence-category allowlists (replaces denylists).
# Any source_kind, evidence_tag, or structural provenance outside these allowlists
# can NEVER certify ACCEPT.
CERTIFIABLE_RECORD_SOURCE_KINDS: frozenset[str] = frozenset(
    {"held_out_eval", "cached_live", "live_api"}
)
CERTIFIABLE_POLICY_EVIDENCE_TAGS: frozenset[str] = frozenset({"HELD_OUT_EVAL"})
CERTIFIABLE_EVIDENCE_CATEGORIES: frozenset[str] = frozenset(
    {"empirical_held_out", "empirical_cached_live", "empirical_live_api"}
)

PLACEHOLDER_TOKENS: frozenset[str] = frozenset(
    {
        "placeholder",
        "todo",
        "tbd",
        "fixme",
        "test",
        "testing",
        "dummy",
        "fake",
        "mock",
        "stub",
        "changeme",
        "xxx",
        "none",
        "null",
        "na",
        "unknown",
        "unset",
        "pending",
        "temp",
        "tmp",
    }
)
NON_CERTIFIABLE_PROVIDER_TOKENS: frozenset[str] = frozenset(
    {"synthetic", "simulator", "fixture", "mock", "dummy", "fake"}
)

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_TOKEN_SPLIT_RE = re.compile(r"[^a-z0-9]+")

EXECUTION_BOUNDARY_NOTE = (
    "An accepted statistical recommendation NEVER authorizes external actions. "
    "Downstream systems must enforce an independent execution authorization policy gate."
)


def is_finite_real(value: Any) -> bool:
    """Return True iff `value` is a finite int/float (excluding bool)."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def is_strict_int(value: Any) -> bool:
    """Return True iff `value` is an int (excluding bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_valid_sha256_hex(value: Any) -> bool:
    """Return True iff `value` is a non-null 64-char lowercase hex SHA-256 digest."""
    if not isinstance(value, str):
        return False
    if not _SHA256_HEX_RE.fullmatch(value):
        return False
    if value == "0" * 64:
        return False
    return True


def is_placeholder_string(value: Any) -> bool:
    """Return True iff `value` is missing, blank, or contains placeholder tokens."""
    if not isinstance(value, str):
        return True
    stripped = value.strip()
    if not stripped:
        return True
    lowered = stripped.lower()
    if lowered in {"n/a", "n.a."}:
        return True
    tokens = [tok for tok in _TOKEN_SPLIT_RE.split(lowered) if tok]
    if not tokens:
        return True
    return any(tok in PLACEHOLDER_TOKENS for tok in tokens)


def parse_iso_utc(ts: Any) -> datetime:
    """Strictly parse a timezone-aware ISO-8601 UTC timestamp string."""
    if not isinstance(ts, str) or not ts.strip():
        raise ValueError("Timestamp must be a non-empty ISO-8601 string.")
    raw = ts.strip()
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        raise ValueError(f"Timestamp must include explicit UTC/timezone offset: {ts!r}.")
    return dt.astimezone(timezone.utc)


def _has_non_certifiable_provider_token(value: str) -> bool:
    tokens = [tok for tok in _TOKEN_SPLIT_RE.split(value.strip().lower()) if tok]
    return any(tok in NON_CERTIFIABLE_PROVIDER_TOKENS for tok in tokens)


def classify_governance_record_provenance(
    record: Any,
) -> tuple[bool, str, str | None]:
    """Classify a `ProbabilityRecord` using an explicit empirical allowlist.

    Returns `(is_certifiable, evidence_category, failure_reason)`.
    Synthetic, fixture, unknown, or missing provenance ALWAYS fails closed.
    """
    if not isinstance(record, ProbabilityRecord):
        return False, "unknown", "INVALID_OR_MISSING_PROBABILITY_RECORD"

    # Structural synthetic checks (F2/F5 alignment).
    if (
        isinstance(record, SyntheticProbabilityRecord)
        or getattr(record, "is_synthetic_simulation", False) is True
        or getattr(record, "is_synthetic", False) is True
        or "synthetic" in type(record).__name__.lower()
    ):
        return False, "synthetic_simulation", "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"

    declared_category = getattr(record, "evidence_category", None)
    if declared_category is not None:
        if not isinstance(declared_category, str) or declared_category not in CERTIFIABLE_EVIDENCE_CATEGORIES:
            return (
                False,
                str(declared_category),
                "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT",
            )

    extra = getattr(record, "extra_metadata", None)
    if isinstance(extra, Mapping):
        if (
            extra.get("synthetic_generator") is True
            or extra.get("is_synthetic_simulation") is True
            or extra.get("is_synthetic") is True
            or extra.get("synthetic") is True
        ):
            return False, "synthetic_simulation", "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"
        meta_cat = extra.get("evidence_category")
        if meta_cat is not None and str(meta_cat) not in CERTIFIABLE_EVIDENCE_CATEGORIES:
            return False, str(meta_cat), "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"

    # Delegate to science-layer classifier so F2 and F5 stay aligned.
    science_cat = str(classify_record_evidence_category(record))
    if science_cat not in CERTIFIABLE_EVIDENCE_CATEGORIES:
        return False, science_cat, "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"

    prov = getattr(record, "provenance", None)
    if not isinstance(prov, ResponseProvenance):
        return False, "unknown", "MISSING_PROVENANCE"
    if getattr(prov, "is_synthetic_simulation", False) is True or getattr(prov, "is_synthetic", False) is True:
        return False, "synthetic_simulation", "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"
    if is_placeholder_string(prov.provider) or is_placeholder_string(prov.model_id):
        return False, "unknown", "MISSING_PROVENANCE"
    if _has_non_certifiable_provider_token(prov.provider) or _has_non_certifiable_provider_token(prov.model_id):
        return False, "synthetic_or_fixture_provider", "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"

    source_kind = prov.source_kind
    if not isinstance(source_kind, str) or source_kind not in CERTIFIABLE_RECORD_SOURCE_KINDS:
        return False, str(source_kind or "unknown"), "NON_VERIFIED_EVIDENCE_CANNOT_CERTIFY_ACCEPT"

    category_map = {
        "held_out_eval": "empirical_held_out",
        "cached_live": "empirical_cached_live",
        "live_api": "empirical_live_api",
    }
    return True, category_map[source_kind], None


def is_certifiable_policy_evidence(policy: Any) -> bool:
    """Return True iff `policy` carries allowlisted held-out calibration evidence."""
    if not isinstance(policy, LanguagePolicyContract):
        return False
    if getattr(policy, "is_synthetic_simulation", False) is True or getattr(policy, "is_synthetic", False) is True:
        return False
    return isinstance(policy.evidence_tag, str) and policy.evidence_tag in CERTIFIABLE_POLICY_EVIDENCE_TAGS


class DecisionOutcome(str, Enum):
    """Explicit fail-closed decision outcomes."""

    ACCEPT = "ACCEPT"
    REVIEW = "REVIEW"
    ABSTAIN = "ABSTAIN"


@dataclass(frozen=True)
class ExecutionAuthorization:
    """Independent execution authorization boundary (always False from decide())."""

    can_execute_external_action: bool = False
    requires_external_policy_gate: bool = True
    boundary_note: str = EXECUTION_BOUNDARY_NOTE

    def __post_init__(self) -> None:
        if self.can_execute_external_action is not False:
            raise ValueError(
                "Statistical decision output MUST NEVER set can_execute_external_action=True."
            )
        if self.requires_external_policy_gate is not True:
            raise ValueError(
                "Statistical decision output MUST ALWAYS set requires_external_policy_gate=True."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "can_execute_external_action": self.can_execute_external_action,
            "requires_external_policy_gate": self.requires_external_policy_gate,
            "boundary_note": self.boundary_note,
        }


def validate_language_policy_invariants(policy: Any) -> tuple[str, ...]:
    """Validate structural & range invariants of a `LanguagePolicyContract` (non-raising)."""
    if not isinstance(policy, LanguagePolicyContract):
        return ("INVALID_LANGUAGE_POLICY_CONTRACT",)

    codes: list[str] = []
    if is_placeholder_string(policy.language):
        codes.append("INVALID_POLICY_LANGUAGE")
    if policy.tier not in ALLOWED_LANGUAGE_TIERS:
        codes.append("INVALID_POLICY_TIER")
    if policy.threshold is not None:
        if not is_finite_real(policy.threshold) or not (0.0 <= float(policy.threshold) <= 1.0):
            codes.append("INVALID_POLICY_THRESHOLD")
    if policy.screening_status not in ALLOWED_SCREENING_STATUSES:
        codes.append("INVALID_SCREENING_STATUS")
    if not is_finite_real(policy.screening_upper_bound) or not (
        0.0 <= float(policy.screening_upper_bound) <= 1.0
    ):
        codes.append("INVALID_SCREENING_UPPER_BOUND")
    if not is_finite_real(policy.screening_delta) or not (
        0.0 < float(policy.screening_delta) < 1.0
    ):
        codes.append("INVALID_SCREENING_DELTA")
    if not is_strict_int(policy.screening_accepted_count) or policy.screening_accepted_count < 0:
        codes.append("INVALID_SCREENING_ACCEPTED_COUNT")
    if not is_strict_int(policy.screening_error_count) or policy.screening_error_count < 0:
        codes.append("INVALID_SCREENING_ERROR_COUNT")
    elif (
        is_strict_int(policy.screening_accepted_count)
        and policy.screening_error_count > policy.screening_accepted_count
    ):
        codes.append("INVALID_SCREENING_ERROR_COUNT")
    if policy.conformal_quantile is not None:
        if not is_finite_real(policy.conformal_quantile) or not (
            0.0 <= float(policy.conformal_quantile) <= 1.0
        ):
            codes.append("INVALID_CONFORMAL_QUANTILE")
    if not is_strict_int(policy.conformal_n_cal) or policy.conformal_n_cal < 0:
        codes.append("INVALID_CONFORMAL_N_CAL")
    if not isinstance(policy.conformal_sufficient, bool):
        codes.append("INVALID_CONFORMAL_SUFFICIENT_FLAG")
    if policy.temperature is not None:
        if not is_finite_real(policy.temperature) or float(policy.temperature) <= 0.0:
            codes.append("INVALID_POLICY_TEMPERATURE")
    if not isinstance(policy.evidence_tag, str) or not policy.evidence_tag.strip():
        codes.append("MISSING_POLICY_EVIDENCE_TAG")
    if policy.screening_record_ids_sha256 is not None and not is_valid_sha256_hex(
        policy.screening_record_ids_sha256
    ):
        codes.append("MISSING_OR_INVALID_SCREENING_EVIDENCE_BINDING")

    return tuple(dict.fromkeys(codes))


@dataclass(frozen=True)
class LanguagePolicyContract:
    """Per-language threshold, risk-screening status, and conformal state."""

    language: str
    tier: LanguageTier
    threshold: float | None
    screening_status: ContractScreeningStatus
    screening_upper_bound: float
    screening_delta: float
    screening_accepted_count: int
    screening_error_count: int
    conformal_quantile: float | None
    conformal_n_cal: int
    conformal_sufficient: bool
    temperature: float | None
    evidence_tag: str
    screening_record_ids_sha256: str | None = None

    def __post_init__(self) -> None:
        violations = validate_language_policy_invariants(self)
        if violations:
            raise ValueError(
                f"Invalid LanguagePolicyContract for {self.language!r}: {list(violations)}."
            )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "language": self.language,
            "tier": self.tier,
            "threshold": self.threshold,
            "screening_status": self.screening_status,
            "screening_upper_bound": self.screening_upper_bound,
            "screening_delta": self.screening_delta,
            "screening_accepted_count": self.screening_accepted_count,
            "screening_error_count": self.screening_error_count,
            "conformal_quantile": self.conformal_quantile,
            "conformal_n_cal": self.conformal_n_cal,
            "conformal_sufficient": self.conformal_sufficient,
            "temperature": self.temperature,
            "evidence_tag": self.evidence_tag,
        }
        if self.screening_record_ids_sha256 is not None:
            payload["screening_record_ids_sha256"] = self.screening_record_ids_sha256
        return payload

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> LanguagePolicyContract:
        if not isinstance(data, Mapping):
            raise ValueError("LanguagePolicyContract payload must be a mapping.")

        def _req_float(key: str) -> float:
            val = data[key]
            if not is_finite_real(val):
                raise ValueError(f"Field {key!r} must be a finite numeric value; got {val!r}.")
            return float(val)

        def _opt_float(key: str) -> float | None:
            val = data.get(key)
            if val is None:
                return None
            if not is_finite_real(val):
                raise ValueError(f"Field {key!r} must be a finite numeric value or None; got {val!r}.")
            return float(val)

        def _req_int(key: str) -> int:
            val = data[key]
            if not is_strict_int(val):
                raise ValueError(f"Field {key!r} must be a strict integer; got {val!r}.")
            return int(val)

        conf_suff = data["conformal_sufficient"]
        if not isinstance(conf_suff, bool):
            raise ValueError(f"Field 'conformal_sufficient' must be bool; got {conf_suff!r}.")

        return cls(
            language=data["language"],
            tier=data["tier"],
            threshold=_opt_float("threshold"),
            screening_status=data["screening_status"],
            screening_upper_bound=_req_float("screening_upper_bound"),
            screening_delta=_req_float("screening_delta"),
            screening_accepted_count=_req_int("screening_accepted_count"),
            screening_error_count=_req_int("screening_error_count"),
            conformal_quantile=_opt_float("conformal_quantile"),
            conformal_n_cal=_req_int("conformal_n_cal"),
            conformal_sufficient=conf_suff,
            temperature=_opt_float("temperature"),
            evidence_tag=data["evidence_tag"],
            screening_record_ids_sha256=data.get("screening_record_ids_sha256"),
        )


def validate_contract_invariants(contract: Any) -> tuple[str, ...]:
    """Strictly validate all invariants of a `StatisticalDecisionContract` (non-raising)."""
    if not isinstance(contract, StatisticalDecisionContract):
        return ("MISSING_OR_INVALID_CONTRACT",)

    codes: list[str] = []

    # Mandatory non-placeholder version and identity bindings.
    for field_name in (
        "contract_version",
        "model_id",
        "taxonomy_id",
        "dataset_version",
        "algorithm_version",
        "calibration_version",
    ):
        val = getattr(contract, field_name, None)
        if is_placeholder_string(val):
            codes.append("INVALID_OR_PLACEHOLDER_CONTRACT_BINDING")
            break

    # Mandatory non-placeholder 64-hex SHA-256 artifact hashes.
    for hash_field in (
        "protocol_manifest_sha256",
        "prompt_sha256",
        "taxonomy_sha256",
        "calibration_sha256",
    ):
        val = getattr(contract, hash_field, None)
        if not is_valid_sha256_hex(val):
            codes.append("INVALID_OR_PLACEHOLDER_ARTIFACT_HASH")
            break

    # Frozen selective-risk target == 0.05.
    risk_target = getattr(contract, "risk_target", None)
    if not is_finite_real(risk_target) or not math.isclose(
        float(risk_target), FROZEN_RISK_TARGET, rel_tol=0.0, abs_tol=1e-12
    ):
        codes.append("INVALID_RISK_TARGET")

    conformal_alpha = getattr(contract, "conformal_alpha", None)
    if not is_finite_real(conformal_alpha) or not (0.0 < float(conformal_alpha) < 1.0):
        codes.append("INVALID_CONFORMAL_ALPHA")

    simultaneous_fwer = getattr(contract, "simultaneous_fwer", None)
    if not is_finite_real(simultaneous_fwer) or not (
        0.0 < float(simultaneous_fwer) <= FROZEN_MAX_SCREENING_DELTA
    ):
        codes.append("INVALID_SIMULTANEOUS_FWER")

    if getattr(contract, "conformal_method", None) not in ALLOWED_CONFORMAL_METHODS:
        codes.append("INVALID_CONFORMAL_METHOD")

    if (getattr(contract, "taxonomy_id", None) == "massive-1.1-intents-60"
            or str(getattr(contract, "contract_version", "")).startswith("sdc-p0")):
        if conformal_alpha != 0.10 or contract.conformal_method != "aps":
            codes.append("INVALID_PRIMARY_CONFORMAL_CONFIGURATION")

    # Timestamps.
    created_dt: datetime | None = None
    try:
        created_dt = parse_iso_utc(getattr(contract, "created_utc", None))
    except ValueError:
        codes.append("INVALID_CONTRACT_TIMESTAMP")

    expires_utc = getattr(contract, "expires_utc", None)
    if expires_utc is not None:
        try:
            expires_dt = parse_iso_utc(expires_utc)
            if created_dt is not None and expires_dt < created_dt:
                codes.append("INVALID_CONTRACT_TIMESTAMP")
        except ValueError:
            codes.append("INVALID_CONTRACT_TIMESTAMP")

    policies = getattr(contract, "language_policies", None)
    if not isinstance(policies, Mapping):
        codes.append("INVALID_LANGUAGE_POLICY_CONTRACT")
    else:
        for key, policy in policies.items():
            if not isinstance(key, str) or not key.strip() or not isinstance(policy, LanguagePolicyContract):
                codes.append("INVALID_LANGUAGE_POLICY_CONTRACT")
                continue
            if policy.language != key:
                codes.append("INVALID_LANGUAGE_POLICY_CONTRACT")
            codes.extend(validate_language_policy_invariants(policy))

    return tuple(dict.fromkeys(codes))


@dataclass(frozen=True)
class StatisticalDecisionContract:
    """Version-bound contract linking model, prompt, taxonomy, dataset, and calibration."""

    contract_version: str
    protocol_manifest_sha256: str
    model_id: str
    prompt_sha256: str
    taxonomy_id: str
    taxonomy_sha256: str
    dataset_version: str
    algorithm_version: str
    calibration_version: str
    calibration_sha256: str
    created_utc: str
    expires_utc: str | None
    risk_target: float
    conformal_alpha: float
    conformal_method: ConformalMethod
    simultaneous_fwer: float
    language_policies: Mapping[str, LanguagePolicyContract]

    def __post_init__(self) -> None:
        if not isinstance(self.language_policies, Mapping):
            raise ValueError("language_policies must be a mapping.")
        if not isinstance(self.language_policies, MappingProxyType):
            object.__setattr__(
                self, "language_policies", MappingProxyType(dict(self.language_policies))
            )
        violations = validate_contract_invariants(self)
        if violations:
            raise ValueError(f"Invalid StatisticalDecisionContract: {list(violations)}.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "protocol_manifest_sha256": self.protocol_manifest_sha256,
            "model_id": self.model_id,
            "prompt_sha256": self.prompt_sha256,
            "taxonomy_id": self.taxonomy_id,
            "taxonomy_sha256": self.taxonomy_sha256,
            "dataset_version": self.dataset_version,
            "algorithm_version": self.algorithm_version,
            "calibration_version": self.calibration_version,
            "calibration_sha256": self.calibration_sha256,
            "created_utc": self.created_utc,
            "expires_utc": self.expires_utc,
            "risk_target": self.risk_target,
            "conformal_alpha": self.conformal_alpha,
            "conformal_method": self.conformal_method,
            "simultaneous_fwer": self.simultaneous_fwer,
            "language_policies": {
                lang: policy.to_dict()
                for lang, policy in sorted(self.language_policies.items())
            },
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> StatisticalDecisionContract:
        if not isinstance(data, Mapping):
            raise ValueError("StatisticalDecisionContract payload must be a mapping.")
        raw_policies = data["language_policies"]
        if not isinstance(raw_policies, Mapping):
            raise ValueError("language_policies must be a mapping.")
        policies = {
            lang: LanguagePolicyContract.from_dict(p)
            for lang, p in dict(raw_policies).items()
        }

        def _req_float(key: str) -> float:
            val = data[key]
            if not is_finite_real(val):
                raise ValueError(f"Field {key!r} must be a finite numeric value; got {val!r}.")
            return float(val)

        return cls(
            contract_version=data["contract_version"],
            protocol_manifest_sha256=data["protocol_manifest_sha256"],
            model_id=data["model_id"],
            prompt_sha256=data["prompt_sha256"],
            taxonomy_id=data["taxonomy_id"],
            taxonomy_sha256=data["taxonomy_sha256"],
            dataset_version=data["dataset_version"],
            algorithm_version=data["algorithm_version"],
            calibration_version=data["calibration_version"],
            calibration_sha256=data["calibration_sha256"],
            created_utc=data["created_utc"],
            expires_utc=data.get("expires_utc"),
            risk_target=_req_float("risk_target"),
            conformal_alpha=_req_float("conformal_alpha"),
            conformal_method=data["conformal_method"],
            simultaneous_fwer=_req_float("simultaneous_fwer"),
            language_policies=policies,
        )


@dataclass(frozen=True)
class DecisionResult:
    """Immutable deterministic output of `decide()`."""

    outcome: DecisionOutcome
    recommended_label: str | None
    top_probability: float | None
    rescaled_confidence: float | None
    prediction_set: tuple[str, ...]
    prediction_set_size: int
    conformal_calibrated: bool
    reason_codes: tuple[str, ...]
    evidence_references: Mapping[str, Any]
    execution_authorization: ExecutionAuthorization
    is_certified_accept: bool
    disclaimer: str

    def __post_init__(self) -> None:
        if not isinstance(self.execution_authorization, ExecutionAuthorization):
            raise ValueError("execution_authorization must be an ExecutionAuthorization instance.")
        if not isinstance(self.evidence_references, MappingProxyType):
            object.__setattr__(
                self, "evidence_references", MappingProxyType(dict(self.evidence_references))
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome.value,
            "recommended_label": self.recommended_label,
            "top_probability": self.top_probability,
            "rescaled_confidence": self.rescaled_confidence,
            "prediction_set": list(self.prediction_set),
            "prediction_set_size": self.prediction_set_size,
            "conformal_calibrated": self.conformal_calibrated,
            "reason_codes": list(self.reason_codes),
            "evidence_references": dict(self.evidence_references),
            "execution_authorization": self.execution_authorization.to_dict(),
            "is_certified_accept": self.is_certified_accept,
            "disclaimer": self.disclaimer,
        }
