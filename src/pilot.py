#!/usr/bin/env python3
"""ConformaIndic controlled API pilot. Hard caps: 48 calls, stop on any integrity failure.

Verified against the official POST /v2/systemone Decisions API contract
(https://docs.sarvam.ai/api-reference/decisions/systemone) on 2026-12-25 IST.
`build_payload()` and `parse_probabilities()` have been repaired to match the
official schema; all caps, SMOKE utterances, and integrity checks are preserved.

Usage:
  export SARVAM_API_KEY=...        # never commit, never print
  python3 src/pilot.py --balance-before <credits> --dry-run   # no calls, prints plan
  python3 src/pilot.py --balance-before <credits>             # executes pilot
Afterwards record balance-after from the Indus dashboard and fill results/pilot-report.json.
"""
import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MAX_CALLS = 48
MAX_CREDITS = 5
API_URL = "https://api.sarvam.ai/v2/systemone"
MODEL = "sarvam-prism"
QUESTION_ID = "intent"
INSTRUCTIONS = "Classify the user utterance into the single best matching assistant intent."

# Smoke utterances (qualitative only; replace with MASSIVE train items when dataset is local).
# 5 per language; first 2 per language are repeated 3x for repeatability.
SMOKE = {
    "en": ["I want to change my delivery address", "Where is my refund?",
           "Book a cab to the airport tomorrow", "Turn off the bedroom lights",
           "What is the weather in Bengaluru today?"],
    "kn": ["ನನ್ನ ಡೆಲಿವರಿ ವಿಳಾಸವನ್ನು ಬದಲಾಯಿಸಬೇಕು", "ನನ್ನ ಹಣ ಮರಳಿ ಎಲ್ಲಿ?",
           "ನಾಳೆ ವಿಮಾನ ನಿಲ್ದಾಣಕ್ಕೆ ಕ್ಯಾಬ್ ಬುಕ್ ಮಾಡಿ", "ಮಲಗುವ ಕೋಣೆಯ ದೀಪಗಳನ್ನು ಆಫ್ ಮಾಡಿ",
           "ಇಂದು ಬೆಂಗಳೂರಿನಲ್ಲಿ ಹವಾಮಾನ ಹೇಗಿದೆ?"],
    "ta": ["என் டெலிவரி முகவரியை மாற்ற வேண்டும்", "என் பணம் திரும்ப எங்கே?",
           "நாளை விமான நிலையத்திற்கு கேப் பதிவு செய்", "படுக்கையறை விளக்குகளை அணை",
           "இன்று பெங்களூரில் வானிலை எப்படி?"],
    "hi": ["मुझे अपना डिलीवरी पता बदलना है", "मेरा रिफंड कहाँ है?",
           "कल हवाई अड्डे के लिए कैब बुक करो", "बेडरूम की लाइट बंद करो",
           "आज बेंगलुरु में मौसम कैसा है?"],
}
# Placeholder 60 intent IDs: MUST be replaced with the exact 60 MASSIVE 1.1 intent IDs
# during Step 1 dataset compatibility setup before running the full pilot or bulk scoring.
INTENTS = [f"intent_{i:02d}" for i in range(60)]


