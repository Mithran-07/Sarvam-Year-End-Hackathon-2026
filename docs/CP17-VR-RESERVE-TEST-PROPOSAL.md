# CP17-VR — Reserve Test & Auto-Top-Up Resolution Proposal (VR2)

> **Execution status: BLOCKED.**
> ALL further live API execution remains **BLOCKED** — including the reserve proposals below, Phase 2 `p2-sarvam-105b`, and any bulk scoring. This document is a **proposal only**; it authorizes **zero** API calls, makes **zero** edits to `specs/` or `results/`, and has **not** been executed.
> **Privacy notice:** Exact account balances, request IDs, local home paths, and raw utterances are excluded.

## Budget Envelope Context (No New Cap Requested)

- Historical ledger position: **33 / 48** cumulative attempts (`1` historical Day 1 call + `32` Phase 1B calls; `0` in flight).
- Unused reserve remaining within the `48`-call cap: **15 calls**.
- Proposed reserve usage (pending `OD-2` + `OD-3`):
  - Shuffled-option mapping stability check: **4 calls**
  - Concurrency Wave 1 (primary proposed scope): **4 calls**
  - **Wave 1 total: 8 calls** (cumulative **41 / 48**, leaving **7 reserve calls unused**)
  - Optional Concurrency Wave 2 (**requires separate written approval; NO automatic second wave**): **4 calls** (cumulative **45 / 48**, leaving **3 reserve calls unused**)
- **Detection-only credit disclaimer:** Request-count caps are hard-enforced pre-send against the locked persistent ledger + anchor sidecar. Post-request two-decimal balance checks are **detection-only** and **cannot** guarantee a monetary ceiling was not breached mid-request, mid-wave, or by external account activity. No verified INR-to-credit equivalence is assumed (`inr_credit_equivalence_verified: false`).

---

## (a) Auto-Top-Up OFF Resolution Path (`UNVERIFIED_SETTING_NOT_FOUND` — `H1` / `OD-3`)

Before **any** further live call (reserve probe, `p2-sarvam-105b`, or bulk), resolve the unverified auto-top-up status via this sequential path and attach dated evidence to `OD-3`:

1. **Pay As You Go dashboard verification:** Log into the Sarvam billing/console dashboard and inspect **Pay As You Go**, **Billing**, **Credits**, **Subscriptions**, and **Account Limits** pages. Record date (UTC), plan/program type (e.g., prepaid hackathon credit grant vs billed account), and whether any auto-top-up, auto-recharge, or recurring charge toggle exists. Store redacted screenshot/notes (no API keys, card numbers, emails, or account IDs).
2. **Billing-method check:** Confirm whether a card, UPI mandate, or post-paid billing instrument capable of automatic recharge is attached. Document `"none attached"` or redacted method status without changing account settings autonomously.
3. **Sarvam support confirmation:** If no self-serve auto-top-up toggle is visible, submit a written inquiry to Sarvam support asking:
   - Whether auto-top-up exists on this account type / hackathon-credit tier;
   - Whether automatic charging is disabled or architecturally inapplicable once promotional credits reach zero (confirm hard stop / `402` behavior).
   Archive the written response date and reference (redacted if shared).
4. **Explicit documented owner risk-acceptance (fallback only if no toggle exists):** If steps 1–3 show no verifiable toggle exists, further live calls remain blocked unless the owner records a **signed, dated written risk-acceptance** acknowledging:
   - Auto-top-up OFF could not be independently verified via platform toggle (`UNVERIFIED_SETTING_NOT_FOUND`);
   - All remaining controls are compensating controls, not a billing-layer hard stop: hard pre-send request-count caps, zero retries, atomic wave reservation, stop-on-guard-failure, detection-only post-wave balance checks, small wave sizes (4 calls), and single-operator exclusivity (no concurrent external account usage).

---

## (b) Shuffled-Option Mapping Stability Proposal (4 Calls — Not Authorized)

