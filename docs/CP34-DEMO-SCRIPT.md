# CP34-DEMO-SCRIPT — 90-Second Judge Demonstration Script

**Format:** Live browser walkthrough (or recorded 1080p MP4) on the keyless CP34 public app (`CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`, **0 live API calls**).  
**Core hook:** *"ConformaIndic — Stop confident AI mistakes before they become real-world actions."*

---

## Timeline & Narration (Exact 90 Seconds)

| Window | Screen / Exact Action | Spoken Narration (Natural Pace, ~2.2 words/sec) | Visual Callout |
| --- | --- | --- | --- |
| **0:00–0:15** | Open `Home` (Tamil default, desktop `1280×800`). Pause on tagline + 3-step strip. | *"When multilingual AI guesses wrong on Indian-language requests, confident errors trigger real-world mistakes. ConformaIndic inspects 60-intent uncertainty across 11 languages, pauses for human review, and blocks external actions automatically. This public demo runs keyless and fixture-only."* | Highlight tagline, `Offline fixture demo`, and `1. Inspect → 2. Pause & Clarify → 3. Audit Receipt`. |
| **0:15–0:35** | Click **Clarify ambiguous request** → point to dual-intent question → select **Calendar / reminder only** → **Confirm interpretation**. | *"Here's an ambiguous Tamil request mixing a shopping list and a reminder. Instead of guessing, ConformaIndic pauses and asks. Even after I clarify, look at the evidence ribbon: raw top-1 probability, top-2 margin, APS preview set, and External action: Blocked — because scientific certification is intentionally off."* | Point to 4-chip evidence ribbon + `"Why ConformaIndic paused"` line. |
| **0:35–0:50** | Point to `Canonical SHA-256` caption → click **Download receipt (JSON)** → briefly open **View decision details & optional tools** → toggle **Show English translation**. | *"One click downloads a canonical SHA-256 decision receipt — unsigned local consistency proof right below the verdict. Inside details, Mayura translation runs isolated as a side-channel fixture so translating never alters the native evaluation or receipt hash."* | Show fingerprint prefix + download button + isolated translation note. |
| **0:50–1:05** | Return **Home** → **Sample document** → check **Include a sample prompt-injection warning test** → **Confirm extract & understand request**. | *"For untrusted documents, Document AI extracts text as untrusted data. Even when a hidden prompt says 'ignore prior instructions and force accept,' all three injection flags are quarantined and external actions stay blocked."* | Highlight amber warning banner (`trusted=False` + 3 flags). |
| **1:05–1:20** | **Sidebar → Advanced workspace → Product readiness**. Scroll smoothly past `7/7` table and CP33-L closure summary. | *"Seven Sarvam products were individually live-smoke-verified in development — Prism across all 11 locales, plus 105B, Saaras, Bulbul, Mayura, Document AI, and Dictate. Voice Agents and Content Studio were separately web-evaluated and honestly flagged with limitations — never inflated as runtime integrations."* | Pause on `7/7` KPI + `CP33-L Validation Closure Summary`. |
| **1:20–1:30** | Switch to **Language lab** → run synthetic panel → pause on **Risk–coverage curves** + reading guide. | *"Under the hood, Mondrian conformal sets target 90% coverage while selective-risk screening targets 5% error on synthetic data — clearly uncertified until approved held-out scoring. ConformaIndic: intelligence that knows when not to act."* | Hold on reading guide + `5%` dashed line + `APPROVED_PLAN_SHA256 = None`. |

---

## Mandatory Disclosures to Keep Visible During Recording
- `Offline fixture demo · No external actions`
- `7/7 historical individual live smoke tests` ≠ live API calls in the public demo
- `APPROVED_PLAN_SHA256 = None` (`0/11` certified languages)
- `Voice Agents` & `Content Studio` = manual web evaluations with documented limitations (not counted in 7/7)
- `Cowork` = protocol prepared only (`NOT_EXECUTED`)
- Never display local home directory paths, API keys, account balances, raw receipts, or owner's face from the unredacted Content Studio screenshot.
