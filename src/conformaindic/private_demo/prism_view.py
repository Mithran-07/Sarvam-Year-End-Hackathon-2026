"""Typed, keyless presentation contract for the CP32 operator demo."""
from dataclasses import dataclass, replace
from enum import StrEnum
from hashlib import sha256
from uuid import UUID

from conformaindic.data.languages import PRIMARY_LANGUAGE_CODES
from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, get_taxonomy_criteria, TAXONOMY_ID_INTENTS_60
from conformaindic.governance.decision import decide
from conformaindic.science.probability import ProbabilityRecord, validate_p0_record


class Availability(StrEnum):
    OFFLINE_ONLY = "offline_only"
    APPROVAL_REQUIRED = "approval_required"
    READY = "ready"
    BLOCKED = "blocked"


class ExecutionState(StrEnum):
    DRAFT = "draft"
    RESERVED = "reserved"
    IN_FLIGHT = "in_flight"
    COMPLETED = "completed"
    FAILED = "failed"
    UNCERTAIN = "uncertain"


class Provenance(StrEnum):
    NONE = "none"
    OFFLINE_FIXTURE = "offline_fixture"
    LIVE_API = "live_api"


class Interpretation(StrEnum):
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid_evidence"
    CLEAR = "clear_uncertified"
    AMBIGUOUS = "ambiguous"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class PrismDemoRequest:
    request_id: UUID
    language: str
    text: str

    def __post_init__(self):
        if type(self.request_id) is not UUID or self.request_id.int == 0:
            raise ValueError("A unique request ID is required.")
        if type(self.language) is not str or self.language not in PRIMARY_LANGUAGE_CODES:
            raise ValueError("Choose Kannada, Tamil, Hindi or English.")
        if type(self.text) is not str or not self.text.strip() or len(self.text) > 500:
            raise ValueError("Enter 1–500 characters of nonblank text.")
        if any(ord(c) < 32 and c not in "\n\t" or 0xD800 <= ord(c) <= 0xDFFF for c in self.text):
            raise ValueError("Unsupported characters in request.")


@dataclass(frozen=True, slots=True)
class IntentScore:
    intent_id: str
    probability: float


@dataclass(frozen=True, slots=True)
class ReliabilityDecision:
    outcome: str
    reason_codes: tuple[str, ...]
    certified: bool = False
    execution_allowed: bool = False


@dataclass(frozen=True, slots=True)
class ClarificationOption:
    key: str
    label: str


@dataclass(frozen=True, slots=True)
class Clarification:
    question: str
    options: tuple[ClarificationOption, ...]
    human_selection: str | None = None


@dataclass(frozen=True, slots=True)
class EvidenceReceipt:
    operation_id: str
    manifest_sha256: str
    input_sha256: str
    prompt_sha256: str
    taxonomy_sha256: str
    response_sha256: str
    model: str
    timestamp_utc: str
    attempt: int
    provenance: Provenance


@dataclass(frozen=True, slots=True)
class DemoError:
    code: str
    message: str
    consumed: bool


@dataclass(frozen=True, slots=True)
class PrismDemoView:
    request: PrismDemoRequest
    availability: Availability = Availability.OFFLINE_ONLY
    state: ExecutionState = ExecutionState.DRAFT
    interpretation: Interpretation = Interpretation.UNAVAILABLE
    provenance: Provenance = Provenance.NONE
    probabilities: tuple[IntentScore, ...] | None = None
    decision: ReliabilityDecision | None = None
    clarification: Clarification | None = None
    receipt: EvidenceReceipt | None = None
    error: DemoError | None = None
    attempts_remaining: int = 0


# Presentation rules only. These are not calibrated thresholds or routing rules.
# Each pair describes two ways to interpret a request about the same object.
CLARIFIABLE_PAIRS = frozenset({
    frozenset(("alarm_set", "alarm_query")),
    frozenset(("calendar_set", "calendar_query")),
    frozenset(("email_query", "email_sendemail")),
    frozenset(("takeaway_order", "takeaway_query")),
})


def _interpret(scores: tuple[IntentScore, ...]) -> tuple[Interpretation, Clarification | None]:
    first, second = scores[:2]
    if first.probability >= 0.80:
        return Interpretation.CLEAR, None
    pair = frozenset((first.intent_id, second.intent_id))
    if (pair not in CLARIFIABLE_PAIRS or second.probability < 0.20
            or first.probability - second.probability > 0.15
            or first.probability + second.probability < 0.75):
        return Interpretation.UNRESOLVED, None
    labels = get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60)
    choices = (
        ClarificationOption(first.intent_id, labels[first.intent_id]),
        ClarificationOption(second.intent_id, labels[second.intent_id]),
        ClarificationOption("neither", "Neither of these"),
        ClarificationOption("unresolved", "Leave unresolved"),
    )
    return Interpretation.AMBIGUOUS, Clarification("Which meaning did you intend?", choices)


def present(request: PrismDemoRequest, record: ProbabilityRecord, receipt: EvidenceReceipt) -> PrismDemoView:
    validate_p0_record(record)
    source = Provenance(record.provenance.source_kind)
    if (source not in (Provenance.LIVE_API, Provenance.OFFLINE_FIXTURE)
            or source != receipt.provenance or record.record_id != str(request.request_id)
            or receipt.operation_id != record.record_id
            or receipt.input_sha256 != sha256(request.text.encode("utf-8")).hexdigest()
            or record.language != request.language or record.expected_options != MASSIVE_60_INTENTS
            or record.provenance.model_id != receipt.model
            or record.provenance.prompt_sha256 != receipt.prompt_sha256):
        raise ValueError("Mismatched evidence.")
    outcome = decide(record, contract=None)
    if (outcome.outcome.value != "REVIEW" or outcome.is_certified_accept or outcome.conformal_calibrated
            or outcome.execution_authorization.can_execute_external_action):
        raise ValueError("Unexpected decision.")
    scores = tuple(IntentScore(label, p) for label, p in record.ranked_options())
    interpretation, clarification = _interpret(scores)
    return PrismDemoView(
        request, availability=Availability.READY if source is Provenance.LIVE_API else Availability.OFFLINE_ONLY,
        state=ExecutionState.COMPLETED, interpretation=interpretation, provenance=source,
        probabilities=scores, decision=ReliabilityDecision(outcome.outcome.value, outcome.reason_codes),
        clarification=clarification, receipt=receipt,
    )


def select(view: PrismDemoView, choice: str) -> PrismDemoView:
    question = view.clarification
    if question is None or choice not in {option.key for option in question.options}:
        raise ValueError("Choose one of the offered options.")
    return replace(view, clarification=replace(question, human_selection=choice))


def unsupported(request: PrismDemoRequest) -> PrismDemoView:
    """Explicit operator scope check. A forced choice cannot detect arbitrary out-of-domain text."""
    return PrismDemoView(
        request, availability=Availability.BLOCKED, interpretation=Interpretation.UNSUPPORTED,
        error=DemoError("UNSUPPORTED", "Outside the supported single-intent scope. Edit the request.", False),
    )
