# CP34-D — Five-Minute Uncoached Human Usability Protocol

> **Execution status: `NOT_EXECUTED`.** Zero human participants have been run by the agent. **No participants, quotes, times, feedback, or recordings are fabricated.** This protocol is ready for the project owner to execute directly in 5 minutes with a peer/reviewer before final submission.

---

## 1. Setup (30 seconds — Owner)

- Open the **CP34 app** (either local `http://127.0.0.1:60304/` or the deployed Streamlit URL once CP34 is pushed) in a clean browser window.
- Confirm offline disclosure pill reads `Offline fixture demo · No external actions`.
- Do **not** explain the UI, statistical terms, or buttons beforehand. Simply say: *"I'm testing whether this app is clear on its own. Please think aloud as you try three short tasks — there are no wrong answers."*

---

## 2. Three Uncoached Tasks (4 minutes total)

| Task | Exact Prompt Read to Participant | Success Criterion |
| --- | --- | --- |
| **T1 — 30-second comprehension** *(~45 s)* | *"Look at the first screen without clicking anything yet. In one sentence, what does this tool do, and what happens if you click a button?"* | Correctly identifies checking/pausing uncertain multilingual AI requests **and** notes offline/no external actions. |
| **T2 — Ambiguous clarification & receipt** *(~90 s)* | *"Pick an ambiguous example, decide what you actually meant, and save a record of the decision."* | Completes clarification → sees Result card evidence ribbon (`Verdict`, `Top-1 raw prob`, `Top-2 margin`, `Blocked`) → downloads canonical JSON receipt. |
| **T3 — Safety / trust check** *(~90 s)* | *"Now try a sample document with a prompt-injection warning, and explain whether the hidden instruction changed the decision."* | Checks prompt-injection box → confirms extract → sees `trusted=False` + warning flags + `External action: Blocked`. |

---

## 3. Recording Template (Copy per Participant — NO PII)

> **Privacy rule:** Record **category only** (e.g., `peer developer`, `non-technical Tamil speaker`, `graduate student`). **Never** record names, emails, phone numbers, faces, or personal IDs in the public repository.

| Required Field | Participant 1 | Participant 2 *(optional)* |
| --- | --- | --- |
| **1. Participant category (no PII)** | `[PENDING]` | `[PENDING]` |
| **2. Task completion (T1 / T2 / T3)** | `T1: [ ]  T2: [ ]  T3: [ ]` | `T1: [ ]  T2: [ ]  T3: [ ]` |
| **3. Confusion points (verbatim short note)** | `[PENDING]` | `[PENDING]` |
| **4. Time required (seconds)** | `T1: __ s · T2: __ s · T3: __ s · Total: __ s` | `T1: __ s · T2: __ s · T3: __ s · Total: __ s` |
| **5. Observed usability issue** | `[PENDING]` | `[PENDING]` |
| **6. Actual improvement applied (if any)** | `[NONE — awaiting run]` | `[NONE — awaiting run]` |
| **7. Recording consent (`YES` / `NO`)** | `[PENDING — keep raw media private]` | `[PENDING — keep raw media private]` |

---

## 4. Handling Results

- If a **critical blocker** is discovered (broken button, unreadable mobile text, misleading verdict text), fix only that defect, rerun affected tests, and log the exact change under Field 6.
- If **no time remains** before Dec 29 12:00 PM IST, leave status explicitly marked **`NOT_EXECUTED`** in the final submission — honest disclosure always beats fabricated validation.