**Objective:** Close the missing §7.4 shuffled-option check using **4 calls** (1 per primary locale: `kn-IN`, `ta-IN`, `hi-IN`, `en-US`).

### Design
- **Item selection:** 1 clean MASSIVE 1.1 `train` item from the existing 6-item pilot set (frozen before approval; never `dev` or `test`), compared against its existing fixed-order Phase 1B pilot record.
- **Permutation:** 1 deterministic, seed-derived permutation of the canonical 60-intent option list (distinct from canonical order; permutation seed, permuted option order hash, and inverse index map recorded prior to dispatch). Use the same permuted order across all 4 locales so language remains the only varying factor.
- **Mapping back:** Before comparing metrics, map each returned option ID and probability back to its canonical 60-intent ID using the inverse permutation. Reject duplicate keys and unknown/missing IDs.
- **Call parameters:** `1` call × `4` locales = **4 calls**, sequential execution, **zero retries**, fresh exact 2-decimal balance recorded before and after (detection-only).

### Mandatory Distinction: Label Mapping Integrity vs Model Order Sensitivity

| Evaluation Layer | Checks / Metrics | Interpretation | Failure Action |
|---|---|---|---|
| **1. Label mapping integrity** *(pass/fail contract check)* | Returned option ID set == canonical 60-intent set; no missing/extra/duplicate keys; inverse map aligns every probability slot to canonical ID; finite values in `[0, 1]`; pre-normalization residual and normalized residual reported separately (`sum = 1 ± 1e-3`); argmax matches reported top label & `p_top`; rescaled `confidence` consistent with `(60 × p_top − 1) / 59`. | Tests the **adapter, prompt contract, parser, and ID-mapping logic**. | **Hard failure — stop immediately.** Diagnose adapter/parser/contract defect before any further live calls. |
| **2. Model order sensitivity** *(exploratory behavioral observation)* | Mapped top-1 winner agreement vs fixed-order record; element-wise comparison of mapped 60-option probability vectors; `\|Δp_top\|` (fixed vs shuffled); Total Variation Distance `TVD = 0.5 × Σ \|p_fixed(i) − p_shuffled(i)\|`; runner-up/gold rank shift. | Measures how the **model's probability distribution** responds to option ordering. **Numerical sensitivity (including `\|Δp_top\|`, nonzero `TVD`, or even a winner shift on a close call) is an exploratory observation — NOT automatically an adapter defect.** | Log and report alongside mapping-integrity result; do **not** misclassify as an adapter bug. Escalate for owner review if large shift occurs (e.g., evaluate margin/prompt design before bulk). |

**Scope limit:** 4 calls on 1 item across 4 locales provide a targeted mapping spot-check only — not general order invariance across all 60 intents or the full dataset.

---

## (c) Modest Concurrency Probe Proposal (Wave 1: 4 Calls — Not Authorized)

**Objective:** Close the missing §7.8 initial concurrency probe (`start at 4`) without exhausting the 15-call reserve or creating unbudgeted retries/overshoots.

### Wave Structure
- **Wave 1 (proposed scope):** **4 concurrent requests** (1 clean train item per locale across `kn-IN`, `ta-IN`, `hi-IN`, `en-US`, dispatched as a single synchronized wave of 4).
- **Optional Wave 2 (NOT authorized by Wave 1 approval):** **4 concurrent requests**, considered **only** after Wave 1 is fully reconciled, clean (`0` errors/`429`s/`5xx`), and covered by a **separate, explicit written owner approval**. **NO automatic second wave.**
- **Total reserve consumption:** `4` (shuffled) + `4` (Wave 1) = **8 / 15 reserve** (`41 / 48` cumulative; **7 reserve unused**). If Wave 2 is later separately approved: **12 / 15 reserve** (`45 / 48` cumulative; **3 reserve unused**).

