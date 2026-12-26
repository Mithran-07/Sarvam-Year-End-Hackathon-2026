# ConformaIndic — CP17-R Independent Offline Verification

**Date:** 2026-12-26 (IST)  
**Verifier role:** Independent read-only verifier (`verifier-r`) on `src/`, `tests/`, `specs/`, and `results/`  
**Python runtime:** Python `3.14.6`, `pytest 9.0.3` (`/opt/anaconda3/bin/python3`)  
**Live API calls / credits consumed:** **`0` calls · `0` credits**  
**Frozen specs (`specs/`):** Byte-for-byte unchanged (`git diff specs/` empty)  
**`APPROVED_PLAN_SHA256`:** **`None`** (unapproved)

---

## 1. Per-Scope Verdicts

| Scope | Verdict | Rationale |
|---|---|---|
| **Offline remediation (`CP17-R1..R7`)** | **`PASS`** | All `713/713` workspace tests pass (`0` failed, `0` skipped, `0` warnings); network-blocked CP17-R run passed `227/227` with `0` real outbound socket attempts; all 5 CLI dry-runs exit `0`; `specs/`, `science/`, `governance/`, `data/`, `app.py`, `app_service.py` untouched; `APPROVED_PLAN_SHA256 is None`; zero INR-vs-credit floor comparisons remain in code or active readiness docs. |
| **Phase 1A (single-call Prism `--probe`)** | **`READY_PENDING_OWNER_APPROVAL`** | `--probe`, `--init-ledger`, `AccountExecutionLock`, `in_flight` crash protection, strict HTTPS allowlist, and `follow_redirects=False` verified offline. **Zero live calls authorized.** |
| **Phase 1B (32-call hardened Prism pilot)** | **`READY_PENDING_PHASE_1A_AND_OWNER_APPROVAL`** | 8-attempt incremental checkpointing, unresolved checkpoint block, 2dp validation, `--ack-sub-resolution-debit`, and `> 5.00` credit stop verified offline. Requires separate owner sign-off **after** Phase 1A completes cleanly. **Zero live calls authorized.** |
| **Phase 2 (6-product exploratory smoke)** | **`PARTIAL_READY_SPEECH_BLOCKED_PENDING_OWNER_APPROVAL`** | Runner, isolated ledger (`6` jobs / `13` HTTP / `3.00` credits), DocAI `max_polls=6` pre-send hook, and `synthetic_doc_en_1page.pdf` (`p2-doc-ai-en`) verified offline (`4/6` jobs `READY` with `--pdf-en`). `p2-saaras-kn` and `p2-dictate-or` remain **`BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`**. **Zero live calls authorized.** |
| **Phase 3 (10-language exploratory checks)** | **`PARTIAL_READY_SPEECH_BLOCKED_PENDING_OWNER_APPROVAL`** | Runner and isolated ledger (`14` jobs / `21` HTTP / `2.00` credits) verified offline (`11/14` jobs `READY` with `--pdf-en`; `10/14` if `--pdf-en` omitted because `p3-doc-ai-od` is PDF-gated). `p3-dictate-bn`, `p3-saaras-od`, and `p3-dictate-or` remain **`BLOCKED_PENDING_OWNER_SPEECH_FIXTURES`**. **Zero live calls authorized.** |
| **Scientific blockers** | **`OPEN`** | `APPROVED_PLAN_SHA256 = None` (`CANDIDATE_UNAPPROVED`); all held-out MASSIVE 1.1 benchmark metrics remain `NOT MEASURED`; `6/7` target products remain unverified live (`Prism` has `1` historical Day 1 call); INR-to-credit conversion remains `UNKNOWN`; `verify_artifact_bundle()` blocks certified P0 verdicts without full `P0Calibration` replay. |
| **Licensing / ToS blockers** | **`OPEN`** | Bulbul output audio commercial redistribution (`C-04`) and hackathon IP/ToS terms (`C-06`) remain open (`do_not_publish_generated_audio: true`); Document AI retains uploaded files for `8` days; ToS §10.5(a) benchmark restriction remains tracked; owner/consenting-speaker speech WAV consent records required before speech live smoke. |

