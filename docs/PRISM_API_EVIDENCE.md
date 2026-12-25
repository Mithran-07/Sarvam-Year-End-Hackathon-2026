# Sarvam Prism Decisions API — Day 1 Verification & Evidence Record

**Verification date:** 2026-12-25 (IST)  
**Evidence status:** Contract & catalog verified from primary sources; live authenticated inference **NOT MEASURED** (0 live calls executed tonight).

## 1. Primary Sources Verified

| Source | Method | Status |
|---|---|---|
| `https://docs.sarvam.ai/api-reference/decisions/systemone.md` | Direct HTTPS fetch (2026-12-25) | Verified primary source |
| `https://docs.sarvam.ai/api/token-factory/models/sarvam-prism.md` | Direct HTTPS fetch (2026-12-25) | Verified primary source |
| `https://docs.sarvam.ai/api/token-factory/decisions-api.md` | Direct HTTPS fetch (2026-12-25) | Verified primary source |
| `https://api.sarvam.ai/v2/models` | Unauthenticated `GET` (2026-12-25) | Live catalog verified |
| `https://docs.sarvam.ai/api-reference/llms.txt` & `/api/platform/llms.txt` | Direct HTTPS fetch (2026-12-25) | Checked for credit-balance API (none found) |

## 2. Live Model Catalog Observation (`GET https://api.sarvam.ai/v2/models`)

Relevant fields observed verbatim for `sarvam-prism`:

- `id`: `"sarvam-prism"`
- `type`: `"decision"`
- `status`: `"ga"` (`access_label`: `"Serverless"`, `beta`: `false`)
- `endpoints`: `["/v2/systemone"]`
- `context_length`: `32768` (`context_length_scope`: `"per_question"`)
- `modalities`: input `["text"]`, output `["probabilities"]`
- `supports_image_input`: `false`, `supports_tools`: `false`
- `decision.question_types`: `["noul", "choice", "score"]`
- `decision.choice_options`: `min: 2, max: 255`
- `decision.score_levels`: `min: 2, max: 10, criteria_format: "array"`
- `pricing`: `currency: "INR", unit: "per_1m_tokens", tax: "excl_gst", billed_on: ["input_tokens"], input: 4.0, output: null`

## 3. Verified Wire Contract (`POST https://api.sarvam.ai/v2/systemone`)

- **Authentication header:** `api-subscription-key: <SARVAM_API_KEY>` (canonical across all Sarvam endpoints; `Authorization: Bearer <key>` is also accepted on `/v2/systemone`). Key is read solely from `SARVAM_API_KEY`.
- **Request schema (`choice`):**
  ```json
  {
    "model": "sarvam-prism",
    "state": "<string | object | array>",
    "questions": {
      "<question_id>": {
        "type": "choice",
        "instructions": "<optional string | object | array>",
        "criteria": {
          "<option_id>": "<description>"
        }
      }
    }
  }
  ```
- **Response schema (`200 OK`, `choice`):**
  ```json
  {
    "model": "sarvam-prism",
    "answers": {
      "<question_id>": {
        "type": "choice",
        "choice": "<winning_option_id>",
        "confidence": 0.7065,
        "probabilities": {
          "<option_id>": 0.8044
        }
      }
    },
    "usage": {
      "input_tokens": 153,
      "output_tokens": 0
    }
  }
  ```
- **Critical semantic distinction (`probabilities[choice]` vs `confidence`):**
  For `K` options, `confidence` is the **rescaled decisiveness** `(p_top - 1/K) / (1 - 1/K)`. In the official docs example (`K=3`, `p_top=0.8044`), `(0.8044 - 1/3) / (2/3) = 0.7066`, printed as `0.7065` (consistent with 4-decimal rounding). Thresholding must operate on `probabilities[choice]`, **never** on `confidence`.
