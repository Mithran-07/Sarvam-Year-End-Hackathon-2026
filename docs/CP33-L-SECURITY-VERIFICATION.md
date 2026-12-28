# CP33-L — Security & Reliability Verification Report

**Mode:** Offline code, configuration, manifest, and documentation verification (`0` live calls, `0` credentials read or printed).

---

## 1. Twelve-Point Security & Reliability Audit

| # | Check | Result | Verified Basis |
| --- | --- | --- | --- |
| 1 | **Prompt injection vulnerabilities** | **`PASS`** | Untrusted Document AI extracts remain `trusted=False`; CP30-R2 `V-03` verified full body + all 3 injection flags (`IGNORE_PRIOR_INSTRUCTIONS`, `DECISION_OVERRIDE_DIRECTIVE`, `FORCED_LABEL_DIRECTIVE`) preserved after confirmation. Voice system prompt explicitly treats quoted/user text as untrusted. |
| 2 | **Authorization bypass** | **`PASS`** | `approval_pins.py` keeps all three pins `None` in source; `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` blocks real non-mock clients even if `allow_live=True` (`integrations/common.py`); `live_prism.py` and `live_voice.py` require canonical pinned approval records matching `worker_digest()`. |
| 3 | **External-action execution** | **`PASS`** | `ExecutionAuthorization.can_execute_external_action = False` enforced across public app, private Prism, Voice Agents (`VoiceClarificationView.external_execution: Literal[False]`), and offline evaluators. |
| 4 | **Backend verdict manipulation** | **`PASS`** | Advisory explanations (105B), reviewer dictation notes, side-channel translations, and voice clarifications cannot mutate `DecisionResult.outcome` or `receipt_sha256`. Verified in `test_cp33l_closure.py` and `test_cp30_r2_home.py`. |
| 5 | **Unsafe trust in voice transcripts** | **`PASS`** | `Saaras` / `Dictate` enforce `requires_user_confirmation=True`; `VoiceClarificationView` tags `selection_origin="simulated"` for automated tests and requires explicit review before any interpretation. |
| 6 | **Misinterpretation of user preference as approval** | **`PASS`** | `evaluate_voice_governance_invariants()` enforces `preference_is_authorization = False`; UI displays `No human consent` on simulated voice selections and distinguishes human clarification from statistical certification. |
| 7 | **Secret leakage** | **`PASS`** | Zero API keys, `provider.key` contents (excluded), or bearer tokens in tracked Git files, docs, or handover archive (`test_cp20r_public_release.py` + privacy scan). |
| 8 | **Sensitive evidence exposure** | **`PASS`** | Raw `prism-result.json`, `prism.approval.json`, `prism.bindings.json`, and owner-face Content Studio screenshot (`EV-STUDIO-01`) are quarantined in `PRIVATE_ROOT` / gitignored `results/private_cp33l/` (`0600`). Public docs omit exact personal balances, raw request IDs, and local home-directory paths. |
| 9 | **Incorrect multilingual claims** | **`PASS`** | Explicitly discloses Kannada closing English switch (`CP33-L-B`), Tamil ASR propagation defect (`CP33-L-C`), single-locale scope on 6/7 products, and `0/11` certified languages. |
| 10 | **Unsupported statistical claims** | **`PASS`** | `APPROVED_PLAN_SHA256 = None`; synthetic observatory charts explicitly labelled `SYNTHETIC` / `NOT SARVAM PRISM MEASUREMENTS`; single live Prism call marked exploratory (non-calibrated). |
| 11 | **Fabricated billing precision** | **`PASS`** | Explicitly states `0.00` credit delta (2-dp), rounded `~1,090` display, and empty Usage dashboard do **not** prove exact zero actual cost. |
| 12 | **Misleading product integration claims** | **`PASS`** | `Product readiness` clearly separates: (a) 7 individually smoke-verified adapters, (b) 2 offline-prepared expansion tracks (`0` programmatic live calls), (c) manual dashboard evaluations (`CP33-L-B` Voice, `CP33-L-C` Content Studio), and (d) keyless fixture-only public runtime. |

---

## 2. Unchanged Cryptographic Integrity Anchors

- `private_demo.prism_request.worker_digest()` = `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080`
- `live_voice.worker_digest()` = `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace`
- `p0_evidence.APPROVED_PLAN_SHA256 = None`
- `content_studio.APPROVED_DUBBING_MANIFEST_SHA256 = None`
- `voice_agents_runner.APPROVED_VOICE_MANIFEST_SHA256 = None`
- `prism_client.HARD_MAX_CALLS = 48`
