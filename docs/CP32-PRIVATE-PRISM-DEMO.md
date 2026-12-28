# CP32 private Prism review — offline candidate

## Start locally

Use a disposable checkout with the project's existing Python 3.11+ dependencies. Apply the verified CP31 combined patch to 7fa09d9247ecd021a8ac3e51f34e4b3ffc2c929a, then apply cp32_private_prism.patch. Use a credential-free shell on a trusted machine with outbound networking denied. From the checkout root:

```sh
env -u SARVAM_API_KEY PYTHONPATH=src STREAMLIT_BROWSER_GATHER_USAGE_STATS=false python -B -m streamlit run private_prism_app.py --server.address=127.0.0.1 --server.port=8512 --server.headless=true --server.fileWatcherType=none
```

Open http://127.0.0.1:8512 locally. Do not expose or forward the port. Stop with Ctrl-C. The public streamlit_app.py remains separate and keyless.

1. Choose Kannada, Tamil, Hindi or English. Enter new, non-sensitive text and select Prepare for review. Inspect the exact draft, 60-intent scope, request size and unapproved manifest. Changing text or language invalidates the draft. Mark out-of-scope requests explicitly. A forced-choice model cannot establish whether a request belongs to the taxonomy.
2. Run Prism is disabled. No new text receives example probabilities. Offline examples is a separate walkthrough with invented scores for two fixed requests. The clear example remains REVIEW without a question. The Tamil example offers related alarm choices, neither or unresolved. A selection is session-local and cannot change the decision.
3. Inspect the example's 60 scores and offline receipt. Refreshing the browser never dispatches a request. The example timestamp and token counts are synthetic.

## Offline operator handoff (macOS canonical temporary root)

`private_demo/journal.py` rejects symlinked account roots (`O_NOFOLLOW`) to prevent path redirection attacks. On macOS, `mktemp -d` typically returns a path under `/tmp` (symlink to `/private/tmp`) or `/var` (symlink to `/private/var`), which causes `JournalBlocked: Invalid account root.` unless canonicalized first:

```sh
session_dir=$(cd -P "$(mktemp -d)" && pwd)
chmod 700 "$session_dir"
PYTHONPATH=src CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 python -B -m conformaindic.private_demo.offline_worker inspect /path/to/synthetic-request.json
PYTHONPATH=src CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 python -B -m conformaindic.private_demo.offline_worker synthetic /path/to/synthetic-request.json --root "$session_dir"
```

Upload the resulting `synthetic-result.json` from `"$session_dir"`. Re-running `synthetic` against the same non-empty root is intentionally rejected. Inspect mode verifies unseen drafts without scoring; there is no live worker command.

## Typed integration contract

The keyless frontend builds PrismDemoRequest and Manifest from private_demo.prism_view and prism_request. It has no worker import, credential field, API client or enabled dispatch button. The private worker owns the adapter. Future live use requires a separately approved operator handoff. No live IPC or approval provisioning is supplied.

| Type | Fields and rules |
|---|---|
| PrismDemoRequest | request_id UUID, language str from the four primary locales, text str. Exact UTF-8 input, at most 500 Unicode code points, nonblank, no unsafe controls or surrogate code points. Serialized body at most 8192 bytes. |
| Manifest | Frozen request, optional account_sha256, operator_sha256 and expires_utc. Payload binds CP31 base and patch, worker sources, operation ID, locale, input and wire hashes, fixed endpoint, POST, model, prompt, canonical taxonomy, one attempt, zero retries, no certification or execution authority. |
| PrismDemoView | request, availability, state, interpretation, provenance, probabilities, decision, clarification, receipt, error and attempts_remaining. No scores on unavailable, failed or uncertain requests. |
| Availability | offline_only, approval_required, ready, blocked. The offline build exposes no live ready state. |
| ExecutionState | draft, reserved, in_flight, completed, failed, uncertain. The durable pre-send state is uncertain until a terminal receipt. The UI does not poll a provider. |
| Provenance | none, offline_fixture, live_api. Fixed walkthroughs are offline_fixture. The live worker requires live_api and never substitutes a fixture. |
| IntentScore | intent_id and probability. All 60 canonical IDs, ranked by descending probability with deterministic label tie-breaking. |
| ReliabilityDecision | outcome, reason_codes, certified=false, execution_allowed=false. The existing decide policy with no contract returns REVIEW for valid predictions and ABSTAIN for invalid evidence. |
| Clarification | question, options (key, label) and optional human_selection. Human choice stays separate from the model result. Editing starts a new draft. |
| EvidenceReceipt | operation_id, manifest_sha256, input_sha256, prompt_sha256, taxonomy_sha256, response_sha256, model, timestamp_utc, attempt and provenance. Hashes establish local consistency only. |
| DemoError | safe code, message and consumed flag. No raw exception, API key or provider payload is shown. |

The worker calls the existing PrismDecisionAdapter with one choice question, the canonical MASSIVE 1.1 60-intent taxonomy and the existing intent prompt. It verifies exact request bytes and endpoint, rejects repeated sends, checks raw JSON for duplicate keys, validates the model, question, probabilities, winner and usage, and invokes the existing adapter and probability validators. The wire sum tolerance is 1e-6 before normalization. Mock responses are accepted only for fixed examples. The UI's synthetic walkthrough uses the same probability and governance validators without invoking a client.

## Clarification policy

The policy is a conservative presentation heuristic, not a calibrated confidence or risk threshold. A leading probability of at least 0.80 is treated as clear for presentation. Otherwise, offer a question only if the first two intents form an allowed same-object pair, the second score is at least 0.20, the gap is at most 0.15 and their combined mass is at least 0.75. Other valid predictions remain unresolved, with edit or leave-unresolved options. Unsupported input, invalid evidence and unavailable execution remain distinct. No single result establishes accuracy, reliability, certification or permission to act.

## Private execution holds

APPROVED_CP32_MANIFEST_SHA256 and APPROVED_PRIVATE_BINDING are None. The default worker blocks before creating a provider client. No caller-supplied live switch, transport, endpoint, approval digest or key is accepted by execute_private. The one-shot journal pins a private root and the lock and journal inodes. An exclusive local flock covers reservation, adapter call and receipt. An fsynced uncertain entry precedes the adapter invocation. Additional bytes, damaged headers, missing files, identity changes or uncertain delivery block replay. No automatic retries or reconciliation. Use only the synthetic provisioning helper in temporary tests.

This is a local cooperative lock. It cannot exclude other machines, dashboard sessions, unrelated keys or processes that ignore the lock. Before a separate live decision, verify exclusive credential custody, deny alternate dispatch, check external inactivity, confirm the applicable spending boundary, retention and permission, and pin the worker binding outside the checkout. Require a new immutable approval for the exact request. No benchmark, pilot or calibration ledger is used. The original scientific and product approval holds remain in force.