- **Error codes documented:** `400 invalid_request_error`, `402 insufficient_quota_error` (never retry), `403 invalid_api_key_error`, `404 not_found_error`, `422 unprocessable_entity_error` (includes `param`), `429 rate_limit_exceeded_error`, `500 internal_server_error`, `502 model_call_failed`, `503 model_overloaded`.

## 4. Repaired Pilot Blockers (`src/pilot.py`)

| Prior Scaffold Blocker | Verified Contract | Repair Applied |
|---|---|---|
| `questions` sent as a JSON list (`[{"type": "choice", "options": ...}]`) | `questions` must be a JSON object keyed by `question_id` | Switched to `{"intent": {"type": "choice", "instructions": ..., "criteria": {...}}}` |
| Option list sent under `"options": [...]` | `choice` requires `"criteria": {option_id: description}`; unknown keys return `422` | Mapped all 60 IDs to `criteria` dict |
| `parse_probabilities()` raised `NotImplementedError` | Response nested under `answers[question_id].probabilities` with `choice`, `confidence`, `usage` | Implemented strict validator checking model, keys, finite non-bool reals, winner consistency, `confidence` range, and `usage` |
| Auth header used `Authorization: Bearer` | Canonical Sarvam header is `api-subscription-key` | Updated to `api-subscription-key` |
| HTTP timeout was 30 s | Documented Prism request timeout is 60 s | Updated `urlopen(..., timeout=60)` |
| `check_vector()` did not reject `bool` or non-finite values other than NaN | Python `isinstance(True, int)` is `True` | Added `_is_finite_real()` rejecting `bool`, `inf`, `-inf`, and `NaN` |

Caps preserved unchanged: `MAX_CALLS = 48`, `MAX_CREDITS = 5`, `SMOKE` (36 planned calls).  
*Still pending before full pilot/bulk run:* Replace placeholder `INTENTS = [f"intent_{i:02d}" ...]` with the verified 60 Amazon MASSIVE 1.1 intent IDs after Step 1 dataset verification.

## 5. Day 1 Live Smoke Test Record

| Field | Value |
|---|---|
| Live API calls executed | **0** |
| Credits consumed | **0** (debit per credit remains UNVERIFIED pending first live call) |
| Live `sarvam-prism` latency / tokens | **NOT MEASURED** |
| Offline fixture demo | Verified (4 synthetic payloads matching schema, 0 network calls) |

### Exact Blockers Preventing Live Calls Tonight

1. **Missing API credential:** `SARVAM_API_KEY` is not set in the local environment and no `.env` file is present.
2. **Unenforceable automated credit ceiling:** Sarvam's public API documentation (`docs.sarvam.ai/api-reference/llms.txt` and `docs.sarvam.ai/api/platform/llms.txt`) exposes **no programmatic credit-balance query endpoint** (balance is visible only in the Sarvam/Indus dashboard). Additionally, no `--balance-before` reading was provided, and the assumed `1 credit = ₹1` conversion has not yet been empirically verified (`specs/FINAL-execution-specification.md §10`). Under the sprint restriction (*"If the credit ceiling cannot be enforced, stop live requests and report the blocker"*), 0 live calls were executed.

## 6. Documented `sarvam-prism` Limitations

- Text and JSON input only; no image input (`images` returns `400` for URLs, `422` for inline base64).
- Synchronous JSON only; no streaming; generation parameters (`temperature`, `max_tokens`, `stream`) return `422`.
- Context limit is `32,768` tokens **per question** (state + question + options); state is never truncated.
- Request timeout is `60` seconds (`503 model_overloaded` on timeout).
- Identical requests can show slight probability jitter; the top option is documented as stable, and `choice` option order does not alter scoring.
- Lower documented automation coverage in Indian languages at a `0.90` probability threshold (~38.4% vs ~68.5% in English), motivating language-aware selective routing and review escalation.
- Live server precision, exact model revision pinning, and per-language Kannada/Tamil calibration curves are **not** guaranteed by the public docs and remain to be measured in the pilot and main benchmark.
