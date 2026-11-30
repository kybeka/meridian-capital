# Public team holdings coverage

Checked 30 November 2026. The [official directory](https://sites.google.com/view/assetmanagementchallenge2026/home) lists ten teams. Our five-series chart covers half the field. Third place on that chart means third among those five public-price reconstructions; it is not a whole-challenge rank or the course's risk-adjusted grading result.

| Team | Latest holdings found | Positions | Performance chart |
|---|---|---:|---|
| Meridian Capital | Round 3, 27 November | 38 | Included |
| Matterhorn Capital | Round 3, 27 November | See directory | Included |
| Rivemont Capital | Round 3, 27 November | See directory | Included |
| Sixfold Capital | Round 3, 27 November | See directory | Included |
| SwissStreet | Round 3, 27 November | See directory | Included |
| Duck Capital Partners | Round 3, 27 November | 55 | Accounting extension needed |
| Trilac Capital | Round 2, 6 November | 13 | Round 3 missing |
| BlackHawk Capital | Round 2, 6 November | 12 | Round 3 missing; foreign currency positions |
| White Rabbit Capital | Round 2, 6 November | 12 | Round 3 missing; foreign currency/listing coverage |
| Quontech | Round 2, 6 November | 12 | Tracker explicitly ends 27 November |

## Newly located holdings

**Duck Capital Partners.** The [strategy page](https://gonneg.wixsite.com/duck/our-strategies) links all three reports. Round 3, Section 8.1, gives 55 positions: IVV, HEFA, IEMG, AGG, VTIP, IAU and CMOD LN; TBF; and 47 equal-sized quality/momentum/low-volatility stocks. TBF is 15% of NAV. The report lists $7,693 cash and a $95,185,917 portfolio, both rounded to whole dollars. The Round 2 book includes UCG IM, KBC BB and ABN NA in EUR. A complete inception-to-date curve requires actual local listing histories, USD conversion, distributions and rebalance reconciliation. Our current USD-listed peer updater does not implement those cross-currency books. No synthetic US substitute is used for them.

**Trilac Capital.** The [site's embedded page](https://sites.google.com/view/trilac-capital) is dated 16 November. Its 6 November book contains VTI, VEA, VWO, IEF, BNDX, TIP, GLD, BCI, IBIT, KBR, MMS, SAIC and FDS, plus $1,228.64 cash. IEF, BNDX and TIP quantities are fractional. It reports −0.91% for Round 1 through 6 November. Reports/code remain labelled “Link coming soon” and Round 3 is described as future work. This older return does not provide a current ranking.

**BlackHawk Capital.** The [Round 2 report](https://amg-challenge.github.io/blackhawk-capital/BlackHawk_Capital_Round2_Report1.pdf), Table 18, contains VOO, VTV, IEFA, EEM, IEF, IGSB, GLD, DBC, VZ, CNR CN, SAN FP and KBR, plus $1,156 cash. Canadian National and Sanofi trade in CAD and EUR respectively. The public site's links and the repository's main-branch file tree contain Round 1 and Round 2 material; no Round 3 book was found.

**White Rabbit Capital.** The [portfolio page](https://white-rabbit-capital.netlify.app/) publishes exact Round 2 quantities and $300.84 cash. Its stocks are Talanx, UniCredit and Imperial Brands, alongside ACWV, MXWO LN, IWVL LN, IEMG, IEI, IEF, VTIP, CMOD LN and ZGLDUS SW. Trading currencies include EUR, GBp and USD. GBp means pence, requiring division by 100 before GBP-to-USD conversion. Round 3 remains labelled “Scheduled”.

**Quontech.** Its [public configuration](https://github.com/davidrizzi/quontech/blob/main/data/portfolio_config.json) contains exact opening and Round 2 quantities, including fractional bond ETF shares. The latest book holds IVV, VEA, XLV, XLE, TIP, SHY, IGSB, GLD, PDBC, DG, CHWY and MU, plus $528.07 cash. Its [performance JSON](https://davidrizzi.github.io/quontech/data/portfolio_performance.json) reports $95,429,558.56 and −4.57% through 27 November. It explicitly sets `holdings_status` to `frozen_awaiting_next_period` and `holdings_valid_until` to 27 November. Its return method scales vendor price relatives to Bloomberg reference baskets. It is recorded as a separately reported result, not spliced into our common-price chart.

## Reuse and limitations

`dist/data/team-directory.json` contains exact quantities transcribed from the above sources, their trading currencies, source links, dates and chart coverage. `dist/data/team-holdings.csv` is the matching download. The directory retains all five already tracked teams' Round 3 quantities as well.

The directory is a dated manual review. The scheduled price workflow updates the five-series chart; it does not discover holdings changes on other websites. A later review should replace older directory snapshots only when a new dated book is published. Foreign listings must retain their listing and currency: CMOD LN, ZGLDUS SW and European stocks cannot be replaced with similarly named US securities.

The course performance page exposes no usable full-field results table at this check. Missing public Round 3 books prevent a verified current rank across all ten teams. No missing return is inferred from an older allocation.
