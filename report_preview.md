---
title: "Monte Carlo-Based Financial Risk Modeling"
subtitle: "Daily industry portfolio stress testing, extreme loss estimation and crisis recovery"
author: "Mahdi Haddad"
lang: en
geometry: margin=0.82in
fontsize: 10pt
colorlinks: true
numbersections: true
header-includes:
  - \usepackage{booktabs}
  - \usepackage{tocloft}
  - \setlength{\cftsecnumwidth}{2.2em}
  - \usepackage{longtable}
  - \usepackage{float}
  - \usepackage{fvextra}
  - \fvset{breaklines=true,breakanywhere=true}
  - \floatplacement{figure}{H}
  - \usepackage{fancyhdr}
  - \pagestyle{fancy}
  - \fancyhf{}
  - \fancyhead[L]{\small MONTE CARLO RISK ENGINE | PORTFOLIO}
  - \fancyfoot[C]{\thepage}
---

\newpage

**Portfolio edition | Mahdi Haddad.** This edition presents a collaborative research project. The results in this report were executed in Python; the accompanying R implementation is supplied but has not been runtime-tested.


# Executive summary

This study examines how market stress and distributional assumptions change extreme daily financial losses. We construct a hypothetical USD 1 million portfolio with equal allocations to 12 US industry portfolios, using the Kenneth R. French Data Library's September 2026 CRSP vintage. We audit 26,338 source observations (1 July 1926--30 September 2026), retain the modern period of 9,254 trading days (2 January 1990--30 September 2026), and conduct rolling one-day-ahead forecasts for 8,254 days. Each of five market scenarios is simulated with 200,000 Gaussian and covariance-matched Student t draws (two million core draws). The primary estimand is one-day 99% Expected Shortfall (ES). Additional experiments quantify simulation and calibration uncertainty, rare-event efficiency, forecast validity, risk attribution, and hypothetical recovery.


**Executed findings.** Baseline 99% ES is USD 19.75k under Gaussian and USD 25.77k under Student t assumptions. The corresponding GFC and COVID Student t estimates are USD 47.24k and 55.84k; severe hypothetical ES is USD 77.43k. All five tested forecast models fail 99% unconditional coverage at the 5% level. EWMA t improves the forecast hit rate and quantile score relative to static Gaussian, but remains undercalibrated. A robust risk system must therefore communicate model limitations rather than select a model merely because it has heavier tails.

The decision implications are to report ranges of plausible risk, monitor model exceptions, distinguish numerical precision from empirical reliability, and require stronger dynamic models before any production application. This is a reproducible research prototype, not investment advice.


\newpage


# Problem definition and research objectives

Let $R=(R_1,\ldots,R_{12})^T$ denote simple daily returns, $w_i=1/12$ and $V_0=1,000,000$. Each industry is internally value weighted; the hypothetical investor allocates equal dollars across industries at the beginning of each day. The loss in dollars is

$$L=-V_0 w^T R.$$

Positive losses indicate declining wealth. Assume no leverage, fees, taxes or transaction costs. The main estimand is $\theta_{s,M}=ES_{0.99}(L\mid s,M)$ for scenario $s$ and model $M$. Define $q_\alpha=\inf\{l:F_L(l)\geq\alpha\}$. For a continuous distribution,

$$VaR_\alpha=q_\alpha,\quad ES_\alpha=E[L\mid L>q_\alpha].$$

For arbitrary distributions, ES is the integrated quantile tail, equivalently $q_\alpha+E[(L-q_\alpha)_+]/(1-\alpha)$. Secondary estimands: 97.5% ES and VaR, probability of exceeding a USD 30,000 daily loss, 12- and 24-month first recovery probabilities. VaR is not a maximum loss. The 97.5% level has professional motivation in Basel market-risk practice, but this model is not a regulatory capital calculation [2].

**Research hypotheses.** H1: covariance-matched heavy-tailed models raise 99% ES relative to Gaussian. H2: crisis covariance and mean changes materially alter ES. H3: importance sampling reduces error for a rare event under a specified Gaussian model. H4: volatility adaptation and heavy tails improve VaR forecasts but must pass empirical coverage and independence tests. H5: recovery probabilities depend on explicitly assumed drift paths.

**Workflow.** Audit aligned returns; define and calibrate scenarios; simulate independent draws; estimate risk and MCSE; verify against analytical benchmarks; backtest without look-ahead; vary assumptions; interpret business implications.


\newpage


# Data and portfolio construction

The supplied archive `12_Industry_Portfolios_daily_CSV.zip` contains one CSV with separate daily value-weighted and equal-weighted sections. The header states it was created using the 202609 CRSP database, portfolios are constructed at the end of June, and missing data are coded -99.99 or -999. We use only the value-weighted section; no mixing of the two sections is allowed. The 26,338 dates are unique and all twelve series are complete. Convert percentages to decimal returns by dividing by 100; do not calculate percentage changes again because observations are already returns. Retain the full cleaned history for audit and use 1990 onward as a pre-specified modern-market scope. No missing returns are filled; no data are fabricated. The equal-allocation weights are a design assumption, not actual fund positions. Pre-1990 dates remain available for future historical stress testing.

The source SHA-256 is `d11f87b42f301ea931d1ddc823d3e2125aba4c8310eeeec43f96554e98b1ebb4`. The original archive and both full and modern cleaned CSVs are included. Industry labels are the source's abbreviated names. The data library should be cited and redistribution permissions checked before a public release.


| Industry   | Weight (%)   | Mean (%)   | SD (%)   | Skew   | Excess kurt.   |
|:-----------|:-------------|:-----------|:---------|:-------|:---------------|
| NoDur      | 8.333        | 0.041      | 0.934    | -0.191 | 9.499          |
| Durbl      | 8.333        | 0.053      | 1.839    | 0.048  | 7.028          |
| Manuf      | 8.333        | 0.053      | 1.292    | -0.210 | 8.621          |
| Enrgy      | 8.333        | 0.050      | 1.618    | -0.123 | 12.397         |
| Chems      | 8.333        | 0.041      | 1.092    | -0.258 | 9.922          |
| BusEq      | 8.333        | 0.066      | 1.594    | 0.167  | 6.407          |
| Telcm      | 8.333        | 0.031      | 1.233    | 0.043  | 8.940          |
| Utils      | 8.333        | 0.040      | 1.062    | 0.070  | 16.767         |
| Shops      | 8.333        | 0.051      | 1.173    | -0.078 | 6.284          |
| Hlth       | 8.333        | 0.050      | 1.138    | -0.171 | 5.333          |
| Money      | 8.333        | 0.051      | 1.495    | 0.075  | 14.610         |
| Other      | 8.333        | 0.036      | 1.216    | -0.306 | 8.754          |
| Portfolio  | 100.000      | 0.047      | 1.070    | -0.270 | 11.777         |



