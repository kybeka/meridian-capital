# Macro regime illustration

These three CSVs are the original saved inputs supplied with the TA macro example.
Notebook 3 repeats its lagged PMI/CPI classification and next-month asset comparison.
The asset panel uses IEF for nominal Treasuries, TIP for inflation-linked bonds,
SPY for stocks, LQD for corporate bonds, DBC for commodities and GLD for gold.

The example retains its original macro observations, including the supplied October
CPI entry. Our current diagnosis uses `../macro_history.csv`, where October CPI is
missing, and therefore uses September as the latest complete PMI/CPI pair. The
illustration provides historical context for the asset choices. It does not test
our frozen SHY/GLD positions as a historical regime-switching strategy.
