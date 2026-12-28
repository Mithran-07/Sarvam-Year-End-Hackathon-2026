"""Fixed synthetic examples only. No client, worker import or free-text parameter."""
from uuid import UUID

from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60
from conformaindic.governance.integrity import canonical_json_bytes
from conformaindic.prism_client import DEFAULT_MODEL
from conformaindic.science.probability import ResponseProvenance, from_validated_choice_decision
from conformaindic.validation import validate_choice_response

from .prism_request import Manifest, QUESTION, sha
from .prism_view import EvidenceReceipt, PrismDemoRequest, PrismDemoView, Provenance, present

EXAMPLES = {
    "clear": (PrismDemoRequest(UUID(int=1), "en-US", "What is the weather tomorrow?"),
              "weather_query", "datetime_query", 0.92, 0.03),
    "ambiguous": (PrismDemoRequest(UUID(int=2), "ta-IN", "நாளை காலை ஏழு மணிக்கான அலாரம் பற்றி சொல்லுங்கள்"),
                  "alarm_query", "alarm_set", 0.46, 0.42),
}


def fixture(name: str) -> tuple[Manifest, dict]:
    request, first, second, p, q = EXAMPLES[name]
    values = dict.fromkeys(MASSIVE_60_INTENTS, (1 - p - q) / 58)
    values.update({first: p, second: q})
    response = {"model": DEFAULT_MODEL, "answers": {QUESTION: {
        "type": "choice", "choice": first, "confidence": (p - 1 / 60) / (1 - 1 / 60),
        "probabilities": values,
    }}, "usage": {"input_tokens": 350, "output_tokens": 0}}
    return Manifest(request), response


def preview(name: str) -> PrismDemoView:
    manifest, raw = fixture(name)
    data = manifest.payload()
    request = manifest.request
    response_sha = sha(canonical_json_bytes(raw))
    provenance = ResponseProvenance(
        source_kind="offline_fixture", provider="cp32-synthetic-example", model_id=DEFAULT_MODEL,
        request_id=None, timestamp_utc="2026-12-27T00:00:00+00:00", input_tokens=350, output_tokens=0,
        latency_s=0, raw_response_sha256=response_sha, prompt_sha256=data["prompt_sha256"],
    )
    record = from_validated_choice_decision(
        validate_choice_response(raw, QUESTION, MASSIVE_60_INTENTS), record_id=str(request.request_id),
        language=request.language, taxonomy_id=TAXONOMY_ID_INTENTS_60, provenance=provenance,
    )
    receipt = EvidenceReceipt(str(request.request_id), manifest.digest, data["input_sha256"],
                              data["prompt_sha256"], data["taxonomy_sha256"], response_sha,
                              DEFAULT_MODEL, provenance.timestamp_utc, 0, Provenance.OFFLINE_FIXTURE)
    return present(request, record, receipt)
