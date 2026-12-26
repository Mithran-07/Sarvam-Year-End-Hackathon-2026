# ConformaIndic — CP17-VR Remediation Report

**Date:** 2026-12-26 (IST)  
**Overall Verdict:** **`PASS_OFFLINE_REMEDIATION` — `READY_FOR_OWNER_DECISION`**  
**Live API calls / credits consumed during CP17-VR:** **`0` calls · `0` credits**  
**Preserved baseline evidence:** **`20/20` byte-identical** (`git diff --stat specs/` empty; `APPROVED_PLAN_SHA256 = None`)

> [!IMPORTANT]
> **Explicit stop state: `READY_FOR_OWNER_DECISION`.**  
> All CP17-VR workstreams are strictly offline / documentation / future-only code hardening. **Zero** further live calls, reserve tests, Phase 2 jobs, bulk scoring, or public releases are authorized or executed.

---

## 1. Consolidated CP17-VR Deliverables (`5` Workstreams)

| Workstream | Owner | Deliverable(s) | Status |
|---|---|---|---|
| **VR1 — Protocol Deviation Register** | `vr-docs` | [`CP17-VR-PROTOCOL-DEVIATION-REGISTER.md`](CP17-VR-PROTOCOL-DEVIATION-REGISTER.md) | `PASS` |
| **VR2 — Reserve Test & Auto-Top-Up Proposal** | `vr-docs` | [`CP17-VR-RESERVE-TEST-PROPOSAL.md`](CP17-VR-RESERVE-TEST-PROPOSAL.md) *(not executed)* | `PASS_PROPOSAL_ONLY` |
| **Owner Decision Register** | `vr-docs` | [`CP17-VR-OWNER-DECISION-REGISTER.md`](CP17-VR-OWNER-DECISION-REGISTER.md) (`OD-1`..`OD-6`) | `PASS_PENDING_OWNER` |
| **VR3 — Future-Only Evidence Integrity** | `pilot-ledger` | `src/conformaindic/prism_client.py`, `src/pilot.py`, `tests/test_cp17vr_evidence_integrity.py` | `PASS_FUTURE_ONLY` |
| **VR4 — Read-Only Cached Pilot View** | `vr-demo` | `src/conformaindic/data/cached_pilot_view.py`, `src/conformaindic/app.py` (`_render_workflow_f()` only, `8` tabs), `tests/test_cp17vr_cached_pilot_view.py` | `PASS_OFFLINE` |
| **VR5 — Independent Verification & Archive** | `verifier-r` | [`CP17-VR-INDEPENDENT-VERIFICATION.md`](CP17-VR-INDEPENDENT-VERIFICATION.md), this report, `ConformaIndic-CP17-VR-Audit-Handover.zip` | `PASS` |

---

## 2. CP17-V Finding Matrix → Current Status

