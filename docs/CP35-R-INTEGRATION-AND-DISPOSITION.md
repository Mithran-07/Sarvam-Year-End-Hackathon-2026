# CP35-R — Public-Release Integration & Patch Disposition

**Branch:** `cp35r-public-release` *(branched off `origin/main` / `cp35-product-integrations` at `7aa51927f4adfdd8a7848cd9e66eb6de4ee2e05e`)*

**Status:** **Digest-preserving offline public release candidate** *(no pushes, deployments, live Sarvam API calls, purchases, or portal submissions performed)*
**Audit source (read-only):** Codex CP35-R handoff package (`SHA256SUMS.txt`: `46/46` OK; public CP35-R ref `a1ee57a4b986064b5f34c8889ae264b9fdfad53e`, Day-5 ref `14e7d6a4b0117be3bd570c78cae314b18116a549`, combined ref `c8e3711c480d9b8fbc07229c28b2e4147012a203`).

---

## 1. Worker-Digest Impact Analysis

Four worker digests are pinned by tests and historical closure packages:

| Worker Digest Function | Hashed Source Files | Status on `cp35r-public-release` |
| --- | --- | --- |
| `prism_request.worker_digest()` | `private_demo/*.py` (excl. `approval_pins.py`), `integrations/prism.py`, `integrations/common.py`, `prism_client.py`, `validation.py`, `data/taxonomy.py`, `data/languages.py`, `science/probability.py`, `governance/{decision,contracts,integrity}.py` | **Unchanged** — `22d194a1758dc29c3cfb403eaf1423029dc31bcc3287b47e73503e7097e99080` |
| `live_voice.worker_digest()` | `live_voice.py`, `integrations/voice_agents_runner.py`, `integrations/voice_agents.py`, `integrations/voice_agents_scenarios.py`, `integrations/common.py`, `private_demo/approval.py` | **Unchanged** — `8703bc8cf4b0bb03a32e562eb6f3609df3bcd9e51eed4b57140bb5cb1dd72ace` |
| `live_dubbing_15s.worker_digest_15s()` | `live_dubbing_15s.py`, `integrations/content_studio.py`, **`integrations/content_studio_workflow.py`**, `integrations/common.py`, `private_demo/approval.py` | **Unchanged** — `c49ceb48b13f4e3dbf7e833a688458f3ed520c58675e452d4ab0df5ee4dc756d` |
| `content_studio_runner.worker_digest()` | `content_studio_runner.py`, `integrations/content_studio.py`, `integrations/common.py`, `private_demo/approval.py` | **Unchanged** — `0e9efcddf278291f31ffd745a2d317542bc51fa777065ad8fc4d026f5634971d` |

