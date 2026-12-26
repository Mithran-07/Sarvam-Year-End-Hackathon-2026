"""Minimal A2: frozen P0 protocol manifest, canonical SHA-256 hashing, and unsigned bundle verification.

Trust Model Disclosure (CP11 / F10):
    All hashes and bundle checks in this module are UNSIGNED SHA-256 internal consistency
    checks ONLY. Passing verification means internal consistency verified; origin
    unauthenticated — SHA-256 hashes do not prevent a malicious producer from constructing
    a fresh self-consistent unsigned bundle. No signing infrastructure, hash chains, or
    databases are used.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from conformaindic.governance.contracts import (
    ALLOWED_CONFORMAL_METHODS,
    CERTIFIABLE_POLICY_EVIDENCE_TAGS,
    FROZEN_MAX_SCREENING_DELTA,
    FROZEN_RISK_TARGET,
    StatisticalDecisionContract,
    is_finite_real,
    is_placeholder_string,
    is_strict_int,
    is_valid_sha256_hex,
    parse_iso_utc,
)
from conformaindic.governance.decision import SCREENING_BOUND_TOLERANCE, decide
from conformaindic.science.probability import ProbabilityRecord, ProbabilityValidationError
from conformaindic.science.selective_risk import clopper_pearson_upper_bound

UNSIGNED_HASH_DISCLAIMER = (
    "Internal consistency verified; origin unauthenticated — unsigned SHA-256 hashes "
    "do NOT provide cryptographic authentication, digital signatures, origin verification, "
    "or defense against a malicious producer constructing a fresh self-consistent unsigned bundle."
)
INTEGRITY_STATUS_PASSED = "INTERNAL_CONSISTENCY_VERIFIED_ORIGIN_UNAUTHENTICATED"
INTEGRITY_STATUS_FAILED = "INTERNAL_CONSISTENCY_FAILED"
INTEGRITY_MESSAGE_PASSED = (
    "Internal consistency verified; origin unauthenticated — SHA-256 hashes do not prevent "
    "a malicious producer from constructing a fresh self-consistent unsigned bundle."
)
INTEGRITY_MESSAGE_FAILED = (
    "Internal consistency verification FAILED (unsigned SHA-256 check; origin unauthenticated)."
)

_REQUIRED_MANIFEST_FIELDS: tuple[str, ...] = (
    "protocol_version",
    "model_id",
    "prompt_sha256",
    "taxonomy_id",
    "taxonomy_sha256",
    "dataset_name",
    "dataset_version",
    "dataset_license",
    "primary_languages",
    "risk_target",
    "conformal_alpha",
    "conformal_primary_method",
    "simultaneous_fwer",
    "master_seed",
    "algorithm_version",
    "calibration_version",
)
_REQUIRED_CALIBRATION_FIELDS: tuple[str, ...] = (
    "model_id",
    "taxonomy_id",
    "dataset_version",
    "calibration_version",
    "languages",
)
_REQUIRED_STORED_VERDICT_KEYS: frozenset[str] = frozenset(
    {
        "outcome",
        "recommended_label",
        "top_probability",
        "rescaled_confidence",
        "prediction_set",
        "prediction_set_size",
        "conformal_calibrated",
        "reason_codes",
        "evidence_references",
        "execution_authorization",
        "is_certified_accept",
        "disclaimer",
    }
)
_POLICY_COMPARISON_FIELDS: tuple[str, ...] = (
    "tier",
    "screening_upper_bound",
    "screening_delta",
    "screening_accepted_count",
    "screening_error_count",
    "conformal_quantile",
    "conformal_n_cal",
    "conformal_sufficient",
    "temperature",
    "evidence_tag",
    "screening_record_ids_sha256",
)


def _normalize_for_canonical_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _normalize_for_canonical_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize_for_canonical_json(v) for v in value]
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float not allowed in canonical JSON: {value!r}.")
        return 0.0 if value == 0.0 else value
    return value


def canonical_json_bytes(obj: Any) -> bytes:
    """Serialize an object canonically (sorted keys, compact separators, UTF-8, no NaN)."""
    normalized = _normalize_for_canonical_json(obj)
    text = json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return text.encode("utf-8")


def sha256_canonical(obj: Any) -> str:
    """Compute unsigned SHA-256 hex digest of canonical JSON serialization."""
    return hashlib.sha256(canonical_json_bytes(obj)).hexdigest()


@dataclass(frozen=True)
class ProtocolManifest:
    """Frozen experimental & governance protocol manifest."""

    protocol_version: str
    model_id: str
    prompt_sha256: str
    taxonomy_id: str
    taxonomy_sha256: str
    dataset_name: str
    dataset_version: str
    dataset_license: str
    primary_languages: tuple[str, ...]
    exploratory_languages: tuple[str, ...]
    risk_target: float
    conformal_alpha: float
    conformal_primary_method: str
    simultaneous_fwer: float
    master_seed: int
    algorithm_version: str
    calibration_version: str
    held_out_wilson_upper_criterion: float = 0.075
    conformal_comparator_method: str = "lac"
    coverage_recovery_min_pp: float = 0.10
    coverage_recovery_ci_lower_pp: float = 0.05
    coverage_recovery_min_indic_languages: int = 2
    primary_deployed_method: str = "method_a_per_language_thresholds"
    pilot_max_calls: int = 48
    pilot_max_credits: float = 5.0
    unsigned_hash_disclaimer: str = UNSIGNED_HASH_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "protocol_version": self.protocol_version,
            "model_id": self.model_id,
            "prompt_sha256": self.prompt_sha256,
            "taxonomy_id": self.taxonomy_id,
            "taxonomy_sha256": self.taxonomy_sha256,
            "dataset_name": self.dataset_name,
            "dataset_version": self.dataset_version,
            "dataset_license": self.dataset_license,
            "primary_languages": list(self.primary_languages),
            "exploratory_languages": list(self.exploratory_languages),
            "risk_target": self.risk_target,
            "held_out_wilson_upper_criterion": self.held_out_wilson_upper_criterion,
            "conformal_alpha": self.conformal_alpha,
            "conformal_primary_method": self.conformal_primary_method,
            "conformal_comparator_method": self.conformal_comparator_method,
            "simultaneous_fwer": self.simultaneous_fwer,
            "coverage_recovery_min_pp": self.coverage_recovery_min_pp,
            "coverage_recovery_ci_lower_pp": self.coverage_recovery_ci_lower_pp,
            "coverage_recovery_min_indic_languages": self.coverage_recovery_min_indic_languages,
            "primary_deployed_method": self.primary_deployed_method,
            "pilot_max_calls": self.pilot_max_calls,
            "pilot_max_credits": self.pilot_max_credits,
            "master_seed": self.master_seed,
            "algorithm_version": self.algorithm_version,
            "calibration_version": self.calibration_version,
            "unsigned_hash_disclaimer": self.unsigned_hash_disclaimer,
        }


def build_frozen_p0_protocol_manifest(
    *,
    prompt_sha256: str,
    taxonomy_sha256: str,
    calibration_version: str = "uncalibrated-p0-v0",
    dataset_version: str = "1.1",
) -> ProtocolManifest:
    """Build the canonical frozen P0 protocol manifest matching `specs/` and Approval Record 21."""
    return ProtocolManifest(
        protocol_version="conformaindic-frozen-p0-v1",
        model_id="sarvam-prism",
        prompt_sha256=prompt_sha256,
        taxonomy_id="massive-1.1-intents-60",
        taxonomy_sha256=taxonomy_sha256,
        dataset_name="Amazon MASSIVE 1.1",
        dataset_version=dataset_version,
        dataset_license="CC-BY-4.0",
        primary_languages=("en-US", "kn-IN", "ta-IN", "hi-IN"),
        exploratory_languages=(),
        risk_target=0.05,
        held_out_wilson_upper_criterion=0.075,
        conformal_alpha=0.10,
        conformal_primary_method="aps",
        conformal_comparator_method="lac",
        simultaneous_fwer=0.05,
        coverage_recovery_min_pp=0.10,
        coverage_recovery_ci_lower_pp=0.05,
        coverage_recovery_min_indic_languages=2,
        primary_deployed_method="method_a_per_language_thresholds",
        pilot_max_calls=48,
        pilot_max_credits=5.0,
        master_seed=20261226,
        algorithm_version="conformaindic-science-0.2.0",
        calibration_version=calibration_version,
    )


@dataclass(frozen=True)
class CanonicalReceipt:
    """Minimal A2 unsigned canonical artifact/response SHA-256 receipt (origin unauthenticated)."""

    receipt_id: str
    artifact_kind: str
    protocol_manifest_sha256: str
    payload_sha256: str
    created_utc: str
    source_kind: str
    metadata: dict[str, Any] = field(default_factory=dict)
    unsigned_hash_disclaimer: str = UNSIGNED_HASH_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "artifact_kind": self.artifact_kind,
            "protocol_manifest_sha256": self.protocol_manifest_sha256,
            "payload_sha256": self.payload_sha256,
            "created_utc": self.created_utc,
            "source_kind": self.source_kind,
            "metadata": dict(self.metadata),
            "unsigned_hash_disclaimer": self.unsigned_hash_disclaimer,
        }


def build_canonical_receipt(
    *,
    receipt_id: str,
    artifact_kind: str,
    protocol_manifest: ProtocolManifest | Mapping[str, Any],
    payload: Any,
    created_utc: str,
    source_kind: str,
    metadata: Mapping[str, Any] | None = None,
) -> CanonicalReceipt:
    """Create a deterministic unsigned SHA-256 receipt bound to a protocol manifest."""
    if not receipt_id.strip():
        raise ValueError("receipt_id must be non-empty.")
    if not artifact_kind.strip():
        raise ValueError("artifact_kind must be non-empty.")
    manifest_obj = (
        protocol_manifest.to_dict()
        if isinstance(protocol_manifest, ProtocolManifest)
        else dict(protocol_manifest)
    )
    return CanonicalReceipt(
        receipt_id=receipt_id,
        artifact_kind=artifact_kind,
        protocol_manifest_sha256=sha256_canonical(manifest_obj),
        payload_sha256=sha256_canonical(payload),
        created_utc=created_utc,
        source_kind=source_kind,
        metadata=dict(metadata or {}),
    )


def verify_canonical_receipt(
    receipt: CanonicalReceipt,
    *,
    payload: Any,
    expected_protocol_manifest_sha256: str | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Verify internal consistency of an unsigned canonical SHA-256 receipt.

    Origin unauthenticated: SHA-256 hashes do not prevent a malicious producer from
    constructing a fresh self-consistent unsigned receipt.
    """
    codes: list[str] = []
    if sha256_canonical(payload) != receipt.payload_sha256:
        codes.append("RECEIPT_PAYLOAD_HASH_MISMATCH")
    if (
        expected_protocol_manifest_sha256 is not None
        and receipt.protocol_manifest_sha256 != expected_protocol_manifest_sha256
    ):
        codes.append("RECEIPT_MANIFEST_HASH_MISMATCH")
    return (len(codes) == 0), tuple(codes)


