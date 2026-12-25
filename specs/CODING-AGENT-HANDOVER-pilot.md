# Coding-Agent Handover — ConformaIndic Pilot Execution

**For:** Mithran's coding agent (Codex / Antigravity), running locally on his MacBook.
**Authority:** Pilot approved by Mithran 25 Dec 2026 night. This handover does **not** authorise bulk scoring, purchases, top-ups, publishing, or external contact.
**Read first:** `FINAL-execution-specification.md` + `SPEC-AMENDMENT-statistical-and-deployment.md` (same folder). Scaffold: `../conformaindic/`.

## Hard restrictions (binding)

- Maximum **48 API calls** total; maximum **5 existing hackathon credits**.
- No purchases, payments, subscriptions, or automatic top-ups.
- No bulk scoring (8,000/4,000-call runs need separate approval after pilot results).
- API key only via `SARVAM_API_KEY` environment variable. Never in chat, code, logs, README, or git history. Verify `.gitignore` covers `.env` before any commit.
- **Stop immediately** and report if: authentication fails, probability vector integrity fails, dataset compatibility fails, or credit accounting is unclear/exceeds cap. Do not retry unchanged requests.

## Step 0 — Verify API schema before any call (no calls yet)

1. Open `https://docs.sarvam.ai/api-reference/decisions/systemone` and the Prism model page.
2. Confirm: base URL, auth header format, exact request payload for a `choice` question with 60 options, exact response shape for per-option probabilities, `usage` token fields, error codes.
3. Adapt **only** `build_payload()` and `parse_probabilities()` in `conformaindic/src/pilot.py`. Do not weaken caps or integrity checks.
4. Replace placeholder `INTENTS` with the exact 60 MASSIVE intent IDs.

## Step 1 — Dataset compatibility (no API calls)

1. Download MASSIVE 1.1 (verify official source/licence CC BY 4.0; record version + date).
2. Verify en-US, kn-IN, ta-IN, hi-IN present; dev 2,033 / test 2,974 / train 11,514 per language (report actuals if different).
3. Verify parallel IDs align across languages; calibration (dev) and test ID sets disjoint.
4. If any check fails: stop, report, make no API calls.

## Step 2 — Dry run

```
cd conformaindic
python3 src/pilot.py --balance-before <balance from Indus dashboard> --dry-run
```
Expected: plan of 36 calls (20 smoke + 16 repeatability), under the 48 cap.

## Step 3 — Execute pilot

```
export SARVAM_API_KEY=<key from Indus, typed locally, never pasted into chat>
python3 src/pilot.py --balance-before <balance>
```
Script stops itself on HTTP errors or probability-integrity failures. Smoke utterances are qualitative; if MASSIVE is local, prefer 5 train-split utterances/language with gold labels and record top-1 correctness.

## Step 4 — Report back (exact fields)

Fill `conformaindic/results/pilot-report.json` and return to Mithran/Muse:
- Calls made; balance before/after; **actual credits consumed** (must be ≤5; if debit cannot be determined, say so — that is a blocker, not a detail).
- Per language: top-label sanity, probability sum/integrity, option-mapping correctness.
- Repeatability: top-label stability, max |Δp_top| across repeats.
- Tokens per call by language; latency p50/p95; any 429s.
- Projected cost/throughput for 8,000-call target and 4,000-call minimum tiers using **measured** debit and latency.
- Dataset compatibility results from Step 1.
- Go/no-go recommendation with reasons. **Do not start bulk scoring.**

## Environment prepared by Muse

`conformaindic/` scaffold: `src/pilot.py` (stdlib-only, caps + integrity checks, dry-run verified), `.gitignore` (`.env` covered), `.env.example`, `tests/`, `results/`. Statistical core, collection job, and dashboard are **not** built yet — they follow pilot approval per the frozen spec.
