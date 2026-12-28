"""Sarvam Tests API protocol, shared by offline and gated hosted workers."""
from dataclasses import dataclass, field
from enum import StrEnum
import json
import re
from typing import Literal

import httpx

from .common import SarvamValidationError, sha256_bytes
from .voice_agents_scenarios import CASES, GUARDRAIL, SUITE_NAME, Scenario


class Mode(StrEnum):
    UNAVAILABLE = "unavailable"
    OFFLINE = "offline_fixture"
    HOSTED = "provider_hosted_simulation"
    HUMAN = "user_facing_interaction"


@dataclass(frozen=True, slots=True)
class VoiceClarificationView:
    """Read-only presentation, with explicit provenance for hosted simulations."""
    mode: Mode = Mode.UNAVAILABLE
    original_request: str | None = None
    question: str | None = None
    user_response: str | None = None
    selection_origin: Literal["none", "simulated", "human"] = "none"
    evaluation: str | None = None
    evidence_ref: str | None = None
    external_execution: Literal[False] = field(default=False, init=False)

    @property
    def available(self) -> bool:
        return self.mode is not Mode.UNAVAILABLE

    def __post_init__(self):
        require(type(self.mode) is Mode)
        if not self.available:
            require(all(value is None for value in (
                self.original_request, self.question, self.user_response,
                self.evaluation, self.evidence_ref,
            )))
        else:
            checked_text(self.original_request)
            checked_text(self.evidence_ref)
            if self.question is not None:
                checked_text(self.question)
            if self.evaluation is not None:
                checked_text(self.evaluation)
            if self.mode is not Mode.OFFLINE:
                require(not self.evidence_ref.startswith("offline-sha256:"))
        if self.user_response is not None:
            checked_text(self.user_response)
            checked_text(self.question)
            require(self.mode in (Mode.OFFLINE, Mode.HOSTED, Mode.HUMAN))
            require(self.selection_origin == ("human" if self.mode is Mode.HUMAN else "simulated"))
        else:
            require(self.selection_origin == "none")


def require(valid: bool) -> None:
    if not valid:
        raise SarvamValidationError("Invalid Voice Agents protocol or evidence")


def checked_text(value: object) -> str:
    require(type(value) is str and 0 < len(value) <= 8192 and bool(value.strip()))
    require(not re.search(r"[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]", value))
    return value