![Daily portfolio returns, 1990 to September 2026. Large market shocks cluster in time.](figures/returns.png){width=91%}


Daily averages are small relative to standard deviations; skewness and excess kurtosis provide evidence of departures from a simple normal distribution. Sample moments are descriptive, not proof of a fitted model. The full correlation matrix is available as CSV.


\newpage


# Scenario calibration

Define baseline $\mu_0,C_0$ as the sample mean and covariance over 2017--2019. The crisis windows are GFC 2007--2009, COVID calendar year 2020, and 2022 full calendar year. These windows include calmer and recovery days; they are retrospective scenario calibrations, not labels for every day's market state. For historical stress $s$, use $\mu_s=0.5\bar R_s+0.5\mu_0$ and $C_s=0.5\widehat C_s+0.5C_0$. This transparent shrinkage reduces estimation noise; 50% is not estimated as an optimum. The hypothetical severe scenario subtracts 0.005 (0.5 percentage points) from each daily mean, multiplies volatility by 2.5 and blends baseline correlation 40% toward perfect positive correlation:

$$C_{sev}=2.5^2(0.6 C_0+0.4 dd^T),\quad d_i=\sqrt{(C_0)_{ii}}.$$

All matrices are verified positive definite for Cholesky factorization. The scenario parameters are conditional assumptions, not predictions of crisis occurrence. The source windows and observed statistics are shown below.


| Scenario            | Days    | Raw mean %   | Raw SD %   | Raw corr.   | Fit mean %   | Fit SD %   |
|:--------------------|:--------|:-------------|:-----------|:------------|:-------------|:-----------|
| Baseline            | 754.000 | 0.047        | 0.759      | 0.604       | 0.047        | 0.759      |
| GFC                 | 756.000 | 0.005        | 1.831      | 0.821       | 0.026        | 1.402      |
| COVID               | 253.000 | 0.101        | 2.205      | 0.805       | 0.074        | 1.649      |
| 2022 shock          | 251.000 | -0.045       | 1.419      | 0.678       | 0.001        | 1.138      |
| Severe hypothetical | 0.000   | —            | —          | —           | -0.453       | 2.091      |


Observed correlations and volatility rise considerably during the GFC and COVID windows. The shift makes diversification less effective. Shrinkage attenuates observed crisis volatility; unshrunk historical references are provided separately in `historical_reference.csv` and should be reviewed alongside model estimates.


\newpage


# Monte Carlo models and justification

**Gaussian direct sampling.** Draw $Z\sim N_{12}(0,I)$ and compute $R=\mu_s+AZ$, where $AA^T=C_s$ (Cholesky decomposition). Generate 200,000 independent draws per scenario. Then compute $L=-V_0w^TR$. This is a transparent benchmark with known mean and variance.

**Covariance-matched Student t.** Draw independent $U\sim\chi^2_\nu$ and $Z\sim N_{12}(0,I)$ and set

$$R=\mu_s+AZ\sqrt{(\nu-2)/U},\quad \nu=5.$$

Since $E[1/U]=1/(\nu-2)$ for $\nu>2$, both models have covariance $C_s$. A common scale factor creates joint extremes. Fixing $\nu=5$ isolates tail shape; it is not an optimized parameter. Sensitivity varies $\nu=4,5,8,15$. Simple-return models can theoretically produce returns below -100%; this is a limitation of the elliptical approximation, not a bounded wealth model.

**Why direct sampling?** The target distribution is explicit and independent sampling is available. MCMC is unnecessary and would introduce autocorrelation and convergence complications. Historical row bootstrap retains cross-industry dependence but cannot invent unseen extremes. The normal and Student t analytical solutions are validation benchmarks, not a reason to omit simulation: future nonlinear instruments may not admit these formulas.

**Analytical benchmark.** Let $m=-V_0w^T\mu_s$, $\sigma=V_0\sqrt{w^TC_sw}$. For $z=\Phi^{-1}(\alpha)$, Gaussian VaR is $m+\sigma z$ and ES is $m+\sigma\phi(z)/(1-\alpha)$. For $q=t_\nu^{-1}(\alpha)$ and $a=\sigma\sqrt{(\nu-2)/\nu}$,

$$VaR=m+aq,\qquad ES=m+a\frac{\nu+q^2}{\nu-1}\frac{f_\nu(q)}{1-\alpha}.$$

These equations independently test the simulation and expose implementation mistakes such as treating t scale as variance.


\newpage


# Estimation and statistical validation

For independent loss draws $L_i$, let $\hat q$ be the empirical quantile. The estimator is

$$\widehat{ES}=\hat q+\frac{1}{N(1-\alpha)}\sum_{i=1}^N(L_i-\hat q)_+.$$

Under a regular continuous loss law, the first-order influence function gives the MCSE

$$\widehat{MCSE}=\frac{sd((L_i-\hat q)_+/(1-\alpha))}{\sqrt N}.$$

The conditional approximate 95% interval is $\widehat{ES}\pm1.96\widehat{MCSE}$. This captures numerical Monte Carlo error conditional on fixed parameters, not market forecast or parameter uncertainty. At 99% and $N=200,000$, the expected tail contains 2,000 samples. The VaR estimates are empirical quantiles; discrete historical benchmarks use the inverse empirical CDF. The ES tail functional handles mass at VaR correctly [3].

We calculate standardized deviations from the analytic truth and evaluate prefixes of 1k, 5k, 10k, 50k and 200k samples. Prefix estimates share draws; intervals are pointwise, not simultaneous. Forty independent 50k-draw repetitions assess the empirical variability and interval coverage. Large $N$ does not address misspecification or insufficient historical data.


![GFC Student t convergence; conditional intervals and analytical benchmark.](figures/convergence.png){width=91%}



| Draws   | ES $k   | MCSE $k   | Low $k   | High $k   | Exact $k   |
|:--------|:--------|:----------|:---------|:----------|:-----------|
| 1,000   | 41.238  | 2.151     | 37.021   | 45.455    | 48.074     |
| 5,000   | 43.152  | 1.816     | 39.593   | 46.711    | 48.074     |
| 10,000  | 45.350  | 1.489     | 42.432   | 48.269    | 48.074     |
| 50,000  | 46.601  | 0.767     | 45.097   | 48.106    | 48.074     |
| 200,000 | 47.240  | 0.397     | 46.463   | 48.017    | 48.074     |


