# Third-Party Notices, Data Attribution & Licensing Constraints

## 1. Benchmark Dataset Reference — Amazon MASSIVE 1.1

ConformaIndic references **Amazon MASSIVE 1.1** (Multilingual Amazon SLURP for Slot Filling and Intent Detection) solely for research evaluation metadata, canonical 60-intent taxonomy definitions, and utterance-free split/ID manifests.

- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**) — https://creativecommons.org/licenses/by/4.0/
- **Canonical Dataset Sources:**
  - GitHub: https://github.com/alexa/massive
  - Hugging Face: https://huggingface.co/datasets/AmazonScience/massive
- **Citation:** FitzGerald, J., Hench, C., Peris, C., Mackie, S., Rottmann, K., Sanchez, A., Nash, A., Urbach, L., Kakarala, V., Singh, R., Ranganath, S., Crist, L., Britan, M., Leeuwis, W., Tur, G., & Natarajan, P. (2022). *MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51 Typologically-Diverse Languages*.
- **Upstream Dataset:** **SLURP** — Bastianelli, E., Vanzo, A., Swietojanski, P., & Rieser, V. (2020). *SLURP: A Spoken Language Understanding Resource Package*.
- **Distribution Notice:** Raw MASSIVE 1.1 archive files and raw utterances are **excluded** from this repository via `.gitignore` (`/data/`, `results/pilot_attempts.jsonl`). Only aggregate utterance-free metadata, ID lists, and canonical SHA-256 digests are included.

### CC BY 4.0 §3(a)(1)(B) Changes-Made & Non-Endorsement Notice

Derivative utterance-free artifacts committed under `results/` reflect the following modifications to Amazon MASSIVE 1.1:

- **Utterance removal:** All raw natural-language utterances (`utt`), annotations, slot spans, and user-facing text fields are stripped; only numeric IDs, locale codes, partition labels, canonical scenario/intent identifiers, aggregate counts, and SHA-256 hashes are retained.
- **Option 3 duplicate-leakage grouping & symmetric exclusion:** Across the 4 primary benchmark locales (`kn-IN`, `ta-IN`, `hi-IN`, `en-US`) under strict Unicode normalization (`NFKC`, casefold, removal of `P*`/`Cf`, collapsed whitespace), transitive union-find grouping identified **57 cross-boundary duplicate components** spanning `dev` and `test`. Those components were symmetrically excluded (**78 `dev` IDs** and **83 `test` IDs** excluded), leaving **1,955 remaining `dev` IDs** and **2,891 remaining `test` IDs** (`0` cross-boundary normalized overlap).
- **Pilot manifest derivation:** Derived a deterministic, utterance-free 6-item clean `train` pilot manifest (`results/pilot_train_manifest.json`) strictly disjoint from raw `dev` and `test`.
- **No endorsement:** Amazon, the MASSIVE authors, and the SLURP authors have **not** reviewed, sponsored, or endorsed ConformaIndic or any derivative metadata, methodology, or conclusions herein.

## 2. Open-Source Python Dependencies

This repository declares the following runtime and development dependencies in `requirements.txt` and `pyproject.toml`:

- `httpx` (`>=0.27.0`) — BSD-3-Clause
- `numpy` (`>=1.26.0`) — BSD-3-Clause
- `scipy` (`>=1.12.0`) — BSD-3-Clause
- `pandas` (`>=2.2.0`) — BSD-3-Clause
- `streamlit` (`>=1.58.0`) — Apache-2.0
- `altair` (`>=5.0.0`) — BSD-3-Clause
- `pytest` (`>=8.0.0`, dev/test) — MIT

*(No external web fonts or third-party CDN assets are loaded at runtime; fonts use a local-first system fallback stack.)*

## 3. Sarvam AI Platform, Media & Retention Notices

- **Bulbul v4 Flash Output Audio (`C-04`):** Generated audio from Sarvam Bulbul TTS is subject to open commercial-redistribution review. **Do NOT publish, commit, or externally redistribute Bulbul-generated audio.**
- **Document AI Retention:** Sarvam Document AI retains uploaded documents and jobs for **8 days**. Only self-authored, zero-PII synthetic fixtures (`results/fixtures/synthetic_doc_en_1page.pdf`, CC0-1.0) are permitted for smoke verification.
- **Speech Fixtures:** Owner/consenting-speaker speech recordings (`results/fixtures/owner_speech_*.wav`) are strictly excluded via `.gitignore` and never committed.

## 4. Release Gate: Sarvam AI Terms of Service & Hackathon IP (`C-06` / `OD-6`)

Public push, external deployment, and creation of a root `LICENSE` file are **explicitly gated** on owner verification of:

- **Sarvam AI Terms of Service & API EULA** (permitted uses, benchmarking/comparison restrictions, output sharing, and attribution obligations).
- **Bulbul v4 Flash non-redistribution rule (`C-04`):** generated audio remains unpublished and excluded from distribution until explicitly cleared.
- **Sarvam AI Year-End Hackathon 2026 IP & publication rules (`C-06` / `OD-6`):** confirming ownership, submission rights, and permission to publish benchmark metadata and an open-source demo.

A root `LICENSE` file has **not yet been added** pending explicit owner confirmation of these terms. Do not assume an open-source grant for original repository code until the owner commits an approved `LICENSE`.
