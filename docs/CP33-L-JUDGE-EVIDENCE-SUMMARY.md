# ConformaIndic — Judge-Facing Evidence Summary (`CP33-L`)

> **ConformaIndic — Stop confident AI mistakes before they become real-world actions.**

---

## 1. The Real-World Problem
When multilingual AI guesses wrong on Indian-language requests, **confident errors** cause costly downstream actions — wrong alarms, transfers, orders, or missed safety escalations. Standard AI demos show *one confident answer* without telling systems when to pause, clarify, or refuse.

## 2. Why Multilingual Uncertainty Handling Matters
ConformaIndic treats intent routing as a **reliability problem**: it validates full 60-intent probability vectors, separates raw probability from calibration, quantifies uncertainty with Mondrian conformal sets, and escalates uncertain or uncertified requests to human review — with **zero automatic external action authority** (`can_execute_external_action = False`).

## 3. Role of Each Sarvam Product (Implemented vs. Evaluated vs. Experimental)

- **Sarvam Prism (`sarvam-prism`) — Core Probability Engine:**
  - *Programmatic adapter & historical smoke:* 40 earlier exploratory calls across `11/11` app locales + **1 additional isolated private `live_api` call in `CP33-L-A`** (`ta-IN`, `1,095` tokens, `0.332 s`, `weather_query 94.499554%`, `60/60` canonical probabilities sum `1.000000000000`, outcome `REVIEW`).
- **Six Additional Individually Smoke-Verified Adapters (Historical Exploratory Only):**
  - `sarvam-105b` (non-overriding advisory, `en-IN`), `saaras:v4` (speech intake w/ confirmation, `kn-IN`), `bulbul:v4-flash` (approved-script audio, `kn-IN`), `mayura:v1` (isolated side-channel translation, `hi-IN → en-IN`), `sarvam-vision-v1` (untrusted Document AI + injection scan, `en-IN`), `dictate-v1-2026-11-05` (non-overriding reviewer notes w/ Odia `od-IN → or-IN` split, `or-IN`).
- **Sarvam Indus Voice Agents (`CP33-L-B`) — Manual Clarification Evaluation (Supporting, Experimental):**
  - Evaluated **manually in Sarvam Indus** (programmatic `live_voice.py` runner remains unexecuted offline). `v2` baseline scored `2/3` (`Tamil PASS`, `Kannada FAIL` — switched to English post-clarification, `English PASS`). Targeted Kannada retest passed automated evaluator `1/1`, but final closing remained English alongside an `End Conversation` event (`UNKNOWN` origin).
- **Sarvam Content Studio Dubbing (`CP33-L-C`) — Manual Communication Workflow (Supporting, Experimental):**
  - Evaluated **manually in the web dashboard** on free minutes (`00:18.25` English→Tamil, job `Completed`, owner preview positive). Programmatic `content_studio_runner.py` remains unexecuted offline. Observed limitations: ASR misrecognized `"ConformaIndic"` as `"Normal index"` (propagated into Tamil), and both MP4 exports (`standard` and `HQ`) displayed **`Failed`**.
- **Public App Runtime:** Keyless **fixture-only** (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, **0 live API calls**). Includes one-click canonical JSON receipt download, side-channel translation, prompt-injection neutralization, and honest `Unavailable in offline demo` rejection of custom text.

## 4. What We Do NOT Claim
- **Not** all Sarvam products are programmatically integrated or chained live end-to-end.
- **Zero** scientific certification (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages).
- **Zero** claims of perfect multilingual accuracy (Kannada closing switch and `"Normal index"` ASR error are documented transparently).
- **Zero** claims of exact zero billing cost (rounded credit displays & empty Usage dashboards are disclosed).
- **Zero** automatic external actions (`can_execute_external_action = False`).

## 5. Security & Authorization Boundaries
Every live workflow is fail-closed behind cryptographic manifests, single-use local locks/journals, explicit human confirmations, and non-override contracts. Simulated test preferences never become human consent or execution authorization.