The independent repetition experiment covers the exact ES in 38 of 40 intervals; empirical SD is USD 845 versus mean MCSE USD 857. This is a finite diagnostic rather than proof of nominal coverage.


\newpage


# Empirical risk estimates

The following table reports one-day 99% VaR, Expected Shortfall, numerical uncertainty and analytic reference values. All monetary columns are in USD thousands. Values are conditional on the chosen scenario and model, not maximum losses or future crisis probabilities.


| Scenario            | Model     | VaR    | ES     | MCSE   | Exact ES   | z error   |
|:--------------------|:----------|:-------|:-------|:-------|:-----------|:----------|
| Baseline            | Gaussian  | 17.259 | 19.750 | 0.076  | 19.742     | 0.113     |
| Baseline            | Student t | 19.364 | 25.768 | 0.229  | 25.686     | 0.362     |
| GFC                 | Gaussian  | 32.361 | 37.123 | 0.144  | 37.091     | 0.221     |
| GFC                 | Student t | 36.109 | 47.240 | 0.397  | 48.074     | -2.104    |
| COVID               | Gaussian  | 37.418 | 42.999 | 0.167  | 43.209     | -1.262    |
| COVID               | Student t | 41.956 | 55.845 | 0.473  | 56.132     | -0.607    |
| 2022 shock          | Gaussian  | 26.781 | 30.663 | 0.118  | 30.306     | 3.029     |
| 2022 shock          | Student t | 29.778 | 39.254 | 0.345  | 39.221     | 0.097     |
| Severe hypothetical | Gaussian  | 53.120 | 60.187 | 0.212  | 60.260     | -0.346    |
| Severe hypothetical | Student t | 59.489 | 77.432 | 0.629  | 76.647     | 1.246     |



![Comparison of 99% ES; preview error bars represent Monte Carlo uncertainty.](figures/stress.png){width=91%}


At the same covariance, Student t produces higher 99% ES than the Gaussian model in all five scenarios. COVID has higher modeled volatility than the GFC under the specified full-calendar windows. This ranking is conditional on scenario design and should not be generalized to every crisis.


\newpage


# Secondary risk level and tail shapes

The secondary 97.5% estimates test whether the comparison persists at a less extreme confidence level. The difference between ES and VaR reflects the additional severity beyond the quantile. Tail shape matters even when standard deviations match.


| Scenario            | Model     | VaR $k   | ES $k   | MCSE $k   | Exact ES $k   |
|:--------------------|:----------|:---------|:--------|:----------|:--------------|
| Baseline            | Gaussian  | 14.438   | 17.288  | 0.054     | 17.258        |
| Baseline            | Student t | 14.743   | 20.308  | 0.124     | 20.216        |
| GFC                 | Gaussian  | 27.189   | 32.503  | 0.101     | 32.502        |
| GFC                 | Student t | 27.405   | 37.511  | 0.220     | 37.968        |
| COVID               | Gaussian  | 31.547   | 37.677  | 0.116     | 37.810        |
| COVID               | Student t | 32.014   | 44.069  | 0.261     | 44.242        |
| 2022 shock          | Gaussian  | 22.491   | 26.880  | 0.083     | 26.582        |
| 2022 shock          | Student t | 22.764   | 31.065  | 0.187     | 31.018        |
| Severe hypothetical | Gaussian  | 45.483   | 53.366  | 0.149     | 53.413        |
| Severe hypothetical | Student t | 46.437   | 62.118  | 0.345     | 61.569        |



![GFC simulated daily loss density; dashed lines identify 99% VaR.](figures/loss_distribution.png){width=91%}


The `risk_estimates.csv` output includes both confidence intervals and simulated probabilities of daily losses exceeding USD 30,000. At the 1% level, the historical baseline contains about 7.5 expected tail observations. Resampling the empirical distribution produces a conditional bootstrap benchmark, not more independent historical information.


\newpage


# Calibration uncertainty and historical benchmark

To quantify uncertainty arising from the finite calibration windows, perform 500 independent paired circular moving-block bootstrap resamples per baseline, GFC and COVID scenario. Each block contains 10 successive daily return vectors; wrap at the window boundary and truncate to original length. Resample baseline and crisis windows independently where appropriate; refit the mean and covariance and calculate exact Student t ES. The block design preserves short-run serial dependence and all cross-sectional relationships within a row. It remains a diagnostic: 10 days is an assumed block length, stationarity within crisis windows is questionable, and it does not capture regime or model uncertainty.


| Scenario   | 2.5% $k   | Median $k   | 97.5% $k   |
|:-----------|:----------|:------------|:-----------|
| Baseline   | 21.42     | 25.50       | 29.81      |
| GFC        | 40.62     | 47.81       | 55.23      |
| COVID      | 35.06     | 53.81       | 75.71      |


The calibration spreads are much larger than MCSE intervals. In particular, the COVID full-year sample contains only 253 days and large volatility shifts. More simulated draws cannot fix that historical estimation problem. The following historical bootstrap estimates condition on the observed baseline empirical distribution; use them as a descriptive reference only.


| Level   | Source days   | VaR $k   | ES $k   | MCSE $k   |
|:--------|:--------------|:---------|:--------|:----------|
| 0.975   | 754.000       | 19.092   | 25.064  | 0.113     |
| 0.990   | 754.000       | 27.292   | 30.641  | 0.108     |



\newpage


# Rare-event simulation with importance sampling

For the baseline Gaussian model, estimate $p=P(L>30,000)$. Standardize to $Z=(L-m)/\sigma$ and $k=(30,000-m)/\sigma$. Crude MC uses indicators $I(Z>k)$ with $Z\sim N(0,1)$. When $p$ is small, many draws do not contribute and sample MCSE may misleadingly be zero. Instead sample from $Q=N(k,1)$ and reweight by the likelihood ratio:

$$\frac{\phi(z)}{\phi(z-k)}=\exp(-kz+k^2/2),\qquad \hat p_{IS}=\frac1N\sum I(Z_i>k)\exp(-kZ_i+k^2/2).$$

The expectation is unchanged under $Q$; the exact benchmark is $1-\Phi(k)$. Use 30 independent repetitions at each of four sample sizes and compare empirical RMSE, MCSE, and zero-event runs. The proposal is deliberately chosen for the controlled one-dimensional Gaussian tail; this is not a general proof of importance-sampling superiority for complex distributions.


