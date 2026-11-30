# Round 3 holdings review

Checked on 30 November 2026. All five snapshots use 27 November closing prices;
the new quantities take over after that close. No return is attributed to the
new book before its entry.

| Portfolio | Positions | Cash USD | Published starting NAV USD | Basket minus published NAV USD |
|---|---:|---:|---:|---:|
| Meridian | 38 | 18.30 | 96,482,817.11 | 0.00 |
| Sixfold / Team A | 38 | 3,763.79 | 96,272,670.42 | 0.00 |
| SwissStreet / Team B | 56 | 3,090.43 | 94,810,063.48 | 0.00 |
| Matterhorn / Team C | 41 | 12,638.61 | 96,827,576.89 | 0.00 |
| Rivemont / Team D | 50 | 3,340.17 | 95,026,580.00 | -0.25 |

Meridian's NAV includes $68,008.92 of dividend receivables alongside the stated
cash. Its quantities match the submitted CSV, including 63,763 HPQ shares,
14,382 Adobe shares and unchanged Kroger and Hormel quantities. The recorded
Bloomberg principal is $96,414,808.19.

Sources:

- [Meridian submitted quantities](../round-3/results/submission/selected_positions.csv).
- [Sixfold current holdings](https://sixfold-capital.github.io/performance.html?lang=en#holdings-r3): quantities, closing prices, cash and NAV from its Round 3 table.
- [SwissStreet portfolio description](https://assetmanagement-theta.vercel.app/assets/aistudio/SwissStreet_Round3_Portfolio_Description_59f0c403.pdf): positions and cash on pages 1–2, excluding the repeated trade quantities on pages 2–3.
- [Matterhorn public holdings](https://matterhorncapitalmanagement.com/data/holdings.json): the Round 3 record provides quantities, cash and starting NAV. Prices use the common daily feed. Cash follows its stated Bloomberg balance of $12,638.61.
- [Rivemont live data](https://rivemontcap.netlify.app/js/live-data.js?v=20261130a): Round 3 `positions`, `cash` and `startValue`. The 25-cent difference is preserved within the existing $1 tolerance for peer-published rounding.

All published entry prices were checked against the common daily feed to the
nearest cent. Matterhorn's quantities and feed prices reconcile exactly to
its stated capital. Peer histories retain their earlier reconstructed returns;
their new basket returns are linked at the rebalance.

The source feed records SCCO's 101:100 stock distribution on 3 November and
SNDK's 8:1 split on 20 November. Both precede the 27 November purchase basis,
so their confirmed Round 3 quantities need no conversion at entry. A future
corporate action while held stops the updater for reconciliation.
