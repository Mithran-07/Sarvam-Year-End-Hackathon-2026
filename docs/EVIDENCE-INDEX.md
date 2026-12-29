# Viveka AI — Evidence Index & Hackathon Evaluation Matrix

## 1. Major Technical Claim → Source Evidence Inventory

| Technical Claim | Primary Source / Code | Report / Artifact | Status |
| --- | --- | --- | --- |
| Dual-mode React 19 + Vite + Python architecture | `frontend/src/App.tsx`, `src/conformaindic/{web_adapter,live_server,viveka_v2_api,viveka_live}.py`, `render.yaml`, `frontend/vercel.json` | [`ARCHITECTURE.md`](ARCHITECTURE.md) | Verified (Vercel + Render Free + Upstash Redis) |
| Original Viveka AI geometric V-prism logo | `frontend/public/assets/icons/viveka-v-symbol{,-footer}.svg` | `assets/release/viveka-hero-banner.svg` | Exact original vector paths |
| Raw `p_top` separated from rescaled `confidence` | `src/conformaindic/validation.py`, `src/conformaindic/prism_client.py` | [`PRISM_API_EVIDENCE.md`](PRISM_API_EVIDENCE.md) | Verified + unit tested |
| Pure non-override `decide()` & blocked external actions | `src/conformaindic/governance/{contracts,decision,integrity}.py` | `tests/test_governance_a1_a2.py`, `test_cp41_release_readiness.py` | Verified from source |
| Pre-body auth, brute-force throttle, Upstash Redis Lua + `fcntl.flock` ledger | `src/conformaindic/live_server.py`, `src/conformaindic/viveka_live.py` | [`v2/CP41-RELEASE-READINESS-AND-APPROVAL-PACKAGE.md`](v2/CP41-RELEASE-READINESS-AND-APPROVAL-PACKAGE.md), `tests/test_cp47r_real_redis7.py` | Verified (incl. real Redis 7 Lua checks) |
| CP40-L live verification (`8/8 HTTP 200`) | `docs/v2/cp40-live-evidence/cp40l_sanitized_evidence.json` | [`v2/CP40-L-LIVE-VERIFICATION-REPORT.md`](v2/CP40-L-LIVE-VERIFICATION-REPORT.md) | Historical live evidence |
| CP41-P 5-product live acceptance (`11/11 ops HTTP 200`) | `docs/v2/cp41p-live-evidence/cp41p_sanitized_evidence.json` | `docs/v2/cp41p-live-evidence/wf{A,B,C1,C2}_*.png` | Historical live evidence |
| 7-product individual historical smoke (`11/11` Prism locales) | `src/conformaindic/integrations/registry.py` | [`../PRODUCT-EVIDENCE.md`](../PRODUCT-EVIDENCE.md) | Historical exploratory smoke |
| Content Studio `15s` REST job (`publication = blocked`) | `src/conformaindic/integrations/content_studio*.py`, `live_dubbing_15s.py` | [`CP35-CONTENT-STUDIO-CLOSURE.md`](CP35-CONTENT-STUDIO-CLOSURE.md) | Historical isolated run (auto check failed) |
| Voice Agents offline bridge & Indus `v2` `2/3` sim | `src/conformaindic/integrations/voice_agent_bridge.py` | [`CP33-L-B-VOICE-AGENT-EVALUATION.md`](CP33-L-B-VOICE-AGENT-EVALUATION.md) | Offline bridge + manual sim |
| Frozen P0 constants & `APPROVED_PLAN_SHA256 = None` | `src/conformaindic/science/{p0_protocol,p0_evidence}.py` | [`v2/V2-SCIENTIFIC-INTEGRITY-REPORT.md`](v2/V2-SCIENTIFIC-INTEGRITY-REPORT.md) | Verified from source |
| CP42 QA defect closure (D01–D09) | `frontend/src/lib/{i18n,scientificHelpers}.ts`, `StoriesScreen.tsx`, `LabScreen.tsx` | [`v2/CP42-DEFECT-CLOSURE-REPORT.md`](v2/CP42-DEFECT-CLOSURE-REPORT.md) | `14/14` Chrome CDP journeys |
| Verified academic DOIs (no runtime fetches) | `frontend/src/screens/ResearchScreen.tsx` | [`RESEARCH-METHODOLOGY.md`](RESEARCH-METHODOLOGY.md) | 5 primary DOIs linked |
| Licensing & MASSIVE 1.1 CC BY 4.0 attribution | `THIRD_PARTY_NOTICES.md` | `results/massive_1_1_audit.json` | Root `LICENSE` withheld (`OD-6`) |

## 2. Official Hackathon Evaluation Criteria — Judge Evidence Matrix

*(No scores or rankings promised; links connect each criterion directly to verifiable evidence.)*

| Criterion | Primary Evidence in Repository | Key Proof Points |
| --- | --- | --- |
| **Working Functionality** | [`TESTING-AND-VERIFICATION.md`](TESTING-AND-VERIFICATION.md), `frontend/`, `src/conformaindic/` | `1,209` Python tests + `7` skipped (CP41 base), `11/11` frontend unit tests, `14/14` headless Chrome journeys, `UNAVAILABLE` fail-closed handling on unmatched offline inputs. |
| **Sarvam Integration Depth** | [`SARVAM-INTEGRATIONS.md`](SARVAM-INTEGRATIONS.md), `src/conformaindic/integrations/` | **5** V2 live-wired products (`sarvam-prism`, `sarvam-105b`, `saaras:v4`, `bulbul:v4-flash`, `sarvam-vision-v1`) verified in CP40-L/CP41-P + offline adapters for `mayura:v1` & `dictate-v1-2026-11-05` + honest reporting of Content Studio & Voice Agents limitations. |
| **Usefulness** | [`DEMO-GUIDE.md`](DEMO-GUIDE.md), `/playground`, `/voice`, `/stories/transfer` | Solves concrete multilingual ambiguity, prompt-injection, and ASR-confirmation risks across Indian languages without automating risky guesses. |
| **Originality** | [`RESEARCH-METHODOLOGY.md`](RESEARCH-METHODOLOGY.md), `src/conformaindic/science/`, `governance/` | Strict separation of coverage ($\phi$), Clopper–Pearson selective risk ($R$), and Mondrian conformal set coverage ($1-\alpha$), paired with non-override governance and honest uncertified defaults. |
| **Product Polish** | `assets/release/*.{svg,webp}`, `frontend/src/styles/` | Original emerald V-prism visual identity, light/dark modes, bundled OFL Indic fonts, immersive story & tour players, 4-language UI copy (draft Indic pending native review). |
| **Reproducibility** | [`QUICKSTART.md`](QUICKSTART.md), `.env.example`, `requirements.txt`, `frontend/package-lock.json` | Single-command offline boot with zero API keys, deterministic fixtures, mocked HTTP test suite. |
| Public offline preview & demo film entry points | [`viveka-ai-lyart.vercel.app`](https://viveka-ai-lyart.vercel.app), [`/playground`](https://viveka-ai-lyart.vercel.app/playground), [`Google Drive film (03:00)`](https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing) | [`DEMO-GUIDE.md`](DEMO-GUIDE.md) | Published (Mode B live separately gated) |
| **Technical Credibility** | [`SECURITY.md`](SECURITY.md), [`LIMITATIONS.md`](LIMITATIONS.md), `specs/` | Upstash Redis Lua + `fcntl.flock` ledger, pre-body auth, worker-digest preservation, explicit disclosure of failed checks & pending certification. |
