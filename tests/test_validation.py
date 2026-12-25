"""Deterministic offline tests for Prism response validation and HTTP client."""

from __future__ import annotations

import copy
import json
import math

import httpx
import pytest

from conformaindic.prism_client import (
    BudgetCapError,
    PrismAPIError,
    PrismAuthError,
    PrismQuotaError,
    SarvamPrismClient,
)
from conformaindic.scenarios import (
    DEMO_EXAMPLES,
    OFFLINE_FIXTURE_RESPONSES,
    SCENARIO_CRITERIA,
    SCENARIO_INSTRUCTIONS,
    SCENARIO_QUESTION_ID,
)
from conformaindic.validation import PrismValidationError, validate_choice_response

# Exact 3-option wire example from official Sarvam Prism documentation.
DOC_OPTIONS = ["billing", "technical", "sales"]
DOC_RESPONSE = {
    "model": "sarvam-prism",
    "answers": {
        "department": {
            "type": "choice",
            "choice": "billing",
            "confidence": 0.7065,
            "probabilities": {
                "billing": 0.8044,
                "technical": 0.1869,
                "sales": 0.0087,
            },
        }
    },
    "usage": {"input_tokens": 153, "output_tokens": 0},
}


def test_official_docs_wire_example_separates_probability_and_confidence():
    decision = validate_choice_response(
        DOC_RESPONSE, question_id="department", expected_options=DOC_OPTIONS
    )
    assert decision.model == "sarvam-prism"
    assert decision.winner == "billing"
    assert math.isclose(decision.top_probability, 0.8044, abs_tol=1e-6)
    assert math.isclose(decision.confidence, 0.7065, abs_tol=1e-6)
    assert decision.top_probability != decision.confidence
    # (0.8044 - 1/3) / (2/3) = 0.7066; docs example rounds to 0.7065
    assert decision.confidence_discrepancy < 1e-3
    assert decision.sum_residual == 0.0
    assert decision.usage.input_tokens == 153
    assert decision.usage.output_tokens == 0


def test_all_four_offline_scenario_fixtures_validate():
    options = list(SCENARIO_CRITERIA.keys())
    assert len(options) == 18
    for ex in DEMO_EXAMPLES:
        resp = OFFLINE_FIXTURE_RESPONSES[ex.example_id]
        decision = validate_choice_response(
            resp, question_id=SCENARIO_QUESTION_ID, expected_options=options
        )
        assert decision.winner == ex.intuitive_scenario
        assert abs(math.fsum(decision.probabilities.values()) - 1.0) < 1e-12
        assert decision.usage.output_tokens == 0


@pytest.mark.parametrize(
    "mutator",
    [
        lambda r: "not-a-dict",
        lambda r: {**r, "model": "other-model"},
        lambda r: {k: v for k, v in r.items() if k != "answers"},
        lambda r: {**r, "answers": {}},
        lambda r: {**r, "answers": {"department": {**r["answers"]["department"], "type": "noul"}}},
        lambda r: {**r, "answers": {"department": {**r["answers"]["department"], "type": "score"}}},
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": 0.9, "technical": 0.1},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": 0.8, "technical": 0.1, "sales": 0.05, "extra": 0.05},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": float("nan"), "technical": 0.1869, "sales": 0.0087},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": float("inf"), "technical": 0.0, "sales": 0.0},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": float("-inf"), "technical": 0.5, "sales": 0.5},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": 1.05, "technical": -0.05, "sales": 0.0},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": True, "technical": 0.0, "sales": 0.0},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": "0.8044", "technical": 0.1869, "sales": 0.0087},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": 0.70, "technical": 0.20, "sales": 0.05},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "probabilities": {"billing": 0.85, "technical": 0.15, "sales": 0.05},
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {
                    **r["answers"]["department"],
                    "choice": "technical",
                }
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {k: v for k, v in r["answers"]["department"].items() if k != "confidence"}
            },
        },
        lambda r: {
            **r,
            "answers": {
                "department": {**r["answers"]["department"], "confidence": 1.2}
            },
        },
        # Passing raw p_top (0.8044) as confidence when K=3 must be caught!
        lambda r: {
            **r,
            "answers": {
                "department": {**r["answers"]["department"], "confidence": 0.8044}
            },
        },
        lambda r: {**r, "usage": {"input_tokens": 0, "output_tokens": 0}},
        lambda r: {**r, "usage": {"input_tokens": True, "output_tokens": 0}},
        lambda r: {**r, "usage": {"input_tokens": 153, "output_tokens": 5}},
        lambda r: {**r, "usage": {"input_tokens": 153, "output_tokens": False}},
    ],
)
def test_malformed_responses_raise_validation_error(mutator):
    bad = mutator(copy.deepcopy(DOC_RESPONSE))
    with pytest.raises(PrismValidationError):
        validate_choice_response(bad, question_id="department", expected_options=DOC_OPTIONS)


