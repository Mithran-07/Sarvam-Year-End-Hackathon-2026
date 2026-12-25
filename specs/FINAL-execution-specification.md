# ConformaIndic — Final Execution Specification & Coding-Agent Handover

**Status:** Frozen P0 scope, pending Mithran's approval to implement and to run paid API calls. No implementation or paid calls have been made under this spec.
**Decision:** Recommendation B — continue with targeted modifications. CP0–CP7 accepted with limitations. D01–D15 preserved unchanged for CP8 comparison.
**Deadline:** 30 Dec 2026 00:00 IST. Internal submission target: 29 Dec 21:00 IST.
**Title:** *ConformaIndic — Language-Aware Selective Routing with Mondrian Conformal Prediction Sets for Sarvam System-1 Decisions*
**Subtitle:** *Recovering Indian-language automation coverage at controlled accepted-prediction error (English · Kannada · Tamil · Hindi)*
**Track:** Open Initiative. **Primary demo language:** Kannada.

## 1. Hypothesis and claim discipline

> Can language-aware statistical calibration, conformal prediction and selective decision routing improve Indian-language automation coverage while maintaining controlled accepted-prediction error, using Sarvam's System-1 decision models?

Binding framing: Prism is documented as **conservative** in Indian languages (38.4% vs 68.5% automation coverage at a 0.9 threshold; observed error below expected among accepted). Never frame Prism as dangerously overconfident. Three quantities must never be conflated:

| Quantity | Definition | Role |
|---|---|---|
| Automation coverage φ | Fraction auto-accepted | Maximise |
| Selective risk R | P(top-1 wrong \| accepted) | Control at target r* = 5% |
| Conformal set coverage | P(true label ∈ prediction set) | Supporting output, nominal 1−α, α = 0.10 primary |

Set coverage does not bound accepted-singleton error. Calibrated probabilities do not guarantee routing risk. "Conformal risk control" must not appear in title or claims.

## 2. Frozen P0 scope

1. Sarvam Prism only (`sarvam-prism`, `POST /v2/systemone`, 60-option `choice`).
2. MASSIVE 1.1 parallel intent evaluation: English, Kannada, Tamil, Hindi.
3. Fixed 0.90 global threshold baseline (+ pooled-threshold baseline).
4. A: language-specific selective thresholds, split-sample certified (§5).
5. B: per-language temperature scaling, probability-quality + routing ablation.
6. C: Mondrian conformal prediction sets (deterministic APS primary, LAC comparator).
7. Reliability dashboard: risk–coverage curves, per-language coverage/risk with CIs, reliability diagrams, set-size/coverage, telemetry.
8. Practical demo: multilingual customer-support intent routing — typed utterance (en/kn/ta/hi) → Prism probabilities → accept auto-route vs escalate with conformal shortlist; cached fallback so the demo never depends on live API. Demo utterances are qualitative only, never in headline metrics.

**Optional extensions (P1, only after P0 numbers are checked):** Clef dual-regime comparison; cascade simulation to `sarvam-105b` with separate end-to-end evaluation; JS-divergence drift simulation with false-alarm rates; code-mixed stress slice.
**Excluded:** CRC claims, fine-tuning, slot-filling, DeepSeek cascade, per-intent guarantees, Tanglish/Kannada-English support claims, synthetic data in results, live-deployment claims.

## 3. Data design (frozen before bulk scoring)

