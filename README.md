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

**Status: adapter and normalized panel contract are ready; entitlement and live schema remain to be confirmed.**

- `wrds_mutual_funds.py` now defines a bounded monthly-return/fund-summary/header query and builds the existing regression columns while retaining funds that disappear before the as-of date.
- Confirm the exact WRDS entitlement first: CRSP stock and Compustat access alone do not reproduce a mutual-fund panel.
- Expand from one cross-section to a dated panel, retain disappeared funds, define share-class aggregation, lag all characteristics, and add market/factor controls.
- Use clustered or Fama-MacBeth-style inference, a frozen specification, robustness by subperiod and objective, and a clearly separated holdout if the analysis is used predictively.

News and options data are not needed for the core question. The live result remains pending confirmation of the exact CRSP mutual-fund library and column schema.

### Credentialed setup

```bash
pip install -r requirements-live.txt
python scripts/check_wrds_access.py
```

At the PC, the first live command is metadata-only:

```bash
python scripts/check_wrds_access.py --live
```

If a candidate mutual-fund profile is complete, create the ignored local panel and run the regression:

```bash
python scripts/prepare_wrds_panel.py --profile quarterly --start 2018-01-01 --end 2024-12-31 --as-of 2024-12-31
python regression.py --input data/private/wrds_small_cap_growth.csv
```

Do not publish or commit WRDS fund-level rows.

## Limitations

- The workbook’s original source date and sampling methodology are not documented in the repository.
- The sample has only 55 observations.
- Statistical association is not causal evidence.
- The condition number is large, so scale and specification sensitivity should be reviewed.
- This is not a portfolio backtest and reports no Sharpe ratio or investment performance.