def _is_finite_real(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_strict_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def build_payload(utterance: str) -> dict:
    """Build a verified POST /v2/systemone choice request for sarvam-prism."""
    return {
        "model": MODEL,
        "state": utterance,
        "questions": {
            QUESTION_ID: {
                "type": "choice",
                "instructions": INSTRUCTIONS,
                "criteria": {intent_id: intent_id.replace("_", " ") for intent_id in INTENTS},
            }
        },
    }


def parse_probabilities(resp: dict) -> dict[str, float]:
    """Validate a POST /v2/systemone response and return {option_id: probability}."""
    if not isinstance(resp, dict):
        raise ValueError("Response must be a JSON object.")
    if resp.get("model") != MODEL:
        raise ValueError(f"Unexpected model {resp.get('model')!r}; expected {MODEL!r}.")

    answers = resp.get("answers")
    if not isinstance(answers, dict) or QUESTION_ID not in answers:
        raise ValueError(f"Response missing answers[{QUESTION_ID!r}].")

    ans = answers[QUESTION_ID]
    if not isinstance(ans, dict) or ans.get("type") != "choice":
        raise ValueError(f"answers[{QUESTION_ID!r}] must be a choice object.")

    probs = ans.get("probabilities")
    if not isinstance(probs, dict) or not probs:
        raise ValueError("choice answer missing non-empty probabilities map.")

    parsed: dict[str, float] = {}
    for opt_id, val in probs.items():
        if not isinstance(opt_id, str):
            raise ValueError("Probability option ID must be a string.")
        if not _is_finite_real(val):
            raise ValueError(f"Probability for {opt_id!r} must be a finite number (not bool).")
        parsed[opt_id] = float(val)

    choice = ans.get("choice")
    if not isinstance(choice, str) or choice not in parsed:
        raise ValueError(f"choice winner {choice!r} is missing from probabilities.")
    max_prob = max(parsed.values())
    if parsed[choice] + 1e-9 < max_prob:
        raise ValueError(
            f"choice winner {choice!r} ({parsed[choice]}) does not match max probability ({max_prob})."
        )

    confidence = ans.get("confidence")
    if not _is_finite_real(confidence) or not (0.0 <= float(confidence) <= 1.0):
        raise ValueError("choice answer confidence must be a finite number in [0, 1].")

    usage = resp.get("usage")
    if not isinstance(usage, dict):
        raise ValueError("Response missing usage object.")
    input_tokens = usage.get("input_tokens")
    output_tokens = usage.get("output_tokens")
    if not _is_strict_int(input_tokens) or input_tokens <= 0:
        raise ValueError("usage.input_tokens must be a positive integer.")
    if not _is_strict_int(output_tokens) or output_tokens != 0:
        raise ValueError("usage.output_tokens must be integer 0 for sarvam-prism.")

    return parsed


def call_api(key: str, utterance: str):
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(build_payload(utterance)).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": key,
        },
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.loads(r.read().decode("utf-8"))
    return body, time.time() - t0


def check_vector(probs: dict) -> list[str]:
    problems = []
    if not isinstance(probs, dict):
        return ["probabilities must be a mapping"]
    if set(probs) != set(INTENTS):
        problems.append(f"option set mismatch: got {len(probs)} options")
    vals = list(probs.values())
    if any(not _is_finite_real(v) for v in vals):
        problems.append("probability non-numeric, bool, or non-finite")
        return problems
    fvals = [float(v) for v in vals]
    if any(v < 0.0 or v > 1.0 for v in fvals):
        problems.append("probability out of [0,1] or NaN")
    total = math.fsum(fvals)
    if abs(total - 1.0) > 1e-3:
        problems.append(f"probabilities sum to {total:.6f}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--balance-before", type=float, required=True, help="credit balance before pilot")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    plan = []  # (language, utterance, repeat_index)
    for lang, utts in SMOKE.items():
        for i, u in enumerate(utts):
            plan.append((lang, u, 0))
            if i < 2:
                plan += [(lang, u, 1), (lang, u, 2)]
    assert len(plan) <= MAX_CALLS, len(plan)
    print(f"Pilot plan: {len(plan)} calls (cap {MAX_CALLS}), credit cap {MAX_CREDITS}, "
          f"balance-before {args.balance_before}")
    if args.dry_run:
        print("Dry run: no calls made.")
        return

    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        sys.exit("STOP: SARVAM_API_KEY not set in environment.")

    results, failures = [], []
    for n, (lang, utt, rep) in enumerate(plan, 1):
        try:
            body, latency = call_api(key, utt)
        except urllib.error.HTTPError as e:
            sys.exit(f"STOP: HTTP {e.code} on call {n} ({lang}). Do not retry unchanged.")
        try:
            probs = parse_probabilities(body)
        except ValueError as e:
            sys.exit(f"STOP: schema validation failure on call {n} ({lang}): {e}")
        problems = check_vector(probs)
        if problems:
            sys.exit(f"STOP: probability integrity failure on call {n} ({lang}): {problems}")
        ans = body["answers"][QUESTION_ID]
        top = ans["choice"]
        p_top = probs[top]
        confidence = float(ans["confidence"])
        usage = body.get("usage", {}) if isinstance(body, dict) else {}
        results.append({
            "n": n,
            "language": lang,
            "repeat": rep,
            "choice": top,
            "top": top,
            "p_top": p_top,
            "confidence": confidence,
            "latency_s": round(latency, 3),
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
        })
        print(
            f"call {n}/{len(plan)} {lang} rep{rep} choice={top} p_top={p_top:.4f} "
            f"confidence={confidence:.4f} latency={latency:.2f}s tokens={usage.get('input_tokens')}"
        )

    out = {
        "calls": len(results),
        "balance_before": args.balance_before,
        "balance_after": None,
        "credits_consumed": None,
        "results": results,
        "failures": failures,
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/pilot-report.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(
        "Pilot calls complete. Record balance-after from Indus dashboard, "
        "compute credits consumed (must be <= 5), fill results/pilot-report.json."
    )


if __name__ == "__main__":
    main()