---

## 2. Exact Verification Commands & Results

### 2.1 Full Integrated Workspace Test Suite
```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 -m pytest -vv
```
- **Result:** **`713 passed, 0 failed, 0 skipped, 0 warnings in 35.04s`** (`EXIT=0`)
- **Breakdown vs CP16 baseline (`486`):** `486` baseline + `36` (`test_cp17r_probe_and_ledger.py`) + `12` (`test_cp17r_exploratory_runner.py`) + `179` (`test_cp17r_endpoint_and_docai.py`) = **`713` exact**.

### 2.2 Explicit Network-Socket-Blocked CP17-R Verification
Ran a Python harness overriding `socket.create_connection`, `socket.socket.connect`, `socket.socket.connect_ex`, and `socket.getaddrinfo` to raise `OUTBOUND_NETWORK_BLOCKED` before executing `pytest.main` across all three new CP17-R suites:
- **Result:** **`227 passed in 5.41s`** (`NETWORK_BLOCKED_PYTEST_RC=0`, **`REAL_OUTBOUND_SOCKET_ATTEMPTS=0`**).

### 2.3 Exact Required Targeted Suite Counts (from `pytest -vv` log)

| Test Suite | Passed | Notes |
|---|---:|---|
| `tests/test_research5_math_acceptance.py` | **`49`** | All **43** math IDs verified (`PV:8, TS:6, CF:9, CP:10, LK:10`; `PV-7` invokes `decide()`) |
| `tests/test_p0_science.py` | **`35`** | Codex science/protocol regression suite |
| `tests/test_cp8_statistical_adversarial.py` | **`39`** | F1/F2/F3/F4/F6 adversarial checks |
| `tests/test_cp8_governance_adversarial.py` | **`157`** | F5/F10 fail-closed contract & bundle checks |
| `tests/test_cp15_integration.py` | **`8`** | `APPROVED_PLAN_SHA256 = None` & replay checks |
| `tests/test_app_and_service.py` | **`4`** | Streamlit `AppTest` 8-tab smoke (`0` exceptions) |
| `tests/test_cp17r_probe_and_ledger.py` | **`36`** | CP17-R1/R2/R3 probe, lock, anchor, crash windows, checkpoints, URL/3xx |
| `tests/test_cp17r_exploratory_runner.py` | **`12`** | CP17-R4 Phase 2/3 ceilings, DocAI pre-send hook, shared lock, no INR floor |
| `tests/test_cp17r_endpoint_and_docai.py` | **`179`** | CP17-R5/R6/R7 8-adapter URL/3xx, DocAI polling, PDF/provenance checks |
| **Other 15 baseline suites** | **`194`** | `a1_acceptance` (`16`), `baseline_and_demo` (`6`), `cp10_adapter_security_adversarial` (`27`), `cp9_leakage_and_hygiene_readonly` (`6`), `dataset_and_multilingual` (`3`), `governance_a1_a2` (`4`), `integrations_7products` (`10`), `p0_protocol_and_receipts` (`3`), `p1_dataset_leakage` (`7`), `p2_pilot_hardening` (`17`), `p3_dictate_and_workflows` (`10`), `p4_p5_multilingual_app` (`23`), `pilot_checks` (`9`), `science_engine` (`21`), `validation` (`32`) |
| **Total** | **`713`** | `0` failed, `0` skipped, `0` warnings |

### 2.4 All 5 Required Offline CLI Dry-Runs

