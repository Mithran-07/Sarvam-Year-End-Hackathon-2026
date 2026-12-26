"""ConformaIndic decision governance & integrity package (Research 4 A1 + Minimal A2).

Note: A3 (Collection Ledger) is intentionally deferred until after the live pilot
audit completes and before bulk inference begins.
"""

from conformaindic.governance.contracts import (
    EXECUTION_BOUNDARY_NOTE,
    ContractScreeningStatus,
    DecisionOutcome,
    DecisionResult,
    ExecutionAuthorization,
    LanguagePolicyContract,
    LanguageTier,
    StatisticalDecisionContract,
)
from conformaindic.governance.decision import DECISION_DISCLAIMER, decide
from conformaindic.governance.integrity import (
    UNSIGNED_HASH_DISCLAIMER,
    ArtifactBundle,
    CanonicalReceipt,
    ProtocolManifest,
    StoredVerdictRecord,
    VerificationIssue,
    VerificationReport,
    build_artifact_bundle,
    build_canonical_receipt,
    build_frozen_p0_protocol_manifest,
    canonical_json_bytes,
    sha256_canonical,
    verify_artifact_bundle,
    verify_canonical_receipt,
    validate_bulk_manifest_ready,
)

__all__ = [
    "EXECUTION_BOUNDARY_NOTE",
    "DECISION_DISCLAIMER",
    "UNSIGNED_HASH_DISCLAIMER",
    "LanguageTier",
    "ContractScreeningStatus",
    "DecisionOutcome",
    "ExecutionAuthorization",
    "LanguagePolicyContract",
    "StatisticalDecisionContract",
    "DecisionResult",
    "decide",
    "canonical_json_bytes",
    "sha256_canonical",
    "ProtocolManifest",
    "build_frozen_p0_protocol_manifest",
    "CanonicalReceipt",
    "build_canonical_receipt",
    "verify_canonical_receipt",
    "validate_bulk_manifest_ready",
    "StoredVerdictRecord",
    "ArtifactBundle",
    "VerificationIssue",
    "VerificationReport",
    "build_artifact_bundle",
    "verify_artifact_bundle",
]
