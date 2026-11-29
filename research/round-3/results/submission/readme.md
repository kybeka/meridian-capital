# Round 3 results

These tables are recalculated by the four submission notebooks. The implemented allocation is in `selected_positions.csv`, with trades in `trades.csv` and Bloomberg target quantities in `bloomberg_positions.csv`.

`Meridian_Round3_Model.xlsx` is the final seven-sheet Excel model. It uses the same quantities and saved financial results. The notebook runner preserves that workbook and recalculates the companion tables for comparison.

The main groups of tables are:

- Round 2 NAV, performance and attribution.
- Quant passing list and all eleven EQBT comparisons.
- Macro monthly exposure diagnostics and full-portfolio comparisons.
- Risk sizing, the final book, covariance sensitivities and risk contributions.
- Frozen nineteen-session windows, other holding lengths, every non-overlapping offset and paired block intervals.
- The long frozen control, forward risk checks and assumed stress returns.

The reported one-month VaR uses a zero-mean Gaussian approximation. The short-history guard depends on assumed volatility ceilings. Neither gives a guaranteed maximum loss.

The frozen-window results do not establish an independent future Sharpe advantage. They reuse historical data and today's selected companies. The long frozen control and standalone MQ backtest contain adverse evidence.

`macro_regime_context.csv` contains the TA-example overheating Sharpe ratios, t-statistics and observation counts recalculated in Notebook 3.
