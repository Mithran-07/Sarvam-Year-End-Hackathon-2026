# CP34-A — Leaderboard Optimization (Verified Official Scoring Rules)

> **Evidence boundary:** Scoring point values below reflect **owner-verified official hackathon rules** supplied on December 28, 2026. Final judge evaluation, exact live rank, and post-submission approval timings remain organizer-controlled — no rank is guaranteed.

**Project:** ConformaIndic · **Team:** ProDevs · **Hackathon:** Sarvam AI Year-End Hackathon 2026  
**Current owner-reported score:** **`263`** *(Project quality currently **`23/50`**, Day-3 pre-CP30–CP34 baseline)*  
**Minimum target:** **`282`** · **Revised target:** **`303–330`**  
**Internal completion deadline:** December 29, 2026, 12:00 PM IST *(hard availability cutoff: 3:00 PM IST)*

---

## 1. Verified Official Scoring Levers

| Scoring Lever | Official Rule / Points | Current Status | Deterministic Gain |
| --- | ---: | --- | ---: |
| **Current verified baseline** | `263` pts *(owner-reported)* | Active | **`263`** |
| **Building → Shipped** | **`+20` pts** | Ready (`cp34-release-candidate` verified offline) | **`+20` → `283`** *(beats `282` min!)* |
| **5th-day repository commit (Dec 29 IST)** | **`+5` pts** | Candidate ready (`cp34-day5-dec29-candidate`: offline receipt verifier CLI) | **`+5` → `288`** |
| **5-day build streak bonus (Dec 25–29)** | **`+15` pts** | Days 1–3 on Dec 27 card; Dec 28 + Dec 29 pending | **`+15` → `303`** *(hits `303` target!)* |
| **Social posts** | **`+4` per eligible post** *(max `5/day`, midnight IST reset)* | Genuine non-spam drafts prepared | **`+8` to `+16`** *(for 2–4 genuine posts)* |
| **Project quality (`5 × 0–10`)** | Currently **`23/50`**; target **`40–45/50`** internal | CP30–CP34 transformation complete | **`+0` assumed deterministic** *(upside `+17` to `+22` upon judge re-score)* |
| **Additional code-integrated Sarvam products** | **`+5` each** *(must genuinely run in project code; manual web usage ineligible)* | **`7/7`** verified; Voice / Content / Cowork **not counted** | **`+0` assumed** *(no dummy wrappers)* |

> **Arithmetic milestone:** Deterministic shipping & streak mechanics alone take ConformaIndic from **`263 → 283 (Shipped) → 288 (Dec 29 commit) → 303 (5-day streak)`**, hitting the **`303`** revised floor **without relying on any risky product wrapper or unverified judge score**.

---

## 2. Two-Day Execution Math (Dec 28 → Dec 29 IST)

| Day (IST) | Authorized Owner Action | Expected Score Effect | Running Total |
| --- | --- | ---: | ---: |
| **Dec 28 (afternoon)** | Approve fast-forward push of **`cp34-release-candidate`** → `origin/main`, verify Streamlit reboot, submit **Shipped** status | **`+20`** *(Building → Shipped)* | **`283`** |
| **Dec 28 (evening)** | Complete **`Swap and Cheer`** (due **11:59 PM IST**) + publish **1–2 genuine progress/demo social posts** (`+4`/post, max `5/day`, midnight IST reset) | **`+4` to `+8`** *(+ any portal feedback pts)* | **`287–291`** |
| **Dec 29 (morning, <12:00 PM IST)** | Approve fast-forward push of **`cp34-day5-dec29-candidate`** (real offline SHA-256 receipt verifier CLI + tests) → `origin/main` | **`+5`** *(Day-5 commit)* + **`+15`** *(5-day streak bonus)* | **`307–311`** |
| **Dec 29 (morning)** | Publish **1–2 genuine launch/reflection social posts** (fresh Dec 29 quota after midnight IST reset) | **`+4` to `+8`** | **`311–319`** |
| **Judge Quality Re-Score** | Official re-evaluation against the 5 criteria (`Does it work?`, `Sarvam depth`, `Usefulness`, `Originality`, `Polish`) | **`+10` to `+22` upside** *(NOT guaranteed)* | **`321–341`** |

---

## 3. Conservative / Expected / Stretch Scenarios *(Arithmetic Projections — NOT Guaranteed)*

| Scenario | Exact Assumptions | Projected Total | Target Status |
| --- | --- | ---: | --- |
| **Conservative (Deterministic Floor)** | `263` + Shipped (`+20`) + Dec 29 commit (`+5`) + 5-day streak (`+15`); `0` extra social; `0` quality delta; `0` extra products | **`303`** | Meets **`282`** & **`303`** floor |
| **Expected** | Conservative (`303`) + **3 genuine social posts** (`+12`) + modest quality lift (`+10` to `+15`, `23 → 33–38/50`) | **`325–330`** | Squarely inside **`303–330`** |
| **Stretch** | Conservative (`303`) + **4 genuine social posts** (`+16`) + strong quality lift (`+17` to `+22`, `23 → 40–45/50`) | **`336–341`** | Exceeds **`330`** stretch |

> **Strategic conclusion:** Do **not** chase fragile `+5` product wrappers before the Dec 29 12:00 PM IST deadline. Lock in **`+40` deterministic points** (Shipped + Dec 29 code commit + 5-day streak), genuine social posts (`+4` each, max `5/day`), and a rock-solid **5-criterion quality presentation**.
