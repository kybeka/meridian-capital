# Public team holdings coverage

Checked 30 November 2026. The [official directory](https://sites.google.com/view/assetmanagementchallenge2026/home) lists ten teams. The original review covered five reconstructed portfolios. The chart now includes all ten, using the estimated carry-forward method described below. It is not the official risk-adjusted grading result.

| Team | Latest holdings found | Positions | Performance chart |
|---|---|---:|---|
| Meridian Capital | Round 3, 27 November | 38 | Included |
| Matterhorn Capital | Round 3, 27 November | 41 | Included |
| Rivemont Capital | Round 3, 27 November | 50 | Included |
| Sixfold Capital | Round 3, 27 November | 38 | Included |
| SwissStreet | Round 3, 27 November | 56 | Included |
| Duck Capital Partners | Round 3, 27 November | 55 | Included, currency-adjusted |
| Trilac Capital | Round 2, 6 November | 13 | Included; older holdings estimate |
| BlackHawk Capital | Round 2, 6 November | 12 | Included; older holdings estimate |
| White Rabbit Capital | Round 2, 6 November | 12 | Included; older holdings estimate |
| Quontech | Round 2, 6 November | 12 | Included; older holdings estimate |

## Newly located holdings

**Duck Capital Partners.** The [strategy page](https://gonneg.wixsite.com/duck/our-strategies) links all three reports. Round 3, Section 8.1, gives 55 positions: IVV, HEFA, IEMG, AGG, VTIP, IAU and CMOD LN; TBF; and 47 equal-sized quality/momentum/low-volatility stocks. TBF is 15% of NAV. The report lists $7,693 cash and a $95,185,917 portfolio, both rounded to whole dollars. The Round 2 book includes UCG IM, KBC BB and ABN NA in EUR. A complete inception-to-date curve requires actual local listing histories, USD conversion, distributions and rebalance reconciliation. The currency-aware updater now implements those cross-currency books. No synthetic US substitute is used for them.

**Trilac Capital.** The [site's embedded page](https://sites.google.com/view/trilac-capital) is dated 16 November. Its 6 November book contains VTI, VEA, VWO, IEF, BNDX, TIP, GLD, BCI, IBIT, KBR, MMS, SAIC and FDS, plus $1,228.64 cash. IEF, BNDX and TIP quantities are fractional. It reports −0.91% for Round 1 through 6 November. Reports/code remain labelled “Link coming soon” and Round 3 is described as future work. This older return does not provide a current ranking.

**BlackHawk Capital.** The [Round 2 report](https://amg-challenge.github.io/blackhawk-capital/BlackHawk_Capital_Round2_Report1.pdf), Table 18, contains VOO, VTV, IEFA, EEM, IEF, IGSB, GLD, DBC, VZ, CNR CN, SAN FP and KBR, plus $1,156 cash. Canadian National and Sanofi trade in CAD and EUR respectively. The public site's links and the repository's main-branch file tree contain Round 1 and Round 2 material; no Round 3 book was found.

**White Rabbit Capital.** The [portfolio page](https://white-rabbit-capital.netlify.app/) publishes exact Round 2 quantities and $300.84 cash. Its stocks are Talanx, UniCredit and Imperial Brands, alongside ACWV, MXWO LN, IWVL LN, IEMG, IEI, IEF, VTIP, CMOD LN and ZGLDUS SW. Trading currencies include EUR, GBp and USD. GBp means pence, requiring division by 100 before GBP-to-USD conversion. Round 3 remains labelled “Scheduled”.

**Quontech.** Its [public configuration](https://github.com/davidrizzi/quontech/blob/main/data/portfolio_config.json) contains exact opening and Round 2 quantities, including fractional bond ETF shares. The latest book holds IVV, VEA, XLV, XLE, TIP, SHY, IGSB, GLD, PDBC, DG, CHWY and MU, plus $528.07 cash. Its [performance JSON](https://davidrizzi.github.io/quontech/data/portfolio_performance.json) reports $95,429,558.56 and −4.57% through 27 November. It explicitly sets `holdings_status` to `frozen_awaiting_next_period` and `holdings_valid_until` to 27 November. Its return method scales vendor price relatives to Bloomberg reference baskets. It is recorded as a separately reported result, not spliced into our common-price chart.

## Chart update, 1 December 2026

At the user's request, all ten portfolios are now plotted together with Team A–I
aliases for peers. The named holdings directory below the graph was removed.
All source quantities remain in the repository. Duck's overseas holdings are
now covered through the currency-aware price calculation. The missing Round 3
books for Trilac, BlackHawk, White Rabbit and Quontech are carried forward as
explicit estimates, marked † in the chart.

`additional-peer-positions.json` contains the five added books and their source
links. Exact initial quantities are available for Duck, BlackHawk, White Rabbit
and Quontech. Trilac starts at its rounded published 6 November NAV of $99.09m;
no earlier daily curve is invented. Its 6 November quantity record is valued
with that day's public closes to determine weights.

Additional portfolios use actual exchange listings and daily local price/FX
relatives anchored to their published reference baskets. Known rebalances are
linked without index jumps. USD-listed London/Swiss ETFs retain their own
prices. EUR and CAD equities use USD-per-local-currency FX; UK pence are divided
by 100 before GBP conversion. Dividends enter on their ex-dates. Local holidays
can use a close no more than four calendar days old. Foreign dividend balances
remain valued in their local currency until the next known portfolio snapshot;
the public sources do not establish payment-day conversion choices.

The official full-field ranking remains unknown. The chart compares public
holdings estimates and should not be described as the official grading result.
