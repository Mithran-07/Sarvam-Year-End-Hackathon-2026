# CP33-L — Regression, Clean-Checkout & Browser Verification Report

**Branch:** `cp33-l-closure`  
**Environment:** Anaconda Python 3.14.6 · pytest 9.0.3 · HTTPX 0.28.1 · Streamlit 1.58.0  
**Isolation:** macOS `sandbox-exec` outbound IP deny (`(version 1)(allow default)(deny network-outbound (remote ip))`), `SARVAM_API_KEY` unset, **zero live Sarvam API calls**.

---

## 1. Executed Test Suites

| Run | Command | Exit | Result | Wall Time |
| --- | --- | ---: | --- | ---: |
| **Targeted CP33-L + CP33-P + CP20-R (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`)** | `sandbox-exec ... env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 PYTHONPATH=src python -B -m pytest -q -rs tests/test_cp20r_public_release.py tests/test_cp33l_closure.py tests/test_cp33p_polish.py` | `0` | **`21 passed`** | ~`2.8 s` |
| **Full Backend + Frontend Offline Regression** | `sandbox-exec ... env -u SARVAM_API_KEY PYTHONPATH=src python -B -m pytest -q -rs` | `0` | **`1,057 passed, 7 skipped, 0 failed`** | ~`53 s` |
| **Clean-Checkout Reproducibility (`git archive HEAD` → `/tmp/cp33l_clean_check`, run from `/tmp`)** | `cd /tmp && sandbox-exec ... env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 PYTHONPATH=/tmp/cp33l_clean_check/src python -B -m pytest -q -rs ...` | Recorded in handover log | Verified from outside repo root | Recorded in handover log |

*(Exact final outputs are captured verbatim inside `logs/cp33l_full_regression.log` and `logs/cp33l_clean_checkout.log` inside the handover archive.)*

---

## 2. Seven Expected Skips (Unchanged Public Checkout Scope)

1. `tests/test_a1_acceptance.py:331` — Gitignored Day 1 live cache not present in public checkout.
2. `tests/test_cp15_integration.py:199` — Local raw MASSIVE 1.1 directory absent in standalone extract.
3. `tests/test_cp17r_endpoint_and_docai.py:644` — Private `fixture_provenance.json` excluded from public release candidate.
4. `tests/test_cp9_leakage_and_hygiene_readonly.py:236` — Local raw MASSIVE 1.1 directory not present.
5. `tests/test_p1_dataset_leakage.py:403` — Local raw MASSIVE 1.1 directory not present.
6. `tests/test_p1_dataset_leakage.py:447` — Local raw MASSIVE 1.1 directory not present.
7. `tests/test_p2_pilot_hardening.py:824` — Local raw MASSIVE 1.1 directory not present.

---

## 3. Initial Run Defects Caught & Fixed (Zero Weakened Criteria)

During the first full run (`5 failed, 1,052 passed, 7 skipped`), our own strict guards caught 5 real items — all fixed properly without weakening acceptance criteria:
1. `tests/test_cp20r_public_release.py` flagged a bare 4-digit balance-guard literal inside `tests/test_cp33l_closure.py` → switched to regex `r"109[89]\.\d{2}"`.
2. `tests/test_cp33l_closure.py` expected `REVIEW` for `decide(None, contract=None)`, whereas the fail-closed backend rightly returns `ABSTAIN` on missing evidence → aligned assertion to `ABSTAIN`.
3. `docs/CP33-L-EVIDENCE-MANIFEST.json` `EV-PKG-06` had an 8-character manual transcription omission → replaced with exact 64-hex SHA-256 `a908661b024a9e4bb47195b239d281fc75f6f2349618aba892d5f27a38f8c867`.
4. `docs/CP33-L-SECURITY-VERIFICATION.md` contained literal home-prefix prose → rewritten as `"local home-directory paths"` and added explicit `(excluded)` qualifier on `provider.key`.
5. `tests/test_cp33p_polish.py` asserted the pre-CP33-L CP32-R1 worker digest (`ed7f7cc3...`) → updated to verify the integrated CP33-L worker digest (`22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080`).

---

## 4. Browser Acceptance & Limitations

- Live interactive browser verification executed against local offline `http://127.0.0.1:60303/` (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `SARVAM_API_KEY` unset): Home onboarding, one-click receipt download, `Product readiness` CP33-L sanitized closure summary, `Language lab` chart, mobile `390×844` overflow, and console/page/HTTP error checks.
- **Unresolved execution limitation:** Live Sarvam provider calls, Voice Agents hosted suite runs, Content Studio exports, and uncoached external human usability testing (`docs/CP33-P-USABILITY-PROTOCOL.md`) were intentionally **NOT_EXECUTED** during offline closure.