| Finding | Summary | Current Status | Notes |
|---|---|---|---|
| **H1** | Unverified auto-top-up OFF setting (`UNVERIFIED_SETTING_NOT_FOUND`) & missing phase-specific written approval | `BLOCKED_PENDING_OWNER` (`OD-3`, `OD-4`; gates `OD-2`, `OD-5`) | Resolution path documented in `docs/CP17-VR-RESERVE-TEST-PROPOSAL.md` §(a). All further live execution remains blocked. |
| **H2** | Pilot protocol deviation vs `specs/FINAL-execution-specification.md` §7 & missing shuffled-option/concurrency evidence | `DOCUMENTED_BLOCKED` (`OD-1`, `OD-2`, `OD-5`) | 32-call run accepted as exploratory evidence only; NOT retroactively approved; `specs/` unchanged; bulk readiness NOT established. `<= 15` reserve shuffled-option & concurrency proposals documented; NOT executed. |
| **M1** | Wire vs normalized probability sum residual ambiguity | `FIXED_FUTURE_ONLY` | Future records/summaries separate `recorded_wire_sum_residual` and `stored_normalized_sum_residual` + reconstruction caveat. Historical logs unchanged. |
| **M2** | Checkpoint `batch_index` gap (`[0, 1, 3, 4, 5]`) using `len() + 1` | `FIXED_FUTURE_ONLY` | `next_checkpoint_batch_index()` computes `max + 1` (empty → `1`, gapped → `6`) without rewriting historical entries. |
| **M3** | Rolling report overwrite & original vs sanitized digest separation | `FIXED_FUTURE_ONLY` | `os.O_EXCL` versioned snapshot (overwrite-resistant, not claiming crypto immutability) + `build_artifact_digest_pair()` (`origin_authenticated=False`). |
| **M4** | Request ID provenance & unsigned hash trust wording | `FIXED_FUTURE_ONLY` | `request_id_source` (`http_header_x_request_id` / `json_body_fallback` / `none`), `request_id_label="recorded_request_id"`, `"matching recorded hashes, not verified wire bytes"`. |
| **L1** | Session report completion vs aggregate billing closure | `FIXED_FUTURE_ONLY` | Future session summaries set `report_scope="session_only"`, `session_status`, and `aggregate_billing_closure_source`. |
| **L2** | Over-broad attestation wording | `FIXED_FUTURE_ONLY` | Scope notes narrowed to exact checks (canonical 60-intent taxonomy, plan membership, observation chain) with unsigned local SHA-256 disclosure. |

---

## 3. Verification Snapshot

- **Network-blocked full workspace suite:** **`728 passed, 0 failed, 0 skipped, 0 warnings in 33.50s`** (`AF_INET_CONNECT_ATTEMPTS=0`, `NON_LOOPBACK_BLOCKED_ATTEMPTS=0`).
- **Baseline evidence:** **`20/20`** byte-identical; `pilot_budget_ledger.json` **`33/48`** (`in_flight_requests={}`, `15` reserve unused); `pilot_checkpoint.json` `status="closed"`, `cumulative_credits_consumed="0.14"`; `exploratory_smoke_budget_ledger.json` `sequence=1` (`phase2-6products`: `0/6`, `0/13`, `"0.00"/3.00`).
- **Protected boundaries:** `git diff --stat specs/` empty; `APPROVED_PLAN_SHA256 = None`.

---

## 4. Unresolved Blockers (Require Explicit Owner Decision)

1. **`OD-1` — Protocol Deviation Disposition:** Decide formal closeout/amendment status for the executed 32-request exploratory pilot vs `specs/` §7.
2. **`OD-2` — Reserve Tests (`<= 15` calls):** Separate approval required before any shuffled-option mapping check or concurrency Wave 1 probe (no automatic Wave 2).
3. **`OD-3` — Auto-Top-Up Setting:** Resolve `UNVERIFIED_SETTING_NOT_FOUND` via dashboard, billing-method check, Sarvam support confirmation, or dated risk acceptance.
4. **`OD-4` — Phase 2 `p2-sarvam-105b`:** Remains blocked pending fresh exact 2dp balance reading and explicit owner sign-off.
5. **`OD-5` — Bulk Tier Lock (`8,000` vs `4,000`) & `A3` Ledger:** Blocked pending `OD-1`..`OD-3` and separate `A3` implementation approval.
6. **`OD-6` — Public Release / ToS / IP / `APPROVED_PLAN_SHA256`:** Bulbul output audio (`C-04`), hackathon IP/ToS (`C-06`), Document AI 8-day retention, speech WAV consent fixtures (`kn-IN`, `or-IN`, `bn-IN`), and `APPROVED_PLAN_SHA256 = None` all remain open.

**Next action:** Owner review of `OD-1`..`OD-6` in [`CP17-VR-OWNER-DECISION-REGISTER.md`](CP17-VR-OWNER-DECISION-REGISTER.md). No further execution permitted until approved.
