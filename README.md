# Small-Cap Growth Fund Returns Regression

A compact cross-sectional regression of mutual-fund three-year returns on fund size, size squared, expense ratio, turnover, age, and volatility.

This repository is best understood as a reproducible spreadsheet analysis artifact, not an application or trading strategy. The extensionless source file has been normalized to `regression.py`, dependencies are declared, and explicit result tables are committed.

## Verified result

The bundled `.xls` workbook contains 55 complete observations used by the model. OLS with HC1 robust standard errors produced:

- R²: 0.343
- adjusted R²: 0.261
- log fund-size coefficient: 0.0495
- log fund-size z-statistic: 3.868
- log fund-size p-value: approximately 0.00011
- all other listed regressors: not statistically significant at 5%

The workbook has only one observed `lipper_class` value (`SCGE`), so a category fixed-effect model is not separately identified; the code reports that fixed effects were not applied.

See [`results/README.md`](results/README.md) for the complete coefficient, VIF, influence, and summary artifacts.

## Reproduce

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python regression.py
```

## Real-data upgrade assessment

**Status: high feasibility if the WRDS subscription includes the CRSP Survivor-Bias-Free US Mutual Fund Database.**

- Replace the undocumented workbook with point-in-time fund returns, total net assets, expenses, turnover, inception/age, objective codes, and dead-fund records from the mutual-fund database.
- Confirm the exact WRDS entitlement first: CRSP stock and Compustat access alone do not reproduce a mutual-fund panel.
- Expand from one cross-section to a dated panel, retain disappeared funds, define share-class aggregation, lag all characteristics, and add market/factor controls.
- Use clustered or Fama-MacBeth-style inference, a frozen specification, robustness by subperiod and objective, and a clearly separated holdout if the analysis is used predictively.

News and options data are not needed for the core question. The current script has no WRDS loader, so this is a documented next research phase rather than a completed real-data result.

## Limitations

- The workbook’s original source date and sampling methodology are not documented in the repository.
- The sample has only 55 observations.
- Statistical association is not causal evidence.
- The condition number is large, so scale and specification sensitivity should be reviewed.
- This is not a portfolio backtest and reports no Sharpe ratio or investment performance.
