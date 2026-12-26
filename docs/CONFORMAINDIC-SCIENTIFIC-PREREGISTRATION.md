# ConformaIndic scientific preregistration

**Status — proposed sample-size policy, pending owner confirmation.** S1 and S2 authorize the engine and Bonferroni design. No empirical results have been measured. The release has no approved plan digest. Test-only fixtures exercise both branches.

## Population and sampling

Use MASSIVE 1.1 with all 60 canonical intent labels, native en-US, kn-IN, ta-IN and hi-IN, and one fixed Prism model and prompt. The unit of pairing is the parallel ID. Freeze the source, normalized duplicate groups, gold labels, exclusions, sampled IDs, prompt, taxonomy, protocol, model and software versions before evaluation.

Use the target tier of 1,000 dev calibration and 1,000 held-out test observations per language. Split dev into 500 cal-A and 500 cal-B. Sample the same IDs for every locale. Use seeds 20261226, 20261227 and 20261228 for calibration, test and allocation. Stratify by intent and keep connected duplicate groups intact. Record the achieved allocations, missing strata and sampling weights. The released dev and test splits each represent 59 intents. Preserve all 60 output options and report absent strata.

The data owner must finalize Option 3 before approval. Form components across locales using NFKC, casefold, removal of Unicode punctuation and format characters, then whitespace collapse. Exclude whole components crossing dev and test from both pools. Keep the pilot train pool disjoint. Verify zero crossing components and parallel IDs across all partitions before freezing. The previously verified exclusion counts were 78 dev and 83 test IDs across 57 components. The active sampler still needs the approved exclusions and an intent-balanced allocation. Recompute hashes after changing ordering or allocation.

## Locked analyses

Cal-A selects the smallest threshold from .30 through .99 in .01 steps with at least 100 accepted and empirical error at most .04. Freeze it before cal-B. If there is no qualifying threshold, accept nothing. Cal-B independently counts accepted m and errors k. For m > 0 use the exact one-sided Clopper–Pearson upper bound BetaQuantile(1−δ, k+1, m−k), with endpoint 1 for k=m. Require U ≤ .05. No re-selection, threshold tuning or post-hoc family choice.

Method A uses raw top probability. Compare its coverage with the fixed .90 baseline on identical test rows. Require 10 × (accepted A − accepted baseline) ≥ n and an adjusted paired CI lower endpoint strictly above .05. Require the two-sided 95% Wilson upper endpoint on accepted test errors ≤ .075. Zero accepted fails. This held-out criterion is descriptive evidence. The calibration screen supplies the 5% risk statement.

Primary Mondrian APS uses the full calibration set at α=.10, ordered by descending probability then lexical label, inclusive cumulative scores and rank ceil((n+1) × .90). The smallest finite calibration size is 9. LAC and α=.05 sensitivity are secondary. For temperature-scaled conformal analysis fit temperature on cal-A and use cal-B for the quantile. Singleton error remains a separate empirical metric.

## Multiplicity and inference

The preregistered Indic family is Kannada, Tamil and Hindi. Use δ=.05/3 for each independent cal-B screen. Use two-sided paired percentile intervals with marginal confidence 1−.05/3 = 98.333…% and tails .05/6. Retain ordinary 95% intervals for description. Require the same two or more distinct Indic languages to pass every gate. English never contributes. A separate simultaneous four-language screening claim requires all four screens at δ=.0125.

Within a language, a composite success requires every conjunct. Under a composite null at least one component fails, so rejection of the conjunction requires a false rejection of a true component null. With valid component tests of size at most .05/3, the union bound over three languages controls the probability of any false composite rejection at .05. Separately, the union bound gives simultaneous nominal 95% coverage for the three adjusted recovery intervals if their marginal coverage holds. Neither argument needs independent locales. The 95% Wilson gate and point-improvement cutoff are additional criteria. The bootstrap is approximate. The two screening families and interval family do not automatically give a global 5% guarantee across all reported statements.

Use 10,000 paired resamples with seed 20261229 and canonical parallel-ID order. Resample whole duplicate groups if repeated, retaining all members and computing the ratio of summed differences to summed group sizes. Align locales by ID and use the same draws for cross-locale contrasts. Percentile intervals can be discrete, unstable near the boundary and sensitive to few influential clusters. Report cluster counts and sizes, accepted counts and both intervals.

## Feasibility and proposed minima

For zero errors the exact CP upper endpoint is 1−δ^(1/m). The first feasible m is ceil(log δ / log .95), giving 59 marginally, 80 for the Indic family and 86 for the four-language family. At zero held-out errors the Wilson endpoint is z²/(m+z²) with z=1.959964. The first feasible m is 48. These are mathematical floors.

For each m find the largest k with BinomialCDF(k; m, .05) ≤ δ. At true risk .02, evaluate BinomialCDF(k; m, .02). The first m with power ≥.80 is 234 at δ=.05, 353 at .05/3 and 363 at .0125. These require 70.6% and 72.6% acceptance from 500 cal-B rows for the two family designs. Power is stepwise. A 250-row cal-B cannot reach either proposed family count. For held-out true risk .05, the Wilson criterion passes with probability .5529 at m=500 and .8011 at m=750, using maximum errors 25 and 42 respectively.

**Proposal for owner review** — use 363 accepted cal-B observations for a shared policy covering both designs, or 353 for Indic-only analysis, and 750 accepted test observations per language. These are planning points for the specified alternatives, not universal guarantees of power. No minimum was approved by this document. Freeze the chosen counts in the plan before seeing results. A failed count means an unsupported claim. Do not expand the sample after observing outcomes.

## Conditions for approval and null results

Exact binomial screening assumes independent, identically distributed accepted errors under the frozen threshold. Exchangeability alone does not establish binomial independence. Intent stratification can alter the target mixture. Repeated utterances can create correlated errors. Group bootstrap addresses recovery dependence only. Before pinning the plan, document the estimand, sampling design, independence justification and any consequences for CP, Wilson and conformal validity. If these conditions remain unresolved, leave claims blocked and seek a separately approved analysis. Do not silently change the frozen criteria.

Report all four languages, thresholds, sample sizes, accepted and error counts, bounds, coverage differences, paired intervals, exclusions and reasons for failure. Report missing thresholds, insufficient evidence and null results explicitly. No empirical certification follows from simulation.