> **Important catch:** Not only `09-P1-01-private.patch` (`live_dubbing_15s.py`), but also `01-P1-02-backend.patch` (`integrations/content_studio_workflow.py`) mutates `live_dubbing_15s.worker_digest_15s()`. With both patches applied together (Codex's tree), `worker_digest_15s()` shifts to `acf79bbf51e21e4b28eb85b02e9b2446a02b9742ed37464a4a2fd2716faabdcf`. Both are held out here pending explicit owner re-pin approval.

---

## 2. Complete Patch-by-Patch Disposition (17 Public + 2 Day-5 Patches)

| Patch | Files | Worker Digest Impact | Disposition on `cp35r-public-release` |
| --- | --- | --- | --- |
| `01-P1-02-backend.patch` | `integrations/content_studio_workflow.py` | **YES** (`worker_digest_15s`) | **HELD OUT** — awaits owner re-pin approval. Residual gap: direct calls to `verify_dubbing_content_preservation()` still append English markers for `ta-IN`/`kn-IN`/`hi-IN`. |
| `02-P1-02-ui.patch` | `ui/observatory_views.py`, `tests/test_cp35r_studio.py` | None | **APPLIED (UI + UI test + cross-locale Tamil test)** — blocks Tamil sample from validating `kn-IN`/`hi-IN`, displays original failed REST check & `publication = blocked`; `test_tamil_cannot_validate_other_targets` passes without `01` and is retained. Only `test_english_only_is_not_localized` is held out with `01`. |
| `03-P1-03-registry.patch` | `integrations/registry.py` | None | **APPLIED** — adds `STUDIO_HISTORY` and `VOICE_HISTORY`, removes stale `"remaining 4"` copy. |
| `04-P1-03-ui.patch` | `ui/observatory_views.py` | None | **APPLIED** — displays reported Content Studio & Voice Agents history separately from the 7 smoke tests. |
| `05-P1-03-docs.patch` | `PRODUCT-EVIDENCE.md`, `README.md`, `tests/test_cp35r_claims.py` | None | **APPLIED** — reconciles `11/23`, `0.00` credit debit, `15s` free allowance, `98.8s` unexecuted, Voice `v2` `2/3` with Kannada closing issue. |
| `06-P1-04-ui.patch` | `ui/{advanced_workspace,observatory_views,workbench_views,workspace_home}.py`, `tests/test_cp35r_errors.py` | None | **APPLIED** — fixed safe offline error categories (no exception details leaked); clears active state on Home error/empty/unmatched. |
| `07-P1-05-backend.patch` | `app_service.py`, `tests/test_app_and_service.py`, `tests/test_cp30_r2_backend.py` | None | **APPLIED + hardened** — introduces `WorkbenchUnavailable`; rejects unsupported locales, whitespace, raw uploads, mismatched `fixture_id`/text, and unmatched input before translation/cache/scoring. Additional review hardening rejects `uploaded_doc_bytes` unless `uploaded_doc_filename` ends with `.txt`/`.md` (blocking direct `.pdf` + curated `text_input` bypass). |
| `08-P1-05-ui.patch` | `ui/{advanced_workspace,view_models,workbench_views,workspace_home}.py`, `tests/test_cp30_r2_backend.py`, `tests/test_cp35r_unavailable.py` | None | **APPLIED** — removes default-fixture fallback bars on unmatched text, blocks unparseable uploads, enforces receipt match checks. |
| `09-P1-01-private.patch` | `live_dubbing_15s.py`, `integrations/voice_agent_bridge.py`, `tests/test_cp35r_private.py`, `tests/test_live_dubbing_15s.py` | **PARTIAL** (`live_dubbing_15s.py` changes `worker_digest_15s`; `voice_agent_bridge.py` does not) | **SPLIT** — `live_dubbing_15s.py` hunk + `test_live_dubbing_15s.py` edit + `live_dubbing_15s` tests **HELD OUT** pending owner re-pin. `voice_agent_bridge.py` manifest-pin-gate hunk + 3 voice tests (`tests/test_cp35r_voice_gate.py`) **APPLIED**. |
| `10-P2-08-backend.patch` | `integrations/voice_agent_bridge.py`, `tests/test_cp35_product_integrations.py` | None | **APPLIED** — strict locale normalization, strict closing script checks, `selected_choice_key = None` until explicit selection. |
| `11-P2-08-ui.patch` | `ui/observatory_views.py`, `tests/test_cp35_product_integrations.py`, `tests/test_cp35r_voice.py` | None (except test assertion) | **APPLIED (except `worker_digest_15s` assertion)** — simulator defaults to `index=None`; `worker_digest_15s` assertion intentionally kept at `c49ceb48...`. |
| `12-P2-07-ui.patch` | `ui/{workbench_views,workspace_home}.py` | None | **APPLIED** — labels 0.25 s `bulbul:v4-flash` WAV fixture as synthetic sample tone (no speech). |
| `13-P2-07-docs.patch` | `PRODUCT-EVIDENCE.md`, `README.md`, `docs/CP33-P-JUDGE-WALKTHROUGH.md` | None | **APPLIED** — updates sample-tone descriptions and explicit approval-hold constants. |
| `14-P1-04-errors-tests.patch` | `tests/test_cp30_r2_advanced.py` | None | **APPLIED** — enforces `"offline error"` with no exception class/message leak. |
| `15-P1-05-unsupported-ui.patch` | `ui/workbench_views.py` | None | **APPLIED** — `UNSUPPORTED — UNAVAILABLE` badge. |
| `16-P1-03-voice-copy.patch` | `ui/observatory_views.py` | None | **APPLIED** — clarifies `"not run through this app"` and `"Offline simulator"`. |
| `17-P2-07-audio-test.patch` | `tests/test_cp18_command_center.py` | None | **APPLIED** — updates audio heading assertion to sample tone label. |
| `day5/day5-original.patch` | `verify_receipt.py`, `tests/test_verify_receipt_cli.py` | None | **DAY-5 BRANCH ONLY** (`cp35r-day5-dec29-candidate`). |
| `day5/day5-P1-06.patch` | `verify_receipt.py`, `tests/test_cp35r_receipt.py` | None | **DAY-5 BRANCH ONLY** (`cp35r-day5-dec29-candidate`). |

---

## 3. Additional Reconciliation Applied in This Branch

- `PRODUCT-EVIDENCE.md`, `README.md`, `docs/CP33-P-JUDGE-WALKTHROUGH.md`, `docs/CP35-CONTENT-STUDIO-CLOSURE.md`, `docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md`, and `src/conformaindic/ui/observatory_views.py` were reconciled so every copy-ready submission block and workbench caption uses `10` requests + `1` earlier blocked attempt (`11/23` total), `0.00` credit debit at displayed dashboard precision, `15s` free allowance consumed (single run only), `98.8s` plan unexecuted, `publication = blocked`, Voice Agents manual `v2` `2/3` with unresolved Kannada closing issue, `APPROVED_DUBBING_15S_MANIFEST_SHA256 = None`, and preserved `worker_digest_15s()`.
- `docs/CP35-RELEASE-AND-SUBMISSION-PACKAGE.md` and `PRODUCT-EVIDENCE.md` were updated to replace stale `df30dec` / `cp35-product-integrations` / unhardened `2ae5f7e` release instructions with `origin/main` `7aa51927` → `cp35r-public-release` → hardened `cp35r-day5-dec29-candidate` (warning explicitly not to push `2ae5f7e` alone).
- Historical checksum-locked files (`docs/CP33-L-SHA256SUMS.txt` and `docs/CP34-SHA256SUMS.txt`) were **not modified**.

---

## 4. Coordination Note for CP36 (`feat/figma-frontend`)

Read-only inspection of CP36's `src/conformaindic/web_adapter.py` confirms zero git-file overlap with CP35-R, **but behavioral contracts changed**:
1. `run_workbench()` (CP36 `web_adapter.py` lines 790, 974, 1103) now raises `WorkbenchUnavailable` for unsupported locales, whitespace, raw uploads (including non-`.txt`/`.md` `uploaded_doc_bytes`), mismatched `fixture_id`/text, and unmatched custom input; lines 974 and 1103 should explicitly catch `WorkbenchUnavailable`.
2. `build_voice_embed_config()` (line 1215) ignores caller-supplied `approved_manifest_sha256` unless it matches trusted `APPROVED_VOICE_MANIFEST_SHA256`.
3. `normalize_voice_locale()` raises `ValueError` for unsupported locales (never defaults to `en-IN`).
4. `run_voice_clarification_session()` (line 1387) returns `selected_choice_key=None`, `acknowledgment=""`, `closing=""`, and `evaluation="AWAITING_CHOICE"` when no choice is selected — CP36 must avoid passing empty `res.acknowledgment` / `res.closing` to strict locale matchers as a failure or success.
5. CP36 calls `verify_dubbing_content_preservation()` (line 1306) alongside its own script/marker checks, and should surface `STUDIO_HISTORY` / `VOICE_HISTORY` separately.
6. If the owner approves re-pinning `worker_digest_15s()` later, apply `01-P1-02-backend.patch` and the remaining `live_dubbing_15s.py` hunk of `09-P1-01-private.patch` together so `verify_dubbing_content_preservation()` rejects English-only markers for non-English targets.

---

## 5. Preserved Holds & Owner Approval Gates

- `APPROVED_PLAN_SHA256 = None`, `HARD_MAX_CALLS = 48`
- `APPROVED_DUBBING_MANIFEST_SHA256 = None`, `APPROVED_DUBBING_15S_MANIFEST_SHA256 = None`, `APPROVED_VOICE_MANIFEST_SHA256 = None`
- `approval_pins.* = None`, `ExecutionAuthorization().can_execute_external_action = False`
- Root `LICENSE` absent (`OD-6`); Content Studio media private (`publication = blocked`).
- **Owner approval required before:**
  1. Applying held-out `01-P1-02-backend.patch` + `09-P1-01-private.patch` (`live_dubbing_15s.py`) and acknowledging new `worker_digest_15s = acf79bbf51e21e4b28eb85b02e9b2446a02b9742ed37464a4a2fd2716faabdcf`.
  2. Pushing `cp35r-public-release` (and later `cp35r-day5-dec29-candidate` on Dec 29) to `origin/main` and verifying signed-out Streamlit Cloud deployment.
  3. Submitting Content Studio 9th-product recognition and updated Shipped submission to the portal.
  4. Any live Voice Agents Tests API execution (`~₹6.00` excl. GST; 5 owner inputs required).
