# CP17-VR — Owner Decision Register

**Global Status:** **ALL further live execution is BLOCKED** (including reserve tests, Phase 2 `p2-sarvam-105b`, and bulk scoring).
**Plan Digest:** `APPROVED_PLAN_SHA256 = None` (unset; no bulk plan approved).
**Immutability:** No file under `specs/` or `results/` has been modified. Exact account balances, request IDs, local home paths, and raw utterances are excluded from this register.

## Decision Summary Table

| ID | Decision Topic | Status | Linked Findings / Gates | Current Constraint | Action Required from Owner |
|---|---|---|---|---|---|
| **OD-1** | Pilot protocol deviation (`specs/FINAL-execution-specification.md` §7 vs executed 32 calls) | `PENDING_OWNER_DECISION` *(partial)* | `H2` (context: `M1`–`M4`, `L1`–`L2`) | **Partial only:** Owner Decision 4 accepts the completed **32-request** collection as **exploratory pilot evidence ONLY**. Protocol deviation is **NOT** retroactively approved, `specs/` is **NOT** modified, and bulk readiness is **NOT** established. | Decide whether to (a) keep deviation explicitly unapproved/historical while relying on VR2 reserve evidence, or (b) issue a formal written deviation amendment/spec version decision (without rewriting historical logs). |
| **OD-2** | Reserve shuffled-option (4 calls) & concurrency probe (Wave 1: 4 calls; optional Wave 2: 4 calls) | `PENDING_OWNER_DECISION` | `H2`, `OD-1`, `OD-3`, VR3 verification | **NOT authorized.** Proposed in `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` (`8` calls default ≤ `15` reserve; optional Wave 2 requires **separate** approval and has no automatic trigger). Zero retries, atomic pre-dispatch reservation, detection-only credit disclaimer. | Issue explicit written approval (or rejection) scoped specifically to shuffled-option (4) and concurrency Wave 1 (4) only, after `OD-3` resolution and VR3 test pass. |
| **OD-3** | Auto-top-up OFF verification (`UNVERIFIED_SETTING_NOT_FOUND`) | `PENDING_OWNER_DECISION` | `H1` (blocks `OD-2`, `OD-4`, `OD-5`) | Platform setting remains `UNVERIFIED_SETTING_NOT_FOUND`. **Blocks all further live API calls.** | Complete `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` §(a): verify Pay As You Go dashboard / billing method / Sarvam support written confirmation — **OR** record explicit dated owner risk-acceptance acknowledging no toggle exists, with compensating controls. |
| **OD-4** | Phase 2 `p2-sarvam-105b` live execution | `PENDING_OWNER_DECISION` | `H1`, `OD-3` | **BLOCKED.** Still awaiting **fresh exact 2-decimal balance**, `OD-3` auto-top-up resolution, and separate phase-specific written approval. | Provide fresh exact 2-decimal balance privately (do not commit raw balances), resolve `OD-3`, and issue separate written Phase 2 approval scoped strictly to `p2-sarvam-105b` before any call. |
| **OD-5** | Bulk scoring tier lock (`8,000` target vs `4,000` minimum) | `PENDING_OWNER_DECISION` | `OD-1`, `OD-2`, `OD-3`, **A3** | **BLOCKED** pending `OD-1`..`OD-3` **plus A3** (throughput/rate-limit feasibility and verified credit/budget envelope; current ₹35.06 / ₹17.53 excl. GST estimates at assumed ₹4/M tokens are mechanical extrapolations only — **no verified INR-to-credit equivalence**). | After `OD-1`..`OD-3` and `A3` evidence land, select and pre-commit `8,000` (1,000+1,000/lang) or `4,000` (500+500/lang) tier — or descope per `specs/FINAL-execution-specification.md` §9 — before any bulk call. |
| **OD-6** | Public release, ToS / IP / attribution / redaction & `APPROVED_PLAN_SHA256` | `PENDING_OWNER_DECISION` | `M3`, `M4`, CP17-V public release gate | **BLOCKED.** No public distribution of examples, results, or code/artifacts; no live proxy or deployment approval. **`APPROVED_PLAN_SHA256` remains `None`.** | Review MASSIVE 1.1 CC BY 4.0 attribution, Sarvam & hackathon ToS/IP terms, and redaction (no request IDs, exact balances, home paths, or raw utterances). Separately authorize any plan hash (`APPROVED_PLAN_SHA256`) only when a bulk plan is formally approved. |

