# Team comparison

The homepage follows Meridian, Sixfold, SwissStreet, Matterhorn and Rivemont
from the 16 October 2026 close through the three challenge rounds. The chart shows each team’s published name. Opening snapshots, Round 2 snapshots and Round
3 snapshots remain separate, dated files in this folder.

Round 3 holdings were checked on 30 November against each team's public
portfolio table or data file. Their common price basis is the 27 November
close. [The source review](round3-holdings-review.md) records counts, cash,
published capital and the small Rivemont rounding difference.

Prices use the same unadjusted daily-close feed for all teams. Dividends accrue
on the ex-date, cash earns zero, and fees and taxes are zero. Each round's
percentage return is linked to the preceding reconstructed index. Differences
between a published rebalance NAV and our reconstructed basket do not produce
an investment gain or loss. The unscaled basket and difference are retained in
`rebalance_reconciliation` beside each series.

The chart uses complete, common valuation dates only and starts every portfolio
at 100. Missing or conflicting data leave the preceding comparison intact.
This reconstruction can differ from official Bloomberg performance.

Run `python research/tracking/code/update_peer_prices.py` to refresh, or add `--history-file
PATH` to use previously downloaded responses. Accounting tests are included in
`python -m unittest discover -s tests -p 'test_*prices.py'`.
