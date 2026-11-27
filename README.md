# Monte Carlo Risk Engine

**Portfolio edition — Mahdi Haddad**

Financial risk research using daily US industry returns, Monte Carlo simulation, stress testing and out-of-sample model validation. This portfolio edition showcases collaborative research.

## Research highlights

- 26,338 source observations across 12 industry portfolios; 9,254 daily observations in the modern analysis.
- Hypothetical $1 million equal-weighted industry portfolio.
- Two million core Gaussian and Student-t simulation draws across five scenarios.
- 8,254 out-of-sample trading days and five VaR forecasting models.
- Rare-event importance sampling, block-bootstrap parameter uncertainty, sensitivity analysis and crisis recovery simulation.

| Scenario | Gaussian 99% daily ES | Student-t 99% daily ES |
|---|---:|---:|
| Normal | $19,750 | $25,770 |
| Global financial crisis | $37,120 | $47,240 |
| COVID-19 | $43,000 | $55,840 |
| 2022 shock | $30,660 | $39,250 |
| Hypothetical severe crisis | $60,190 | $77,430 |

All five models failed formal 99% VaR coverage tests. EWMA Student-t had the best quantile score among the candidates. Importance sampling reduced empirical RMSE by approximately 85.5× in the specified Gaussian rare-event experiment, not universally.

## Reproduction

Data source: [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), **12 Industry Portfolios [Daily]**, value-weighted returns. Download the CSV ZIP and place it at `data/12_Industry_Portfolios_daily_CSV.zip`. The original analysis used the snapshot through September 2026; newer snapshots may differ. Raw data is not redistributed pending verification of source terms.

Python: `python -m pip install -r requirements.txt`, then `python python/risk_engine.py` from the repository root.

R: install rmarkdown and knitr and a XeLaTeX distribution, then render `report.Rmd`. Python findings were executed; R runtime validation remains pending. Results are research estimates, not investment advice or a production/regulatory risk system.
