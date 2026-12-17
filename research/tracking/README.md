# Challenge performance

The homepage reads `dist/data/challenge-valuations.csv`,
`dist/data/portfolio-contributions.json` and `dist/data/peer-valuations.json`.
It tracks the confirmed holdings across all three rounds:

| Snapshot | Closing-price basis | Takes over after | Positions |
|---|---|---|---:|
| `opening-positions.json` | 16 October 2026 | Opening valuation | 6 |
| `round2-positions.json` | 6 November 2026 | 6 November close | 12 |
| `round3-positions.json` | 27 November 2026 | 27 November close | 38 |

The Round 3 entry date is 28 November. Its 30 company stocks and eight ETFs
match `research/round-3/results/submission/selected_positions.csv`, including
63,763 HPQ shares. Running an optimizer does not change the tracked quantities.

## NAV and distributions

The series starts at $100 million and stays continuous through each rebalance.
Rows contain `date,nav_usd,source`, using completed trading dates only. The
chart indexes NAV to 100 at inception. There are no external deposits or
withdrawals, fees, taxes or interest on cash.

Daily closes come from Yahoo with automatic dividend adjustment disabled,
rounded to cents. Distributions enter NAV on the ex-date and remain cash or
receivables, without reinvestment. Payment changes their accounting category
without adding income a second time. An ex-date at the rebalance close belongs
to the outgoing quantities; later entitlements use the incoming quantities.

Round 2 has $116.04561 residual cash and an opening NAV of $97,115,068.57561.
The November VGSH and STIP distributions are already included in that budget.
`verified-distributions.json` preserves their issuer-confirmed precision;
`dividend-evidence/` and `nav-reconciliation-2026-11-06.json` record the checks.
Conflicting vendor amounts stop publication.

Round 3 begins with $96,482,817.11 economic NAV: $96,414,808.19 Bloomberg
principal plus $68,008.92 of earned Round 2 dividends. Principal includes
$18.30 cash. The snapshot records cash and receivables separately. Kroger's
$45,323.85 entitlement and Exxon's $22,685.07 survive the stock reductions and
Exxon sale. These balances are carried forward once.

The updater rejects a Meridian rebalance discrepancy above one cent. It checks
entry prices against the common daily feed. A split during a holding period
requires reconciliation; pre-purchase splits are already reflected in the
confirmed entry price and quantity. This matters for the 3 November SCCO
stock distribution and the 20 November SNDK split, both before our purchase.
Missing prices, differing trading dates, stale responses and failed downloads
preserve the saved data. Weekends and exchange holidays add no observations.

`portfolio-contributions.json` carries each ticker's P&L through the rebalances.
Cumulative contributions divide by the initial $100 million; daily contributions
divide by the previous close's NAV. Sold positions keep their earlier P&L and
stop contributing after sale. New positions contribute only after purchase.
The tooltip separates core ETFs, Round 2 stocks, quant sectors and macro ETFs.
Quant sectors combine all 26 stocks by business activity. Every ticker appears
once, so the subgroup totals sum to the portfolio return. The historical
Round 1 contribution export remains available separately.

## Team comparison

All ten official participants appear on the same chart. The public legend and
tooltip use Meridian Capital and stable Team A–I labels. The named directory
below the graph has been removed.

The four original peers have opening snapshots in `peer-positions.json`,
Round 2 in `peer-round2-positions.json`, and Round 3 in
`peer-round3-positions.json`. Those five series retain their existing accounting.
`additional-peer-positions.json` supplies the other five published books.
`extra_peer_prices.py` values actual exchange listings, including EUR, CAD,
UK pence and USD-listed European ETFs. It applies local total-return relatives
and daily USD FX relatives to each published basket and links known rebalances.
GBp prices are divided by 100 before GBP/USD conversion. Cash earns no interest.
Overseas market holidays use the latest close, at most four calendar days old.
Price data are calibrated to each published reference basket, so differences
between Bloomberg and vendor closing prices create no rebalance return.

Trilac has no complete opening quantity record: its line starts on 6 November
at the published rounded $99.09m NAV, indexed to 99.09. Earlier observations are
null, not interpolated. Trilac, BlackHawk, White Rabbit and Quontech have no
confirmed Round 3 update, so their Round 2 books are carried forward and marked
with †. These are estimates of the published holdings, not confirmed current
team performance or the official challenge ranking.

Each peer's round return is linked to its preceding reconstructed closing
index. Published cash or NAV differences do not create chart returns at the
rebalance. Meridian uses its continuous dollar NAV directly.
`peer-distributions.json` supplements vendor events with documented events.
A split during a holding period or an unexpected listing currency stops the
refresh. FX quotes use their own daily session dates, avoiding a one-day shift
from interpreting FX timestamps as New York equity timestamps.
See [the source review](team-coverage-review.md) for public references.

## Updates and local checks

The [weekday workflow](../../.github/workflows/update-prices.yml) runs at
21:37 UTC Monday–Friday. Catch-up checks run Tuesday–Saturday at 00:37,
03:37, 05:17, 08:37, 11:37, 14:37 and 17:37 UTC. GitHub can delay scheduled
runs. Catch-ups skip downloads and deployment once both trackers cover the
latest weekday close. A market holiday can prompt extra checks. Only actual
trading dates enter the series.

If a required close is missing after the short retries, the scheduled run
records a warning and keeps the last verified figures online. The final check
and manual runs surface a missing Meridian close as a failure. Conflicting
quotes and accounting errors still fail immediately. If only peer prices are
late, Meridian can publish independently and later checks retry the comparison.

The workflow values saved snapshots. Check the source pages before adding
a later snapshot.

```bash
python research/tracking/code/update_challenge_prices.py
python research/tracking/code/update_peer_prices.py
python -m unittest discover -s tests -p 'test_*prices.py'
node --test tests/*.test.cjs
```

Either updater accepts `--history-file PATH`, a JSON mapping of ticker to
`closes`, `dividends` and `splits`, for a reproducible run without downloading.
Each security is downloaded from the first snapshot that holds it. Earlier
missing prices and pre-purchase splits cannot block a later purchase; missing
required prices with no previously validated close still stop publication. Peer downloads
use the earliest holding date across the published books.

Downloads validate every recorded entry and rebalance close before returning
history. Requests include a seven-day calendar buffer before the first holding,
then discard pre-holding bars before validation. A missing entry bar or conflicting
response gets up to three fresh requests with wider windows, alternating
Yahoo's query1/query2 endpoints, with cache bypass and short backoff. Prices
are never rescaled to force agreement. A persistent mismatch still fails and
preserves the last published data; the error includes the date and both prices.

`price-history.json` retains the histories from successful, reconciled runs.
If Yahoo later omits an old row or returns a null close, that date keeps its
previously validated price. A conflicting valid price is still rejected, and
no prior close is carried forward to manufacture a new trading day's return.
The seed SNDK closes reproduce its published contributions through 1 December.
The cache is saved only after the full portfolio or peer calculation validates.

The current session is included 30 minutes after its scheduled regular close,
including early closes; missing session metadata retains the 18:00 New York
fallback. Downloads use at most five concurrent requests. A failed peer refresh leaves
the last complete comparison visible and does not stop Meridian's update.

The workflow explicitly deploys Pages after saving a successful main-branch
update. The chart shows the latest completed valuation date; during a US
trading session it continues to show the previous completed close.