def test_prism_client_sends_verified_request_and_enforces_call_cap():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["header_key"] = request.headers.get("api-subscription-key")
        captured["auth_header"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json=DOC_RESPONSE)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    secret = "sk-test-never-leak-this"
    client = SarvamPrismClient(api_key=secret, max_calls=1, http_client=http)

    assert secret not in repr(client)
    decision, latency_s, _raw = client.classify_choice(
        "My checkout failed",
        question_id="department",
        criteria={"billing": "Payments", "technical": "Bugs", "sales": "New sales"},
        instructions="Which team should handle this?",
    )
    assert decision.winner == "billing"
    assert latency_s >= 0.0
    assert client.calls_made == 1
    assert client.total_input_tokens == 153
    assert math.isclose(client.estimated_inr_cost, 153 * 4.0 / 1_000_000.0)

    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.sarvam.ai/v2/systemone"
    assert captured["header_key"] == secret
    assert captured["auth_header"] is None
    assert captured["body"]["model"] == "sarvam-prism"
    assert "department" in captured["body"]["questions"]

    # Second call must fail closed before touching transport.
    with pytest.raises(BudgetCapError):
        client.classify_choice(
            "Another state",
            question_id="department",
            criteria={"billing": "Payments", "technical": "Bugs", "sales": "New sales"},
        )


def test_prism_client_missing_key_fails_before_http(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json=DOC_RESPONSE)

    client = SarvamPrismClient(
        api_key=None,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(PrismAuthError):
        client.classify_choice(
            "hello",
            question_id=SCENARIO_QUESTION_ID,
            criteria=SCENARIO_CRITERIA,
            instructions=SCENARIO_INSTRUCTIONS,
        )
    assert not called


@pytest.mark.parametrize(
    ("status_code", "error_body", "expected_exc"),
    [
        (402, {"error": {"code": "insufficient_quota_error", "message": "Empty balance"}}, PrismQuotaError),
        (403, {"error": {"code": "invalid_api_key_error", "message": "Bad key"}}, PrismAuthError),
        (
            422,
            {
                "error": {
                    "code": "unprocessable_entity_error",
                    "message": "Extra inputs are not permitted",
                    "request_id": "req-123",
                    "param": "questions.scenario.options",
                }
            },
            PrismAPIError,
        ),
        (429, {"error": {"code": "rate_limit_exceeded_error", "message": "Too many requests"}}, PrismAPIError),
    ],
)
def test_prism_client_maps_http_errors_without_retrying_or_leaking_key(
    status_code, error_body, expected_exc
):
    attempts = 0
    secret = "sk-secret-abc-999"

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        body = copy.deepcopy(error_body)
        body["error"]["message"] += f" {secret}"
        return httpx.Response(status_code, json=body)

    client = SarvamPrismClient(
        api_key=secret,
        max_calls=4,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(expected_exc) as exc_info:
        client.classify_choice(
            "test",
            question_id="department",
            criteria={"billing": "Payments", "technical": "Bugs", "sales": "New sales"},
        )
    assert attempts == 1
    assert secret not in str(exc_info.value)
    if status_code == 422:
        assert exc_info.value.param == "questions.scenario.options"
        assert exc_info.value.request_id == "req-123"
