# Spec Amendment — Statistical Resolutions & Deployment Strategy

**Date:** 25 Dec 2026 night IST · **Status:** Approved direction (Recommendation B); pilot approved ≤48 calls, ≤5 hackathon credits, no purchases/top-ups/bulk scoring.
**Parent spec:** `FINAL-execution-specification.md` (unchanged; this amendment resolves four concerns and prevails where they conflict).

## 1. Temperature scaling + conformal prediction: independence

- **Primary C** uses **raw** Prism probabilities; Mondrian APS quantile from full calibration set at pre-registered α = 0.10. No temperature involved, no independence issue.
- **Secondary C-TS** (temperature-scaled conformal) is permitted only with disjoint data: temperature T_g fitted on **cal-A**, conformal quantile computed on **cal-B** (independent of T_g), evaluated on test. Fitting temperature and computing conformal quantiles on the same items would break the exchangeability argument for the scaled scores and is prohibited.
- Report C and C-TS separately; never pool. C-TS calibration n is half of C's, so wider quantile variability is expected and must be stated.

## 2. Multiple-method certification

- **Method A (per-language thresholds) is pre-designated the primary deployed method** before any certification outcome is seen. B and C are comparators; their results do not select the deployed method.
- If the deployed method were instead chosen **because** it certified best, certification must pay for that selection: Bonferroni-split δ across candidate methods (δ/3 for A/B/C) and across languages for joint claims (δ/(3×4)). Post-hoc selection with uncorrected δ is prohibited.
- Any deviation (switching primary method after seeing outcomes) requires the corrected bounds, explicit disclosure in README, and Mithran's approval.

## 3. Clopper–Pearson selective-risk certification: precise assumptions

For language g, frozen threshold τ_g (selected on cal-A, independent of cal-B), define selective risk R_g = P(top-1 prediction wrong | p_top ≥ τ_g) under the deployment distribution for language g.

Certification on cal-B: m = number accepted, k = errors among accepted. The Clopper–Pearson upper bound U(k, m; δ) satisfies P(R_g ≤ U) ≥ 1 − δ **provided**:

1. Cal-B items are i.i.d. draws from the same distribution as deployment items within language g (same language/script/domain mix). Mere exchangeability of a finite pool is not sufficient for the binomial model; i.i.d. sampling is the stated assumption.
2. Conditional on acceptance, error indicators are i.i.d. Bernoulli(R_g). The bound is conditional on the observed accepted count m > 0; m itself is random and not modelled.
3. τ_g, the model (`sarvam-prism`), prompt, and option list are frozen and independent of cal-B.
4. Gold labels are treated as correct; label noise inflates/deflates R_g accordingly and is audited separately.
5. No distribution shift between cal-B and deployment. Code-mixing increase, domain change, or model-version change voids the certificate; drift monitoring can flag this but cannot restore the bound without fresh labelled calibration data.

Wording: "certified at ≤5% selective risk with 95% confidence under i.i.d. within-language sampling" — never an unconditional guarantee.

## 4. Public live-demo deployment (separate from local dashboard)

Two tiers, independently useful:

- **Tier 1 — static public dashboard (default):** precomputed results + cached demo examples as a static site (GitHub Pages or Vercel static). No API key anywhere, no live calls, renders during judging even if Sarvam API is down. This satisfies the live-link leaderboard item.
- **Tier 2 — live typed-utterance demo (optional, needs separate publish approval):** static frontend → small serverless proxy (Vercel Function / Cloudflare Worker) holding the Sarvam key **server-side only** in platform secrets; proxy enforces input length cap, per-IP rate limit, timeout, and returns accept/escalate + conformal shortlist using frozen artefacts; on any API failure it falls back to a cached example with a visible "cached" label. Key must never appear in client code, repo, or logs. Credit exposure capped by rate limit + a hard daily call ceiling in the proxy.
- Local dashboard execution remains the analysis environment; deployment is a publishing step requiring Mithran's separate approval. Demo video shows Tier 1 fully and Tier 2 if approved, so judging never depends on live infrastructure.

## 5. Pilot authorisation record

Approved by Mithran 25 Dec 2026 night: initial engineering environment preparation + controlled live API pilot, max 48 calls, max 5 existing hackathon credits, no purchases/top-ups/bulk scoring, no key exposure, immediate stop on authentication / probability-integrity / dataset-compatibility / credit-accounting failure. Bulk scoring requires a separate approval after measured pilot results.