### Mandatory Execution & Accounting Safeguards
1. **Atomic pre-dispatch reservation of ALL attempts:** Acquire the ledger lock and atomically reserve **all 4 wave attempt keys** in the persistent ledger + anchor sidecar (transitioning `reserved/in_flight` count from `0 → 4` and checking `cumulative + 4 ≤ 48` and `≤ wave_cap`) **before** opening any network request. If atomic reservation fails for any slot, dispatch **0** requests.
2. **Explicit accounting for already-in-flight requests on failure:** Once a wave's requests are dispatched, any failure on one request does **not** undo requests already on the wire. Every pre-reserved attempt remains explicitly accounted for (`completed_ok`, `completed_error`, or `unknown_in_flight_outcome`) until reconciled; timed-out or ambiguously terminated calls remain charged against the 48-call attempt budget and are **never** silently deleted or assumed free.
3. **Immediate stop of subsequent dispatches on guard failure:** A shared abort latch stops **all not-yet-dispatched** requests immediately upon any:
   - Auth/billing/client error (`400`, `401`, `402`, `403`, `404`, `422`),
   - Rate limit or server error (`429`, `5xx`),
   - Timeout / transport error,
   - Malformed vector / schema / mapping-integrity failure,
   - Detection-only balance guard trigger (if observed post-call balance breaches ceiling or moves unexpectedly).
4. **NO automatic second wave:** Wave execution strictly terminates after Wave 1 completes and reconciles. Higher concurrency (`Wave 2` or stepping beyond 4) requires fresh review and a separate written owner decision.
5. **Zero retries:** No exponential backoff retries or automatic replays inside reserve probes. Any `429` or `5xx` is recorded directly as wave evidence.
6. **Hard pre-send caps & single-operator exclusivity:** Hard cap = approved wave size (`4`), enforced pre-send against the locked ledger + anchor sidecar. Operator confirms no concurrent account activity during the wave window.
7. **Detection-only credit disclaimer & exact post-wave reconciliation:** Capture fresh exact 2-decimal balance before and after the wave (post-request balance checks are **detection-only** and cannot prevent mid-wave monetary overshoot or external account activity; no INR-to-credit equivalence). Reconcile using VR3 future-only ledger/report metadata (`next_checkpoint_batch_index` → `6`, `7`, …, `O_EXCL` versioned snapshot, separate `recorded_wire_sum_residual` vs `stored_normalized_sum_residual`, `request_id_source`, `origin_authenticated=False`, `report_scope="session_only"`).

### Measurements Recorded
- Per-call and wave wall-clock latency (`min`, `median`, `p95`, `max`, aggregate throughput).
- HTTP status codes, `429`/`5xx`/timeout counts, malformed-vector count.
- `usage.input_tokens`, `request_id_source`, distinct `recorded_request_id` count.
- Post-wave 2-decimal balance delta (`detection_only_post_request`; `inr_credit_equivalence_verified: false`).

**Scope limit:** A 4-call wave (or 8 calls across two separately approved waves) tests basic concurrent dispatch, error handling, and burst tolerance only. It does **not** establish a sustained rate-limit curve or SLA for 4,000–8,000 bulk requests.

---

## Pre-Execution Checklist (All Currently Unmet)

- [ ] `OD-1` resolved/acknowledged (protocol deviation governance recorded; `specs/` unchanged).
- [ ] `OD-3` resolved (auto-top-up OFF verified via steps 1–3, or explicit written owner risk-acceptance logged via step 4).
- [ ] `OD-2` explicit written approval for exact wave scope (4 shuffled + 4 concurrency Wave 1 = 8 calls max; Wave 2 excluded).
- [ ] Fresh exact 2-decimal balance recorded immediately before each step; zero concurrent account usage confirmed.
- [ ] Independent verification of VR3 future-only evidence-integrity changes (`src/pilot.py`, `src/conformaindic/prism_client.py`) passed before any live dispatch.
- [ ] No request dispatched if any checkbox above is unmet. **Proposal NOT executed.**