def validate_bulk_manifest_ready(manifest_payload: Mapping[str, Any]) -> None:
    """Refuse bulk scoring unless required seeds, ID lists, hashes, and pilot gate are present (LK-9)."""
    required_fields = (
        "master_seed",
        "dataset_version",
        "prompt_sha256",
        "taxonomy_sha256",
    )
    missing = [k for k in required_fields if manifest_payload.get(k) in (None, "")]
    if missing:
        raise ValueError(f"Bulk run refused: manifest missing required fields {missing}.")

    id_lists = manifest_payload.get("partition_ids")
    id_hashes = manifest_payload.get("partition_hashes")
    for part in ("cal_a", "cal_b", "test"):
        has_list = (
            isinstance(id_lists, Mapping)
            and isinstance(id_lists.get(part), (list, tuple))
            and len(id_lists[part]) > 0
        )
        has_hash = (
            isinstance(id_hashes, Mapping)
            and is_valid_sha256_hex(id_hashes.get(part))
        )
        if not (has_list or has_hash):
            raise ValueError(
                f"Bulk run refused: manifest missing ID list or SHA-256 hash for partition {part!r}."
            )
    if manifest_payload.get("pilot_audit_passed") is not True:
        raise ValueError("Bulk run refused: pilot_audit_passed must be explicitly True.")


