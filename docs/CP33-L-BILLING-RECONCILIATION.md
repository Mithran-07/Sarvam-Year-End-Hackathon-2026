# CP33-L — Billing & Free-Allowance Reconciliation

**Status:** **`PASS_WITH_LIMITATIONS`** *(no invoices, sub-cent precision, or complete billing-dashboard screenshots available; exact zero actual cost is **never** claimed)*

---

## 1. Per-Activity Reconciliation Table

| Activity | Execution Mode | Observed Pre / Post Balance or Allowance | Observed Delta | Evidence Maturity | Billing Limitation |
| --- | --- | --- | --- | --- | --- |
| **CP33-L-A — Prism** (`1` request, `ta-IN`, `1,095` input tokens, `0` retries) | Isolated private CLI (`live_api`) | Exact two-decimal balance redacted from public tracked docs | **`0.00` credits** at 2-decimal dashboard precision | `OWNER_REPORTED` (`MISSING_EVIDENCE` screenshot) | Sub-resolution debit possible (list-price estimate was ~₹0.13 excl. GST at 32,768 input tokens). **Does NOT prove zero actual cost.** |
| **CP33-L-B — Voice Agents** (`v2` 3 tests + targeted retest) | Manual Sarvam Indus dashboard | No separate per-run debit or invoice recorded | `UNKNOWN` | `MISSING_EVIDENCE` | Programmatic `live_voice.py` runner was **not** executed; billing unit & exact test-suite debit unverified. |
| **CP33-L-C — Content Studio** (`00:18.25` English→Tamil dub) | Manual web dashboard (free plan) | Free dubbing allowance: **`30m 00s → 29m 42s`** (owner-reported). Rounded credit display: `~1,090` before & after. Usage dashboard (`Nov 29 – Dec 28, 2026`): **`"No usage in this period."`** | **`18 s` free allowance** (owner-reported); **`~0` rounded credits** | `OWNER_REPORTED` + `EV-STUDIO-01` free-minutes watermark notice | Free-minutes watermark verified in screenshot (`"dubbed entirely with free minutes"`), **but** rounded credit balance and empty Usage dashboard do **not** independently prove exact zero billable credit consumption or exclude delayed reporting. |

---

## 2. Explicit Non-Claims

1. Zero purchases, zero top-ups, and zero subscription upgrades were executed.
2. No INR-to-credit conversion rate is inferred from any dashboard observation.
3. No `"zero actual cost"` claim is made for Prism, Voice Agents, or Content Studio.
4. No billing/balance values from private operational ledgers are republished in public tracked files.
