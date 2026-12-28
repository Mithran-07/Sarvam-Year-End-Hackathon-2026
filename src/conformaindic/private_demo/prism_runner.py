"""One-shot operator worker. The shipped build has no approved digest or live binding."""
from datetime import datetime, timezone
from hashlib import sha256
import math
import os

import httpx

from conformaindic.data.taxonomy import MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60
from conformaindic.governance.decision import decide
from conformaindic.governance.integrity import sha256_canonical
from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.prism_client import DEFAULT_MODEL
from conformaindic.science.probability import loads_strict_unique_json

from . import approval
from .journal import Binding, finish, initialize_empty, reserve
from .prism_preview import EXAMPLES
from .prism_request import ENDPOINT, MAX_WIRE_BYTES, QUESTION, Manifest, prompt, wire_bytes, worker_digest
from .prism_view import (
    Availability, DemoError, EvidenceReceipt, ExecutionState, Interpretation,
    PrismDemoView, Provenance, ReliabilityDecision, present,
)

APPROVED_CP32_MANIFEST_SHA256: str | None = None
APPROVED_PRIVATE_BINDING: Binding | None = None
MAX_RESPONSE_BYTES = 65536


class ExecutionBlocked(RuntimeError):
    pass


class InvalidEvidence(ValueError):
    pass


def _authorize(manifest: Manifest, session: approval.Session | None = None) -> None:
    if os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "").strip() == "1":
        raise ExecutionBlocked("Public offline mode forbids private dispatch.")
    if (type(session) is not approval.Session or type(manifest) is not Manifest
            or session.operation != "prism" or session.record["manifest_sha256"] != manifest.digest
            or session.record["worker_sha256"] != worker_digest()):
        raise ExecutionBlocked("Private Prism execution is not approved.")
    session.verify()
    if (not manifest.expires_utc or datetime.fromisoformat(manifest.expires_utc) <= datetime.now(timezone.utc)
            or session.record["expires_utc"] != manifest.expires_utc
            or session.record["account_sha256"] != manifest.account_sha256
            or session.record["operator_sha256"] != manifest.operator_sha256):
        raise ExecutionBlocked("Expired or mismatched authorization.")


def _check_response(response: httpx.Response) -> str:
    if response.status_code != 200:
        raise ExecutionBlocked("No validated response.")
    if (response.headers.get("content-type", "").split(";")[0].lower() != "application/json"
            or not 0 < len(response.content) <= MAX_RESPONSE_BYTES):
        raise InvalidEvidence()
    data = loads_strict_unique_json(response.content)
    if type(data) is not dict or set(data["answers"]) != {QUESTION} or data["model"] != DEFAULT_MODEL:
        raise InvalidEvidence()
    answer = data["answers"][QUESTION]
    if answer["type"] != "choice" or set(answer["probabilities"]) != set(MASSIVE_60_INTENTS):
        raise InvalidEvidence()
    values = answer["probabilities"]
    if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in values.values()):
        raise InvalidEvidence()
    if abs(math.fsum(values.values()) - 1) > 1e-6:
        raise InvalidEvidence()
    if answer["choice"] != min(values, key=lambda label: (-values[label], label)):
        raise InvalidEvidence()
    if data["usage"]["input_tokens"] > 32768:
        raise InvalidEvidence()
    header_id = response.headers.get("x-request-id")
    body_id = data.get("request_id")
    if ("request_id" in data and (type(body_id) is not str or not body_id.strip())
            or header_id and body_id and header_id != body_id):
        raise InvalidEvidence()
    return sha256(response.content).hexdigest()


def _check_fixture_input(manifest: Manifest) -> None:
    if not any(manifest.request == item[0] for item in EXAMPLES.values()):
        raise ExecutionBlocked("Offline responses are limited to the fixed examples.")