- **Source:** MASSIVE 1.1, CC BY 4.0, 60 intents; dev 2,033/lang, test 2,974/lang, train 11,514/lang. Record version, download date, licence attribution.
- **Target tier:** 1,000 calibration + 1,000 test per language = 8,000 Prism calls. **Minimum research tier:** 500 + 500 per language = 4,000 calls. Tier chosen by pilot throughput rule (§7), pre-committed, not negotiated mid-run.
- **Sampling:** stratified by intent; sample parallel item IDs once, apply identically to all four languages. Calibration IDs from dev split, test IDs from test split, ID-disjoint asserted in code. Pilot items from train split only, never reused in cal/test.
- **Seeds:** master seed `20261226`. Calibration sampling seed = master; test sampling = master+1; cal-A/cal-B split = master+2; bootstrap = master+3 (10,000 paired resamples); any randomised-APS sensitivity = master+4. Record all seeds and sampled ID lists in repo before bulk scoring.
- **Calibration split:** per language, calibration set split stratified 50/50 into **cal-A (select/fit)** and **cal-B (certify)**. At target tier: 500 + 500 per language. At minimum tier: 250 + 250 — certification will be weak; report as such.
- **Duplicates:** normalise/hash utterances, report duplicate counts per language/split; primary analysis keeps items as-is, dedup sensitivity analysis reported. Never silently drop.
- **Label audit:** inspect random 100 cal + 100 test English/Tamil items; report issue rate; do not relabel test. Hindi/Kannada audit limitation stated.
- **Cache:** append-only JSONL per call: item ID, language, split, gold intent, full 60-option probability vector, top label/probability, `usage.input_tokens`, latency, timestamp, request ID if returned, prompt/option-list hash, raw-response hash. Never re-call a cached ID. Malformed vectors (missing options, sum ≠ 1 ± 1e-3, NaN) quarantined, counted, disclosed.

## 4. Prompt contract (freeze after pilot, before bulk)

One `choice` question per utterance; state = utterance text; criteria = 60 intent IDs with short English glosses (same option text for all languages, so language is the only varying factor). Record prompt hash. Threshold on top-option probability only; never use the rescaled `confidence` field. Clip probabilities at 1e-12 for log/temperature computations; report clipping frequency.

## 5. Threshold selection, certification, and the 5% vs 7.5% distinction

### 5.1 Why naive selection is biased
Choosing τ to just meet a risk target on the same data used to estimate that risk, over many candidate τ, optimistically biases the estimate. An ordinary confidence interval computed after such selection is **not** a valid post-selection guarantee.

### 5.2 Frozen procedure (split-sample certification)
1. **Select on cal-A only.** Grid τ ∈ {0.30, 0.31, …, 0.99}. For each language, τ_g = smallest grid value with observed cal-A selective risk ≤ 4.0% **and** at least 100 accepted cal-A items. (4.0% selection target leaves headroom for certification at 5%.) If no grid value qualifies, record "no certifiable threshold at target" for that language — do not relax post hoc.
2. **Freeze τ_g.** No further tuning using cal-B or test.
3. **Certify on cal-B only.** With m accepted and k errors among cal-B at frozen τ_g, compute the one-sided Clopper–Pearson upper bound U(k, m; δ). Because τ_g was selected independently of cal-B, this single-threshold bound needs no grid-multiplicity correction. Per-language claims use δ = 0.05; any joint four-language claim uses Bonferroni δ = 0.0125 per language.
4. **Certified claim (only if U ≤ 5%):** "With 95% confidence over the calibration draw, true selective risk at τ_g is ≤ 5%, under within-language exchangeability between calibration and deployment items." If U > 5%, the threshold is reported as empirical/uncertified at 5% with its actual bound — never rounded into a guarantee.
5. **Temperature scaling (B):** fit T_g by NLL on cal-A; select its threshold on cal-A by the same rule; certify on cal-B identically. Fitting and certifying on disjoint data avoids reuse bias.
6. **Conformal (C):** Mondrian APS quantile per language from the full calibration set at pre-registered α = 0.10 (0.05 sensitivity). α is fixed in advance, so no selection bias; group-conditional set coverage holds under within-group exchangeability. Singleton-accept selective risk is measured empirically on test; it is not certified by conformal theory.
7. **Test evaluation:** frozen artefacts applied to test exactly once for headline numbers. Any test-informed adjustment converts test into calibration and must be disclosed.