| Draws   | Method              | Estimate ppm   | MCSE ppm   | RMSE ppm   | Zero runs   |
|:--------|:--------------------|:---------------|:-----------|:-----------|:------------|
| 1,000   | Crude MC            | 0.000          | 0.000      | 29.394     | 30          |
| 1,000   | Importance sampling | 28.792         | 1.940      | 2.332      | 0           |
| 10,000  | Crude MC            | 26.667         | 24.714     | 51.280     | 23          |
| 10,000  | Importance sampling | 29.261         | 0.625      | 0.600      | 0           |
| 100,000 | Crude MC            | 31.667         | 16.761     | 19.297     | 1           |
| 100,000 | Importance sampling | 29.329         | 0.198      | 0.256      | 0           |
| 200,000 | Crude MC            | 27.833         | 11.504     | 12.121     | 0           |
| 200,000 | Importance sampling | 29.373         | 0.140      | 0.142      | 0           |



![RMSE across 30 independent repetitions per method and sample size.](figures/importance_sampling.png){width=91%}


Exact probability is 29.394 ppm; standardized threshold 4.018. At 200,000 draws, crude RMSE / importance RMSE is 85.5. This ratio is empirical, not a universal efficiency guarantee.


\newpage


# Rolling out-of-sample VaR backtesting

Each forecast uses only the preceding 1,000 daily portfolio losses; 8,254 held-out trading days follow the initial training period. Static Gaussian and Student t use rolling sample mean and SD; historical uses rolling empirical quantiles. EWMA normal and EWMA t use zero mean and variance recursion $h_t=0.94 h_{t-1}+0.06 L_{t-1}^2$, initialized from the first loss in the window. The fixed 0.94 decay and t degrees of freedom are assumptions rather than tuned on the test sample. No future returns enter a forecast. Crisis calibration is retrospective and separate from this exercise.

Let $I_t=1\{L_t>VaR_t\}$. Under ideal conditional calibration, $I_t$ is IID Bernoulli with probability $1-\alpha$. Kupiec unconditional coverage compares the likelihood at observed and target hit rates [4]. Christoffersen independence compares a two-state Markov transition model with IID hits; conditional coverage sums the two likelihood ratio statistics [5]. The exact binomial test checks frequency under the independence assumption. Quantile loss is $(\alpha-I\{L_t<q_t\})(L_t-q_t)$; lower average is preferable. These are VaR tests, not ES backtests.


| Model       | Days   | Hits   | Expected   | Hit %   | Score USD   |
|:------------|:-------|:-------|:-----------|:--------|:------------|
| EWMA normal | 8,254  | 177    | 82.54      | 2.14    | 362.51      |
| EWMA t      | 8,254  | 117    | 82.54      | 1.42    | 347.93      |
| Gaussian    | 8,254  | 194    | 82.54      | 2.35    | 501.55      |
| Historical  | 8,254  | 127    | 82.54      | 1.54    | 458.69      |
| Student t   | 8,254  | 154    | 82.54      | 1.87    | 478.74      |



| Model       | Kupiec p   | Indep. p   | Joint p   | Binomial p   |
|:------------|:-----------|:-----------|:----------|:-------------|
| EWMA normal | 0.00000    | 0.00193    | 0.00000   | 0.00000      |
| EWMA t      | 0.00033    | 0.00780    | 0.00005   | 0.00031      |
| Gaussian    | 0.00000    | 0.00000    | 0.00000   | 0.00000      |
| Historical  | 0.00001    | 0.00000    | 0.00000   | 0.00001      |
| Student t   | 0.00000    | 0.00000    | 0.00000   | 0.00000      |



![Held-out one-day Student t VaR and realized losses. Breaches are highlighted.](figures/backtest.png){width=91%}


All models over-breach at 99%, and the unconditional coverage tests reject at the 5% level. EWMA t has the lowest 99% quantile score and fewest breaches among the tested models, but is not adequately calibrated; independence also fails at the 5% level. Dynamic volatility improves predictive scoring but does not solve extreme risk. At 97.5%, all models also fail unconditional coverage. The full CSV includes both levels, transition counts and forecast dates. These retrospective tests are useful diagnostics, not proof of future performance.


\newpage


# Sensitivity, attribution and practical interpretation

Evaluate 48 combinations of degrees of freedom (4, 5, 8, 15), volatility multipliers (1, 1.5, 2, 2.5), and covariance blends toward perfect correlation (0, 0.25, 0.5). Use the baseline mean, closed-form 99% ES and covariance-matched t. This isolates the effects of tail thickness, volatility and dependence.


![Sensitivity of 99% ES to volatility and correlation at five degrees of freedom.](figures/sensitivity.png){width=91%}


For elliptical distributions, $ES=-V_0w^T\mu+V_0k_\alpha\sqrt{w^TCw}$ with tail constant $k_\alpha$. Euler contributions are

$$RC_i=V_0 w_i[-\mu_i+k_\alpha(Cw)_i/\sqrt{w^TCw}].$$

They sum exactly to ES by homogeneity. Contributions reflect marginal portfolio exposure, not standalone industry ES. The GFC breakdown below allows a risk manager to identify concentrations despite equal dollar allocation.


| Industry   | Weight %   | ES contribution $k   | Share %   |
|:-----------|:-----------|:---------------------|:----------|
| NoDur      | 8.33       | 2.67                 | 5.56      |
| Durbl      | 8.33       | 5.20                 | 10.83     |
| Manuf      | 8.33       | 4.58                 | 9.53      |
| Enrgy      | 8.33       | 4.83                 | 10.04     |
| Chems      | 8.33       | 3.49                 | 7.26      |
| BusEq      | 8.33       | 4.02                 | 8.36      |
| Telcm      | 8.33       | 3.97                 | 8.25      |
| Utils      | 8.33       | 3.02                 | 6.29      |
| Shops      | 8.33       | 3.47                 | 7.22      |
| Hlth       | 8.33       | 2.80                 | 5.81      |
| Money      | 8.33       | 5.80                 | 12.06     |
| Other      | 8.33       | 4.22                 | 8.78      |



\newpage


# Crisis recovery simulation

This is a separate monthly positive-wealth model. Start at $W_0=0.75$ relative to pre-crisis wealth 1 and simulate $W_t=W_{t-1}\exp(d_t+\sigma_m Z_t)$. The monthly log-return innovation SD is estimated from the 36 compounded baseline monthly portfolio returns; the daily variance is not incorrectly substituted into a monthly model. The scenario drifts are assumptions: V-shaped uses 5.5% monthly log drift for 6 months then 0.8%; W-shaped uses 5.5% for 4 months, -16% in month 5, 3.5% for 7 months then 0.8%; slow recovery uses 0.5% for 6 months, 2.5% for 12 and 0.8% for 6. Use 50,000 paths per scenario with common random numbers for comparable paths.