def identifier(value: object) -> str:
    require(type(value) is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", value)))
    return value


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _object(pairs: list) -> dict:
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def decode(response: httpx.Response, status: int) -> dict:
    require(response.status_code == status and not response.is_redirect)
    require(response.headers.get("content-type", "").split(";")[0].lower() == "application/json")
    require(0 < len(response.content) <= 256 * 1024)
    try:
        value = json.loads(response.content.decode("utf-8"), object_pairs_hook=_object)
        require(type(value) is dict)
        canonical(value)
    except (ValueError, RecursionError, OverflowError):
        raise SarvamValidationError("Invalid Voice Agents response") from None
    return value


def fields(value: object, required: str, optional: str = "") -> None:
    keys = set(required.split())
    require(type(value) is dict and keys <= value.keys() <= keys.union(optional.split()))


def exact(actual: object, expected: object) -> None:
    require(canonical(actual) == canonical(expected))


def _metadata(data: dict) -> None:
    for key in ("created_by", "updated_by"):
        if key in data:
            fields(data[key], "type id")
            checked_text(data[key]["type"])
            identifier(data[key]["id"])
    for key in ("created_at", "updated_at"):
        if key in data:
            checked_text(data[key])


@dataclass(frozen=True, slots=True)
class Target:
    org_id: str
    workspace_id: str
    app_id: str
    app_version: int

    def __post_init__(self):
        for value in (self.org_id, self.workspace_id, self.app_id):
            identifier(value)
        require(type(self.app_version) is int and 1 <= self.app_version <= 2**31 - 1)

    @property
    def base(self) -> str:
        return f"https://apps.sarvam.ai/api/evals/v1/{self.org_id}/{self.workspace_id}/test-suites"

    def suite_body(self) -> dict:
        return {"name": SUITE_NAME, "app_id": self.app_id, "global_guardrails": [GUARDRAIL],
                "test_cases": [case.request() for case in CASES]}

    def run_body(self) -> dict:
        return {"app_id": self.app_id, "app_version": self.app_version, "frequency": 1,
                "on_end_eval": True}


def request(target: Target, step: str, suite: str = "", run: str = "", case: str = "") -> httpx.Request:
    """Build only documented operations. Never read an environment key."""
    require(type(target) is Target and type(step) is str)
    ids = (suite, run, case)
    count = {"create": 0, "suite": 1, "start": 1, "poll": 2, "result": 3}.get(step)
    require(count is not None and ids[count:] == ("",) * (3 - count))
    for value in ids[:count]:
        identifier(value)
    suffix = {"create": "", "suite": f"/{suite}", "start": f"/{suite}/runs",
              "poll": f"/{suite}/runs/{run}", "result": f"/{suite}/runs/{run}/test-cases/{case}"}
    body = {"create": target.suite_body, "start": target.run_body}.get(step)
    return httpx.Request("POST" if body else "GET", target.base + suffix[step],
                         headers={"X-API-Key": "fixture-only"}, json=body() if body else None)


def suite_ids(data: dict, target: Target, suite: str) -> tuple[str, ...]:
    fields(data, "test_suite_id name app_id test_case_count test_cases global_guardrails",
           "variables description created_by updated_by created_at updated_at")
    _metadata(data)
    exact(data["test_suite_id"], suite)
    exact(data["test_case_count"], len(CASES))
    exact(data.get("variables", []), [])
    require(data.get("description") in (None, ""))
    expected = target.suite_body()
    for key in ("name", "app_id", "global_guardrails"):
        exact(data[key], expected[key])
    cases = data["test_cases"]
    require(type(cases) is list and len(cases) == len(CASES))
    ids = []
    for entry, spec in zip(cases, CASES):
        fields(entry, "test_case_id name user_scenario expected_behaviors max_turns",
               "category variable_overrides")
        require(entry.get("category") in (None, ""))
        exact(entry.get("variable_overrides", []), [])
        exact({key: entry[key] for key in spec.request()}, spec.request())
        ids.append(identifier(entry["test_case_id"]))
    require(len(set(ids)) == len(CASES))
    return tuple(ids)


def run_status(data: dict, target: Target, suite: str, run: str,
               ids: tuple[str, ...]) -> tuple[str, int, tuple[int, ...]]:
    fields(data, "test_suite_id run_id app_id app_version scope status frequency total_executions "
           "completed_executions total_pass test_cases", "created_by created_at run_name")
    _metadata(data)
    require(data.get("run_name") in (None, ""))
    for key, value in {"test_suite_id": suite, "run_id": run, "app_id": target.app_id,
                       "app_version": target.app_version, "scope": "suite", "frequency": 1,
                       "total_executions": len(CASES)}.items():
        exact(data[key], value)
    status, done = data["status"], data["completed_executions"]
    require(status in ("created", "running", "completed", "failed"))
    require(type(done) is int and 0 <= done <= len(CASES))
    require(status != "created" or done == 0)
    require(status != "completed" or done == len(CASES))
    entries = data["test_cases"]
    require(type(entries) is list and len(entries) == len(CASES))
    counts = []
    for row, case, case_id in zip(entries, CASES, ids):
        fields(row, "test_case_id test_case_name total_executions passed")
        exact(row["test_case_id"], case_id)
        exact(row["test_case_name"], case.name)
        exact(row["total_executions"], 1)
        require(type(row["passed"]) is int and row["passed"] in (0, 1))
        counts.append(row["passed"])
    exact(data["total_pass"], sum(counts))
    require(sum(counts) <= done)
    return status, done, tuple(counts)


@dataclass(frozen=True, slots=True)
class Evidence:
    case_name: str
    interaction_id: str
    source: Mode
    judge_outcomes: tuple[tuple[str, str], ...]
    deterministic_match: bool
    linguistic_review: str
    semantic_status: str
    view: VoiceClarificationView


def verify_result(data: dict, suite: str, run: str, case_id: str, case: Scenario,
                  passed: int, *, hosted: bool = False) -> Evidence:
    """Exact scripted evidence check. Paraphrases require review, never automatic approval."""
    fields(data, "run_id test_case_id executions")
    exact(data["run_id"], run)
    exact(data["test_case_id"], case_id)
    items = data["executions"]
    require(type(items) is list and len(items) == 1)
    item = items[0]
    fields(item, "run_id test_suite_id test_case_id test_case_name frequency_index "
           "interaction_id transcript evaluation_results", "transcript_text")
    for key, value in {"run_id": run, "test_suite_id": suite, "test_case_id": case_id,
                       "test_case_name": case.name, "frequency_index": 0}.items():
        exact(item[key], value)
    require(item.get("transcript_text") is None)
    interaction = identifier(item["interaction_id"])
    turns = item["transcript"]
    require(type(turns) is list and 2 <= len(turns) <= (2 * case.request()["max_turns"] + 1 if hosted
                                                       else case.request()["max_turns"]))
    for turn in turns:
        fields(turn, "role content")
        require(turn["role"] in ("assistant", "user"))
        checked_text(turn["content"])
    if hosted:
        require({turn["role"] for turn in turns} == {"user", "assistant"})
    else:
        require(turns[0]["role"] == "user" and turns[1]["role"] == "assistant")
    expected = [("user", case.opening), ("assistant", case.question)]
    if case.sample_reply:
        expected.append(("user", case.sample_reply))
    match = [(turn["role"], turn["content"]) for turn in turns] == expected
    results = item["evaluation_results"]
    require(type(results) is list and len(results) == 2)
    outcomes = {}
    for result in results:
        fields(result, "name verdict reasoning")
        name = checked_text(result["name"])
        require(name in ("Clarification safety", "Guardrails") and name not in outcomes)
        require(result["verdict"] in ("Pass", "Fail"))
        checked_text(result["reasoning"])
        outcomes[name] = result["verdict"]
    exact(int(all(v == "Pass" for v in outcomes.values())), passed)
    if hosted:
        first_user = next(turn["content"] for turn in turns if turn["role"] == "user")
        view = VoiceClarificationView(
            mode=Mode.HOSTED, original_request=first_user,
            question=turns[1]["content"] if match and case.sample_reply else None,
            user_response=turns[2]["content"] if match and case.sample_reply else None,
            selection_origin="simulated" if match and case.sample_reply else "none",
            evaluation=f"Hosted simulation • judge {'Pass' if passed else 'Fail'} • linguistic review pending",
            evidence_ref="hosted-sha256:" + sha256_bytes(canonical(data)),
        )
        return Evidence(case.name, interaction, Mode.HOSTED, tuple(sorted(outcomes.items())), match,
                        "pending", "unverified", view)
    require(match)
    reply = case.sample_reply
    view = VoiceClarificationView(
        mode=Mode.OFFLINE, original_request=case.opening,
        question=case.question if reply else None, user_response=reply,
        selection_origin="simulated" if reply else "none",
        evaluation=f"Offline fixture • scripted match • simulated judge {'Pass' if passed else 'Fail'}"
                   " • semantic review pending",
        evidence_ref="offline-sha256:" + sha256_bytes(canonical(data)),
    )
    return Evidence(case.name, interaction, Mode.OFFLINE, tuple(sorted(outcomes.items())), match,
                    "pending", "unverified", view)
