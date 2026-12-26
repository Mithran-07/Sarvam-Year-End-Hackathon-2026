# Sarvam Prism Decisions API — Day 1 Verification & Evidence Record

**Verification date:** 2026-12-25 (IST / UTC)  
**Evidence status:** Contract & catalog verified from primary sources; **1 live authenticated Kannada (`kn-IN`) `sarvam-prism` inference call verified on 2026-12-25 UTC**. Other languages (`ta-IN`, `hi-IN`, `en-US`), repeatability, benchmark metrics, and empirical credit-to-INR conversion remain **NOT MEASURED** pending the Day 2 pilot.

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

| Field | Observed Value |
|---|---|
| Live API calls executed | **1** (`demo-kn-01`, Kannada `kn-IN`, qualitative example outside benchmark splits; 0 retries) |
| Endpoint / model | `POST https://api.sarvam.ai/v2/systemone` / `sarvam-prism` |
| HTTP status / latency | `200 OK` / `0.3273 s` |
| UTC timestamp | `2026-12-25T16:13:44.743088+00:00` |
| Request ID (`x-request-id`) | `<REDACTED_DAY1_REQUEST_ID>` |
| Input / output tokens | `403` / `0` |
| Estimated cost (`₹4.00 / 1M` input tokens, excl. GST) | `₹0.001612` |
| Dashboard `balance_before` | `<REDACTED_BALANCE>` (operator integer reading; auto-top-ups disabled) |
| Dashboard `balance_after` | `<REDACTED_2DP_BALANCE>` (operator 2-decimal reading) |
| `credits_consumed` | **Indeterminate / sub-resolution** (see billing precision note below) |

### Validated Probability & Uncertainty Output (`demo-kn-01`, 18 MASSIVE 1.1 Scenarios)

- **Utterance (`kn-IN`):** `"ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಏಳು ಗಂಟೆಗೆ ಅಲಾರಂ ಇಡು"` (intuitive scenario: `alarm`)
- **Winner:** `alarm`
- **Top probability (`p_top = probabilities["alarm"]`):** `0.971846`
- **Separate `confidence` field:** `0.970190` (exact match to `(p_top - 1/18)/(1 - 1/18) = 0.970190`, diff `0.000000`)
- **Probability sum / residual (18 options):** `0.99999999` / `0.00000001`
- **Top-5 probabilities:**
  1. `alarm`: `0.971846`
  2. `calendar`: `0.002052`
  3. `datetime`: `0.001759`
  4. `audio`: `0.001705`
  5. `general`: `0.001694`
- **Predictive entropy (`H`):** `0.207964` nats (`H_norm = 0.071951`)
- **Top-2 margin:** `0.969794`
- **Preliminary review recommendation:** `AUTO_ROUTE_CANDIDATE` (threshold `0.90` on `p_top`; `UNCERTIFIED_PRELIMINARY_BASELINE`, `certified = False`)
- **Sanitized local record:** `results/live_day1_raw_sanitized.json` and `results/live_day1_smoke.json` (both gitignored; contain no API keys or request headers)

### Billing & Credit Precision Limitations

- The operator recorded `balance_before = <REDACTED_BALANCE>` (integer reading) before the call and `balance_after = <REDACTED_2DP_BALANCE>` (2-decimal reading) after the call.
- The apparent `+0.61` delta reflects integer truncation in the before-reading combined with the single call's estimated cost (`₹0.001612` excl. GST) falling below the dashboard's `0.01`-credit display granularity.
- No material debit occurred (well within the `<= 5 credits` authorization), **but empirical credit-to-INR conversion (`1 credit = ₹1` assumption) cannot be confirmed from a single call**. It remains unverified until a multi-call Day 2 pilot using matching 2-decimal before/after readings.

### Remaining Unmeasured Items / Blockers

1. **No programmatic credit-balance API endpoint:** Sarvam's public docs expose no endpoint to query live account balance programmatically (dashboard-only).
2. **Additional languages & repeatability not yet measured:** Live calls for `ta-IN`, `hi-IN`, and `en-US`, plus repeated-call probability jitter measurements, remain deferred to the Day 2 pilot (`<= 48` calls, `<= 5` credits).
3. **Placeholder 60 intents in `src/pilot.py`:** Must be replaced with the verified 60 Amazon MASSIVE 1.1 intent IDs after Step 1 dataset verification before full pilot or bulk scoring.
4. **Qualitative only:** This single Kannada example verifies live API integration and response validation; it provides **no** benchmark accuracy, calibration, or selective-risk evidence.

## 6. Documented `sarvam-prism` Limitations

- Text and JSON input only; no image input (`images` returns `400` for URLs, `422` for inline base64).
- Synchronous JSON only; no streaming; generation parameters (`temperature`, `max_tokens`, `stream`) return `422`.
- Context limit is `32,768` tokens **per question** (state + question + options); state is never truncated.
- Request timeout is `60` seconds (`503 model_overloaded` on timeout).
- Identical requests can show slight probability jitter; the top option is documented as stable, and `choice` option order does not alter scoring.
- Lower documented automation coverage in Indian languages at a `0.90` probability threshold (~38.4% vs ~68.5% in English), motivating language-aware selective routing and review escalation.
- Live server precision, exact model revision pinning, and per-language Kannada/Tamil calibration curves are **not** guaranteed by the public docs and remain to be measured in the pilot and main benchmark.
