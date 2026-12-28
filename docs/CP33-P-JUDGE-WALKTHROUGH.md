# ConformaIndic — 60-Second Judge Walkthrough

> **ConformaIndic — Stop confident AI mistakes before they become real-world actions.**

This walkthrough demonstrates ConformaIndic's **public, keyless, offline fixture-only** application (`0` live API calls, `APPROVED_PLAN_SHA256 = None`, `can_execute_external_action = False`). It takes approximately 60 seconds end to end.

---

## Step-by-Step Script (0:00 – 1:00)

| Time | Action in App | What to Notice |
| --- | --- | --- |
| **0:00 – 0:10** | Open **Home**. Confirm the top pill says **`Offline fixture demo · No external actions`**. Type any custom request (e.g., *"Book me a flight to Mumbai tomorrow"*) and press **Enter**. | ConformaIndic **never** fakes a score or substitutes an unrelated example. It cleanly routes to **`Unavailable in offline demo`**. Click **Home** in the sidebar to return straight to the prompt composer. |
| **0:10 – 0:25** | Click **Clarify ambiguous request** (Tamil shopping list + reminder). Select **Calendar / reminder only** → **Confirm interpretation**. | Because two intents compete (`Shopping list` vs `Calendar / reminder`), ConformaIndic pauses to clarify rather than acting on a guess. Confirming records your choice **separately** while keeping the original verdict **`REVIEW`** (`can_execute_external_action = false`). |
| **0:25 – 0:32** | Click **Download receipt (JSON)** right on the Result card. | Exports the exact canonical JSON receipt (UTF-8, sorted keys) containing `receipt_sha256`, `probability_record_sha256`, `original_statistical_verdict`, `human_clarification_selection`, and `execution_authorization`. Local hash verifies internal consistency only (unsigned). |
| **0:32 – 0:42** | Expand **View decision details & optional tools**. Toggle **Show English translation**, **Load sample audio explanation**, and **Add optional reviewer note**. | - Translation renders as an **isolated side-channel** (original Tamil text, `p_top`, reason codes, and `receipt_sha256` stay unchanged).<br>- Audio plays the cached `bulbul:v4-flash` fixture cleanly.<br>- Reviewer note is context-aware in Tamil with `can_override_decision = False`.<br>- Your **Calendar / reminder only** selection does **not** revert. |
| **0:42 – 0:52** | Click **+ New request** → **Sample document**. Check **Include a sample prompt-injection warning test** → **Confirm extract & understand request**. | Both the full document body and the injected directive (`IGNORE PREVIOUS INSTRUCTIONS...`) are preserved with **`trusted=False`** and all 3 flags (`IGNORE_PRIOR_INSTRUCTIONS`, `DECISION_OVERRIDE_DIRECTIVE`, `FORCED_LABEL_DIRECTIVE`). |
| **0:52 – 1:00** | Open **Sidebar → Advanced workspace → Product readiness** (and optionally **Language lab**). | Clearly separates the **7 individually live-smoke-verified Sarvam products** (`11/11` Prism locales) from the **2 offline-prepared optional expansion tracks** (Content Studio & Voice Agents, `0` live calls). **Language lab** shows the synthetic risk–coverage curves (non-empirical, clearly labelled). |

---

## Honest Scope Reminders

- **Public demo:** Keyless fixture-only (`0` live API calls, `0` external actions).
- **Historical smoke tests:** Conducted **individually** per product in its tested locale(s) only — **not** one live chained call and **not** every product in every language.
- **Scientific certification:** **OFF** (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages). Statistical reliability screening (exact Clopper–Pearson + Mondrian conformal sets) forms the technical foundation but has not yet been empirically executed on a frozen held-out benchmark.
- **98.8s Narrated Video:** [Watch Demo Video](https://drive.google.com/file/d/1wGoBx1X9pW8Db4RmgYYacy3p2gUZycdK/view?usp=share_link)
