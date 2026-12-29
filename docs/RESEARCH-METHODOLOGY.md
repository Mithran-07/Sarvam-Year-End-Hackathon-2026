# Viveka AI — Research Methodology & Scientific Foundation

> **Mandatory Disclosure:** All live predictions remain **uncertified** (`APPROVED_PLAN_SHA256 = None`, `0/11` certified languages). Live calibration is **unavailable**. Empirical held-out validation remains **pending**. Interactive **Stories** and **Reliability Lab** visualizations use **synthetic illustrations** — never empirical Sarvam benchmark measurements.

<p align="center">
  <img src="../assets/release/viveka-science-pipeline.svg" alt="Three distinct statistical quantities in Viveka AI" width="100%" />
</p>

## 1. Predictive Uncertainty Signals

For a validated softmax probability vector $p = (p_1, \dots, p_K)$ over $K$ options (18 scenarios or 60 intents):

- **Top-1 raw probability:** $p_{\text{top}} = \max_i p_i$ (always kept separate from Prism's rescaled `confidence` $= (p_{\text{top}} - 1/K)/(1 - 1/K)$).
- **Top-2 margin:** $m = p_{(1)} - p_{(2)}$, highlighting narrow competing intents.
- **Shannon predictive entropy (implemented in `baseline.py`):**

  $$H(p) = -\sum_{i:\,p_i > 0} p_i \ln p_i, \qquad H_{\text{norm}}(p) = \frac{H(p)}{\ln K} \in [0, 1]$$

## 2. Three Non-Interchangeable Reliability Quantities

| Quantity | Formula | Implemented Role |
| --- | --- | --- |
| **Automation Coverage ($\phi$)** | $\text{accepted} / N$ | Fraction auto-accepted at a cutoff $\tau$; maximize only under controlled risk. |
| **Selective Risk ($R$)** | $P(\text{top-1 wrong} \mid \text{accepted})$ | Target $r^* = 5\%$ screened on disjoint `cal-B` using one-sided exact **Clopper–Pearson** bounds ($\delta = 0.05$ per language; Bonferroni for joint claims). **If `accepted == 0`, returns `null` / `"Unavailable"`.** |
| **Conformal Set Coverage ($1-\alpha$)** | $P(y \in C(x))$ | Supporting prediction-set guarantee under within-group exchangeability ($\alpha = 0.10$ primary). **Does NOT bound singleton top-1 error.** |

## 3. Temperature Scaling (`science/calibration.py`)

For positive scalar temperature $T > 0$ applied in log-probability space:

$$q_i(T) = \frac{\exp\!\left(\frac{1}{T}\ln p_i\right)}{\sum_{j=1}^K \exp\!\left(\frac{1}{T}\ln p_j\right)} \propto p_i^{1/T}$$

- **$T < 1$** sharpens the distribution (increases $p_{\text{top}}$).
- **$T = 1$** leaves $p$ unchanged.
- **$T > 1$** softens the distribution (reduces $p_{\text{top}}$).
- Because $x \mapsto \frac{1}{T}\ln x$ is strictly increasing, scalar temperature scaling **cannot re-rank intents or improve top-1 accuracy**. Probabilities are explicitly **not** treated as raw pre-softmax logits.

## 4. Conformal Prediction Sets (`science/conformal.py`)

- **Primary score — Adaptive Prediction Sets (APS):** Orders classes by descending probability $p_{(1)} \ge p_{(2)} \ge \dots$ and takes cumulative probability mass up to the quantile $\hat{q}_g$ calibrated separately per language group $g$ (Mondrian conformal prediction — **no global pooling**).
- **Comparator score — Least Ambiguous Set-Valued Classifier (LAC):** Nonconformity score $s(x, y) = 1 - p_y(x)$.
- **Finite-sample quantile convention:** $k = \lceil (n + 1)(1 - \alpha) \rceil$; if $k > n$, $\hat{q} = +\infty$ (returns the full set).
- **Current status:** Demonstrations in `/lab` and `/showcase` are **illustrative only** and do not establish measured coverage guarantees.

## 5. Frozen P0 Protocol Constants (`science/p0_protocol.py`, `p0_evidence.py`)

- **Approved plan digest:** `APPROVED_PLAN_SHA256 = None` *(unapproved — zero held-out scoring executed)*
- **Primary languages (4, MASSIVE 1.1):** `en-US`, `kn-IN`, `ta-IN`, `hi-IN`
- **Target partition tier:** `cal_a = 500`, `cal_b = 500`, `test = 1000` (disjoint; duplicate-component grouped)
- **Risk target / held-out screen:** `r* = 0.05` (Clopper–Pearson on `cal-B`); `0.075` Wilson 95% upper bound check on held-out test
- **Conformal nominal $\alpha$:** `0.10` (`0.05` sensitivity)
- **Pilot ceiling:** `HARD_MAX_CALLS = 48`

## 6. Human Clarification & Non-Override Governance

Human confirmation records user preference **separately** from the model prediction and statistical verdict. It **never** certifies prediction correctness, never converts `REVIEW` into `ACCEPT`, and never authorizes external action (`can_execute_external_action = False`).

## 7. Verified Primary-Source References

These exact DOIs are linked passively in `ResearchScreen.tsx` (zero runtime network fetches):

1. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). *On Calibration of Modern Neural Networks.* — [`10.48550/arXiv.1706.04599`](https://doi.org/10.48550/arXiv.1706.04599)
2. Vovk, V., Gammerman, A., & Shafer, G. (2005). *Algorithmic Learning in a Random World.* — [`10.1007/b106715`](https://doi.org/10.1007/b106715)
3. Romano, Y., Sesia, M., & Candès, E. J. (2020). *Classification with Valid and Adaptive Coverage.* — [`10.48550/arXiv.2006.02544`](https://doi.org/10.48550/arXiv.2006.02544)
4. Angelopoulos, A. N., & Bates, S. (2021). *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification.* — [`10.1561/2200000101`](https://doi.org/10.1561/2200000101)
5. Geifman, Y., & El-Yaniv, R. (2017). *Selective Classification for Deep Neural Networks.* — [`10.48550/arXiv.1705.08500`](https://doi.org/10.48550/arXiv.1705.08500)
6. FitzGerald, J. et al. (2022). *MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51 Typologically-Diverse Languages.* (CC BY 4.0) — [github.com/alexa/massive](https://github.com/alexa/massive)
