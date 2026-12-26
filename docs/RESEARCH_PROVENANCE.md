# ConformaIndic — Research Provenance & Primary Sources

**Recorded:** 2026-12-26 (IST)

## 1. Inspected In-Repository Artifacts

| Path | Role | Status |
|---|---|---|
| `21 — Approval Record (2026-12-26)` (conversation amendment) | Binding owner approval overriding conflicting Day 2 master prompt items | Active precedence; not stored in `specs/` |
| [`specs/FINAL-execution-specification.md`](../specs/FINAL-execution-specification.md) | Frozen P0 execution specification | Read, preserved byte-for-byte |
| [`specs/SPEC-AMENDMENT-statistical-and-deployment.md`](../specs/SPEC-AMENDMENT-statistical-and-deployment.md) | Statistical & deployment amendment (prevails where conflicting) | Read, preserved byte-for-byte |
| [`specs/CODING-AGENT-HANDOVER-pilot.md`](../specs/CODING-AGENT-HANDOVER-pilot.md) | Pilot execution handover & hard caps | Read, preserved byte-for-byte |
| [`docs/PRISM_API_EVIDENCE.md`](PRISM_API_EVIDENCE.md) | Day 1 verified Prism wire contract & single-call live evidence | Read, preserved |
| `results/live_day1_smoke.json` / `results/live_day1_raw_sanitized.json` | Gitignored sanitized Day 1 live `kn-IN` Prism record | Read (contains no secrets) |
| `src/pilot.py`, `src/conformaindic/*.py`, `tests/*.py` | Day 1 codebase & 47 passing tests | Read, preserved |

## 2. External Research Packages Referenced (Not Bundled In-Repo)

The Day 2 execution specification references the following prior research artifacts:
- **Scientific research package** (D01–D15 / CP0–CP7 history)
- **Research 4 audit package**
- **Research 4 acceptance-test matrix** & negative-test catalogue

**Transparency note:** These external document bundles are **not present in this repository** (`git log` begins at Day 1 commit `5644be5`). In accordance with the owner's **zero direct source-code reuse** decision, Day 2 implements all owner-approved mechanisms (**A1**, **Minimal A2**, and a comprehensive negative-test suite) cleanly from first principles strictly following the approved Day 2 specification and the frozen in-repo specs. No prior project source code was copied or imported.

## 3. Primary-Source Documentation Verified on 2026-12-26

### Sarvam AI Official API Docs & Live Public Catalog (Unauthenticated)
- `GET https://api.sarvam.ai/v2/models` (HTTP 200, 14 live Token Factory models inspected verbatim — `sarvam-prism`, `sarvam-105b`, `sarvam-105b-conversations`, `clef`, `glm5.3-flash`, `glm5.3`, `gemma4`, `deepseekv4.1-flash-*`, `deepseekv4-pro`, `kimi-k3.1-pro`, `qwen38-27b`, `embeddinggemma-2`)
- `https://docs.sarvam.ai/api/developer-tools/build-with-ai.md` (auth header rules, `401` vs `403` error codes, `od-IN` vs `or-IN` Odia split, deprecated model warnings)
- `https://docs.sarvam.ai/api/getting-started/models.md` (current model IDs: `saaras:v4`, `bulbul:v4-flash`, `bulbul:v3`, `mayura:v1`, `sarvam-translate:v1`, `sarvam-vision-v1`, `sarvam-105b`, `sarvam-prism`, `clef`)
- `https://docs.sarvam.ai/api/getting-started/pricing.md` (official INR rates excl. GST)
- `https://docs.sarvam.ai/api-reference/decisions/systemone.md` (Decisions API — verified Day 1 & Day 2)
- `https://docs.sarvam.ai/api/token-factory/models/clef.md` (Clef 27B multimodal decision model)
- `https://docs.sarvam.ai/api-reference/chat/chat-completions-v2.md` (Chat Completions `/v2/chat/completions`)
- `https://docs.sarvam.ai/api-reference/speech-to-text/transcribe.md` (Saaras REST `POST /speech-to-text`)
- `https://docs.sarvam.ai/api-reference/text-to-speech/convert.md` (Bulbul `POST /text-to-speech`)
- `https://docs.sarvam.ai/api-reference/text/translate-text.md` (Translate `POST /translate`)
- `https://docs.sarvam.ai/api-reference/doc-ai/job/parse.md`, `status.md`, `results.md` (Document AI Parse async job API)
- `https://docs.sarvam.ai/api/api-guides-tutorials/models/sarvam-vision.md` (Sarvam Vision language coverage)

### Amazon MASSIVE 1.1 Official Sources
- `https://raw.githubusercontent.com/alexa/massive/main/README.md` (HTTP 200; version 1.1 release note, JSONL schema, attribution)
- `https://huggingface.co/datasets/AmazonScience/massive/raw/main/massive.py` (HTTP 200; exact 52 locale codes, 18 scenarios, 60 intent IDs, CC BY 4.0 license text)
- `HEAD https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz` (HTTP 200, `40,251,390` bytes, `application/x-gzip`)

*Note on credit balance:* No public programmatic balance endpoint exists in `docs.sarvam.ai/api-reference/llms.txt`; balance remains dashboard-only.

## 4. Zero-Reuse & Integrity Attestation
- Every module added on Day 2 under `src/conformaindic/` and `tests/` was authored cleanly for ConformaIndic.
- Unsigned SHA-256 hashes used in Minimal A2 detect accidental or uncoordinated modification of canonical artifacts; they do **not** establish cryptographic identity, signatures, or tamper resistance against an adversary who can recompute both artifact and manifest hashes.
