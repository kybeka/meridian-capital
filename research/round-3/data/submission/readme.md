# Saved Round 3 inputs

Prices are fixed at **27 November 2026**. The stock and ETF histories are the same saved histories used for the final allocation. No notebook downloads prices or needs a live Bloomberg login.

- `previous_holdings.csv`, `round2_positions.json` and `opening_positions.json`: the recorded books carried into the analysis.
- `entry_prices.csv`: closing prices used for the new quantities.
- `daily_closes.csv` and `dividends.json`: split-consistent price units and cash distributions for the frozen-quantity tests. Cash distributions are not reinvested in those tests.
- `daily_adjusted_prices.csv`: the adjusted daily histories used for current risk and forward risk diagnostics.
- `monthly_total_returns.csv`: the latest sixty completed monthly USD returns, with missing listing history retained. Bloomberg's refreshed total-return histories are used where available; the saved public histories cover additional instruments.
- `monthly_risk_free.csv`: the saved monthly Treasury proxy used for the EQBT statistics and monthly macro diagnostic.
- `replay_monthly_risk_free.csv`: the saved monthly proxy carried into the frozen-portfolio research. Each day uses the previous completed month's daily equivalent.
- `fred_dgs1mo.csv`: daily one-month Treasury yields for October–November, retrieved from [FRED](https://fred.stlouisfed.org/series/DGS1MO) on 29 November. Notebook 1 converts the annual yield into a geometric daily proxy and reproduces the report's rounded Round 2 Sharpe figures.
- `screen_membership.csv`: current equal-weight memberships for the exported signals and basket sizes.
- `bloomberg/`: the eleven original EQBT exports, the MQ passing-list cell snapshot, the refreshed quant values workbook and macro workbook. The original MQ export is a cell snapshot because its original holdings workbook was no longer available at the supplied path.
- `macro_history.csv`: the parsed macro observations. October year-on-year CPI is missing; the notebooks use September's complete PMI/CPI pair.
- `sources.json`: dated macro and issuer readings and their original links. CFNAI is a revised series.
- `round2_discount_rate_scenarios.csv` and `round2_dividend_models.csv`: the earlier valuation sensitivities used in the stock review. Full calculations remain in the Round 2 notebooks.
- `stock_decisions.csv`, `assumptions.json` and `stress_assumptions.csv`: our decisions and assumptions. Stress returns and monitoring thresholds are judgments, with no assigned probabilities.
- `earlier_comparison_positions.csv`: the earlier allocation used as a comparison case. It is not the implemented book.

The original SAA weights remain the benchmark. Current stock choices are applied retrospectively in the frozen-holding tests. Historical EQBT returns use changing constituents; the exports do not provide a full historical constituent and fundamental-vintage archive.

- `macro_regime_example/`: the three original TA regime-example CSVs used to reproduce the illustrative asset Sharpe and t-statistics in Notebook 3. Its original macro observations are separate from our current-diagnosis series.