| Command | Exit | Key Verified Output |
|---|---:|---|
| `PYTHONPATH=src /opt/anaconda3/bin/python3 -m conformaindic.demo --mode offline-fixture` | `0` | 4-language synthetic fixture output (`UNCERTIFIED_PRELIMINARY_BASELINE`) |
| `PYTHONPATH=src /opt/anaconda3/bin/python3 src/pilot.py --probe --balance-before 100.00 --dry-run` | `0` | `max_new_attempts=1, max_retries=0, prior=1, cap 48, item=kn-IN/11977`; explicitly states no INR-to-credit rate from `0.00` debit |
| `PYTHONPATH=src /opt/anaconda3/bin/python3 src/pilot.py --balance-before 100.00 --batch-max-new-attempts 8 --dry-run` | `0` | `32 calls (prior=1, reserve=15, cap 48), max_new_attempts=8`; distinguishes hard pre-send request caps from detection-only credit checks |
| `PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py --phase phase2-6products --balance-before 100.00 --dry-run` *(verified both without and with `--pdf-en results/fixtures/synthetic_doc_en_1page.pdf`)* | `0` | `planned_job_count=6, planned_max_http_requests=13, max_credits=3.00, doc_ai_max_polls=6, http_requests_sent=0`; with `--pdf-en`: `p2-doc-ai-en=READY`, only `p2-saaras-kn` & `p2-dictate-or` blocked as `BLOCKED_PENDING_OWNER_SPEECH_FIXTURES` |
| `PYTHONPATH=src /opt/anaconda3/bin/python3 src/exploratory_smoke.py --phase phase3-10lang-exploratory --balance-before 100.00 --dry-run` | `0` | `planned_job_count=14, planned_max_http_requests=21, max_credits=2.00, doc_ai_max_polls=6, http_requests_sent=0, status=BLOCKED_PENDING_OWNER_SPEECH_FIXTURES` |

*(No live ledgers or lock files created in `results/`; dry-run JSON reports directed to scratch directory.)*

---

## 3. Static & Security Audits

| Audit | Result |
|---|---|
| **`git diff specs/`** | Empty (`0` bytes changed) |
| **Protected packages (`science/`, `governance/`, `data/`, `app.py`, `app_service.py`)** | Untouched by CP17-R (`APPROVED_PLAN_SHA256 = None` verified) |
| **INR-vs-credit / `1.5× GST-inclusive` grep across `src/`, `tests/`, `docs/`** | `0` active floor comparisons in `src/` or `tests/`; old draft text removed from `docs/CP17-LIVE-READINESS-PROPOSAL.md` (`CP9` historical Day 1 note retained only as historical context) |
| **Shared `AccountExecutionLock`** | Imported and entered via context manager in both `src/pilot.py` and `src/exploratory_smoke.py` |
| **Pre-send `in_flight` & no-auto-replay** | Verified in `prism_client.py` / `pilot.py` (`defer_completion=True`, `check_no_ambiguous_in_flight()`) and `exploratory_ledger.py` / `exploratory_smoke.py` (`reconcile_in_flight_as_consumed()`, `auto_replay_allowed=False`) |
| **HTTPS `api.sarvam.ai` allowlist & `follow_redirects=False`** | Verified across `prism_client.py` (`validate_sarvam_live_url`) and all 8 integration adapters (`validate_sarvam_base_url`, owned `httpx.Client(..., trust_env=False, follow_redirects=False)`, per-request `follow_redirects=False`, HTTP `3xx` rejected) |
| **Synthetic PDF fixture SHA-256** | `results/fixtures/synthetic_doc_en_1page.pdf` verified `1,388` bytes, SHA-256 `e1bf057cd6c4a246e15af73997f9d6c1ad8083686c281c5ca7b2f98be4ef6b16` (matches `fixture_provenance.json`) |
| **Secret / PII scan** | `116` workspace files checked against exact local `.env` secret (unprinted), API tokens, personal paths, and real emails: **`0` real secrets, `0` personal paths, `0` real emails** (3 regex hits were intentional fake URL userinfo literals `supersecret@api.sarvam.ai` / `secretpass@api.sarvam.ai` in URL-rejection unit tests) |
| **Doc relative-link audit** | Verified across `README.md` + all `docs/*.md` including new CP17-R9 docs (`0` broken links; final post-write audit recorded in handover `audit/` bundle) |
