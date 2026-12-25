"""ConformaIndic — Day 1 Sarvam Prism integration and validation package."""

from conformaindic.baseline import (
    BASELINE_DISCLAIMER,
    BASELINE_LABEL,
    PreliminaryReviewAssessment,
    assess_preliminary_review,
    normalized_entropy,
    predictive_entropy,
    top_two_margin,
)
from conformaindic.prism_client import (
    DECISIONS_PATH,
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    HARD_MAX_CALLS,
    BudgetCapError,
    PrismAPIError,
    PrismAuthError,
    PrismClientError,
    PrismQuotaError,
    SarvamPrismClient,
    build_choice_request,
)
from conformaindic.validation import (
    PrismValidationError,
    UsageInfo,
    ValidatedChoiceDecision,
    validate_choice_response,
)

__version__ = "0.1.0-day1"

__all__ = [
    "__version__",
    "BASELINE_LABEL",
    "BASELINE_DISCLAIMER",
    "PreliminaryReviewAssessment",
    "assess_preliminary_review",
    "predictive_entropy",
    "normalized_entropy",
    "top_two_margin",
    "DEFAULT_BASE_URL",
    "DECISIONS_PATH",
    "DEFAULT_MODEL",
    "HARD_MAX_CALLS",
    "PrismClientError",
    "PrismAuthError",
    "PrismQuotaError",
    "PrismAPIError",
    "BudgetCapError",
    "SarvamPrismClient",
    "build_choice_request",
    "PrismValidationError",
    "UsageInfo",
    "ValidatedChoiceDecision",
    "validate_choice_response",
]
