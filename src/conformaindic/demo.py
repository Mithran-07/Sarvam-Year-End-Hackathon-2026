"""CLI demonstration for ConformaIndic Day 1 scenario classification.

Supports two explicit modes:
  - `offline-fixture` (default): zero network calls; runs deterministic synthetic
    payloads matching the verified POST /v2/systemone schema.
  - `live`: calls Sarvam Prism (max 4 calls by default, hard cap 48) ONLY when
    SARVAM_API_KEY is set, --balance-before is provided, and --confirm-manual-credit-check
    is passed (since Sarvam exposes no programmatic balance query endpoint).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from conformaindic.baseline import (
    BASELINE_DISCLAIMER,
    BASELINE_LABEL,
    assess_preliminary_review,
)
from conformaindic.prism_client import (
    HARD_MAX_CALLS,
    PrismClientError,
    SarvamPrismClient,
)
from conformaindic.scenarios import (
    DEMO_EXAMPLES,
    OFFLINE_FIXTURE_RESPONSES,
    OFFLINE_FIXTURE_SOURCE,
    SCENARIO_CRITERIA,
    SCENARIO_INSTRUCTIONS,
    SCENARIO_QUESTION_ID,
)
from conformaindic.validation import PrismValidationError, validate_choice_response


def run_demo(
    *,
    mode: str,
    threshold: float = 0.90,
    max_calls: int = 4,
    balance_before: float | None = None,
    confirm_manual_credit_check: bool = False,
) -> dict[str, Any]:
    """Run the 4-language Day 1 scenario demo and return a sanitized summary dict."""
    if mode not in ("offline-fixture", "live"):
        raise ValueError(f"Unsupported mode: {mode!r}")
    if not (1 <= max_calls <= HARD_MAX_CALLS):
        raise ValueError(f"max_calls must be in 1..{HARD_MAX_CALLS}.")

    examples = DEMO_EXAMPLES[:max_calls]
    options = list(SCENARIO_CRITERIA.keys())
    records: list[dict[str, Any]] = []
    total_input_tokens = 0
    calls_executed = 0
    source_label = OFFLINE_FIXTURE_SOURCE

    client: SarvamPrismClient | None = None
    if mode == "live":
        if not os.environ.get("SARVAM_API_KEY", "").strip():
            raise SystemExit(
                "BLOCKED: SARVAM_API_KEY is not set in the environment. "
                "Zero live API calls executed. Export SARVAM_API_KEY locally (never commit it)."
            )
        if balance_before is None:
            raise SystemExit(
                "BLOCKED: --balance-before <dashboard_credits> is required for live mode "
                "so spend against the 5-credit ceiling can be audited. Zero live API calls executed."
            )
        if not confirm_manual_credit_check:
            raise SystemExit(
                "BLOCKED: Sarvam exposes no programmatic credit-balance API endpoint, so the "
                "5-credit ceiling cannot be automatically enforced by code alone. Pass "
                "--confirm-manual-credit-check only if you have recorded your dashboard balance "
                "and will verify balance-after immediately. Zero live API calls executed."
            )
        source_label = "LIVE_SARVAM_PRISM_API"
        client = SarvamPrismClient(max_calls=max_calls)

    for example in examples:
        if mode == "offline-fixture":
            raw_resp = OFFLINE_FIXTURE_RESPONSES[example.example_id]
            decision = validate_choice_response(
                raw_resp,
                question_id=SCENARIO_QUESTION_ID,
                expected_options=options,
            )
            latency_s = 0.0
        else:
            assert client is not None
            try:
                decision, latency_s, _raw = client.classify_choice(
                    example.utterance,
                    question_id=SCENARIO_QUESTION_ID,
                    criteria=SCENARIO_CRITERIA,
                    instructions=SCENARIO_INSTRUCTIONS,
                )
            except (PrismClientError, PrismValidationError) as exc:
                raise SystemExit(f"STOP on {example.locale} ({example.example_id}): {exc}") from None
            calls_executed += 1

        assessment = assess_preliminary_review(decision, probability_threshold=threshold)
        total_input_tokens += decision.usage.input_tokens

        records.append(
            {
                "example_id": example.example_id,
                "locale": example.locale,
                "language": example.language_name,
                "qualitative_demo_only": example.qualitative_demo_only,
                "intuitive_scenario": example.intuitive_scenario,
                "model": decision.model,
                "winner": decision.winner,
                "p_top": round(decision.top_probability, 6),
                "confidence": round(decision.confidence, 6),
                "expected_confidence": round(decision.expected_confidence, 6),
                "probability_sum_residual": decision.sum_residual,
                "predictive_entropy_nats": round(assessment.predictive_entropy_nats, 6),
                "normalized_entropy": round(assessment.normalized_entropy, 6),
                "top_two_margin": round(assessment.top_two_margin, 6),
                "threshold_on_p_top": assessment.threshold_on_top_probability,
                "recommendation": assessment.recommendation,
                "baseline_label": assessment.label,
                "certified": assessment.certified,
                "input_tokens": decision.usage.input_tokens,
                "output_tokens": decision.usage.output_tokens,
                "latency_s": round(latency_s, 4),
            }
        )

    return {
        "mode": mode,
        "source": source_label,
        "baseline_label": BASELINE_LABEL,
        "baseline_disclaimer": BASELINE_DISCLAIMER,
        "certified": False,
        "api_calls_executed": calls_executed,
        "balance_before": balance_before,
        "balance_after": None,
        "credits_consumed": None if mode == "live" else 0,
        "total_input_tokens": total_input_tokens,
        "estimated_inr_at_4_per_1m": round(total_input_tokens * 4.0 / 1_000_000.0, 6)
        if mode == "live"
        else 0.0,
        "results": records,
    }


def _print_report(summary: dict[str, Any]) -> None:
    if summary["mode"] == "offline-fixture":
        print("=== CONFORMAINDIC DAY 1 DEMO: OFFLINE FIXTURE MODE (NO LIVE API CALLS) ===")
        print("NOTE: Probabilities below are synthetic offline fixtures matching the verified")
        print("      POST /v2/systemone schema. They are NOT live Sarvam Prism measurements.")
    else:
        print("=== CONFORMAINDIC DAY 1 DEMO: LIVE SARVAM PRISM SMOKE TEST ===")
        print(f"API calls executed: {summary['api_calls_executed']} | balance_before: {summary['balance_before']}")
        print("Record balance_after from the Sarvam/Indus dashboard to verify credits <= 5.")

    print(f"Baseline status: {summary['baseline_label']} (certified={summary['certified']})")
    print("-" * 108)
    print(
        f"{'LOCALE':<8} {'WINNER':<12} {'P_TOP':>7} {'CONF':>7} {'H(nats)':>8} "
        f"{'H_norm':>7} {'MARGIN':>7} {'TOKENS':>7}  RECOMMENDATION"
    )
    print("-" * 108)
    for row in summary["results"]:
        print(
            f"{row['locale']:<8} {row['winner']:<12} {row['p_top']:>7.4f} {row['confidence']:>7.4f} "
            f"{row['predictive_entropy_nats']:>8.4f} {row['normalized_entropy']:>7.4f} "
            f"{row['top_two_margin']:>7.4f} {row['input_tokens']:>7d}  {row['recommendation']}"
        )
    print("-" * 108)
    print(summary["baseline_disclaimer"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="ConformaIndic Day 1 multilingual scenario classification demo."
    )
    parser.add_argument(
        "--mode",
        choices=("offline-fixture", "live"),
        default="offline-fixture",
        help="Run deterministic offline fixtures (default) or live Sarvam Prism smoke test.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.90,
        help="Uncertified preliminary threshold applied to p_top (NOT confidence). Default: 0.90.",
    )
    parser.add_argument(
        "--max-calls",
        type=int,
        default=4,
        help=f"Maximum demo items/calls (1..{HARD_MAX_CALLS}). Default: 4.",
    )
    parser.add_argument(
        "--balance-before",
        type=float,
        default=None,
        help="Dashboard credit balance before running live mode (required for --mode live).",
    )
    parser.add_argument(
        "--confirm-manual-credit-check",
        action="store_true",
        help="Acknowledge manual dashboard balance verification before/after live mode.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write sanitized JSON output (contains no credentials).",
    )
    args = parser.parse_args(argv)

    summary = run_demo(
        mode=args.mode,
        threshold=args.threshold,
        max_calls=args.max_calls,
        balance_before=args.balance_before,
        confirm_manual_credit_check=args.confirm_manual_credit_check,
    )
    _print_report(summary)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote sanitized JSON report to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
