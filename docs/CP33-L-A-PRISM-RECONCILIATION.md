# CP33-L-A — Private Prism Reconciliation

**Checkpoint Status:** **`PASS_WITH_LIMITATIONS`** *(no additional live Prism requests executed during closure)*

---

## 1. Executed Request & Response Summary

| Field | Verified Value |
| --- | --- |
| **Product / Model / Endpoint** | Sarvam Prism · `sarvam-prism` · `POST https://api.sarvam.ai/v2/systemone` |
| **Locale & Approved Input** | `ta-IN` · `நாளை மாலை சென்னையில் மழை பெய்யுமா?` *(Will it rain in Chennai tomorrow evening?)* |
| **Attempts / Retries** | `1` HTTP request · `0` retries |
| **Timestamp (UTC)** | `2026-12-28T04:30:53.676798+00:00` |
| **Input Tokens / Output Tokens** | `1,095` input tokens · `0` output tokens |
| **Latency** | `0.3320315000019036 s` |
| **Provenance** | `live_api` (`provider="sarvam-ai"`, strictly separate from `offline_fixture`) |
| **Top-1 Predicted Intent** | `weather_query` — **`94.499554%`** |
| **Top-2..5 Intents** | `qa_factoid` (`0.120768%`), `general_quirky` (`0.104739%`), `alarm_set` (`0.103631%`), `general_greet` (`0.103355%`) |
| **Canonical 60-Intent Check** | `60/60` MASSIVE 1.1 intents present · sum = **`1.000000000000`** · all finite in `[0, 1]` |
| **Governance Verdict** | **`REVIEW`** (`MISSING_OR_INVALID_CONTRACT`) |
| **Certification / Execution** | `certified = False` · `execution_allowed = False` |

---

## 2. Manifest, Approval & Evidence Integrity Digests

| Artifact | Location | Size (B) | SHA-256 |
| --- | --- | ---: | --- |
| Request manifest | `ConformaIndic-CP33-L-A-Prism.zip::prism-manifest.json` | `1,237` | `450e0e4d92a9b204a0225ea984e8aa3f25994ec562fc1ba30cfb53a2db0569ce` |
| Worker code digest (`worker_digest()`) | `src/conformaindic/private_demo/prism_request.py` | — | `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080` |
| Private approval record | `PRIVATE_ROOT/prism.approval.json` *(excluded from Git)* | `836` | `8dde732b843b13888f9e6f2a4d882f58c643ca43f9fd10c1263f259a91df6260` |
| Private alias binding | `PRIVATE_ROOT/prism.bindings.json` *(excluded from Git)* | `582` | `e528ae74de9116938abd5d9642eced2919f2520dd4e32196e48ad5bd75ed7af2` |
| Private live receipt | `PRIVATE_ROOT/prism-result.json` *(excluded from Git)* | `4,520` | `b056258502695505e1333a3fbcc3a335c1eb59855ffb77df27e7e9fb729d6341` |
| Completion marker | `PRIVATE_ROOT/prism.completed` *(excluded from Git)* | `64` | `64976374c3aa992437d1fe415aa25ff389bee2f33fea767ecefbb37ac31c8698` |
| Single-use attempt journal | `PRIVATE_ROOT/prism/cp32-attempts.jsonl` *(3 lines: `init → uncertain → completed`)* | `687` | `fc057695d9b2936d1a19c2cb4636a9bb27b0167082dde6e03d9893ecd5f1193a` |
| Raw response bytes hash | `prism-result.json::response_base64` | — | `280b6a657c7cb1c5dc6b2fd3306cf109910ab367fbea5aed969d3b9a303b66e9` |
| Canonical parsed response hash | `prism-result.json::provenance.raw_response_sha256` | — | `a753e88bb3e53833a590775910e9af1438301d7aa46755521cf6455200677431` |

*(No pending file `prism.pending` exists. Source checkout `approval_pins.py` keeps all three `*_RECORD_SHA256` pins set to `None`. Old Dec 25 workspace key was confirmed revoked by owner prior to execution; raw `provider.key` was never read or printed.)*

---

## 3. Separation of Live Evidence vs. Public Fixtures

- The **public Streamlit application** executes strictly keyless and fixture-only (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, `source_kind="offline_fixture"`). It never reads `PRIVATE_ROOT` or `prism-result.json`.
- `live_prism.py show` reads the genuine `live_api` receipt privately and independently re-validates all 60 probabilities, the 3-line hash-chained journal, and `prism.completed`.
- Scientific certification remains **disabled** (`APPROVED_PLAN_SHA256 = None`); this single exploratory call is **not** a calibrated benchmark sample and **cannot** authorize `ACCEPT`.

---

## 4. Billing & Unresolved Limitations

- **Observed dashboard debit:** `0.00` credits at two-decimal dashboard precision *(exact account balance redacted from public tracked docs)*. **Does not establish zero actual cost** (list pricing estimate was ~₹0.13 excl. GST at 32,768 input tokens).
- **Dashboard screenshot:** `MISSING_EVIDENCE` (owner-reported figure only).
- **Prism-specific data retention:** Not displayed in Sarvam dashboard; accepted under explicit owner waiver for this single non-sensitive Tamil sentence.
- **No provider cryptographic signature:** Local SHA-256 digests establish internal consistency only, not third-party authenticated provenance.
