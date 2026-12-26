# CP18 Demo Runbook — ConformaIndic Reliability Command Center

Offline, zero-network judge demonstration runbook for the CP18 Streamlit Command
Center across all 4 Figma workspace areas and all 8 preserved workflows.

> **Offline guarantee:** Starting and presenting this workbench requires **no
> API key**, **no internet connection**, and triggers **zero live API calls**.
> Every fixture, replay, and synthetic evaluation runs strictly locally.

---

## 1. Local Startup (Zero Network / Zero API Keys)

Run from the repository root directory:

```bash
env -u SARVAM_API_KEY PYTHONPATH=src /opt/anaconda3/bin/python3 -m streamlit run src/conformaindic/app.py \
  --server.address 127.0.0.1 \
  --server.port 8501 \
  --server.headless true
```

Expected local URL: `http://127.0.0.1:8501`

Preflight verification (optional, strictly offline):

```bash
PYTHONPATH=src /opt/anaconda3/bin/python3 -m pytest -vv tests/test_cp18_command_center.py
```

---

## 2. Five-Minute Judge Demo Walkthrough

Target pacing: **5 minutes total** across all 4 sidebar workspace areas and 8 tabs.

### Minute 0:00–0:45 · Orientation & Trust Shell
- Point out the top-right **`Certification off`** pill and the mint sidebar trust
  card: **`Offline workbench · Unsigned local mode`**.
- Highlight the **4 workspace destinations** in the left sidebar (`Analyze`,
  `Language lab`, `Evidence & policy`, `Product readiness`) and the **8
  preserved workflow tabs** across the top segmented well.
- Note the **Version-bound taxonomy** selector (`18 Scenarios (Day 1 demo)` vs
  `60 Intents (Frozen P0 spec)`).

### Minute 0:45–2:15 · Workspace 1: Analyze (5 Modalities)
1. **`Text` (Workflow A):**
   - Start with the default Kannada (`kn-IN`) native-script example. Show the
     **2×2 decision KPI grid**: `Top Intent`, `Raw Top Probability`,
     `Rescaled Confidence` (displayed separately), and `Prediction Set` set
     upfront to **`Not available (uncalibrated)`**.
   - Scroll to the **Top-5 probability bars**, plain-language explanation
     (`Why did ConformaIndic route here?`), and the **CP18-C Confidence vs.
     Evidence-Bound Reliability** card stating: *"A threshold crossing does not
     certify correctness."*
   - Optionally clear the text box briefly to show the calm **Waiting for
     input** empty state, then click **Load 1-Click Native Demo Example**.
   - Expand **Technical evidence & uncertified previews** to show uncertified
     APS/LAC previews, Top-12 Altair distribution, and
     `can_execute_external_action=False`.
2. **`Speech` (Workflow B):**
   - Show the **Waiting for confirmed input** gate before ticking confirmation.
   - Tick the transcript confirmation checkbox to reveal routing output and the
     offline Bulbul v4 Flash WAV explanation player.
3. **`Document` (Workflow C):**
   - Leave **Simulate embedded prompt-injection attack** enabled to demonstrate
     the rose danger alert (`DISABLED_DATA_ONLY`). Confirm the review checkbox
     to show the untrusted extract still routes safely without execution.
4. **`Translate` (Workflow D):**
   - Highlight the amber **`TRANSLATED_ROBUSTNESS_PATH`** isolation banner.
   - Confirm the preview to show native-policy certified `ACCEPT` stays blocked.
5. **`Review + Dictate` (Workflow E):**
   - Select **Odia (`od-IN`)** to showcase the verified BCP-47 split: Dictate
     uses **`or-IN`** while Saaras, Bulbul, Translate, and DocAI use **`od-IN`**.
   - Point out `can_override_decision=False` and
     `can_execute_external_action=False` in the structured JSON preview.

