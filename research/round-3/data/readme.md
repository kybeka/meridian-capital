# Round 3 inputs

The four final notebooks use this single input folder. The cutoff is 27 November 2026; dates are stored in the data and assumptions rather than in separate version folders.

- `assumptions.json` is the only JSON file: portfolio settings, benchmark weights, dated source observations and source links.
- `securities.csv` combines entry prices, security names and screen memberships. Opening and Round 2 holdings are read from the existing files in `research/tracking/`.
- Daily closes, adjusted prices, monthly total returns and the three risk-free series retain their distinct frequencies and return conventions. They support the reported performance, risk and frozen-holdings comparisons.
- `corporate_actions.csv` contains cash dividends and split notes. Saved closes and dividend amounts already use consistent post-split units; splits are documented rather than applied again. Dividends stay in cash in frozen-holdings tests.
- `bloomberg/` contains one workbook with the eleven EQBT backtests on separate sheets, and the 26-stock MQ screen as CSV. All monthly observations were compared with the original exports before deleting the separate files. `strategies.csv` identifies each tested rule, its sheet and original export name.
- `macro_history.csv` supports the current diagnosis. The separate `macro_regime_example/` tables reproduce the classroom illustration; its revised observations are not a real-time backtest of the selected SHY/GLD allocation.
- The stock decisions, earlier valuation sensitivities, stress assumptions and one withdrawn allocation preserve the comparisons explained in the final notebooks.

No live Bloomberg login or price download is required. The remaining files support the final analysis; exploratory policy snapshots, duplicate holdings and unused exports have been deleted.
