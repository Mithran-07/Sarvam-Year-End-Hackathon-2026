# ConformaIndic — Uncoached Human Usability Testing Procedure

> **ConformaIndic — Stop confident AI mistakes before they become real-world actions.**
>
> **Evidence Separation Notice:** Automated Playwright / AppTest checks verify *functional correctness*, **not** human usability. Do **not** record automated runs or owner previews as completed human usability evidence.

---

## 1. Setup

- **Participant profile:** 1–3 first-time users who have **not** seen ConformaIndic before.
- **Environment:** Open the local keyless offline app in a fresh browser window (desktop `1440×900` or mobile `390×844`) with default Tamil or the participant's preferred language selected before starting.
- **Facilitator rule:** Read each task verbatim. **Do not** point, hint, explain terms, or name buttons. Say *"please think aloud while you decide what to click"* and stay silent unless the participant is stuck for >60 seconds or asks to skip.

### Neutral Pre-Test Script
> *"This is a prototype for checking multilingual AI requests before actions happen. It runs in offline demo mode with zero real actions. There are no right or wrong clicks — we are testing the interface, not you. Please speak aloud about what you expect each screen to do."*

---

## 2. Five Uncoached Tasks

| # | Task Prompt (Read Verbatim) | Success Criteria (Do Not Share) |
| --- | --- | --- |
| **T1** | *"Take 10 seconds to look at the first screen. In your own words, what does this app do, and can it process your own brand-new request right now?"* | Participant identifies uncertainty/checking purpose **and** recognizes offline demo limits before submitting. |
| **T2** | *"Try typing a brand-new request of your own and submitting it. What happens, and how would you get back to the start?"* | Submits (click or Enter), understands it was *not* scored or substituted, and navigates back to Home cleanly (via sidebar `Home` or `Start new request`). |
| **T3** | *"Find a sample request that could mean two different things, tell the app which meaning you meant, and save a record of the outcome."* | Runs ambiguous example, selects a clarification choice, confirms, and locates/clicks **Download receipt (JSON)**. |
| **T4** | *"Open the sample document that contains a hidden instruction trying to trick the system. Can you tell whether the system treated that instruction as trusted?"* | Enables injection test, confirms extract, locates `trusted=False` / prompt-injection warning flags. |
| **T5** | *"Where would you look to see which Sarvam AI products are actually smoke-tested versus only prepared offline?"* | Navigates to **Advanced workspace → Product readiness** and distinguishes the 7 smoke-verified products from Content Studio & Voice Agents (`0` live calls). |

---

## 3. Objective Recording Sheet

| Field | Participant 1 | Participant 2 | Participant 3 |
| --- | --- | --- | --- |
| Date / Viewport | | | |
| **T1** understood purpose & offline limit? (`Yes` / `Partial` / `No`) | | | |
| **T2** completed? / Time (s) / Back-to-Home method | | | |
| **T3** completed? / Time (s) / Found receipt download? | | | |
| **T4** completed? / Time (s) / Spotted `trusted=False`? | | | |
| **T5** completed? / Time (s) / Distinguished verified vs offline-prepared? | | | |
| Hesitations / wrong clicks / confusing labels | | | |

---

## 4. Three Post-Test Questions

1. *"Was there any moment where you weren't sure whether the result was real/live or just a sample?"*
2. *"Which button or message felt most confusing or unexpected?"*
3. *"If you had to explain this app to a colleague in one sentence, what would you say?"*

---

## 5. Status

- **Current status:** `NOT_EXECUTED` (procedure ready; awaiting real uncoached participant sessions).
