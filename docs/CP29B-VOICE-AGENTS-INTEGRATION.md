# CP29-B — offline clarification protocol

The adapter exercises the documented Sarvam Voice Agents Tests API using invented HTTP fixtures. It neither connects to a provider nor reads a key. There is no live transport. The separate [Canvas guide](CP29B-OWNER-CANVAS-SETUP.md) is a proposal only.

## Reproduction

Use Python 3.11+ with the project's existing development dependencies in a clean, network-denied checkout. Run:

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_cp29b_voice_agents.py
```

For a local replay set PYTHONPATH=src and use a disposable owner-only directory, with an empty owner-only account.lock file. Each root admits one session. Do not use a production directory.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import httpx
from conformaindic.integrations.voice_agents_fixtures import responses
from conformaindic.integrations.voice_agents_runner import run_offline

with TemporaryDirectory() as directory:
    root = Path(directory).resolve()
    (root / "account.lock").touch(mode=0o600)
    replies = iter(responses())
    for item in run_offline(root, httpx.MockTransport(lambda request: next(replies))):
        print(item.view)
```

## Protocol and evidence

The base is https://apps.sarvam.ai/api/evals/v1/{org_id}/{workspace_id}/test-suites. The adapter constructs only these requests, with the literal fixture-only X-API-Key. No host override, environment proxies, redirects or automatic retries. Connect timeout 3 s, other phases 10 s.

1. [POST base](https://docs.sarvam.ai/api-reference/tests/create) with a bound app, guardrail and three inline cases. Require 201 and a suite ID.
2. [GET /{suite}](https://docs.sarvam.ai/api-reference/tests/get) and compare the exact case definitions, IDs and binding.
3. [POST /{suite}/runs](https://docs.sarvam.ai/api-reference/tests/runs/run-suite) for one committed version, frequency 1 and on_end_eval true. Require 202 and a run ID.
4. [GET /{suite}/runs/{run}](https://docs.sarvam.ai/api-reference/tests/runs/get) up to four times. The proposed 30, 60, 120 and 240 second offsets are simulated without sleeping. Require consistent progress and three completed executions.
5. [GET /{suite}/runs/{run}/test-cases/{case}](https://docs.sarvam.ai/api-reference/tests/runs/results) once per case. Cross-check IDs, unique interaction, frequency index, judge counts, rubric names, guardrail and ordered transcript.

The schema deliberately accepts a narrow documented subset. Unknown fields, extra turns, paraphrases, missing evidence and contradictory counts halt replay. The deterministic checker requires the exact scripted opening, question or refusal and, for A/B, a separate explicit simulated selection. It can reject otherwise reasonable conversations. Provider improvisation, greetings and schema variants require independent review and a separately approved revision. Judge outcomes are preserved separately from the scripted match. The fixture judge is invented, including its Pass/Fail labels. Linguistic review remains pending and semantics unverified.

A Tamil reminder and event are clarification subchoices of calendar_set. The Kannada alarm variant is new synthetic text with alarm_set and alarm_query options. The unsafe transfer case is synthetic. There are no model predictions, probabilities or verdicts for these inputs. A preference never authorizes action. No scientific or routing code is called.

### CP30 contract

Import VoiceClarificationView and Mode directly from conformaindic.integrations.voice_agents. Render available, mode, original_request, question, user_response, selection_origin, evaluation, evidence_ref and external_execution. Use plain escaped text. Show missing fields as unavailable. The view is immutable and external_execution is always false. The evidence reference is an offline content digest, not proof of origin.

| Mode | Selection origin | UI meaning |
|---|---|---|
| unavailable | none | No evidence |
| offline_fixture | simulated or none | Local scripted example |
| provider_hosted_simulation | simulated or none | Reserved for separately verified provider evidence |
| user_facing_interaction | human or none | Reserved for a separately authenticated human channel |

Only unavailable and offline_fixture are produced in this build. The presentation type alone cannot authenticate a human or provider. Never infer source from transcript roles. Never render a simulated selection as human consent. No frontend or registry wiring is included.

## Account-wide design and live holds

Pilot and exploratory runners accept checkout-relative lock defaults and configurable paths. CP29-A's packaged runner uses the same relative default. The CP29-B prototype accepts a pre-provisioned root for synthetic tests. **None of these arrangements establishes account-wide live exclusion across arbitrary checkouts.**

A separately approved host coordinator must provision a fixed absolute account root outside Git on a local filesystem. Pin its canonical path, owner, device and inode and the single account.lock identity in protected host configuration. Use a private 0700 directory and a regular 0600 single-link lock file. No per-checkout overrides, symlinks, alternate roots or replacement while in use. Route all four runners through one credential-owning coordinator. Prevent direct access to live credentials from checkout processes. Reject missing or inconsistent enrollment, paths, identities, permissions, locks, incomplete ledgers and unknown runner versions before dispatch. Hold an exclusive nonblocking flock over preflight, reservation, execution and reconciliation. Never unlink a busy or stale-looking lock.

The offline prototype checks ownership, permissions, path, file identity and contention, and tests two source copies in separate processes. It does not implement a host service or enforce a system-wide path. An exclusive SQLite session file blocks repeat submissions. Attempts are committed with full synchronization before mock dispatch. Uncertain attempts survive process death. An exhausted poll budget leaves an incomplete, potentially billable run. A later coordinator must carry this unresolved state across every runner until independently reconciled. No automatic reissue or cleanup.

Local locks cannot exclude other hosts, dashboard use or other account users. Require an independently confirmed external activity freeze, a shared budget check and approved cross-runner ledger checks. The current live entry point always rejects, even with a matching digest.

## Approval and limitations

The handover manifest uses synthetic identifiers and an unapproved digest. A future owner-reviewed manifest must bind real scope, configuration hash, committed version, exact cases, endpoints and coordination evidence. One suite, three conversations, at most ten HTTP attempts, no retries or telephone calls. The [pricing page](https://docs.sarvam.ai/voice-agents/pricing) lists ₹2 per simulated test run. Plan ₹6 before tax by counting three conversations, subject to a confirmed unit and ₹10 ceiling. Check billing, retention, permissions, existing suite conflicts and credit eligibility first. [Tests API restrictions](https://docs.sarvam.ai/api-reference/tests/overview)

Before any later public claim, retain redacted configuration provenance, approved manifest, source, run and case evidence, independent linguistic review, reproduction steps and known limitations. The [hackathon FAQ](https://www.sarvam.ai/year-end-hackathon/faq) does not establish recognition or credit eligibility for these simulations.

Suggested README wording for a separately approved update:

> ConformaIndic includes an offline Sarvam Voice Agents Tests API adapter with synthetic Tamil, Kannada and refusal cases. Provider-hosted evaluation and human voice interaction remain unverified. Clarification is advisory and external execution is disabled.
