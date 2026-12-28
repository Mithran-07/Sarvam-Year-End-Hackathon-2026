# CP34-A — Leaderboard and Scoring Reconciliation

> **Evidence boundary:** Local artifacts cannot read the live Sarvam hackathon portal API. Every figure below is explicitly tagged as **`VERIFIED_LOCAL_SNAPSHOT`**, **`OWNER_REPORTED`**, or **`UNVERIFIED_PORTAL_ONLY`**. No awarded points are invented and no final ranking is guaranteed.

**Project:** ConformaIndic · **Team:** ProDevs · **Hackathon:** Sarvam AI Year-End Hackathon 2026  
**Snapshot date:** December 28, 2026 (~12:33 PM IST)  
**Internal target deadline:** December 29, 2026, 12:00 PM IST · **Absolute owner availability deadline:** December 29, 2026, 3:00 PM IST

---

## 1. Historical Verified Snapshots vs. Current Owner-Reported Total

| Date (IST) | Total Score | Rank (of builders) | Verified / Reported Details | Source Tag |
| --- | ---: | ---: | --- | --- |
| Earlier Day 3 | `188` | `#340` | Project quality: `23/50` · Product points reported pending (`10/50` achievable from existing integrations at the time) | `OWNER_REPORTED` |
| Dec 27, 2026 | `238` | `#147` of `6,427` | Status: `BUILDING` · `8 Sarvam products` · `3 build days` · `15 posts` | `VERIFIED_LOCAL_SNAPSHOT` (Dec 27 rank card screenshot) |
| Dec 28, 2026 (~12:33 PM) | **`263`** | `UNVERIFIED_PORTAL_ONLY` | `+25` points above Dec 27 rank card; exact live rank and per-category breakdown not visible locally | `OWNER_REPORTED` |

