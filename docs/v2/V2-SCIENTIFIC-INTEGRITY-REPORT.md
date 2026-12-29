# Viveka AI V2 — Scientific Integrity Report

## Verified Protocol Constants (Read Directly from Source)

- `src/conformaindic/science/p0_evidence.py`: `APPROVED_PLAN_SHA256 = None`
- `src/conformaindic/science/p0_protocol.py`:
  - Primary conformal method: `aps` (inclusive cumulative); explicit comparator: `lac`
  - Selective risk target: `0.05` (Clopper-Pearson on disjoint `cal_b`); held-out Wilson 95% upper bound: `0.075`
  - Conformal alpha: `0.10` (sensitivity `0.05`)
  - Primary languages: `en-US`, `kn-IN`, `ta-IN`, `hi-IN`
  - Partition tier: `cal_a = 500`, `cal_b = 500`, `test = 1000` (duplicate-group disjoint)
  - Pilot ceiling: `HARD_MAX_CALLS = 48`
- `src/conformaindic/science/calibration.py`:
  - Positive scalar temperature `T > 0` in log-probability space preserves class ranking, argmax, and top-1 accuracy.
  - Probabilities are explicitly **not** treated as raw logits.
  - UI displays single-item synthetic NLL/Brier illustration clearly labeled non-empirical.

## Scientific Guardrails Verified

- **No empirical claims:** `empirical_runs_attached = False` across `/api/v2/capabilities`, `/api/v2/research/evidence`, and all Lab views.
- **No individual correctness guarantees:** Conformal Lab and Research screens explicitly state that target coverage (`1 - α`) is marginal under within-group exchangeability, not a guarantee on individual predictions.
- **No global pooling:** Mondrian APS reports all four language groups individually as `PENDING_EVALUATION` with `pooling_used = False`.
- **Undefined risk handling:** When `accepted == 0`, `/api/v2/lab/threshold` and `/api/v2/lab/risk-coverage` return `risk: null` (never `0.0`).
- **Independent policies:** Fixed threshold, language-aware selective prediction, and Mondrian APS evaluate the same request independently — returning `Accept`, `Escalate`, and `Clarify` respectively on the synthetic ₹10,000 Tamil scenario.