def _classify(manifest: Manifest, *, mock_response: bytes | None = None,
              session: approval.Session | None = None) -> PrismDemoView:
    """Internal worker boundary. The only injected transport is an offline mock."""
    request = manifest.request
    expected = wire_bytes(request)
    mock = mock_response is not None
    if mock:
        _check_fixture_input(manifest)
    sent = False
    response_digest = None
    response_bytes = b""

    def check_request(wire: httpx.Request) -> None:
        nonlocal sent
        if (sent or wire.method != "POST" or str(wire.url) != ENDPOINT or wire.content != expected):
            raise ExecutionBlocked("Unexpected dispatch.")
        if not mock:
            _authorize(manifest, session)
        sent = True

    def check_response(response: httpx.Response) -> None:
        nonlocal response_digest, response_bytes
        response.read()
        if response.status_code != 200:
            raise ExecutionBlocked("Provider request did not complete.")
        try:
            response_digest = _check_response(response)
            response_bytes = response.content
        except Exception:
            raise InvalidEvidence() from None

    if mock:
        transport = httpx.MockTransport(lambda _: httpx.Response(
            200, headers={"content-type": "application/json"}, content=mock_response))
    else:
        _authorize(manifest, session)
        transport = httpx.HTTPTransport(retries=0, trust_env=False)
    with httpx.Client(transport=transport, trust_env=False, follow_redirects=False,
                      event_hooks={"request": [check_request], "response": [check_response]}) as client:
        adapter = PrismDecisionAdapter(
            api_key="cp32-offline-only" if mock else session.key, allow_live=not mock,
            max_calls=1, max_input_chars=MAX_WIRE_BYTES, http_client=client,
        )
        try:
            record = adapter.classify(request.text, record_id=str(request.request_id),
                                      language=request.language, taxonomy_id=TAXONOMY_ID_INTENTS_60,
                                      **prompt())
            if not sent or response_digest is None or record.provenance.source_kind != (
                "offline_fixture" if mock else "live_api"
            ):
                raise InvalidEvidence()
            data = manifest.payload()
            receipt = EvidenceReceipt(
                data["operation_id"], manifest.digest, data["input_sha256"], data["prompt_sha256"],
                data["taxonomy_sha256"], response_digest, DEFAULT_MODEL, record.provenance.timestamp_utc,
                1, Provenance(record.provenance.source_kind),
            )
            view = present(request, record, receipt)
            if not mock:
                from .prism_receipt import save_receipt
                try:
                    save_receipt(session, manifest, view, record, response_bytes)
                except Exception:
                    raise ExecutionBlocked("Private evidence persistence failed.") from None
            return view
        except (ExecutionBlocked, httpx.TransportError):
            raise
        except Exception:
            raise InvalidEvidence() from None


def _attempt(manifest: Manifest, binding: Binding, *, mock_response: bytes | None = None,
             session: approval.Session | None = None) -> PrismDemoView:
    if mock_response is None:
        _authorize(manifest, session)
        if binding.root != session.state:
            raise ExecutionBlocked("Mismatched private binding.")
    if mock_response is not None:
        _check_fixture_input(manifest)
    consumed = False
    try:
        with reserve(binding, manifest) as fd:
            consumed = True
            try:
                result = _classify(manifest, mock_response=mock_response, session=session)
            except InvalidEvidence:
                finish(fd, "failed")
                decision = decide(None, contract=None)
                return PrismDemoView(
                    manifest.request, Availability.BLOCKED, ExecutionState.FAILED, Interpretation.INVALID,
                    decision=ReliabilityDecision(decision.outcome.value, decision.reason_codes),
                    error=DemoError("INVALID_EVIDENCE", "Evidence rejected. No scores available.", True),
                )
            evidence = sha256_canonical({
                "receipt": result.receipt.response_sha256, "manifest": result.receipt.manifest_sha256,
                "decision": result.decision.outcome,
            }) if session is None else approval.digest(approval.read_private(session.root / "prism-result.json", 131072))
            finish(fd, "completed", evidence)
            return result
    except Exception:
        # No replay, error details or provider payloads on the presentation channel.
        return PrismDemoView(
            manifest.request, Availability.BLOCKED, ExecutionState.UNCERTAIN if consumed else ExecutionState.FAILED,
            error=DemoError("UNRESOLVED" if consumed else "BLOCKED",
                            "Stop and review the private journal before any further operation.", consumed),
        )


def execute_private(manifest: Manifest) -> PrismDemoView:
    """No caller-provided key, transport, approval digest, lock path or live switch."""
    if os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "").strip() == "1":
        raise ExecutionBlocked("Public offline mode forbids private dispatch.")
    try:
        with approval.approved_session("prism", manifest.digest, worker_digest()) as session:
            _authorize(manifest, session)
            binding = initialize_empty(session.state, manifest)
            result = _attempt(manifest, binding, session=session)
            if result.error is not None:
                raise ExecutionBlocked("Unresolved or rejected evidence.")
            return result
    except Exception:
        raise ExecutionBlocked("Private execution blocked. Check approval and journal. Do not retry.") from None
