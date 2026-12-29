# V2-02 — Architecture & Backend Contract Audit

## 1. Preserved Non-Negotiable Backend

No scientific algorithm, frozen protocol, dataset partition, worker digest, authorization pin, spending guard, or existing `/api/*` endpoint was altered. The new V2 layer is mounted cleanly alongside existing routes:

```text
Viveka AI V2 React/Vite/TS Frontend
   → src/lib/api.ts (typed fetch client, 15s timeout, zero secrets)
   → src/conformaindic/web_adapter.py (CSP, offline-only, SARVAM_API_KEY stripped)
   → src/conformaindic/viveka_v2_api.py (/api/v2/* thin typed adapter)
   → Existing scientific backend (app_service, calibration, conformal, p0_protocol, p0_evidence, registry, languages)
```

## 2. Capability Classification Matrix (A–E)

| Feature | Class | Actual Backend Contract / Reason |
| --- | --- | --- |
| Health & readiness | **A** | `GET /api/health`, `GET /api/readiness`, `GET /api/v2/capabilities` |
| Fixture-based intent prediction & decision policy | **B** | `app_service.run_workbench()` wrapped by `POST /api/v2/playground/analyze` (returns `UNAVAILABLE` for unmatched custom text) |
| Temperature scaling | **B** | `science.calibration.scale_probabilities_temperature()` wrapped by `POST /api/v2/lab/temperature` |
| Conformal prediction set & quantile (APS) | **B** | `science.conformal.{finite_sample_conformal_quantile, nonconformity_scores, min_calibration_samples}` wrapped by `POST /api/v2/lab/conformal` |
| Threshold histogram, Risk–Coverage, Flagship ₹10,000 story | **C** | Deterministic Python synthetic simulations explicitly tagged `SYNTHETIC_DEMONSTRATION` (`risk: null` when `accepted == 0`) |
| Independent policy comparison | **B/C** | Evaluates Fixed Threshold, Language-Aware Selective Prediction, and Mondrian APS independently on identical input |
| Research protocol & product registry | **A/B** | Live constants from `p0_protocol.py`, `p0_evidence.py`, `integrations/registry.py` via `GET /api/v2/research/evidence` |
| Live Sarvam Prism / Saaras / Bulbul / Voice Agents / Content Studio | **D** | Requires external API key, owner approval pin, and authorization — disabled in offline public mode |
| Empirical held-out 90% coverage metrics & native-speaker review | **E** | Not yet executed / pending evaluation (`APPROVED_PLAN_SHA256 = None`) |

## 3. Provenance & Failure-Mode Guarantees

- Every `/api/v2/*` response carries explicit `provenance` (`SYNTHETIC_DEMONSTRATION`, `OFFLINE_FIXTURE_NOT_LIVE_API`, `THEORETICAL_EXPLANATION`, `PENDING_EVALUATION`, `UNAVAILABLE`).
- Live failures never silently substitute synthetic results; unmatched custom prompts return `status: "UNAVAILABLE"`, `raw_top_probability: null`, `candidates: []`, `policies: []`.
- Missing values render `"Unavailable"` in the UI — never `0`.
- Zero accepted predictions in selective risk / risk–coverage return JSON `null` — never `0.0`.
