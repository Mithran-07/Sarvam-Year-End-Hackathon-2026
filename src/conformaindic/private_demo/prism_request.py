"""No credentials, clients or dispatch in the frontend request builder."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from conformaindic.data.taxonomy import (
    MASSIVE_60_INTENTS, TAXONOMY_ID_INTENTS_60, get_taxonomy_criteria, get_taxonomy_sha256,
)
from conformaindic.governance.integrity import sha256_canonical
from conformaindic.prism_client import DEFAULT_BASE_URL, DEFAULT_MODEL, DECISIONS_PATH, build_choice_request

from .prism_view import PrismDemoRequest

BASE_REVISION = "7fa09d9247ecd021a8ac3e51f34e4b3ffc2c929a"
CP31_PATCH_SHA256 = "de69f1d595618cb066da94884bf1bcb4051b16fb1931a27f2f603f0e06e02fb1"
MAX_WIRE_BYTES = 8192
QUESTION = "intent"
INSTRUCTIONS = "Classify the user utterance into the single best matching assistant intent."
ENDPOINT = DEFAULT_BASE_URL + DECISIONS_PATH


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def prompt() -> dict:
    criteria = get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60)
    if len(criteria) != 60 or tuple(criteria) != MASSIVE_60_INTENTS:
        raise ValueError("Unexpected taxonomy.")
    return {"question_id": QUESTION, "instructions": INSTRUCTIONS, "criteria": criteria}


def wire_bytes(request: PrismDemoRequest) -> bytes:
    if type(request) is not PrismDemoRequest:
        raise ValueError("Invalid request.")
    payload = build_choice_request(request.text, model=DEFAULT_MODEL, **prompt())
    # Match SarvamPrismClient's serialization, including whitespace and UTF-8.
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_WIRE_BYTES:
        raise ValueError("The serialized request exceeds the private demo limit.")
    return encoded


def worker_digest() -> str:
    package = Path(__file__).resolve().parents[1]
    paths = [*(p for p in Path(__file__).resolve().parent.glob("*.py") if p.name != "approval_pins.py"),
             *(package / name for name in (
                 "integrations/prism.py", "integrations/common.py", "prism_client.py",
                 "validation.py", "data/taxonomy.py", "data/languages.py", "science/probability.py",
                 "governance/decision.py", "governance/contracts.py", "governance/integrity.py",
             ))]
    return sha256_canonical({str(p.relative_to(package)): sha(p.read_bytes()) for p in paths})


@dataclass(frozen=True, slots=True)
class Manifest:
    request: PrismDemoRequest
    account_sha256: str | None = None
    operator_sha256: str | None = None
    expires_utc: str | None = None

    def __post_init__(self):
        for value in (self.account_sha256, self.operator_sha256):
            if value is not None and (type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value)):
                raise ValueError("Invalid identity binding.")
        if self.expires_utc is not None:
            expiry = datetime.fromisoformat(self.expires_utc)
            if expiry.tzinfo != timezone.utc or expiry.isoformat() != self.expires_utc:
                raise ValueError("Use an explicit canonical UTC expiry.")
        wire_bytes(self.request)

    def payload(self) -> dict:
        return {
            "schema": "cp32-prism-one-shot-v1", "base_revision": BASE_REVISION,
            "cp33_patch_sha256": "f6cce9fe5432482cfa7f0659a1ad02db7a1bf09bd6d61b9462af4ad228fde191",
            "cp31_patch_sha256": CP31_PATCH_SHA256, "worker_sha256": worker_digest(),
            "operation_id": str(self.request.request_id), "language": self.request.language,
            "input_sha256": sha(self.request.text.encode("utf-8")), "wire_sha256": sha(wire_bytes(self.request)),
            "model": DEFAULT_MODEL, "endpoint": ENDPOINT, "method": "POST",
            "question_id": QUESTION, "prompt_sha256": sha256_canonical(prompt()),
            "taxonomy_id": TAXONOMY_ID_INTENTS_60, "taxonomy_sha256": get_taxonomy_sha256(TAXONOMY_ID_INTENTS_60),
            "account_sha256": self.account_sha256, "operator_sha256": self.operator_sha256,
            "expires_utc": self.expires_utc, "max_attempts": 1, "retries": 0,
            "max_input_chars": 500, "max_wire_bytes": MAX_WIRE_BYTES,
            "certification": False, "external_execution": False,
        }

    @property
    def digest(self) -> str:
        return sha256_canonical(self.payload())
