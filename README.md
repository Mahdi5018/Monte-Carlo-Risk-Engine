# Monte Carlo Risk Engine

**Financial Risk Analytics | Portfolio edition — Mahdi Haddad**

A reproducible market-risk research prototype that estimates extreme portfolio losses, compares distributional assumptions, evaluates forecasting reliability and models hypothetical crisis recovery. This portfolio edition showcases collaborative research.

[Research report (PDF)](report_preview.pdf) · [Presentation (PowerPoint)](presentation.pptx) · [R Markdown source](report.Rmd) · [Python implementation](python/risk_engine.py) · [R implementation](R/risk_engine.R)

## Research at a glance

| Metric | Scope |
|---|---:|
| Historical source observations (1926–2026) | 26,338 |
| Modern analysis observations (1990–2026) | 9,254 |
| US industry portfolios | 12 |
| Hypothetical portfolio notional | $1,000,000 |
| Core Monte Carlo draws | 2,000,000 |
| Out-of-sample forecast days | 8,254 |
| Forecasting models | 5 |
| Hypothetical recovery paths | 150,000 |

## Key findings

![Expected shortfall across market scenarios](figures/portfolio_es_summary.svg)

Covariance-matched Student-t models estimate approximately 30.5% higher 99% expected shortfall than the Gaussian model in the baseline scenario. Under severe hypothetical stress the estimate rises to approximately $77,430. These values are conditional on the chosen scenario parameters and are not market forecasts.

![Out-of-sample VaR exception counts](figures/portfolio_backtest_summary.svg)

All five forecasting models reject formal 99% VaR unconditional coverage. EWMA Student-t achieves the best quantile loss score and closest breach rate to target among the tested models, but remains undercalibrated.

![Importance sampling](figures/importance_sampling.png)

In a controlled Gaussian rare-event experiment, importance sampling reduces empirical RMSE by approximately 85.5× at 200,000 draws over 30 repetitions. This efficiency gain is specific to the experimental design.

## Methodology

- Daily equal-weighted exposure across twelve value-weighted US industry portfolios.
- Gaussian and covariance-matched Student-t direct simulation; historical row bootstrap.
- One-day VaR and expected shortfall at 97.5% and 99%; analytical benchmarks, MCSE and convergence analysis.
- Normal, global financial crisis, COVID-19, 2022 shock and severe hypothetical stress.
- Rolling forecasts, EWMA, Kupiec and Christoffersen tests, binomial tests and quantile loss.
- Circular moving-block bootstrap, risk attribution and sensitivity analysis.
- V-shaped, W-shaped and slow recovery scenarios conditional on specified assumptions.

## Repository guide

| Path | Contents |
|---|---|
| [report_preview.pdf](report_preview.pdf) | Executed Python findings and commented R code appendix |
| [presentation.pptx](presentation.pptx) | Editable 17-slide research presentation |
| [report.Rmd](report.Rmd) | R Markdown document that executes the R engine |
| [python/](python/) | Executed Python analysis |
| [R/](R/) | Corresponding R implementation; runtime validation pending |
| [results/](results/) | Published aggregate research outputs and metadata |
| [figures/](figures/) | Original research charts and summary visualizations |
| [data/](data/) | Data provenance and retrieval instructions |
| [presentation_notes.md](presentation_notes.md) | Presentation speaking guide |

## Reproduce the research

1. Obtain the original **12 Industry Portfolios [Daily]** CSV ZIP from the [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Place it at `data/12_Industry_Portfolios_daily_CSV.zip`. See [data provenance](data/README.md) for the original snapshot hash and data vintage. A newer snapshot can change results.
2. From the repository root, install Python dependencies and run:

```bash
python -m pip install -r requirements.txt
python python/risk_engine.py
```

3. For R, install `rmarkdown` and `knitr` and a XeLaTeX distribution, then render:

```r
rmarkdown::render("report.Rmd")
```

Python results were executed and checked. R source has not yet been runtime-tested. It generates separate R results and figures; independent random streams may produce different Monte Carlo estimates. The PDF contains executed Python results, not a verified R render.

Raw source data and row-level returns/forecast exports are excluded from this public repository pending verification of redistribution terms. They can be generated locally from the source archive.

## Limitations and next steps

Historical crisis windows are retrospective. Portfolio composition, fixed Student-t degrees of freedom, shrinkage, EWMA decay and hypothetical recovery assumptions are documented design choices. All models failed the coverage test, and VaR tests do not establish ES calibration. This is a research prototype, not investment advice, regulatory capital software or a production risk system.

Future extensions: fitted GARCH-t, filtered historical simulation, ES-specific backtesting, portfolio optimization, configurable portfolios and interactive risk dashboards.