### 5.3 5% target vs 7.5% acceptance criterion — never merge them
- **5%** is the design target for selective risk and the certification bound in §5.2.
- **7.5%** is a pre-registered *test-evidence acceptance criterion*: the Wilson 95% upper bound on observed test selective risk must be ≤ 7.5% for the headline claim to be accepted. It is weaker than 5% and exists because finite test samples cannot confirm a 5% bound tightly.
- Permitted wording if both hold: "Thresholds certified at ≤5% selective risk (95% confidence, calibration); on held-out test, observed selective risk was X% (95% CI […], upper bound ≤7.5%)."
- Forbidden wording: "guaranteed ≤5% error" based on test results, or any claim that the 7.5% criterion certifies 5%.

## 6. Metrics, tests, and failure criteria (pre-registered)

**Primary endpoint:** automation coverage at selective-risk target ≤5%, per language; headline comparison = coverage recovery vs fixed 0.90 baseline in Kannada/Tamil/Hindi.
**Claim bar:** ≥10 pp coverage recovery vs fixed 0.90 in ≥2 Indic languages, paired-bootstrap 95% CI lower bound >5 pp, and test selective-risk Wilson upper bound ≤7.5% in those languages.
**Secondary:** risk–coverage curves + AURC; coverage at risk targets 2/5/10% (calibration-chosen thresholds; test-oracle curve labelled diagnostic only); top-1 and macro accuracy; ECE (10 equal-mass bins), Brier, NLL before/after temperature scaling; T̂_g with bootstrap CI; conformal empirical coverage vs nominal, mean/median set size, singleton/empty rates; worst-language coverage; English-vs-Indic gaps before/after routing; cost per 1,000 items; latency p50/p95.
**Inference:** Wilson CIs for proportions; paired bootstrap by parallel item ID (10,000 resamples) for all cross-language/cross-architecture differences; headline claims limited to pre-registered comparisons, rest labelled exploratory.
**Monotonicity check (B vs A):** Spearman correlation of acceptance scores, discordant-pair fraction, ΔAURC equivalence margin ±0.005, Δcoverage-at-target margin ±2 pp. If B beats A beyond margins, audit leakage/bugs before claiming a re-ranking effect.
**Failure criteria:** no certifiable threshold in ≥2 Indic languages; coverage recovery <10 pp or CI lower bound ≤5 pp; test risk upper bound >7.5%; conformal set coverage materially below nominal (outside CI); "language-specific thresholds suffice / no material gap on MASSIVE" is an allowed honest outcome and must be reported as such.

## 7. Live API pilot protocol (requires Mithran's explicit approval; paid calls)

**Size:** ≤48 calls. Items: MASSIVE train split only. 5 utterances/language × 4 languages = 20 calls; repeatability: 2 utterances/language × 3 repeats = 24 calls (includes first calls where possible); 4 malformed/edge probes maximum. Record balance before/after.
**Checks and pass criteria:**
1. Authentication: key from environment variable only; no key in code/repo/chat. 403 ⇒ stop, fix, re-approve.
2. Kannada input: kn-IN utterances return sane top labels (above chance, plausible intents); same for ta/hi/en.
3. Probability integrity: 60 options present, values in [0,1], sum = 1 ± 1e-3, no NaN.
4. Option mapping: returned option IDs match sent IDs exactly; argmax consistent with probabilities; spot-check one shuffled-option call for mapping stability.
5. Repeatability: top label stable across repeats; report max |Δp_top|; if >0.02, freeze single-call procedure and widen margins.
6. Tokens: record `usage.input_tokens` per language; replace planning assumptions.
7. Credit debit: derive credits/call and credits/token from balance delta; project target/minimum tier cost; hard stop if projection exceeds approved envelope.
8. Rate limits/latency: measure per-call latency; test modest concurrency (start 4, step up only if clean); 429 handling = exponential backoff + jitter, resumable cache. Tier rule: largest tier completable by 27 Dec evening with ≥30% buffer; else minimum tier; else descope languages per §9.
9. Dataset compatibility: MASSIVE download verified (version, licence, splits, paired IDs align, cal/test disjoint) before bulk scoring.
**Pilot output:** one-page pilot report with measured tokens, debit, latency, repeatability, tier decision. Bulk scoring starts only after Mithran approves pilot results.

## 8. Architecture and implementation handover

