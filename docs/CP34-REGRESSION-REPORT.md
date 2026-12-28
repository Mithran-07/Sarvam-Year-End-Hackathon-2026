# CP34-E — Engineering Regression Report

**Branch:** `cp34-release-candidate` (derived from `cp33-l-closure` `0a29f88aca6bd545ea8ee13fdf16dd4bbdd91182`)  
**Network isolation:** macOS `sandbox-exec -p '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'` with `SARVAM_API_KEY` unset.

---

## 1. Full Offline Regression Suite

- **Command:** `sandbox-exec ... env -u SARVAM_API_KEY PYTHONPATH=src python -B -m pytest -q -rs`
- **Clean final-revision single-pass result:** **`1,063 passed, 0 failed, 7 skipped in 51.33s`** (`PYTEST_RC=0`, log saved as `logs/pytest_full.txt` inside the Desktop release archive).
- **Skip reasons (all 7 expected absent optional local raw datasets/private caches):** Day 1 live cache (`1`), MASSIVE 1.1 raw directory (`5`), private `fixture_provenance.json` (`1`).

---

## 2. Clean-Checkout Reproducibility (from `/tmp`)

- Executed via disposable detached worktree from `/tmp` under macOS `sandbox-exec` outbound IP deny with `SARVAM_API_KEY` unset: **`25 passed in 3.40s`** (`test_cp20r_public_release.py`, `test_cp33l_closure.py`, `test_cp34_release_candidate.py`, `test_app_and_service.py`; log saved as `logs/clean_checkout.txt` inside Desktop release archive).

---

## 3. Live Desktop & Mobile Browser QA (`http://127.0.0.1:60304/`, Keyless Offline Mode)

| Check | Viewport | Status | Key Verified Evidence |
| --- | --- | --- | --- |
| Home 30-second clarity & 3-step strip | `1280×800` | **PASS** | Offline pill, mission tagline, `1. Inspect`, `2. Pause & Clarify`, `3. Audit Receipt` all above the fold |
| Clarification → Result → Evidence Ribbon → SHA-256 | `1280×800` | **PASS** | `Verdict: REVIEW`, `Top-1 raw prob: 56.0%`, `Top-2 margin: 28.0%`, `APS preview set: 8`, `External action: Blocked`, `"Why ConformaIndic paused"`, `Canonical SHA-256: 2e5cdec595cd8e7b…` directly above `Download receipt (JSON)` |
| Product readiness | `1280×800` | **PASS** | `7/7`, `11/11`, `CP33-L Validation Closure Summary`, `Cowork remains NOT_EXECUTED` |
| Language lab & Vega chart | `1280×800` | **PASS** | `"How to read this chart:"` directly above Vega chart with finite axes (`0.00–1.00`, `0.00–0.20`) and 4 curves |
| Mobile Home & Result layout | `390×844` | **PASS** | `0px` horizontal overflow (`html`/`body` width `390px`, `maxRight=379.60px`, `horizontalScrollDelta=0px`); 3-step strip stacked cleanly in single column |

- **Console errors:** `0`
- **Failed HTTP requests:** `0` (of `19` requests)
- **Vega `Infinite extent` warnings:** `0 observed` *(finite axes verified visually; `console.warn` stream not directly exposed by `webview_browser`)*

---

## 4. Known Non-Blocking Warnings

- Streamlit emits deprecation warnings recommending `width='stretch'` instead of `use_container_width=True` (zero functional impact; intentionally left unchanged to keep diff minimal).