@dataclass(frozen=True)
class StoredVerdictRecord:
    """Stored record + verdict pair checked by the unsigned internal-consistency verifier."""

    record_dict: dict[str, Any]
    stored_verdict: dict[str, Any]
    evaluated_at_utc: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_dict": self.record_dict,
            "stored_verdict": self.stored_verdict,
            "evaluated_at_utc": self.evaluated_at_utc,
        }


@dataclass(frozen=True)
class ArtifactBundle:
    """Self-contained unsigned bundle of protocol, taxonomy, prompt, calibration, contract, and verdicts."""

    manifest: dict[str, Any]
    taxonomy: dict[str, Any]
    prompt: dict[str, Any]
    calibration_artifact: dict[str, Any]
    contract: dict[str, Any]
    artifact_hashes: dict[str, str]
    stored_verdicts: tuple[StoredVerdictRecord, ...] = ()
    unsigned_hash_disclaimer: str = UNSIGNED_HASH_DISCLAIMER


@dataclass(frozen=True)
class VerificationIssue:
    code: str
    artifact: str
    message: str


@dataclass(frozen=True)
class VerificationReport:
    """Result of unsigned internal-consistency & verdict-recomputation checks.

    Passing indicates internal consistency verified; origin unauthenticated — SHA-256
    hashes do not prevent a malicious producer from constructing a fresh self-consistent
    unsigned bundle.
    """

    passed: bool
    issues: tuple[VerificationIssue, ...]
    checked_hashes: dict[str, bool]
    verdicts_checked: int
    verdicts_matched: int
    unsigned_hash_disclaimer: str = UNSIGNED_HASH_DISCLAIMER
    summary_codes: tuple[str, ...] = field(default_factory=tuple)
    integrity_status: str = INTEGRITY_STATUS_FAILED
    integrity_message: str = INTEGRITY_MESSAGE_FAILED

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "integrity_status": self.integrity_status,
            "integrity_message": self.integrity_message,
            "issues": [
                {"code": i.code, "artifact": i.artifact, "message": i.message}
                for i in self.issues
            ],
            "checked_hashes": dict(self.checked_hashes),
            "verdicts_checked": self.verdicts_checked,
            "verdicts_matched": self.verdicts_matched,
            "summary_codes": list(self.summary_codes),
            "unsigned_hash_disclaimer": self.unsigned_hash_disclaimer,
        }


def build_artifact_bundle(
    *,
    manifest: ProtocolManifest,
    taxonomy: dict[str, Any],
    prompt: dict[str, Any],
    calibration_artifact: dict[str, Any],
    contract: StatisticalDecisionContract,
    stored_verdicts: Sequence[StoredVerdictRecord] = (),
) -> ArtifactBundle:
    """Construct an unsigned `ArtifactBundle` with canonical SHA-256 fingerprints."""
    manifest_dict = manifest.to_dict()
    contract_dict = contract.to_dict()
    hashes = {
        "manifest": sha256_canonical(manifest_dict),
        "taxonomy": sha256_canonical(taxonomy),
        "prompt": sha256_canonical(prompt),
        "calibration_artifact": sha256_canonical(calibration_artifact),
        "contract": sha256_canonical(contract_dict),
    }
    return ArtifactBundle(
        manifest=manifest_dict,
        taxonomy=dict(taxonomy),
        prompt=dict(prompt),
        calibration_artifact=dict(calibration_artifact),
        contract=contract_dict,
        artifact_hashes=hashes,
        stored_verdicts=tuple(stored_verdicts),
    )


def _float_or_none_close(a: Any, b: Any, *, tol: float = 1e-9) -> bool:
    if a is None and b is None:
        return True
    if not is_finite_real(a) or not is_finite_real(b):
        return False
    return abs(float(a) - float(b)) <= tol


