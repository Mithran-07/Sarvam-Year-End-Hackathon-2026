# CP34-B — Sarvam Product Eligibility & Recognition Review *(Amended Official Rules)*

> **Corrected official eligibility rule (verified Dec 28, 2026):**  
> **A feature in the project's code must genuinely use the Sarvam product (`+5` each).** Manual dashboard usage alone is **NOT** sufficient. Dummy integrations, unused API wrappers, fabricated evidence, and superficial mentions are strictly excluded.

---

## 1. Seven Genuinely Code-Integrated Products (`7/7` — Verified & Unchanged)

Each of the 7 active products below has a real integration adapter under `src/conformaindic/integrations/`, active application workflow wiring, and historical individual live-smoke verification:

`sarvam-prism` (`40` calls, `11/11` locales) · `sarvam-105b` (`en-IN`, 3 attempts: 2 prior fails + 1 pass) · `saaras:v4` (`kn-IN`, 1 call) · `bulbul:v4-flash` (`kn-IN`, 1 call) · `mayura:v1` (`hi-IN → en-IN`, 1 call isolated) · `sarvam-vision-v1` (`en-IN`, 1 synthetic PDF job / 3 HTTP) · `dictate-v1-2026-11-05` (`or-IN` Odia split, 1 call).

*(Public app runs strictly keyless fixture-only for reproducible judging; zero live API calls during public execution.)*

---

## 2. Eligibility Reclassification — Voice Agents, Content Studio & Cowork

| Product | Code-Level Status | Manual Web Evidence | Official `+5` Eligibility | Decision Before Dec 29 12 PM IST |
| --- | --- | --- | --- | --- |
| **Voice Agents** (`CP33-L-B`) | Offline adapter exists (`voice_agents.py`), `APPROVED_VOICE_MANIFEST_SHA256 = None`, **`0` live code-path calls** | Indus Canvas `v2` (`2/3` pass) + targeted Kannada retest (unresolved English closing); sanitized crop [cp34_voice_v3_draft_sanitized.png](screenshots/cp34_voice_v3_draft_sanitized.png) | **`INELIGIBLE_FOR_NEW_PRODUCT_CREDIT (MANUAL_WEB_ONLY)`** | **Do NOT claim `+5` product credit.** Retain strictly as honest UX/safety evaluation & feedback evidence (`PASS_WITH_LIMITATIONS`). |
| **Content Studio** (`CP33-L-C`) | Genuine async REST/SDK adapter exists (`content_studio.py`), `APPROVED_DUBBING_MANIFEST_SHA256 = None`, **`0` live code-path calls** | `00:18.25` English→Tamil free-plan dub preview; `"ConformaIndic" → "Normal index"` ASR defect; MP4 & HQ-MP4 exports **Failed**; face-free crop [cp34_content_studio_export_failed_sanitized.png](screenshots/cp34_content_studio_export_failed_sanitized.png) | **`PENDING / INELIGIBLE_WITHOUT_LIVE_API_RUN`** | **Do NOT run paid live dubbing before deadline.** Estimated ~₹66, unresolved 30-vs-60 min docs conflict, and prior MP4 export failures make a rushed live run unsafe/unjustified for `+5` vs `+40` deterministic Shipped/streak points. Retain as honest bug report & offline-prepared expansion. |
| **Sarvam Indus Cowork** | **No public app-to-Cowork client API** (interactive workspace MCP consumer); `0` code integration | **None (`NOT_EXECUTED`)** | **`INELIGIBLE / IMPRACTICAL_BEFORE_DEADLINE`** | **SKIP.** Building an untested MCP server solely for `+5` before Dec 29 12 PM IST risks stability and would violate the no-dummy-wrapper rule. |

**Net additional product credits assumed in CP34 scoring plan:** **`+0`** *(honest, zero-risk baseline; prioritize Shipped `+20`, Dec 29 Day-5 commit `+5`, and 5-day streak `+15`)*.

---

## 3. Copy-Ready Honest Feedback / Engineering Notes *(NOT Claimed as New Product Credits)*

- **Voice Agents (`PASS_WITH_LIMITATIONS`):** Explored a tool-free clarification-only agent (`ConformaIndic Voice Reliability`) constrained never to override deterministic verdicts. Committed `v2` passed `2/3` automated tests (Tamil PASS, English safety refusal PASS, Kannada FAIL — switched to English after clarification). Amended `v3 · Draft` (`docs/screenshots/cp34_voice_v3_draft_sanitized.png`) passed a targeted Kannada retest (`1/1`) yet kept an English closing after an `End Conversation` event. *Not claimed as a live runtime code integration or new `+5` product credit.*
- **Content Studio (`PASS_WITH_LIMITATIONS` — Actionable Bug Report):** Tested English-to-Tamil dubbing (`00:18.25`, free-plan minutes) via the web interface and prepared an offline async API adapter (`content_studio.py`). Documented two concrete product defects (face-free crop `docs/screenshots/cp34_content_studio_export_failed_sanitized.png`): (1) brand-name ASR error (`"ConformaIndic"` → `"Normal index"`), and (2) both `Dubbed video MP4` and `Dubbed video (with HQ audio) MP4` exports returned `Failed`. *Not claimed as a live runtime code integration or new `+5` product credit.*