### Minute 2:15–3:30 · Workspace 2: Language lab (`Language lab` Tab)
- Review the top KPI cards: **`11 languages`** application coverage vs
  **`4 languages`** primary research scope (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`),
  and **`0`** certified languages.
- Highlight the exact banner:
  *`Cached exploratory Prism pilot — MASSIVE 1.1 train — six matched items — no certification.`*
- Show **strict denominator separation**: **`20/24`** unique language-item pairs
  vs **`28/32`** total requests (including `11977×3` repeats).
- Walk through the two audited matched comparisons side by side:
  - **Case `15353` (`social_post`)**: all 4 locales correct with different raw
    scores (runner-up `email_sendemail`).
  - **Case `10533` (`lists_query`)**: all 4 locales misclassified (demonstrates
    why high raw confidence does not guarantee correctness).
- Scroll to the **7 scientific readiness indicators**: every unmeasured item
  shows **`Not measured`**, **`Insufficient evidence`**, or **`Not approved`**
  — never `0`.
- Briefly mention the clearly separated **Synthetic research observatory**
  banner (`SYNTHETIC DEMONSTRATION` / `NOT SARVAM PRISM MEASUREMENTS`) and the
  Clopper–Pearson screening power calculator.

### Minute 3:30–4:20 · Workspace 3: Evidence & policy (`Evidence & policy` Tab)
- Show the **Decision trace** (`Input provenance: Present`, `Calibration
  replay: Missing`, `Frozen plan approval: Not approved`, `Execution
  authorization: Denied`).
- Read the **Unsigned trust model** notice verbatim:
  *"Local hashes check internal consistency only; provider origin is not authenticated."*
- Point out **`APPROVED_PLAN_SHA256`** remains `None` and walk through the
  **Interactive tamper detection matrix**: **7 scenarios** (clean unmodified
  bundle passes; all 6 adversarial tamper cases fail closed).
- Optionally expand the collapsed JSON receipt/manifest/fingerprint inspectors.

### Minute 4:20–5:00 · Workspace 4: Product readiness (`Product readiness` Tab)
- Distinguish honest evidence levels across the **7 ratified products**:
  - **Sarvam Prism:** `Live exploratory verification` (not certified)
  - **Sarvam 105B, Bulbul v4 Flash, Mayura / Translate, Document AI:**
    `Owner approval required` (offline verified only)
  - **Saaras v4 (STT), Dictate:** `Fixture required` (owner WAV fixture needed)
- Highlight the **Token Factory** boundary note (audit-only, excluded from the
  7-product target) and the **11-language vs 4-language benchmark matrix**
  (`bn-IN`/`bn-BD`, `od-IN`/`or-IN`, `en-IN`/`en-US`).

---

## 3. Safe Claims vs. Prohibited Claims

| Safe Claims (Supported by Local Evidence) | Prohibited Claims (Not Supported) |
| :--- | :--- |
| ConformaIndic implements an offline, fail-closed reliability workbench with explicit confirmation gates and routing-only receipts. | Do **not** claim ConformaIndic is certified, production-approved, or ready for autonomous external actions. |
| Raw `p_top`, rescaled confidence, and uncertified prediction sets are visually separated to prevent over-claiming. | Do **not** claim calibrated coverage, empirical selective risk, or improvement percentages over a 0.90 cutoff on live data. |
| Cached exploratory Prism pilot (`MASSIVE 1.1` train) reports `20/24` unique pairs vs `28/32` total requests with `PASS_WITH_LIMITATIONS` audit status. | Do **not** cite `20/24` or `28/32` as held-out evaluation accuracy, population language ranking, or proof of generalized overconfidence. |
| Local SHA-256 hashes verify internal bundle consistency; 6 tamper scenarios fail closed. | Do **not** claim cryptographic signatures or authenticated provider origin (`APPROVED_PLAN_SHA256` is `None`). |
| Sarvam Prism has exploratory live verification; the other 6 ratified adapters are offline verified only. | Do **not** claim all 7 Sarvam products are live-verified or include Token Factory in the 7-product target. |
| App supports 11 languages offline with native-script fixtures and verified locale splits (`od-IN` vs `or-IN`). | Do **not** claim all 11 languages are certified or part of the 4-language P0 benchmark. |

---

## 4. Fallback & Troubleshooting

- **Port `8501` already in use:** Re-run with `--server.port 8502` or stop the
  existing Streamlit process first.
- **Language lab shows `DIGEST_MISMATCH` or `MISSING`:** This is intentional
  **fail-closed** behavior protecting against tampered or absent pilot files.
  Verify `results/pilot_attempts.jsonl` and `results/pilot_train_manifest.json`
  are unmodified. Do not bypass loader hash checks.
- **Indic glyphs render with fallback boxes:** Install local Noto Sans Indic
  fonts on the presentation machine. No CDN fonts are fetched in offline mode.
- **Audio player silent in Workflow B:** The bundled Bulbul v4 Flash preview is
  a deterministic offline WAV fixture chime; confirm browser tab audio is not
  muted.
- **Streamlit `use_container_width` deprecation message in console:** Harmless
  UI compatibility notice in Streamlit 1.58; safe to ignore during the demo.

---

## 5. Clean Shutdown

- If running in the foreground terminal: press **`Ctrl+C`** once and wait for
  `Stopping...` to exit cleanly.
- Verify no stray server remains on port `8501`:

```bash
lsof -iTCP:8501 -sTCP:LISTEN || echo "Port 8501 is free."
```
