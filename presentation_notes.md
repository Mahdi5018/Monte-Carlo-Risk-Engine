# Presentation speaking guide

17 slides; suggested speaking-time allocation 19:30. This portfolio edition presents a collaborative research project. Displayed results were executed in Python; reconcile numbers if the R implementation is rerun.

## Slide 1 — 0:35

Introduce the portfolio edition and research question. This research uses actual daily industry returns to investigate how risk changes across market scenarios. The question is not how to predict when a crisis occurs; it is how to estimate conditional risk when a model and scenario are specified. The displayed simulation numbers are from the executed Python analysis. The accompanying R implementation has not yet been runtime-tested.

## Slide 2 — 1:10

Define VaR as a loss percentile, not a maximum, and ES as the tail mean for a continuous law. The primary target is 99 percent daily ES, with 97.5 percent as a secondary level. This matters to risk committees because two models can agree on variance but disagree substantially on extreme losses. We use the same hypothetical portfolio and fixed scenario parameters for a fair comparison; this is exploratory research, not regulatory capital or investment advice.

## Slide 3 — 1:15

The ZIP contains two sections, value weighted and equal weighted. We use only the first, with 26,338 complete dates, dividing percentages by 100. No price transformation or imputation is required. Our primary sample starts in 1990 and ends on September 30, 2026. The earlier data are retained for audit. Each industry is internally value weighted but receives equal dollars in the hypothetical daily-rebalanced portfolio.

## Slide 4 — 1:20

The normal scenario uses 2017 through 2019. The GFC is 2007 through 2009, COVID is the full calendar year 2020, and the 2022 shock uses the entire year. Crisis mean and covariance blend halfway with baseline. This is a transparent stabilization assumption, not an optimized weight. The severe hypothetical scenario changes volatility, correlation and mean simultaneously. None of these parameters is a prediction of the probability of a future crisis.

## Slide 5 — 1:25

Explain Cholesky correlation, independent standard normal sampling, and the independent chi-square scale. Because the expectation of inverse chi-square is one over nu minus two, the t distribution has covariance C, rather than an inflated covariance. The common random scale means that industries can experience extremes together. Portfolio loss is minus one million times the weighted return. Direct sampling works because the distribution is explicit; MCMC is not required.

## Slide 6 — 1:20

Define the empirical quantile q hat. The positive-part functional handles the tail including discrete loss distributions. The displayed MCSE follows from the influence function for continuous regular distributions. Conditional intervals are estimate plus or minus 1.96 MCSE. Both models have exact formulas for VaR and ES because loss is linear and the return law elliptical. This lets us check simulation implementation against known values.

## Slide 7 — 1:20

At the same fitted mean and covariance, Student t estimates 99 percent ES about 30 percent above Gaussian at baseline. The GFC t estimate is 47.2 thousand dollars; COVID is 55.8 thousand and hypothetical severe is 77.4 thousand. These numbers describe conditional losses, not maximum losses or crisis costs. The ranking depends on the specified calendar windows and shrinkage.

## Slide 8 — 1:00

The distributions share mean and covariance, but differ in shape. The t model is more peaked in the center and has more severe tails. This establishes a difference in modeled extreme risk, not evidence that the t law is exactly true. Five degrees of freedom is a fixed assumption, and we later vary it to test sensitivity.

## Slide 9 — 1:15

The GFC Student t is checked using prefixes of the same sample and 40 independent replications. The analytical line is a benchmark. An individual estimate may lie outside a 95 percent interval even when the algorithm is correct. The purpose is to verify numerical precision, not prove market predictability.

## Slide 10 — 1:10

Unlike simulation intervals, the block-bootstrap experiment varies fitted parameters. Resample ten-day aligned blocks to preserve local temporal dependence and contemporaneous industry correlation, then refit means and covariance. COVID has a particularly wide interval. The exercise is a diagnostic of calibration uncertainty and not a complete crisis prediction interval.

## Slide 11 — 1:20

The standardized threshold is approximately 4.018. Crude simulation estimates the event probability by averaging indicators. Importance sampling shifts the normal proposal toward the threshold and corrects by the likelihood ratio exp minus k times z plus k squared over two. This maintains the target expectation while making rare events easier to observe. The observed RMSE ratio is specific to this controlled experiment; it is not a universal guarantee.

## Slide 12 — 1:20

Each forecast uses only the previous 1,000 observations. Gaussian and t have static rolling moments; EWMA models update volatility using a fixed decay of 0.94. Historical uses empirical quantiles. Expected exceptions are 82.54. All models have too many exceptions and all reject Kupiec coverage. EWMA t produces 117 exceptions and the best quantile loss at 99 percent, but fails independence too. This is a finding, not a defect to hide; it demonstrates rigorous model validation.

## Slide 13 — 1:05

The graph shows clustering of extreme losses. A fixed rolling distribution has difficulty adapting to sudden shocks. EWMA helps with changing volatility but does not resolve the full tail problem. We distinguish VaR forecast validation from validation of ES itself, which needs separate methods.

## Slide 14 — 1:05

The heatmap varies volatility and the blend toward perfect positive correlation. We also evaluate four t degrees of freedom. Greater dependence weakens diversification. Euler attribution breaks ES into industry contributions, which sum to total ES. Equal dollars do not imply equal risk contributions.

## Slide 15 — 1:15

Recovery is modeled with a separate monthly log-wealth process. The volatility comes from compounded baseline monthly returns, and each drift path is hypothetical. All scenarios start at 75 percent of pre-crisis wealth. The W shape adds a second negative shock. First recovery means crossing the original value at any time, not ending above it. The probabilities are conditional illustrations.

## Slide 16 — 1:10

Conclude that the model calculations are transparent and validated numerically, but the forecasts do not pass empirical tests. This is the basis for a future fitted GARCH-t or filtered historical model, plus ES-specific backtesting. Document every assumption and do not present this research prototype as regulatory or trading software. If the R version is rerun, compare its results with the Python findings.

## Slide 17 — 0:25

Acknowledge the source and research references, and invite questions about the model choice, data, uncertainty, and practical meaning of the results.
