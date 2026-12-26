# Pilot Hardening Proposal (CP3 — Narrowly Scoped, Pre-A3)

**Status:** `PROPOSAL_ONLY — NOT YET APPLIED TO src/pilot.py OR src/conformaindic/prism_client.py`
**Precedence:** Per `21 — Approval Record (2026-12-26)` Rule 3, we do **not** destabilize the pilot scaffold or implement the full **A3 Collection Ledger** before the pilot audit completes. Below is the exact narrowly scoped diff awaiting owner approval.

## 1. Gap Analysis Across All 8 Required Hardening Controls

| # | Required Control | Current `prism_client.py` / `pilot.py` State | Proposed Narrow Fix |
|---|---|---|---|
| 1 | Count every attempted outbound request (incl. failures & retries) | **GAP (`P04`):** `prism_client.py:252` increments `calls_made` only *after* HTTP 200 + validation succeeds. | Pre-increment `attempts_made += 1` immediately **before** sending HTTP; enforce `attempts_made < max_calls`. |
| 2 | Preserve complete 60-option probability vectors | **GAP (`P06`):** `pilot.py:205-216` stores only `choice`, `p_top`, `confidence`; discards full vector. | Persist full normalized `probabilities` map in each JSONL record. |
| 3 | Persist partial results safely after each completed response | **GAP (`P06`):** `pilot.py:222-231` writes `pilot-report.json` only after all calls finish; `URLError`/`TimeoutError` loses prior items. | Append-only JSONL (`flush()` + `os.fsync()`) after every call (including failure entries); catch `URLError`/`TimeoutError`/`OSError` cleanly. |
| 4 | Prevent accidental duplicate requests | **GAP:** No resume/dedup check in `pilot.py`. | Compute deterministic `request_key = sha256(lang, repeat, utterance, prompt_sha256)`; skip already-succeeded keys on rerun. |
| 5 | Preserve request & response provenance | **GAP (`P08`):** `pilot.py` omits `prompt_sha256`, `raw_response_sha256`, `x-request-id`, `utc_timestamp`. | Record all 4 fields plus `model` and `access_date_utc` on every JSONL line. |
| 6 | Protect credentials and sensitive content | **PASS (`P10`):** Env-only `SARVAM_API_KEY`, scrubbed errors, `.gitignore` covers `.env` and `results/live_*.json`. | Preserve verbatim; add secret scrub to `pilot.py` error prints too. |
| 7 | Preserve `48`-call and `5`-credit ceilings | **PASS (`P05` note):** `MAX_CALLS = 48`, `MAX_CREDITS = 5` intact. | Preserve exact constants unchanged. |
| 8 | Fail closed when budget accounting is indeterminate | **GAP (`P05`/`P12`):** `balance_before` accepts integer `100` with no 2-decimal precision requirement. | Require `--confirm-2dp-balance` check + refuse if `balance_before` string lacks 2 decimal places (`re.fullmatch(r"\d+\.\d{2}", ...)`). |

## 2. Scope Boundary vs Full A3 Collection Ledger

- **Included in this narrow proposal:** single-process pre-send counter, append-only JSONL line flush, deterministic skip-on-resume `request_key`, provenance fields, full 60-option vector, 2-decimal balance input guard.
- **Explicitly deferred to A3 (post-pilot-audit, pre-bulk):** reserve-before-send SQLite/WAL ledger, multi-worker concurrency leases, `UNKNOWN_OUTCOME` reconciliation workflow, fault-injection provider harness, and automated bulk budget tracking.

## 3. Exact Proposed Unified Diff (Do Not Apply Until Owner Approves)

### Diff A — `src/conformaindic/prism_client.py` (Pre-send attempt accounting)

```diff
--- a/src/conformaindic/prism_client.py
+++ b/src/conformaindic/prism_client.py
@@ -143,6 +143,7 @@ class SarvamPrismClient:
         self._http_client = http_client
 
         self.calls_made: int = 0
+        self.attempts_made: int = 0
         self.total_input_tokens: int = 0
 
     def __repr__(self) -> str:
@@ -178,7 +179,7 @@ class SarvamPrismClient:
         if not self._api_key:
             raise PrismAuthError("SARVAM_API_KEY is missing or empty in the environment.")
 
-        if self.calls_made >= self.max_calls:
+        if self.attempts_made >= self.max_calls:
             raise BudgetCapError(
-                f"Refusing request: configured call cap reached ({self.calls_made}/{self.max_calls})."
+                f"Refusing request: outbound attempt cap reached ({self.attempts_made}/{self.max_calls})."
             )
@@ -203,6 +204,7 @@ class SarvamPrismClient:
             "Content-Type": "application/json",
         }
 
+        self.attempts_made += 1  # Count every outbound attempt, incl. failures
         t0 = time.monotonic()
         try:
```

### Diff B — `src/pilot.py` (Full vector + append-only JSONL + dedup key + provenance + 2-decimal guard)

```diff
--- a/src/pilot.py
+++ b/src/pilot.py
@@ -17,6 +17,9 @@
+import hashlib
+import re
+from datetime import datetime, timezone
...
+def _append_jsonl(path: Path, record: dict) -> None:
+    path.parent.mkdir(parents=True, exist_ok=True)
+    with path.open("a", encoding="utf-8") as fh:
+        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
+        fh.flush()
+        os.fsync(fh.fileno())
+
+def _load_completed_keys(path: Path) -> set[str]:
+    if not path.is_file():
+        return set()
+    done: set[str] = set()
+    with path.open("r", encoding="utf-8") as fh:
+        for line in fh:
+            if not line.strip():
+                continue
+            row = json.loads(line)
+            if row.get("status") == "ok" and isinstance(row.get("request_key"), str):
+                done.add(row["request_key"])
+    return done
+
+def _canonical_sha256(obj) -> str:
+    return hashlib.sha256(
+        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
+    ).hexdigest()
...
+# In main():
+# - Require --balance-before as string matching r"^\d+\.\d{2}$" (fail closed on integer readings).
+# - Track attempts_made BEFORE call_api(); hard stop if attempts_made >= MAX_CALLS.
+# - Compute prompt_sha256 = _canonical_sha256({"question_id": QUESTION_ID, "instructions": INSTRUCTIONS, "intents": INTENTS}).
+# - Compute request_key = _canonical_sha256({"lang": lang, "rep": rep, "utt": utt, "prompt_sha256": prompt_sha256}); skip if in completed_keys.
+# - Catch (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError), write failure JSONL line (scrubbed), then sys.exit(1).
+# - On HTTP 200 validated response, write full `probabilities` map, `raw_response_sha256`, `prompt_sha256`, `request_id`, `utc_timestamp` via _append_jsonl().
```

## 4. Approval Request

Approve applying **Diff A** and **Diff B** (and separately approve replacing hand-written `SMOKE` items with MASSIVE 1.1 `train`-split items) before any future live pilot run. *No live execution is requested here.*