Define first passage $T=\inf\{t:W_t\geq1\}$. Estimate $P(T\leq12)$ and $P(T\leq24)$ as proportions; MCSE is $\sqrt{\hat p(1-\hat p)/N}$. First passage differs from terminal wealth above 1. Report median first passage among recovered paths, explicitly conditional, and maximum drawdown relative to pre-crisis or subsequent peak. Paths are scenario-conditional illustrations, not actual recovery forecasts.


| Scenario      | 12m %   | 24m %   | MCSE pp   | Terminal %   | Median month   |
|:--------------|:--------|:--------|:----------|:-------------|:---------------|
| V-shaped      | 87.65   | 95.35   | 0.09      | 86.17        | 6.00           |
| W-shaped      | 58.63   | 84.83   | 0.16      | 74.60        | 11.00          |
| Slow recovery | 19.77   | 77.92   | 0.19      | 70.28        | 15.00          |



![Median wealth and pointwise 5th--95th percentile bands for the recovery assumptions.](figures/recovery.png){width=91%}



\newpage


# Discussion and conclusions

The experiments demonstrate distributional model risk, stress-induced dependence, numerical convergence, the benefits of importance sampling and the limits of predictive calibration. The simulation answers the assigned estimand and validates it analytically; backtesting shows why an accurate calculation of a model's ES is not the same as an accurate prediction of actual losses. We recommend monitoring model exceptions and using scenario ranges, not relying on a single VaR. Equal-weight portfolios remain exposed to common market shocks. The separate recovery experiment illustrates decision-relevant scenario dependence without pretending to forecast crisis duration.

**Limitations.** US industry portfolios are research exposures, not executable holdings; daily rebalancing omits transaction costs. The data vintage may contain revisions. The 1990 cutoff, crisis windows, fixed 50% shrinkage, 5 degrees of freedom, EWMA decay, scenario shifts, and recovery drifts are design assumptions. Elliptical distributions lack asymmetry and nonlinear dynamics. Static crisis models do not model transitions or probability of occurrence. Block bootstrap is not a full uncertainty model. VaR tests do not validate ES. Multiple model comparisons are descriptive, not confirmatory selection. No regulatory-capital or trading claim is made. Future extensions: fitted asymmetric GARCH-t, filtered historical simulation, genuine ES backtests, nonlinear derivatives, multiday horizon simulation, stress-period robustness checks, transaction costs, and an interactive application. Models should be tested on genuinely unseen future observations before use.

**Reproducibility.** The public repository contains aggregate results, charts and commented R and Python source; the input archive must be obtained separately, and row-level datasets are regenerated locally. Python executed with seed 20261127; R uses its own random stream so simulation estimates need not match exactly, but deterministic analytical calculations should agree. Run from the project directory. In RStudio, install `rmarkdown` and `knitr`, install a LaTeX distribution with XeLaTeX, open `report.Rmd`, and Knit to PDF. Verify outputs and update the presentation if R random estimates differ. The current PDF reports executed Python results; the R implementation has not been runtime-tested.

# References

1. Kenneth R. French Data Library. 12 Industry Portfolios [Daily], 202609 CRSP vintage, supplied archive. https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
2. Basel Committee on Banking Supervision (2019). Minimum capital requirements for market risk. https://www.bis.org/bcbs/publ/d457.htm
3. Rockafellar, R. T. & Uryasev, S. (2000). Optimization of Conditional Value-at-Risk. Journal of Risk, 2(3), 21--41. DOI: 10.21314/JOR.2000.038.
4. Kupiec, P. H. (1995). Techniques for verifying the accuracy of risk measurement models. Journal of Derivatives, 3(2), 73--84. DOI: 10.3905/jod.1995.407942.
5. Christoffersen, P. F. (1998). Evaluating interval forecasts. International Economic Review, 39(4), 841--862. DOI: 10.2307/2527341.


\newpage


# Appendix: Commented R implementation

The following code is supplied for inspection; it has not been executed in this environment.