## Detailed Decision Records (Sign-Off Templates)

> Leave sign-off fields blank until the owner issues an explicit written decision. Do **not** infer approval from silence, exploratory acceptance, or prior general messages.

### OD-1 — Pilot Protocol Deviation (`PENDING_OWNER_DECISION`, partial)
- **What is already granted (Owner Decision 4):** Completed 32-request collection accepted as **exploratory pilot evidence ONLY**.
- **What is NOT granted:** Retroactive approval of the §7 protocol deviation (`6×4 + 1×2×4 = 32`, fixed order, 0 concurrency, 0 probes), any edit to `specs/`, or bulk scoring readiness.
- **Reference:** `docs/CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`.
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`

### OD-2 — Reserve Shuffled-Option & Concurrency Wave 1 (`PENDING_OWNER_DECISION`)
- **Scope if approved:** 4 shuffled-option calls + 4 concurrent Wave 1 calls = **8 calls max** (cumulative `41 / 48`; `7` reserve remaining). **Optional Wave 2 (4 calls) excluded** — requires separate approval.
- **Hard prerequisites:** `OD-3` resolved; VR3 future-only evidence-integrity checks verified; fresh exact 2-decimal balance recorded privately; detection-only credit disclaimer acknowledged.
- **Reference:** `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` §§(b)–(c).
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`

### OD-3 — Auto-Top-Up OFF Resolution (`PENDING_OWNER_DECISION`)
- **Current finding (`H1`):** `UNVERIFIED_SETTING_NOT_FOUND`.
- **Resolution options:** (1) Verified toggle OFF on Pay As You Go dashboard; (2) Verified billing method + Sarvam support written confirmation of hard-stop / no auto-top-up; (3) Explicit written risk-acceptance (fallback only if no toggle exists) retaining all compensating controls.
- **Reference:** `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` §(a).
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`

### OD-4 — Phase 2 `p2-sarvam-105b` Execution (`PENDING_OWNER_DECISION`)
- **Missing prerequisites:** Fresh exact 2-decimal account balance (supplied privately at execution time), `OD-3` resolution, and separate phase-specific written approval.
- **Constraint:** No `p2-sarvam-105b` call may execute until all three are recorded.
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`

### OD-5 — Bulk Scoring Tier Lock: 8,000 vs 4,000 (`PENDING_OWNER_DECISION`)
- **Blocking dependencies:** `OD-1`, `OD-2`, `OD-3`, **and `A3`** (verified throughput/rate-limit feasibility and credit/budget envelope, noting no INR-to-credit equivalence has been verified).
- **Options:** Target tier `8,000` calls (1,000 cal + 1,000 test × 4 locales), minimum research tier `4,000` calls (500 cal + 500 test × 4 locales), or descope per `specs/FINAL-execution-specification.md` §9.
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`

### OD-6 — Public Release, ToS/IP & `APPROVED_PLAN_SHA256` (`PENDING_OWNER_DECISION`)
- **Current state:** `APPROVED_PLAN_SHA256 = None`. External publication, public repo sharing of examples/results, live proxy use, and deployment remain **BLOCKED**.
- **Checks before release:** Dataset attribution (MASSIVE 1.1, CC BY 4.0), Sarvam & hackathon ToS/IP clearance, redaction check (no request IDs, exact balances, local paths, credentials, or raw utterances), and claim-discipline review against `CP17-V-EVIDENCE-CLAIM-MATRIX.md`.
- **Owner Decision:** `________` | **Approver:** `________` | **Date (UTC):** `________` | **Ref / Hash:** `________`
