# Round 3 presentation prompts

The main talk has 14 numbered slides, including the cover. Aim for about 9 minutes 45 seconds; the five backup slides are for questions. All five members should speak. The report and portfolio were already submitted; these slides explain that decision.

## 1. Cover · 10 seconds

- Round 2 results, stock decisions, quant strategy, macro position, then risk and implementation.
- Prices are from 27 November; the trades were entered on 28 November.

## 2. Round 2 return and risk · 45 seconds

- We lost 0.651%, or $632,251. The SAA comparison lost 1.994% over the same dates.
- The portfolio recovered after its 20 November low. Its volatility and drawdown were also lower than the SAA comparison.
- Sharpe is annualised from only fourteen daily returns, so it is unstable.

## 3. Tactical deviation · 40 seconds

- We finished 1.343 percentage points ahead of SAA, about $1.30m.
- Stock gains contributed 0.678 point. Holding less of each core ETF saved another 0.665 point, especially through lower DBC exposure.
- Realised TE reached 6.54%, above the earlier 5% limit. This motivates the extra daily checks in Round 3.

## 4. Attribution · 40 seconds

- DBC lost $1.10m, more than the whole portfolio's net loss.
- HPQ, Kroger and Hormel earned about $943,000 together.
- Separate absolute P&L from relative performance: positive stocks and avoiding some ETF losses both helped us beat SAA.

## 5. Keep or close · 60 seconds

- Keep KR and HRL quantities unchanged. Their 3 December results are still ahead, but sharing the date creates concentration risk.
- Trim Adobe to 3.5%; retain roughly half of HPQ after its rise to the earlier valuation reference.
- Close BMY and XOM following their catalyst review and the weaker remaining cases.
- The valuation column shows Round 2 reference values, not newly established fair values.

## 6. Factor rationale · 40 seconds

- Momentum uses total return over the prior year, excluding the latest month.
- ROA means return on assets. It adds an operating-profitability check to price strength.
- Underreaction is a possible explanation for momentum; profitability may reflect durable advantages or risks. Neither guarantees an excess return next month.

## 7. Construction · 45 seconds

- Active Russell 1000 stocks, with financials removed before ranking because ROA is less comparable for banks.
- Rank momentum and ROA, average those ranks equally, then rank the average again.
- EXP8 ≥98 returns 26 stocks because ties are included. Each gets about 0.462% of NAV within the 12% sleeve.
- EQBT reconstitutes monthly. Our actual challenge shares remain frozen.

## 8. Backtest · 50 seconds

- The changing EQBT rule has Sharpe 0.461 versus Russell 1000's 0.647. We are not claiming a standalone advantage.
- The separate full-portfolio replay freezes the current holdings for nineteen sessions. It beats SAA's Sharpe in eleven of eighteen non-overlapping windows, with wide uncertainty.
- A 50% Sharpe haircut is a sensitivity assumption. Joint risk checks set the 12% allocation.

## 9. Quant risks · 35 seconds

- Past winners can reverse together. The rule has experienced monthly losses close to 20%.
- Fifteen technology names overlap with Adobe and SPY. The basket also has accounting and short-history risks.
- Pure momentum is a credible alternative; MQ has no clear statistical lead over it.

## 10. Macro view · 40 seconds

- Baseline: overheating. The latest complete PMI/CPI pair is September: PMI above 50, with CPI inflation above its year-earlier rate.
- October PMI and PCE support inflation pressure. Near-zero CFNAI adds stagflation risk rather than proving that this is already stagflation.
- This is a discretionary defensive macro position around the December Fed and inflation releases.

## 11. Macro holdings · 45 seconds

- 5% SHY for short Treasury income; 3% GLD for gold diversification.
- SHY's 4.55% SEC yield is annualised. A short-horizon price loss can outweigh income.
- We hold more SHY because gold is more volatile. Together they lower estimated whole-portfolio volatility from 9.95% to 9.55%; the replay does not establish an extra Sharpe benefit.
- STIP already supplies inflation-linked exposure. Longer bonds add duration; floating-rate bonds add credit risk.

## 12. Macro risks and monitoring · 50 seconds

- A 100bp short-yield rise plus a 15% gold fall costs roughly 0.54% of total NAV from the macro ETFs alone.
- The whole-portfolio inflation/real-yield shock is worse: −6.94%, versus −0.93% for SAA. This is an assumed scenario, not a forecast.
- SHY signal: core CPI on 10 December or core PCE on 23 December at least 0.4% month-on-month.
- Gold requires BOTH positive three-month CFNAI on 21 December AND published core PCE at or below 3.1% year-on-year on 23 December.
- These signals would prompt an exit if trading were allowed. During the challenge we monitor and record them; the holdings stay frozen.

## 13. Joint risk · 50 seconds

- TE is volatility of the full portfolio's return minus SAA's return, accounting for all cross-correlations.
- Monthly TE is 3.78%, against the 7% limit. Daily estimates are 5.14% and 4.89%; our additional short-history guard gives 6.08%.
- The 6.5% buffer is our own sizing rule. Increasing quant to 14% pushes the stress estimate to 6.73%.
- The ETF core's negative contribution offsets some active risk. The signed contributions sum to 100%.

## 14. Implementation · 35 seconds

- New strategies use 20% of NAV: 12% quant, 5% SHY, 3% gold.
- Funding is roughly 13% of NAV from stock reductions and 7% from proportional core sales. Each core quantity falls about 10.6% before rounding.
- Final book: 30 company stocks, eight ETFs, $18.30 residual cash. Economic NAV includes $68,008.92 earned dividends.

## Backup slides

1. Final holdings and trades: the retained/core/macro quantities and the two closed stocks.
2. Quant holdings: all 26 stock quantities and prices.
3. Sources and methods: report, notebooks, model and underlying sources.
4. Exact Bloomberg FORM expressions.
5. Frozen-period evidence: overlapping and chronological samples, uncertainty intervals and the adverse longer-history result.