```r
# Financial Risk Analytics | base R implementation of the daily engine.
# Run from the repository root; report.Rmd executes this entire script.
# The Python implementation is independently executed. R uses its own RNG stream.
set.seed(20261127)
N <- 200000L; V <- 1000000; nu <- 5; alphas <- c(.975,.99)
assets <- c('NoDur','Durbl','Manuf','Enrgy','Chems','BusEq','Telcm','Utils','Shops','Hlth','Money','Other')
w <- rep(1/12,12); stopifnot(abs(sum(w)-1)<1e-12)
THRESHOLD <- 30000; TRAIN <- 1000L
out <- 'results_r'; fig <- 'figures_r'
dir.create(out,showWarnings=FALSE); dir.create(fig,showWarnings=FALSE)
write_result <- function(x,name) {write.csv(x,file.path(out,paste0(name,'.csv')),row.names=FALSE); x}
# Parse only the value-weighted daily section; returns are percentages.
source_zip <- 'data/12_Industry_Portfolios_daily_CSV.zip'
entry <- unzip(source_zip,list=TRUE)$Name[1]
con <- unz(source_zip,entry,open='rt'); lines <- readLines(con,warn=FALSE); close(con)
a <- which(trimws(lines)=='Average Value Weighted Returns -- Daily')
b <- which(trimws(lines)=='Average Equal Weighted Returns -- Daily')
rows <- lines[(a+2):(b-1)]; rows <- rows[grepl('^[0-9]{8},',rows)]
raw <- read.csv(text=paste(c(paste(c('Date',assets),collapse=','),rows),collapse='\n'),check.names=FALSE)
raw$Date <- as.Date(as.character(raw$Date),format='%Y%m%d')
full <- as.matrix(raw[,assets]); full[full %in% c(-99.99,-999)] <- NA_real_; full <- full/100
stopifnot(!anyNA(raw$Date),!anyDuplicated(raw$Date),!is.unsorted(raw$Date),!anyNA(full),all(full>=-1))
keep <- raw$Date>=as.Date('1990-01-01'); X <- full[keep,,drop=FALSE]; dates <- raw$Date[keep]; pr <- drop(X %*% w); loss <- -V*pr
write_result(data.frame(date=raw$Date,full,Portfolio=drop(full%*%w),check.names=FALSE),'full_history_returns')
write_result(data.frame(date=dates,X,Portfolio=pr,check.names=FALSE),'daily_returns')
win <- function(a,b) X[format(dates,'%Y-%m')>=a & format(dates,'%Y-%m')<=b,,drop=FALSE]
windows <- list(Baseline=c('2017-01','2019-12'),GFC=c('2007-01','2009-12'),COVID=c('2020-01','2020-12'),'2022 shock'=c('2022-01','2022-12'))
base <- win('2017-01','2019-12'); m0 <- colMeans(base); C0 <- cov(base)
# Covariance-matched Student t: covariance is C, NOT C*nu/(nu-2).
exact_risk <- function(mu,sig,a,model,df=nu) {
  if(model=='Gaussian') {z<-qnorm(a); return(c(VaR=mu+sig*z,ES=mu+sig*dnorm(z)/(1-a)))}
  z<-qt(a,df); s<-sig*sqrt((df-2)/df)
  c(VaR=mu+s*z,ES=mu+s*(df+z^2)/(df-1)*dt(z,df)/(1-a))
}
# Rockafellar-Uryasev tail functional; influence-function MCSE for continuous losses.
measure <- function(x,a,discrete=FALSE) {
  q<-as.numeric(quantile(x,a,type=if(discrete) 1 else 7)); u<-pmax(x-q,0)/(1-a)
  c(VaR=q,ES=q+mean(u),MCSE=sd(u)/sqrt(length(x)))
}
draw <- function(m,C,model,n=N,df=nu) {
  Z<-matrix(rnorm(n*length(w)),n,length(w)) %*% chol(C)
  if(model=='Student t') Z<-Z*sqrt((df-2)/rchisq(n,df))
  -V*drop(sweep(Z,2,m,'+') %*% w)
}
# Descriptive asset statistics: moment-based skewness and excess kurtosis.
asset_stats <- do.call(rbind,lapply(seq_len(ncol(X)+1),function(i){x<-if(i<=ncol(X)) X[,i] else pr; z<-(x-mean(x))/sqrt(mean((x-mean(x))^2)); data.frame(asset=c(assets,'Portfolio')[i],weight=c(w,1)[i],mean_pct=100*mean(x),sd_pct=100*sd(x),skew=mean(z^3),excess_kurtosis=mean(z^4)-3)}))
write_result(asset_stats,'asset_statistics'); write.csv(cor(X),file.path(out,'correlation.csv'))
scenarios<-list(); sr<-list(); histrows<-list(); rr<-list(); samples<-list()
for(name in names(windows)) {
  x<-do.call(win,as.list(windows[[name]])); h<-if(name=='Baseline') 0 else .5
  m<-(1-h)*colMeans(x)+h*m0; C<-(1-h)*cov(x)+h*C0; scenarios[[name]]<-list(m=m,C=C)
  p<-drop(x %*% w); cc<-cor(x)
  sr[[name]]<-data.frame(scenario=name,days=nrow(x),shrink=h,raw_mean_pct=100*mean(p),raw_sd_pct=100*sd(p),raw_avg_corr=mean(cc[upper.tri(cc)]),model_mean_pct=100*sum(m*w),model_sd_pct=100*sqrt(drop(t(w)%*%C%*%w)))
  for(a in alphas) {e<-measure(-V*p,a,TRUE); histrows[[length(histrows)+1]]<-data.frame(scenario=name,alpha=a,n=length(p),VaR=e[1],ES=e[2],expected_tail_count=length(p)*(1-a))}
}
C<-2.5^2*(.6*C0+.4*outer(sqrt(diag(C0)),sqrt(diag(C0)))); m<-m0-.005
scenarios[['Severe hypothetical']]<-list(m=m,C=C)
sr[['Severe hypothetical']]<-data.frame(scenario='Severe hypothetical',days=0,shrink=NA,raw_mean_pct=NA,raw_sd_pct=NA,raw_avg_corr=NA,model_mean_pct=100*sum(m*w),model_sd_pct=100*sqrt(drop(t(w)%*%C%*%w)))
scenario_parameters<-write_result(do.call(rbind,sr),'scenario_parameters'); historical_reference<-write_result(do.call(rbind,histrows),'historical_reference')
for(name in names(scenarios)) {
  m<-scenarios[[name]]$m; C<-scenarios[[name]]$C; stopifnot(min(eigen(C,symmetric=TRUE,only.values=TRUE)$values)>0)
  mu<- -V*sum(m*w); sig<-V*sqrt(drop(t(w)%*%C%*%w))
  for(model in c('Gaussian','Student t')) {
    x<-draw(m,C,model); samples[[paste(name,model)]]<-x
    for(a in alphas) {
      e<-measure(x,a); truth<-exact_risk(mu,sig,a,model)
      rr[[length(rr)+1]]<-data.frame(scenario=name,model=model,alpha=a,n=N,VaR=e[1],ES=e[2],MCSE_ES=e[3],CI_low=e[2]-1.96*e[3],CI_high=e[2]+1.96*e[3],exact_VaR=truth[1],exact_ES=truth[2],z_error=(e[2]-truth[2])/e[3],prob_loss_gt_3pct=mean(x>THRESHOLD))
    }
  }
}
risk_estimates<-write_result(do.call(rbind,rr),'risk_estimates'); stopifnot(all(risk_estimates$ES>=risk_estimates$VaR))
# Paired row bootstrap preserves cross-sectional dependence but cannot invent extremes.
hx<- -V*drop(base %*% w); boot<-sample(hx,N,replace=TRUE)
historical_bootstrap<-write_result(do.call(rbind,lapply(alphas,function(a){e<-measure(boot,a,TRUE);data.frame(alpha=a,VaR=e[1],ES=e[2],MCSE_conditional=e[3],source_days=length(hx))})),'historical_bootstrap')
# Prefix convergence and independent numerical uncertainty checks.
m<-scenarios$GFC$m; C<-scenarios$GFC$C; truth<-exact_risk(-V*sum(m*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t')[2]
convergence<-write_result(do.call(rbind,lapply(c(1000,5000,10000,50000,200000),function(n){e<-measure(samples[['GFC Student t']][seq_len(n)],.99);data.frame(n=n,ES=e[2],MCSE=e[3],CI_low=e[2]-1.96*e[3],CI_high=e[2]+1.96*e[3],exact_ES=truth)})),'convergence')
mc_repetitions<-write_result(do.call(rbind,lapply(1:40,function(j){e<-measure(draw(m,C,'Student t',50000),.99);data.frame(rep=j,n=50000,ES=e[2],MCSE=e[3],exact_ES=truth,covered=abs(e[2]-truth)<=1.96*e[3])})),'mc_repetitions')
# Calibration uncertainty: circular blocks of 10 aligned daily rows.
block_rows <- function(x,k=10L) {n<-nrow(x); starts<-sample.int(n,ceiling(n/k),replace=TRUE)-1L; idx<-as.vector(t(outer(starts,0:(k-1),"+")))%%n+1L; x[idx[seq_len(n)],,drop=FALSE]}
parrows<-list()
for(name in c('Baseline','GFC','COVID')) {
  x<-do.call(win,as.list(windows[[name]]))
  for(j in 1:500) {
    b<-block_rows(base); s<-block_rows(x)
    m<-if(name=='Baseline') colMeans(b) else .5*(colMeans(b)+colMeans(s)); C<-if(name=='Baseline') cov(b) else .5*(cov(b)+cov(s))
    e<-exact_risk(-V*sum(m*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t')[2]
    parrows[[length(parrows)+1]]<-data.frame(scenario=name,rep=j,ES=e)
  }
}
parameter_bootstrap<-write_result(do.call(rbind,parrows),'parameter_bootstrap')
parameter_uncertainty<-write_result(do.call(rbind,lapply(c('Baseline','GFC','COVID'),function(s){q<-quantile(parameter_bootstrap$ES[parameter_bootstrap$scenario==s],c(.025,.5,.975));data.frame(scenario=s,p025=q[1],median=q[2],p975=q[3])})),'parameter_uncertainty')
# Rare-event experiment. Under Q=N(k,1) likelihood ratio is exp(-k*z+k^2/2).
mu<- -V*sum(m0*w); sig<-V*sqrt(drop(t(w)%*%C0%*%w)); k<-(THRESHOLD-mu)/sig; rare_truth<-pnorm(k,lower.tail=FALSE)
isrows<-list()
for(n in c(1000,10000,100000,200000)) for(method in c('Crude MC','Importance sampling')) {
  val<-se<-numeric(30)
  for(j in 1:30) {z<-rnorm(n,mean=if(method=='Importance sampling') k else 0); y<-(z>k)*(if(method=='Importance sampling') exp(-k*z+k^2/2) else 1); val[j]<-mean(y);se[j]<-sd(y)/sqrt(n)}
  isrows[[length(isrows)+1]]<-data.frame(n=n,method=method,reps=30,estimate=mean(val),empirical_sd=sd(val),mean_MCSE=mean(se),RMSE=sqrt(mean((val-rare_truth)^2)),exact_probability=rare_truth,zero_runs=sum(val==0))
}
importance_sampling<-write_result(do.call(rbind,isrows),'importance_sampling')
# Rolling forecasts: only previous 1000 observations, one day ahead.
fore<-list()
for(i in (TRAIN+1):length(pr)) {
  x<-loss[(i-TRAIN):(i-1)]; mu<-mean(x); sig<-sd(x); ew<-x[1]^2
  ew <- .94^(length(x)-1)*x[1]^2 + .06*sum(.94^((length(x)-2):0)*x[-1]^2)
  for(a in alphas) for(model in c('Gaussian','Student t','Historical','EWMA normal','EWMA t')) {
    e<-if(model=='Historical') measure(x,a,TRUE) else if(model %in% c('EWMA normal','EWMA t')) exact_risk(0,sqrt(ew),a,if(model=='EWMA t') 'Student t' else 'Gaussian') else exact_risk(mu,sig,a,model)
    q<-e[1]; y<-loss[i]; fore[[length(fore)+1]]<-data.frame(date=dates[i],model=model,alpha=a,loss=y,VaR=q,ES=e[2],hit=as.integer(y>q),pinball=(a-as.integer(y<q))*(y-q))
  }
}
backtest_forecasts<-write_result(do.call(rbind,fore),'backtest_forecasts')
ll<-function(n0,n1,p){(if(n1==0) 0 else n1*log(p))+(if(n0==0) 0 else n0*log1p(-p))}
btr<-list()
for(a in alphas) for(model in unique(backtest_forecasts$model)) {
  g<-backtest_forecasts[backtest_forecasts$alpha==a & backtest_forecasts$model==model,]
  h<-g$hit;n<-length(h);j<-sum(h); uc<-max(0,2*(ll(n-j,j,j/n)-ll(n-j,j,1-a)))
  h0<-h[-n];h1<-h[-1]; n00<-sum(h0==0 & h1==0);n01<-sum(h0==0 & h1==1);n10<-sum(h0==1 & h1==0);n11<-sum(h0==1 & h1==1)
  ind<-if(n00+n01==0 || n10+n11==0) NA_real_ else max(0,2*(ll(n00,n01,n01/(n00+n01))+ll(n10,n11,n11/(n10+n11))-ll(n00+n10,n01+n11,(n01+n11)/(n-1))))
  btr[[length(btr)+1]]<-data.frame(model=model,alpha=a,n=n,exceptions=j,expected=n*(1-a),hit_rate=j/n,kupiec_p=pchisq(uc,1,lower.tail=FALSE),exact_binomial_p=binom.test(j,n,1-a)$p.value,independence_p=pchisq(ind,1,lower.tail=FALSE),conditional_p=pchisq(uc+ind,2,lower.tail=FALSE),mean_pinball=mean(g$pinball),n00=n00,n01=n01,n10=n10,n11=n11)
}
backtest_summary<-write_result(do.call(rbind,btr),'backtest_summary')
# Sensitivity: covariance-matched t, stress volatility and pairwise correlations.
sensitivity<-expand.grid(df=c(4,5,8,15),vol_multiplier=c(1,1.5,2,2.5),corr_mix=c(0,.25,.5))
sensitivity$VaR<-sensitivity$ES<-NA_real_
for(i in seq_len(nrow(sensitivity))) {g<-sensitivity[i,]; C<-g$vol_multiplier^2*((1-g$corr_mix)*C0+g$corr_mix*outer(sqrt(diag(C0)),sqrt(diag(C0))));e<-exact_risk(-V*sum(m0*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t',g$df);sensitivity[i,c('VaR','ES')]<-as.list(e)}
write_result(sensitivity,'sensitivity')
# Euler decomposition of ES under an elliptical distribution, fixed portfolio weights.
attr<-list()
for(name in names(scenarios)) {m<-scenarios[[name]]$m;C<-scenarios[[name]]$C;s<-sqrt(drop(t(w)%*%C%*%w));e<-exact_risk(-V*sum(m*w),V*s,.99,'Student t')[2];f<-(e+V*sum(m*w))/(V*s);contrib<-V*w*(-m+f*drop(C%*%w)/s);stopifnot(isTRUE(all.equal(sum(contrib),as.numeric(e))));attr[[name]]<-data.frame(scenario=name,asset=assets,weight=w,ES_contribution=contrib,share=contrib/e)}
risk_attribution<-write_result(do.call(rbind,attr),'risk_attribution')
# Hypothetical 24-month recovery, initial 25% shock. Common random numbers.
nr<-50000; H<-24; sig<-sd(tapply(log1p(drop(base%*%w)),format(dates[format(dates,"%Y") %in% c("2017","2018","2019")],"%Y-%m"),sum)); noise<-matrix(rnorm(nr*H,sd=sig),nr,H)
drifts<-list('V-shaped'=c(rep(.055,6),rep(.008,18)),'W-shaped'=c(rep(.055,4),-.16,rep(.035,7),rep(.008,12)),'Slow recovery'=c(rep(.005,6),rep(.025,12),rep(.008,6)))
rec<-list(); path<-list()
for(name in names(drifts)) {
  increments<-sweep(noise,2,drifts[[name]],'+'); cumul<-increments
  for(j in 2:H) cumul[,j]<-cumul[,j-1]+increments[,j]
  wealth<-cbind(.75,.75*exp(cumul)); hit<-wealth>=1; reached<-rowSums(hit)>0; fp<-max.col(hit,ties.method='first')-1; p<-mean(reached)
  peak<-rep(1,nr); maxdd<-rep(0,nr)
  for(j in 1:ncol(wealth)) {peak<-pmax(peak,wealth[,j]);maxdd<-pmax(maxdd,1-wealth[,j]/peak)}
  rec[[name]]<-data.frame(scenario=name,n=nr,prob_recover_12=mean(rowSums(hit[,1:13])>0),prob_recover_24=p,MCSE_prob=sqrt(p*(1-p)/nr),prob_terminal_above_initial=mean(wealth[,25]>=1),median_first_passage_recovered_only=median(fp[reached]),mean_max_drawdown=mean(maxdd),median_terminal=median(wealth[,25]))
  q<-apply(wealth,2,quantile,c(.05,.5,.95));path[[name]]<-data.frame(scenario=name,month=0:H,p05=q[1,],median=q[2,],p95=q[3,])
}
recovery_summary<-write_result(do.call(rbind,rec),'recovery_summary'); recovery_paths<-write_result(do.call(rbind,path),'recovery_paths'); stopifnot(all(recovery_summary$prob_recover_24>=recovery_summary$prob_recover_12),nrow(backtest_forecasts)==(length(pr)-TRAIN)*10)
# Figures. R outputs are intentionally separated from the executed Python preview.
cols<-c('#245B78','#D17939','#19877E','#9C4E66','#68788D')
plot_png<-function(name,expr){png(file.path(fig,paste0(name,'.png')),width=1500,height=760,res=170);par(mar=c(4.5,4.8,3.2,1));force(expr);dev.off()}
plot_png('returns',{plot(dates,100*pr,type='l',col=cols[1],xlab='Date',ylab='Daily return (%)',main='Observed portfolio returns');abline(h=0,col='grey')})
plot_png('stress',{r<-risk_estimates[risk_estimates$alpha==.99,]; mat<-matrix(r$ES/1000,nrow=2);bp<-barplot(mat,beside=TRUE,names.arg=names(scenarios),col=cols[1:2],cex.names=.7,ylab='99% ES (USD thousands)',main='Tail risk by scenario');legend('topleft',c('Gaussian','Student t'),fill=cols[1:2],bty='n')})
plot_png('convergence',{g<-convergence;plot(g$n,g$ES/1000,log='x',type='b',pch=19,col=cols[1],ylim=range(c(g$CI_low,g$CI_high))/1000,xlab='Simulation draws (log scale)',ylab='99% ES (USD thousands)',main='GFC Student t convergence');arrows(g$n,g$CI_low/1000,g$n,g$CI_high/1000,angle=90,code=3,length=.04,col=cols[1]);abline(h=g$exact_ES[1]/1000,lty=2,col=cols[2])})
plot_png('importance_sampling',{g<-importance_sampling;plot(range(g$n),range(g$RMSE),log='xy',type='n',xlab='Draws per replication',ylab='RMSE',main='Crude versus importance sampling');for(i in 1:2){z<-g[g$method==unique(g$method)[i],];lines(z$n,z$RMSE,type='b',pch=19,col=cols[i])};legend('topright',unique(g$method),col=cols[1:2],lty=1,pch=19,bty='n')})
plot_png('backtest',{g<-backtest_forecasts[backtest_forecasts$model=='Student t' & backtest_forecasts$alpha==.99,];plot(g$date,g$loss/1000,type='l',col=cols[1],xlab='Date',ylab='USD thousands',main='One-day-ahead Student t VaR',ylim=range(c(g$loss,g$VaR))/1000);lines(g$date,g$VaR/1000,col=cols[2]);points(g$date[g$hit==1],g$loss[g$hit==1]/1000,pch=19,col='red');legend('topleft',c('Realized loss','99% VaR','Breach'),col=c(cols[1:2],'red'),lty=c(1,1,NA),pch=c(NA,NA,19),bty='n')})
plot_png('recovery',{g<-recovery_paths;plot(0:24,rep(1,25),type='n',ylim=range(c(g$p05,g$p95)),xlab='Months after shock',ylab='Relative wealth',main='Hypothetical recovery scenarios');for(i in 1:3){z<-g[g$scenario==names(drifts)[i],];polygon(c(z$month,rev(z$month)),c(z$p05,rev(z$p95)),border=NA,col=adjustcolor(cols[i],alpha.f=.1));lines(z$month,z$median,col=cols[i],lwd=2)};abline(h=1,lty=2);legend('topleft',names(drifts),col=cols[1:3],lty=1,bty='n')})
plot_png('loss_distribution',{x<-samples[['GFC Gaussian']]/1000;y<-samples[['GFC Student t']]/1000;d1<-density(x);d2<-density(y);plot(d1,xlim=c(-100,100),ylim=c(0,max(d1$y,d2$y)),col=cols[1],main='GFC loss density',xlab='USD thousands');lines(d2,col=cols[2]);abline(v=quantile(x,.99),col=cols[1],lty=2);abline(v=quantile(y,.99),col=cols[2],lty=2);legend('topright',c('Gaussian','Student t'),col=cols[1:2],lty=1,bty='n')})
plot_png('sensitivity',{g<-sensitivity[sensitivity$df==5,];mat<-xtabs(ES~vol_multiplier+corr_mix,g)/1000;image(1:4,1:3,mat,axes=FALSE,xlab='Volatility multiplier',ylab='Correlation blend',main='99% ES sensitivity (USD thousands)',col=hcl.colors(20,'YlOrRd',rev=TRUE));axis(1,1:4,rownames(mat));axis(2,1:3,colnames(mat));for(i in 1:4) for(j in 1:3) text(i,j,round(mat[i,j]))})
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
message('R analysis complete. Results: ',out,'; figures: ',fig)

```
