# ConformaIndic

**Statistical Reliability Infrastructure for India's Multilingual AI Ecosystem**  
*Sarvam AI Year-End Hackathon 2026 — Open Initiative (Day 1 Milestone)*

> **Status:** Day 1 engineering milestone **and single-call live Sarvam Prism verification complete**. One authenticated Kannada (`kn-IN`) `POST /v2/systemone` call succeeded (`HTTP 200`, `0.3273 s`, `403` input tokens / `0` output tokens, validated 18-option probability distribution matching `confidence` exactly). This is a qualitative integration check (`UNCERTIFIED_PRELIMINARY_BASELINE`, `certified=False`) — no benchmark or statistical certification runs have been executed yet. See [Verified Day 1 Live Inference Evidence](#verified-day-1-live-inference-evidence) and [`docs/PRISM_API_EVIDENCE.md`](docs/PRISM_API_EVIDENCE.md).

## Project Objective

ConformaIndic evaluates and implements **language-aware selective routing with Mondrian conformal prediction sets** for Sarvam's System-1 decision model (`sarvam-prism`), targeting English (`en-US`), Kannada (`kn-IN`), Tamil (`ta-IN`), and Hindi (`hi-IN`) under the frozen scientific specification in [`specs/`](specs/).

**Important framing (from the frozen spec):** Sarvam documents Prism as *conservative* in Indian languages (~38.4% coverage vs ~68.5% in English at a `0.90` top-probability threshold, with observed error below expected among accepted predictions). ConformaIndic never conflates three distinct quantities:

| Quantity | Definition | Role in P0 |
|---|---|---|
| **Automation coverage ($\phi$)** | Fraction of requests auto-accepted | Maximize |
| **Selective risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Control at target $r^* = 5\%$ (split-sample certified on `cal-B`) |
| **Conformal set coverage** | $P(\text{true label} \in C(x))$ | Supporting output, nominal $1 - \alpha$ ($\alpha = 0.10$ primary) |

Set coverage does **not** bound accepted-singleton error, and calibrated probabilities alone do **not** guarantee routing risk. No "conformal risk control" claims or unverified statistical guarantees are made.

## Architecture

### Day 1 Scope (Implemented & Offline-Verified)

```text
Utterance (kn-IN / ta-IN / hi-IN / en-US)
   │
   ▼
SarvamPrismClient (POST https://api.sarvam.ai/v2/systemone, api-subscription-key)
   │  • Enforces call cap (default 4, hard max 48) and payload size cap
   │  • Fail-closed HTTP handling (402 quota stop, 403 auth stop, no auto-retry)
   ▼
validate_choice_response()
   │  • Verifies exact option key set, finite non-bool probabilities in [0, 1]
   │  • Checks unit-mass residual (<= 1e-3), winner/argmax agreement, usage tokens
   │  • Separates raw p_top = probabilities[choice] from rescaled `confidence`
   ▼
baseline.assess_preliminary_review()  [UNCERTIFIED_PRELIMINARY_BASELINE]
   │  • Predictive entropy H(p), normalized entropy H(p)/log(K), top-2 margin
   │  • Preliminary threshold on p_top ONLY (never `confidence`)
   └─► AUTO_ROUTE_CANDIDATE  or  RECOMMEND_HUMAN_REVIEW  (certified=False)
```

### Target Frozen P0 Pipeline (Upcoming — Not Implemented Tonight)

See [`specs/FINAL-execution-specification.md`](specs/FINAL-execution-specification.md) and [`specs/SPEC-AMENDMENT-statistical-and-deployment.md`](specs/SPEC-AMENDMENT-statistical-and-deployment.md):

1. Verified Amazon MASSIVE 1.1 parallel splits (`dev` $\rightarrow$ `cal-A` / `cal-B`, `test` held out once).
2. Resumable JSONL collection cache for `sarvam-prism`.
3. Method A (primary): per-language selective thresholds selected on `cal-A`, certified on `cal-B` via Clopper–Pearson.
4. Method B (ablation): per-language temperature scaling fit on `cal-A`.
5. Method C (supporting output): Mondrian APS conformal prediction sets (LAC comparator).
6. Static reliability dashboard + qualitative demo with cached fallback.

## Repository Structure

```text
.
├── docs/
│   └── PRISM_API_EVIDENCE.md                  # Verified API contract, catalog output, blockers
├── specs/                                     # Frozen scientific specs (preserved byte-for-byte)
│   ├── FINAL-execution-specification.md
│   ├── SPEC-AMENDMENT-statistical-and-deployment.md
│   └── CODING-AGENT-HANDOVER-pilot.md
├── src/
│   ├── pilot.py                               # Repaired controlled pilot scaffold (caps intact)
│   └── conformaindic/
│       ├── __init__.py
│       ├── prism_client.py                    # Bounded POST /v2/systemone client
│       ├── validation.py                      # Strict choice-response & probability validator
│       ├── baseline.py                        # Entropy, margin, uncertified baseline recommender
│       ├── scenarios.py                       # 18 MASSIVE 1.1 scenarios + 4-language demo fixtures
│       └── demo.py                            # CLI demo (offline-fixture default / gated live mode)
├── tests/
│   ├── test_pilot_checks.py                   # Original + expanded pilot contract tests
│   ├── test_validation.py                     # Schema, malformed-vector, and MockTransport tests
│   └── test_baseline_and_demo.py              # Entropy, p_top-vs-confidence, and CLI gate tests
├── .env.example
├── .gitignore
├── pyproject.toml
└── requirements.txt
```

## Setup

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional credential setup for a future live smoke test (never commit `.env`):

```bash
cp .env.example .env
# Edit .env locally to set SARVAM_API_KEY=... OR export it in your shell:
export SARVAM_API_KEY="<your-sarvam-api-key>"
```

## Working Demonstration Instructions

### 1. Run Deterministic Offline Tests

```bash
pytest -v
```

### 2. Run the 4-Language Scenario Demo (Offline Synthetic Fixtures — Zero API Calls)

```bash
PYTHONPATH=src python3 -m conformaindic.demo --mode offline-fixture
```

Prints normalized probabilities, winner, separate rescaled `confidence`, predictive entropy (`H(nats)` / `H_norm`), top-2 margin, and the `UNCERTIFIED_PRELIMINARY_BASELINE` review recommendation across `kn-IN`, `ta-IN`, `hi-IN`, and `en-US`.

### 3. Run the Pilot Plan Dry Run (Zero API Calls)

```bash
python3 src/pilot.py --balance-before 100 --dry-run
```

### 4. Run a Bounded Live Smoke Test (Only After Setting Key & Dashboard Check)

Because Sarvam does not expose a programmatic credit-balance API endpoint, live mode explicitly requires `SARVAM_API_KEY`, `--balance-before`, and `--confirm-manual-credit-check`:

```bash
export SARVAM_API_KEY="<your-sarvam-api-key>"
PYTHONPATH=src python3 -m conformaindic.demo \
  --mode live \
  --balance-before <BALANCE_FROM_DASHBOARD> \
  --confirm-manual-credit-check \
  --max-calls 4 \
  --output results/live_day1_smoke.json
```

Immediately record `balance-after` from the Sarvam/Indus dashboard to confirm actual debit is `<= 5 credits`. Note that `results/live_*.json` is gitignored by default.

## Verified Day 1 Live Inference Evidence

One authorized live call (`demo-kn-01`, Kannada `kn-IN`, 18 MASSIVE 1.1 scenarios, 0 retries) succeeded against `POST https://api.sarvam.ai/v2/systemone` using `sarvam-prism`:

| Metric | Observed Value |
|---|---|
| HTTP Status / Latency | `200 OK` / `0.3273 s` |
| Request ID (`x-request-id`) | `20261225_484b49a0-d955-4703-981e-6bed2df579b8` |
| Token Usage | `input_tokens = 403`, `output_tokens = 0` |
| Estimated Cost (`₹4.00 / 1M` input tokens, excl. GST) | `₹0.001612` |
| Winner / `p_top` / separate `confidence` | `alarm` / `0.971846` / `0.970190` (exact formula diff `0.000000`) |
| 18-Option Probability Sum / Residual | `0.99999999` / `0.00000001` |
| Entropy (`H` / `H_norm`) / Top-2 Margin | `0.207964` nats / `0.071951` / `0.969794` |
| Uncertified Recommendation (`p_top >= 0.90`) | `AUTO_ROUTE_CANDIDATE` (`certified = False`) |
| Dashboard Balance (`before` → `after`) | `1099` (integer reading) → `1099.61` (2-decimal reading) |
| Credits Consumed | **Indeterminate / sub-resolution** (estimated `₹0.001612` < `0.01` dashboard granularity; exact debit rate unverified pending multi-call pilot) |

*Full sanitized evidence, top-5 probabilities, and billing precision notes: [`docs/PRISM_API_EVIDENCE.md`](docs/PRISM_API_EVIDENCE.md).*

## Current Status & Blockers

| Item | Status |
|---|---|
| Official Sarvam Prism contract & `/v2/models` catalog verified | Done ([evidence](docs/PRISM_API_EVIDENCE.md)) |
| Frozen specs preserved verbatim under `specs/` | Done |
| Pilot API blockers repaired in `src/pilot.py` (caps intact) | Done |
| Minimal `SarvamPrismClient` + strict validator + uncertified baseline | Done |
| 4-language scenario demo (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) | Done (offline synthetic fixtures verified) |
| Deterministic offline test suite (`pytest -v`) | Done (47 passed, 0 failed) |
| Single-call live Kannada `sarvam-prism` verification (`<= 5 credits`) | **Done** (`HTTP 200`, `0.3273 s`, validated 18-option output; no material debit) |
| Programmatic balance API / exact credit-to-INR debit rate | **Open** — no balance API endpoint exists; single-call cost fell below `0.01` display granularity (verify in Day 2 multi-call pilot with matching 2-decimal readings) |
| Live `ta-IN`, `hi-IN`, `en-US` calls + repeatability | Pending Day 2 pilot |
| Placeholder 60 intent IDs in `src/pilot.py` | Pending Step 1 MASSIVE 1.1 dataset verification |
| Bulk scoring / statistical core / conformal sets / dashboard | Intentionally deferred to Days 2–5 |

## Scientific Roadmap

Per [`specs/FINAL-execution-specification.md`](specs/FINAL-execution-specification.md):

- **Day 2 (26 Dec):** Verify Amazon MASSIVE 1.1 (`en-US`, `kn-IN`, `ta-IN`, `hi-IN`, CC BY 4.0); replace 60 placeholder intents in `src/pilot.py`; execute approved `<= 48`-call pilot and lock tier (`1,000+1,000` target or `500+500` minimum/lang); begin resumable collection.
- **Day 3 (27 Dec):** Implement statistical core with tests; fit/certify Methods A & B (`cal-A` / `cal-B`), compute Mondrian APS conformal sets (Method C), run frozen test evaluation once, draft dashboard.
- **Day 4 (28 Dec):** Harden demo with cached fallback, audit README claims, complete product feedback and submission checks.
- **Day 5 (29 Dec):** Record demo video and submit by 21:00 IST (deadline: 30 Dec 00:00 IST).

## Dataset Attribution & Security

- This repository references the **Amazon MASSIVE 1.1** scenario taxonomy (CC BY 4.0) for scenario classification labels. No dataset files are bundled here.
- Day 1 demo utterances in `src/conformaindic/scenarios.py` are qualitative examples only and are excluded from benchmark calibration and evaluation splits.
- `.env`, API keys, raw datasets, and live output files (`results/live_*.json`) are excluded via `.gitignore`.