**Target gap:**
- Current owner-reported score: **`263`**
- Minimum target: **`282`** → **gap = `+19` points**
- Stretch target: **`290–300`** → **gap = `+27` to `+37` points**
- Desired ranking: **Top 100** *(depends on other teams' submissions and final Judge Review, which accounts for 90% of final evaluation; leaderboard is 10%)*

---

## 2. Twelve-Bucket Reconciliation Matrix

| # | Scoring Category | Known Value / State | Source Tag | Gap / Actionable Lever |
| ---: | --- | --- | --- | --- |
| 1 | Current total score | **`263`** | `OWNER_REPORTED` | `+19` pts to `282`; `+27–37` pts to `290–300` |
| 2 | Current rank | Not captured locally (`#147` on Dec 27 at `238`) | `UNVERIFIED_PORTAL_ONLY` | Owner checks portal dashboard |
| 3 | Product credits | `8` Sarvam products credited on Dec 27 card | `VERIFIED_LOCAL_SNAPSHOT` (Dec 27) / `UNVERIFIED_PORTAL_ONLY` (Dec 28) | Submit truthful recognition updates for **Voice Agents** & **Content Studio** (and optional **Cowork** only if executed) |
| 4 | Project quality score | `23/50` last reported on Day 3 (before CP30–CP34 UX transformation) | `OWNER_REPORTED` (older snapshot) / `UNVERIFIED_PORTAL_ONLY` (current) | Highest-leverage upside: publish CP34 app + README + submit concise quality update |
| 5 | Shipping status | `BUILDING` on Dec 27 card | `VERIFIED_LOCAL_SNAPSHOT` (Dec 27) | Advance to final/shipped submission status before Dec 29 12:00 PM IST |
| 6 | Language credits | `11/11` Prism locales smoke-verified (10 Indian languages + English) | `VERIFIED_LOCAL_CODE_AND_LOGS` | Already demonstrated; keep scope claims honest (0 certified) |
| 7 | Demo & live app credits | Public CP25 Streamlit URL live + `98.8 s` narrated demo video linked in README | `VERIFIED_LOCAL_SNAPSHOT` | Push CP34 upgrade so live URL reflects 30-sec clarity + receipt UX |
| 8 | README credits | Judge-tour README shipped Day 3; refined in CP34 with submission & recognition links | `VERIFIED_LOCAL_CODE_AND_LOGS` | Publish with CP34 release candidate |
| 9 | Social post credits | `15 posts` on Dec 27 rank card | `VERIFIED_LOCAL_SNAPSHOT` (Dec 27) | Publish 1–2 genuine progress/demo posts (no spam or duplicates) |
| 10 | Daily streak & completion bonus | `3 build days` on Dec 27 card (Dec 25–27); Dec 28 & Dec 29 remaining | `VERIFIED_LOCAL_SNAPSHOT` (Dec 27) | **Today's `Swap and Cheer` checkpoint due Dec 28, 11:59 PM IST** + eligible Dec 28–29 commit/post cadence |
| 11 | Feedback credits | `UNVERIFIED_PORTAL_ONLY` | `UNVERIFIED_PORTAL_ONLY` | Provide genuine peer feedback during Swap & Cheer — zero fabricated feedback |
| 12 | Pending organizer approvals | Voice Agents / Content Studio / Cowork recognition, quality re-score, and final judging | `UNVERIFIED_PORTAL_ONLY` | Exact organizer weights & approval timings are controlled solely by the portal |

---

## 3. Minimum Legitimate Path for `+19` Points (`263 → 282`)

Because exact per-item organizer point weights for Dec 28 checkpoints, product updates, and quality re-scoring are **not publicly documented locally**, the scenarios below use **explicitly conditional, non-guaranteed actions**:

| Action | Priority | Exact Requirement | Expected Impact |
| --- | --- | --- | --- |
| **1. Complete today's `Swap and Cheer` checkpoint** | **P0 — Due Dec 28, 11:59 PM IST** | Give genuine, constructive feedback on assigned peer project(s) and submit checkpoint proof in portal | Protects Dec 28 daily checkpoint / streak / feedback credits *(exact pts portal-defined)* |
| **2. Publish CP34 Release Candidate to GitHub & Streamlit** | **P0 — Dec 28 afternoon** | Owner approves push of `cp34-release-candidate` → `origin/main` and verifies live app reboot | Enables judges to inspect the transformed UI, sanitized evidence crops, and updated README |
| **3. Submit Project Quality Improvement Update** | **P0 — Immediately after push** | Submit concise summary of CP30–CP34 UX, receipt usability, conformal chart clarity, and regression verification | Largest potential quality-score upside (from prior `23/50` baseline; re-score organizer-controlled) |
| **4. Submit Voice Agents & Content Studio Product Updates** | **P1 — Dec 28 evening** | Submit truthful manual-web-evaluation evidence (with sanitized crops + explicit limitations) | Possible additional product recognition if not already counted among the `8` credited on Dec 27 |
| **5. Dec 29 Daily Update + Final Submission Lock** | **P0 — Dec 29 before 12:00 PM IST** | Complete final Dec 29 build-day post/commit and lock final submission form | Preserves streak/completion eligibility ahead of hard 3:00 PM IST availability cutoff |
| **6. Optional: Controlled Cowork Single-Session Evaluation** | **P2 — Only if time & approval permit** | Run the minimal read-only protocol in `CP34-PRODUCT-RECOGNITION-PACKAGE.md` | Potential +1 product evidence **only if executed truthfully**; skip if time is tight |

---

## 4. Conservative / Expected / Stretch Scenarios *(Illustrative — NOT Guaranteed)*

| Scenario | Assumptions | Illustrative Final Total | Relation to Target |
| --- | --- | --- | --- |
| **Conservative** | `Swap and Cheer` + Dec 28–29 streak/completion + final shipping update; **0** extra product credit; **+5 to +8** project quality re-score | `~272–280` | Close to `282`; strong Final Judge Review (90% weight) upside |
| **Expected** | All Conservative items + **+10 to +15** quality improvement after CP34 live app + **1** newly recognized product (or feedback credit) | `~282–292` | Meets **`282`** minimum target |
| **Stretch** | All Expected items + **+15 to +20** quality re-score + Voice Agents & Content Studio (and optional executed Cowork) recognized + full streak/completion bonus | `~292–305+` | Meets **`290–300`** stretch target |

> **Critical honesty note:** Even with a lower leaderboard rank, **Final Judge Review accounts for 90% of the hackathon score** (leaderboard is 10%). Prioritizing a **truthful, instantly understandable, crash-free live application and airtight evidence** maximizes both leaderboard recovery and final jury scoring simultaneously.