```
MASSIVE dev IDs ──► Prism collection (resumable, cached JSONL) ──► cal-A: fit T_g, select τ_g
                                                                └► cal-B: certify τ_g (Clopper–Pearson)
                                                                └► full cal: Mondrian APS quantiles q̂_g
Frozen artefacts JSON: {T_g, τ_g, certification bounds, q̂_g, prompt hash, seeds, dataset version}
Utterance + language ──► Prism p ──► accept iff p_top ≥ τ_g ──► auto-route intent + telemetry
                                 └─► else escalate with APS shortlist ──► human queue (P0) / 105B simulation (P1)
Test IDs ──► one frozen evaluation pass ──► dashboard + README numbers
```

**Stack:** Python 3.11+, raw HTTP (`httpx`) preferred over SDK-version risk, `numpy`/`scipy` (Clopper–Pearson via beta quantiles), `pandas`, `matplotlib`, JSONL cache, `pytest` for statistical core (quantile convention, certification, APS construction, parser). Static HTML or Streamlit dashboard only after P0 numbers exist. No database, no cloud deploy, no frontend framework.
**Repo hygiene from first commit:** `.env` + `.gitignore`, secret scan before freeze, MASSIVE CC BY 4.0 attribution, pre-registration file (this spec) committed before bulk scoring, deviation log.
**Error handling:** 429/502/503 backoff+resume; 402 stop and report, never retry; 400/403/404/422 fail fast; malformed vector ⇒ quarantine/escalate; demo API failure ⇒ cached replay.

## 9. Remaining-time schedule and descope checkpoints

| When | Work | Gate / descope |
|---|---|---|
| 25 Dec night (≤1 h) | Repo, README skeleton, first commit, leaderboard update, Day-1 post (approval-gated) | No repo tonight ⇒ leaderboard streak lost; still proceed |
| 26 Dec morning | Pilot (§7) after approval; freeze prompt/seeds/IDs; tier lock | Pilot fail ⇒ fix auth/prompt by midday or return to Mithran; Kannada collapse ⇒ Tamil/Hindi primary decision |
| 26 Dec afternoon–evening | Bulk Prism collection (resumable); statistical core + tests on synthetic data while collecting | Throughput shortfall ⇒ minimum tier (500+500); never below 500 cal/language |
| 27 Dec | Fit/certify A/B, conformal C, test evaluation once, headline numbers + CIs, dashboard skeleton, Sunday tracker review | A-vs-C not done by 18:00 ⇒ ship A/B + dashboard, C as analysis only |
| 28 Dec (college) | Harden demo, product-feedback form, README claims audit, Discord submission-format check | Cut P1 extensions in order: code-mix → drift → cascade → Clef |
| 29 Dec (college) | Demo video, final submission by 21:00 IST, buffer | No new scoring except demo calls; submit with what is verified |

Tracker protection: explicit daily trade-off recorded; hackathon does not silently cancel the 90-day plan. Sleep stop 22:00 nightly.

## 10. Reconciliation notes (D10/D11/D12/D14)

- D12's 300+300/language is superseded by the frozen 1,000+1,000 target / 500+500 minimum.
- D11's Wilson-upper-bound threshold rule is replaced by split-sample Clopper–Pearson certification (§5.2) to resolve selection bias cleanly; Wilson remains for descriptive test CIs.
- APS is primary conformal score (D10), LAC comparator (D11 had LAC primary; APS sets are the better demo/uncertainty output, both reported).
- D14 was written before D05–D12 landed; its Recommendation B stands, conditional flags reconciled here and in CP3–CP7 checkpoint.
- Credit conversion (1 credit = ₹1, Wave 1) still to be confirmed by pilot debit; projections must use measured debit, not assumption.

## 11. Outstanding decisions for Mithran

1. Approve pilot paid calls (≤48 calls) and credit envelope cap.
2. Confirm API key created and public repo status; approve Day-1 commit/post/update.
3. Approve title, r* = 5%, α = 0.10, certification procedure §5.
4. Approve tier-fallback authority (target → minimum → language descope) per §7/§9.
5. Confirm tracker-time exchange for 26–29 Dec.
6. Approve customer-support demo framing.