def _values_equal_strict(a: Any, b: Any) -> bool:
    """Compare values without conflating bool with int/float."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if is_finite_real(a) and is_finite_real(b):
        return abs(float(a) - float(b)) <= 1e-9
    return a == b


def _dicts_equal_strict(a: Any, b: Any) -> bool:
    if not isinstance(a, Mapping) or not isinstance(b, Mapping):
        return False
    if set(a.keys()) != set(b.keys()):
        return False
    for k in a.keys():
        va, vb = a[k], b[k]
        if isinstance(va, Mapping) or isinstance(vb, Mapping):
            if not _dicts_equal_strict(va, vb):
                return False
        elif isinstance(va, (list, tuple)) and isinstance(vb, (list, tuple)):
            if len(va) != len(vb) or not all(_values_equal_strict(x, y) for x, y in zip(va, vb)):
                return False
        elif not _values_equal_strict(va, vb):
            return False
    return True


def verify_artifact_bundle(
    bundle: ArtifactBundle,
    *,
    now_utc: str | None = None,
) -> VerificationReport:
    """Verify internal consistency of an unsigned bundle (hashes, bindings, screening math, verdicts).

    Validates ALL security-relevant fields including `execution_authorization`,
    protocol/model/taxonomy/dataset/calibration bindings, required fields, exact
    Clopper-Pearson bounds, evidence allowlists, and recomputed `decide()` verdicts.

    Trust model: Passing means internal consistency verified; origin unauthenticated —
    SHA-256 hashes do not prevent a malicious producer from constructing a fresh
    self-consistent unsigned bundle.
    """
    issues: list[VerificationIssue] = []
    checked_hashes: dict[str, bool] = {}

    components: dict[str, Any] = {
        "manifest": bundle.manifest,
        "taxonomy": bundle.taxonomy,
        "prompt": bundle.prompt,
        "calibration_artifact": bundle.calibration_artifact,
        "contract": bundle.contract,
    }

    # 1. Verify component types and canonical SHA-256 fingerprints.
    computed_hashes: dict[str, str | None] = {}
    for name, payload in components.items():
        if not isinstance(payload, Mapping):
            checked_hashes[name] = False
            computed_hashes[name] = None
            issues.append(
                VerificationIssue(
                    code="MISSING_REQUIRED_FIELD",
                    artifact=name,
                    message=f"Component {name!r} must be a mapping.",
                )
            )
            continue
        try:
            actual_hash = sha256_canonical(payload)
        except (TypeError, ValueError) as exc:
            checked_hashes[name] = False
            computed_hashes[name] = None
            issues.append(
                VerificationIssue(
                    code="ARTIFACT_CANONICALIZATION_FAILED",
                    artifact=name,
                    message=f"Component {name!r} is not canonically serializable: {exc}",
                )
            )
            continue

        computed_hashes[name] = actual_hash
        expected_hash = (
            bundle.artifact_hashes.get(name)
            if isinstance(bundle.artifact_hashes, Mapping)
            else None
        )
        if not is_valid_sha256_hex(expected_hash):
            checked_hashes[name] = False
            issues.append(
                VerificationIssue(
                    code="ARTIFACT_HASH_MISSING",
                    artifact=name,
                    message=f"Missing or malformed stored SHA-256 hash for {name}.",
                )
            )
        elif expected_hash != actual_hash:
            checked_hashes[name] = False
            issues.append(
                VerificationIssue(
                    code="ARTIFACT_HASH_MISMATCH",
                    artifact=name,
                    message=f"Stored hash {expected_hash[:12]} != recomputed {actual_hash[:12]}.",
                )
            )
        else:
            checked_hashes[name] = True

    manifest = bundle.manifest if isinstance(bundle.manifest, Mapping) else {}
    taxonomy = bundle.taxonomy if isinstance(bundle.taxonomy, Mapping) else {}
    prompt = bundle.prompt if isinstance(bundle.prompt, Mapping) else {}
    cal_art = bundle.calibration_artifact if isinstance(bundle.calibration_artifact, Mapping) else {}
    contract = bundle.contract if isinstance(bundle.contract, Mapping) else {}

    # 2. Validate mandatory required fields across manifest, taxonomy, prompt, calibration_artifact.
    for req_key in _REQUIRED_MANIFEST_FIELDS:
        if req_key not in manifest or manifest[req_key] in (None, ""):
            issues.append(
                VerificationIssue(
                    code="MISSING_REQUIRED_FIELD",
                    artifact="manifest",
                    message=f"Manifest missing required field {req_key!r}.",
                )
            )
    for req_str in (
        "protocol_version",
        "model_id",
        "taxonomy_id",
        "dataset_name",
        "dataset_version",
        "algorithm_version",
        "calibration_version",
    ):
        if req_str in manifest and is_placeholder_string(manifest.get(req_str)):
            issues.append(
                VerificationIssue(
                    code="INVALID_OR_PLACEHOLDER_BINDING",
                    artifact="manifest",
                    message=f"Manifest field {req_str!r} is empty or placeholder: {manifest.get(req_str)!r}.",
                )
            )

    if is_placeholder_string(taxonomy.get("taxonomy_id")) or not isinstance(
        taxonomy.get("criteria"), Mapping
    ) or len(taxonomy["criteria"]) == 0:
        issues.append(
            VerificationIssue(
                code="MISSING_REQUIRED_FIELD",
                artifact="taxonomy",
                message="Taxonomy must contain non-placeholder 'taxonomy_id' and non-empty 'criteria'.",
            )
        )

    if is_placeholder_string(prompt.get("question_id")) or not isinstance(
        prompt.get("instructions"), str
    ) or not prompt["instructions"].strip():
        issues.append(
            VerificationIssue(
                code="MISSING_REQUIRED_FIELD",
                artifact="prompt",
                message="Prompt must contain non-empty 'question_id' and 'instructions'.",
            )
        )

    for req_key in _REQUIRED_CALIBRATION_FIELDS:
        if req_key not in cal_art or cal_art[req_key] in (None, ""):
            issues.append(
                VerificationIssue(
                    code="MISSING_REQUIRED_FIELD",
                    artifact="calibration_artifact",
                    message=f"Calibration artifact missing required field {req_key!r}.",
                )
            )
    if "languages" in cal_art and not isinstance(cal_art.get("languages"), Mapping):
        issues.append(
            VerificationIssue(
                code="MISSING_REQUIRED_FIELD",
                artifact="calibration_artifact",
                message="Calibration artifact 'languages' must be a mapping.",
            )
        )

    # 3. Verify taxonomy, prompt, manifest, and calibration canonical hash bindings.
    actual_tax_hash = computed_hashes.get("taxonomy")
    actual_prompt_hash = computed_hashes.get("prompt")
    actual_manifest_hash = computed_hashes.get("manifest")
    actual_cal_hash = computed_hashes.get("calibration_artifact")

    if (
        actual_tax_hash is None
        or actual_tax_hash != manifest.get("taxonomy_sha256")
        or actual_tax_hash != contract.get("taxonomy_sha256")
    ):
        issues.append(
            VerificationIssue(
                code="TAXONOMY_HASH_MISMATCH",
                artifact="taxonomy",
                message="Taxonomy canonical hash disagrees with manifest or contract binding.",
            )
        )

    if (
        actual_prompt_hash is None
        or actual_prompt_hash != manifest.get("prompt_sha256")
        or actual_prompt_hash != contract.get("prompt_sha256")
    ):
        issues.append(
            VerificationIssue(
                code="PROMPT_HASH_MISMATCH",
                artifact="prompt",
                message="Prompt canonical hash disagrees with manifest or contract binding.",
            )
        )

    # 4. Verify ALL protocol, model, taxonomy, dataset, and calibration bindings across artifacts.
    binding_checks = [
        ("model_id", manifest.get("model_id"), contract.get("model_id")),
        ("taxonomy_id", manifest.get("taxonomy_id"), contract.get("taxonomy_id")),
        ("dataset_version", manifest.get("dataset_version"), contract.get("dataset_version")),
        ("algorithm_version", manifest.get("algorithm_version"), contract.get("algorithm_version")),
        ("calibration_version", manifest.get("calibration_version"), contract.get("calibration_version")),
        ("protocol_manifest_sha256", actual_manifest_hash, contract.get("protocol_manifest_sha256")),
        ("calibration_sha256", actual_cal_hash, contract.get("calibration_sha256")),
        ("risk_target", manifest.get("risk_target"), contract.get("risk_target")),
        ("conformal_alpha", manifest.get("conformal_alpha"), contract.get("conformal_alpha")),
        ("conformal_method", manifest.get("conformal_primary_method"), contract.get("conformal_method")),
        ("simultaneous_fwer", manifest.get("simultaneous_fwer"), contract.get("simultaneous_fwer")),
    ]
    for field_name, exp_val, got_val in binding_checks:
        if exp_val is None or got_val is None or not _values_equal_strict(exp_val, got_val):
            issues.append(
                VerificationIssue(
                    code="VERSION_BINDING_MISMATCH",
                    artifact="contract",
                    message=f"Binding mismatch for {field_name}: expected {exp_val!r}, got {got_val!r}.",
                )
            )

    if taxonomy.get("taxonomy_id") != manifest.get("taxonomy_id"):
        issues.append(
            VerificationIssue(
                code="VERSION_BINDING_MISMATCH",
                artifact="taxonomy",
                message=(
                    f"Taxonomy taxonomy_id={taxonomy.get('taxonomy_id')!r} != "
                    f"manifest taxonomy_id={manifest.get('taxonomy_id')!r}."
                ),
            )
        )

    for field_name in ("model_id", "taxonomy_id", "dataset_version", "calibration_version"):
        cal_val = cal_art.get(field_name)
        man_val = manifest.get(field_name)
        if cal_val is None or man_val is None or cal_val != man_val:
            issues.append(
                VerificationIssue(
                    code="VERSION_BINDING_MISMATCH",
                    artifact="calibration_artifact",
                    message=f"Calibration {field_name}={cal_val!r} != manifest {man_val!r}.",
                )
            )

    # Enforce frozen risk target (0.05) and valid conformal method/fwer on manifest and contract.
    man_risk = manifest.get("risk_target")
    con_risk = contract.get("risk_target")
    if (
        not is_finite_real(man_risk)
        or not is_finite_real(con_risk)
        or not math.isclose(float(man_risk), FROZEN_RISK_TARGET, rel_tol=0.0, abs_tol=1e-12)
        or not math.isclose(float(con_risk), FROZEN_RISK_TARGET, rel_tol=0.0, abs_tol=1e-12)
    ):
        issues.append(
            VerificationIssue(
                code="INVALID_RISK_TARGET",
                artifact="contract",
                message=f"Frozen risk_target must equal {FROZEN_RISK_TARGET}; got manifest={man_risk!r}, contract={con_risk!r}.",
            )
        )

    if manifest.get("taxonomy_id") == "massive-1.1-intents-60" and (
        manifest.get("conformal_primary_method") != "aps" or manifest.get("conformal_alpha") != 0.10
    ):
        issues.append(VerificationIssue(
            code="INVALID_PRIMARY_CONFORMAL_CONFIGURATION", artifact="manifest",
            message="P0 requires APS at alpha=0.10.",
        ))
    if manifest.get("conformal_primary_method") not in ALLOWED_CONFORMAL_METHODS:
        issues.append(
            VerificationIssue(
                code="VERSION_BINDING_MISMATCH",
                artifact="manifest",
                message=f"Invalid conformal_primary_method={manifest.get('conformal_primary_method')!r}.",
            )
        )

    # 5. Verify contract staleness (fail closed if expires_utc or now_utc missing).
    expires_utc = contract.get("expires_utc")
    created_utc = contract.get("created_utc")
    if expires_utc is None:
        issues.append(
            VerificationIssue(
                code="MISSING_CONTRACT_EXPIRY",
                artifact="contract",
                message="Contract missing required expires_utc binding.",
            )
        )
    elif now_utc is None:
        issues.append(
            VerificationIssue(
                code="MISSING_EVALUATION_TIMESTAMP",
                artifact="contract",
                message="Evaluation timestamp now_utc is required when contract expires_utc is set.",
            )
        )
    else:
        try:
            now_dt = parse_iso_utc(now_utc)
            exp_dt = parse_iso_utc(expires_utc)
            created_dt = parse_iso_utc(created_utc)
            if now_dt > exp_dt:
                issues.append(
                    VerificationIssue(
                        code="STALE_CALIBRATION",
                        artifact="contract",
                        message=f"Evaluation time {now_utc} exceeds contract expires_utc {expires_utc}.",
                    )
                )
            elif now_dt < created_dt:
                issues.append(
                    VerificationIssue(
                        code="EVALUATION_BEFORE_CONTRACT_CREATION",
                        artifact="contract",
                        message=f"Evaluation time {now_utc} precedes contract created_utc {created_utc}.",
                    )
                )
        except ValueError:
            issues.append(
                VerificationIssue(
                    code="STALE_CALIBRATION",
                    artifact="contract",
                    message="Invalid ISO-8601 timestamp format for staleness verification.",
                )
            )

    # 6. Recompute policy consistency and exact Clopper-Pearson screening math.
    cal_langs = cal_art.get("languages") if isinstance(cal_art.get("languages"), Mapping) else {}
    contract_langs = (
        contract.get("language_policies")
        if isinstance(contract.get("language_policies"), Mapping)
        else {}
    )
    if not isinstance(contract.get("language_policies"), Mapping):
        issues.append(
            VerificationIssue(
                code="MISSING_REQUIRED_FIELD",
                artifact="contract",
                message="Contract missing required 'language_policies' mapping.",
            )
        )

    for lang, policy in contract_langs.items():
        if not isinstance(policy, Mapping):
            issues.append(
                VerificationIssue(
                    code="CONTRACT_DESERIALIZATION_FAILED",
                    artifact=f"contract.language_policies.{lang}",
                    message="Policy entry must be a mapping.",
                )
            )
            continue

        if lang not in cal_langs or not isinstance(cal_langs[lang], Mapping):
            issues.append(
                VerificationIssue(
                    code="MISSING_CALIBRATION_BINDING",
                    artifact=f"contract.language_policies.{lang}",
                    message=f"Language {lang!r} in contract is missing from calibration_artifact.languages.",
                )
            )
        else:
            cal_entry = cal_langs[lang]
            if not _values_equal_strict(policy.get("threshold"), cal_entry.get("threshold")):
                issues.append(
                    VerificationIssue(
                        code="POLICY_THRESHOLD_MISMATCH",
                        artifact=f"contract.language_policies.{lang}",
                        message=(
                            f"Contract threshold {policy.get('threshold')!r} != "
                            f"calibration artifact threshold {cal_entry.get('threshold')!r}."
                        ),
                    )
                )
            if policy.get("screening_status") != cal_entry.get("screening_status"):
                issues.append(
                    VerificationIssue(
                        code="SCREENING_VERDICT_RECOMPUTATION_MISMATCH",
                        artifact=f"contract.language_policies.{lang}",
                        message="Contract screening_status disagrees with calibration artifact.",
                    )
                )
            for sub_field in _POLICY_COMPARISON_FIELDS:
                if sub_field in cal_entry or sub_field in policy:
                    if not _values_equal_strict(policy.get(sub_field), cal_entry.get(sub_field)):
                        issues.append(
                            VerificationIssue(
                                code="CALIBRATION_POLICY_BINDING_MISMATCH",
                                artifact=f"contract.language_policies.{lang}",
                                message=(
                                    f"Contract {sub_field}={policy.get(sub_field)!r} != "
                                    f"calibration artifact {sub_field}={cal_entry.get(sub_field)!r}."
                                ),
                            )
                        )

        # Recompute Clopper-Pearson upper bound directly from k, m, delta.
        m_raw = policy.get("screening_accepted_count")
        k_raw = policy.get("screening_error_count")
        delta_raw = policy.get("screening_delta")
        stored_ub_raw = policy.get("screening_upper_bound")
        stored_status = policy.get("screening_status")

        if (
            not is_strict_int(m_raw)
            or not is_strict_int(k_raw)
            or m_raw < 0
            or k_raw < 0
            or k_raw > m_raw
            or not is_finite_real(delta_raw)
            or not (0.0 < float(delta_raw) <= FROZEN_MAX_SCREENING_DELTA)
            or not is_finite_real(stored_ub_raw)
        ):
            issues.append(
                VerificationIssue(
                    code="SCREENING_VERDICT_RECOMPUTATION_MISMATCH",
                    artifact=f"contract.language_policies.{lang}",
                    message="Invalid screening counts, delta, or upper bound parameters.",
                )
            )
            continue

        recomputed_ub = clopper_pearson_upper_bound(k_raw, m_raw, float(delta_raw))
        stored_ub = float(stored_ub_raw)
        if abs(stored_ub - recomputed_ub) > SCREENING_BOUND_TOLERANCE:
            issues.append(
                VerificationIssue(
                    code="SCREENING_VERDICT_RECOMPUTATION_MISMATCH",
                    artifact=f"contract.language_policies.{lang}",
                    message=f"Stored upper bound {stored_ub:.6f} != recomputed {recomputed_ub:.6f}.",
                )
            )
        recomputed_passed = (m_raw > 0) and (recomputed_ub <= FROZEN_RISK_TARGET)
        if stored_status == "SCREENING_PASSED":
            if not recomputed_passed:
                issues.append(
                    VerificationIssue(
                        code="SCREENING_VERDICT_RECOMPUTATION_MISMATCH",
                        artifact=f"contract.language_policies.{lang}",
                        message="Stored status is SCREENING_PASSED but recomputed Clopper-Pearson bound fails.",
                    )
                )
            if policy.get("evidence_tag") not in CERTIFIABLE_POLICY_EVIDENCE_TAGS:
                issues.append(
                    VerificationIssue(
                        code="NON_VERIFIED_EVIDENCE_SCREENING_PASSED",
                        artifact=f"contract.language_policies.{lang}",
                        message=(
                            f"Stored status is SCREENING_PASSED for non-allowlisted evidence_tag "
                            f"{policy.get('evidence_tag')!r}."
                        ),
                    )
                )
            if not is_valid_sha256_hex(policy.get("screening_record_ids_sha256")):
                issues.append(
                    VerificationIssue(
                        code="MISSING_OR_INVALID_SCREENING_EVIDENCE_BINDING",
                        artifact=f"contract.language_policies.{lang}",
                        message="SCREENING_PASSED requires valid 64-hex screening_record_ids_sha256.",
                    )
                )

    # 7. Deserialize contract and independently recompute ALL stored verdicts via pure decide().
    verdicts_checked = 0
    verdicts_matched = 0
    try:
        contract_obj = StatisticalDecisionContract.from_dict(contract)
    except Exception as exc:
        contract_obj = None
        issues.append(
            VerificationIssue(
                code="CONTRACT_DESERIALIZATION_FAILED",
                artifact="contract",
                message=str(exc),
            )
        )

    for idx, item in enumerate(bundle.stored_verdicts):
        verdicts_checked += 1
        artifact_label = f"stored_verdicts[{idx}]"
        stored = item.stored_verdict
        if not isinstance(stored, Mapping):
            issues.append(
                VerificationIssue(
                    code="STORED_VERDICT_MISSING_FIELDS",
                    artifact=artifact_label,
                    message="Stored verdict must be a mapping.",
                )
            )
            continue

        # Always inspect execution_authorization explicitly even if other fields fail.
        stored_exec = stored.get("execution_authorization")
        exec_auth_failed = False
        if not isinstance(stored_exec, Mapping):
            exec_auth_failed = True
            issues.append(
                VerificationIssue(
                    code="EXECUTION_AUTHORIZATION_VIOLATION",
                    artifact=artifact_label,
                    message="Stored verdict missing required execution_authorization mapping.",
                )
            )
        elif (
            stored_exec.get("can_execute_external_action") is not False
            or stored_exec.get("requires_external_policy_gate") is not True
        ):
            exec_auth_failed = True
            issues.append(
                VerificationIssue(
                    code="EXECUTION_AUTHORIZATION_VIOLATION",
                    artifact=artifact_label,
                    message=(
                        "Stored verdict violates execution authorization boundary: "
                        f"can_execute_external_action={stored_exec.get('can_execute_external_action')!r}, "
                        f"requires_external_policy_gate={stored_exec.get('requires_external_policy_gate')!r}."
                    ),
                )
            )

        missing_verdict_keys = sorted(_REQUIRED_STORED_VERDICT_KEYS - set(stored.keys()))
        extra_verdict_keys = sorted(set(stored.keys()) - _REQUIRED_STORED_VERDICT_KEYS)
        if missing_verdict_keys:
            issues.append(
                VerificationIssue(
                    code="STORED_VERDICT_MISSING_FIELDS",
                    artifact=artifact_label,
                    message=f"Stored verdict missing required fields: {missing_verdict_keys}.",
                )
            )
        if extra_verdict_keys:
            issues.append(
                VerificationIssue(
                    code="STORED_VERDICT_UNEXPECTED_FIELDS",
                    artifact=artifact_label,
                    message=f"Stored verdict contains unexpected fields: {extra_verdict_keys}.",
                )
            )

        rec_dict = item.record_dict
        prov_dict = rec_dict.get("provenance") if isinstance(rec_dict, Mapping) else None
        if (
            not isinstance(prov_dict, Mapping)
            or not prov_dict.get("model_id")
            or not prov_dict.get("source_kind")
        ):
            issues.append(
                VerificationIssue(
                    code="MISSING_PROVENANCE",
                    artifact=artifact_label,
                    message="Record missing required provenance fields (model_id, source_kind).",
                )
            )
            continue

        try:
            rec_obj = ProbabilityRecord.from_dict(rec_dict)
        except (ProbabilityValidationError, KeyError, TypeError, ValueError) as exc:
            issues.append(
                VerificationIssue(
                    code="INVALID_STORED_RECORD",
                    artifact=artifact_label,
                    message=str(exc),
                )
            )
            continue

        recomputed = decide(
            rec_obj,
            contract_obj,
            now_utc=item.evaluated_at_utc or now_utc,
            expected_taxonomy_sha256=actual_tax_hash,
            expected_prompt_sha256=actual_prompt_hash,
            expected_protocol_manifest_sha256=actual_manifest_hash,
        )
        recomputed_dict = recomputed.to_dict()

        # Check exact execution_authorization match against recomputed boundary object.
        if not exec_auth_failed and not _dicts_equal_strict(
            stored_exec, recomputed_dict["execution_authorization"]
        ):
            exec_auth_failed = True
            issues.append(
                VerificationIssue(
                    code="EXECUTION_AUTHORIZATION_VIOLATION",
                    artifact=artifact_label,
                    message="Stored execution_authorization differs from recomputed boundary metadata.",
                )
            )

        outcome_ok = stored.get("outcome") == recomputed_dict["outcome"]
        cert_ok = (
            type(stored.get("is_certified_accept")) is bool
            and stored.get("is_certified_accept") == recomputed_dict["is_certified_accept"]
        )
        reasons_ok = (
            isinstance(stored.get("reason_codes"), (list, tuple))
            and list(stored["reason_codes"]) == recomputed_dict["reason_codes"]
        )
        label_ok = stored.get("recommended_label") == recomputed_dict["recommended_label"]
        pset_ok = (
            isinstance(stored.get("prediction_set"), (list, tuple))
            and list(stored["prediction_set"]) == recomputed_dict["prediction_set"]
        )
        pset_size_ok = (
            is_strict_int(stored.get("prediction_set_size"))
            and stored.get("prediction_set_size") == recomputed_dict["prediction_set_size"]
        )
        conf_cal_ok = (
            type(stored.get("conformal_calibrated")) is bool
            and stored.get("conformal_calibrated") == recomputed_dict["conformal_calibrated"]
        )
        top_p_ok = _float_or_none_close(stored.get("top_probability"), recomputed_dict["top_probability"])
        rescaled_ok = _float_or_none_close(
            stored.get("rescaled_confidence"), recomputed_dict["rescaled_confidence"]
        )
        refs_ok = _dicts_equal_strict(
            stored.get("evidence_references"), recomputed_dict["evidence_references"]
        )
        disclaimer_ok = stored.get("disclaimer") == recomputed_dict["disclaimer"]

        all_fields_ok = (
            not exec_auth_failed
            and not missing_verdict_keys
            and not extra_verdict_keys
            and outcome_ok
            and cert_ok
            and reasons_ok
            and label_ok
            and pset_ok
            and pset_size_ok
            and conf_cal_ok
            and top_p_ok
            and rescaled_ok
            and refs_ok
            and disclaimer_ok
        )
        if all_fields_ok:
            verdicts_matched += 1
        elif not exec_auth_failed or not (outcome_ok and cert_ok and reasons_ok and label_ok and pset_ok):
            mismatched_fields = [
                name
                for name, ok in (
                    ("outcome", outcome_ok),
                    ("is_certified_accept", cert_ok),
                    ("reason_codes", reasons_ok),
                    ("recommended_label", label_ok),
                    ("prediction_set", pset_ok),
                    ("prediction_set_size", pset_size_ok),
                    ("conformal_calibrated", conf_cal_ok),
                    ("top_probability", top_p_ok),
                    ("rescaled_confidence", rescaled_ok),
                    ("evidence_references", refs_ok),
                    ("disclaimer", disclaimer_ok),
                )
                if not ok
            ]
            if mismatched_fields:
                issues.append(
                    VerificationIssue(
                        code="STORED_VERDICT_MISMATCH",
                        artifact=artifact_label,
                        message=(
                            f"Stored verdict mismatch on fields {mismatched_fields}: "
                            f"stored=({stored.get('outcome')}, cert={stored.get('is_certified_accept')}) "
                            f"!= recomputed=({recomputed.outcome.value}, cert={recomputed.is_certified_accept})."
                        ),
                    )
                )

    passed = len(issues) == 0
    summary_codes = tuple(dict.fromkeys(i.code for i in issues))
    return VerificationReport(
        passed=passed,
        issues=tuple(issues),
        checked_hashes=checked_hashes,
        verdicts_checked=verdicts_checked,
        verdicts_matched=verdicts_matched,
        summary_codes=summary_codes,
        integrity_status=INTEGRITY_STATUS_PASSED if passed else INTEGRITY_STATUS_FAILED,
        integrity_message=INTEGRITY_MESSAGE_PASSED if passed else INTEGRITY_MESSAGE_FAILED,
    )
