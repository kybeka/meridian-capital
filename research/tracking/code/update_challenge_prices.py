"""Value confirmed holdings from Yahoo daily closes; never replace the opening NAV."""
import argparse
import csv
import io
import json
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
NY = ZoneInfo('America/New_York')


class MissingClose(ValueError):
    """A required trading day's quote is unavailable after checking saved prices."""


def non_security_balance(snapshot):
    balances = [snapshot['cash_usd'], snapshot.get('receivables_usd', 0)]
    if any(not math.isfinite(value) or value < 0 for value in balances):
        raise ValueError('Invalid snapshot cash or receivables')
    return sum(balances)


def split_during_holding(event, start, end):
    if event.get('date') is None:
        return True
    day = datetime.fromtimestamp(event['date'], NY).date().isoformat()
    return start < day and (end is None or day <= end)


def apply_verified_distributions(ticker, history, ledger):
    """Keep documented precision when Yahoo reports the same event to three decimals."""
    dividends = history['dividends'].copy()
    for event in ledger:
        if event['ticker'] != ticker:
            continue
        amount = event['amount']
        day = event['ex_date']
        if not math.isfinite(amount) or amount < 0:
            raise ValueError(f'{ticker}: invalid verified distribution on {day}')
        if day in dividends:
            vendor = dividends[day]
            exact_match = math.isclose(vendor, amount, rel_tol=0, abs_tol=1e-8)
            rounded_match = math.isclose(vendor, round(amount, 3), rel_tol=0, abs_tol=1e-8)
            if not exact_match and not rounded_match:
                raise ValueError(f'{ticker}: vendor distribution {vendor} and documented amount {amount} conflict on {day}')
        dividends[day] = amount
    return {**history, 'dividends': dividends}


def calculate(positions, histories):
    opening = positions['reference_date']
    dates = None
    for ticker, history in histories.items():
        if history['splits']:
            raise ValueError(f'{ticker}: split detected; reconcile shares and price basis before updating')
        available = set(history['closes'])
        if not available:
            raise MissingClose(f'{ticker}: no completed daily closes returned')
        if dates is None:
            dates = available
        elif dates != available:
            raise MissingClose('ETF trading dates do not match; refusing a partial valuation')
    balance = non_security_balance(positions)
    initial = balance + sum(p['shares'] * p['price'] for p in positions['positions'].values())
    if abs(initial - positions['capital_usd']) > .01:
        raise ValueError('Opening holdings and cash do not reconcile')
    rows = [(opening, f'{initial:.2f}', 'User-confirmed Bloomberg holdings at closing prices')]
    for day in sorted(d for d in dates if d > opening):
        nav = balance
        for ticker, holding in positions['positions'].items():
            history = histories[ticker]
            # Ex-date entitlements remain in NAV as receivables, without reinvestment.
            distributions = sum(amount for ex_date, amount in history['dividends'].items() if opening < ex_date <= day)
            nav += holding['shares'] * (round(history['closes'][day], 2) + distributions)
        rows.append((day, f'{nav:.2f}', 'USD closes rounded to cents plus cash and issuer-verified distributions'))
    return rows


def contributions(positions, histories, rows):
    """Attribute fixed-share Round 1 P&L, including ex-date receivables."""
    tickers = list(positions['positions'])
    if set(tickers) != {'SPY', 'EEMV', 'DBC', 'VGSH', 'SCHD', 'STIP'}:
        raise ValueError('Contribution export is restricted to the published Round 1 ETFs')
    opening = positions['reference_date']
    initial = positions['capital_usd']
    previous = {t: p['shares'] * p['price'] for t, p in positions['positions'].items()}
    original = previous.copy()
    previous_nav = initial
    output = []
    for day, nav, _ in rows:
        if day > '2026-11-06':
            break
        values = original.copy() if day == opening else {
            t: positions['positions'][t]['shares'] * (round(histories[t]['closes'][day], 2) + sum(
                amount for ex, amount in histories[t]['dividends'].items() if opening < ex <= day
            )) for t in tickers
        }
        total = positions['cash_usd'] + sum(values.values())
        if abs(total - float(nav)) > .011:
            raise ValueError('Contribution values do not reconcile to portfolio NAV')
        output.append({'date': day, 'nav_usd': float(nav),
            'since': {t: (values[t] - original[t]) / initial * 100 for t in tickers},
            'daily': {t: (values[t] - previous[t]) / previous_nav * 100 for t in tickers}})
        previous, previous_nav = values, total
    return {'tickers': tickers, 'reference_date': opening, 'rows': output}


def calculate_timeline(snapshots, histories, link_rounds=False):
    """Value each confirmed basket over its holding period and carry attributed P&L."""
    if not snapshots or any(b['reference_date'] <= a['reference_date'] for a, b in zip(snapshots, snapshots[1:])):
        raise ValueError('Holding snapshots must be in chronological order')
    initial = snapshots[0]['capital_usd']
    tickers = list(dict.fromkeys(t for snapshot in snapshots for t in snapshot['positions']))
    cumulative = {t: 0.0 for t in tickers}
    rows, attribution, boundaries = [], [], []
    for index, snapshot in enumerate(snapshots):
        start = snapshot['reference_date']
        end = snapshots[index + 1]['reference_date'] if index + 1 < len(snapshots) else None
        selected = {}
        for ticker, holding in snapshot['positions'].items():
            if any(not math.isfinite(holding[k]) or holding[k] <= 0 for k in ('shares', 'price')):
                raise ValueError(f'{ticker}: invalid holding')
            history = histories[ticker]
            close = history['closes'].get(start)
            validate_reference_price(ticker, start, holding['price'], close)
            selected[ticker] = {**history,
                'splits': [event for event in history['splits'] if split_during_holding(event, start, end)],
                'closes': {
                d: v for d, v in history['closes'].items() if d >= start and (end is None or d <= end)
            }}
        balance = non_security_balance(snapshot)
        basket = balance + sum(p['shares'] * p['price'] for p in snapshot['positions'].values())
        if abs(basket - snapshot['capital_usd']) > (1 if link_rounds else .011):
            raise ValueError('Snapshot holdings and cash do not reconcile to published capital')
        phase_rows = calculate({**snapshot, 'capital_usd': basket}, selected)
        scale = 1.0
        if rows:
            if rows[-1][0] != start:
                raise ValueError('Missing rebalance close')
            prior_nav = float(rows[-1][1])
            if not link_rounds and abs(prior_nav - basket) > .011:
                raise ValueError('Rebalance would create an unexplained NAV jump')
            scale = prior_nav / basket if link_rounds else 1.0
            boundaries.append({'date': start, 'prior_nav_usd': prior_nav,
                'published_basket_usd': round(basket, 2), 'difference_usd': round(basket-prior_nav, 2)})
        previous_values = {t: h['shares'] * h['price'] for t, h in snapshot['positions'].items()}
        previous_nav = basket * scale
        for day, _, source in phase_rows:
            if day == start and index:
                continue
            values = {t: h['shares'] * (h['price'] if day == start else
                round(selected[t]['closes'][day], 2) + sum(v for ex, v in selected[t]['dividends'].items() if start < ex <= day))
                for t, h in snapshot['positions'].items()}
            nav = (balance + sum(values.values())) * scale
            pnl = {t: (values.get(t, 0)-previous_values.get(t, 0))*scale for t in tickers}
            for ticker in tickers:
                cumulative[ticker] += pnl[ticker]
            if abs(initial + sum(cumulative.values()) - nav) > .011:
                raise ValueError('Attributed P&L does not reconcile to NAV')
            rows.append((day, f'{nav:.2f}', source))
            attribution.append({'date': day, 'nav_usd': round(nav, 2),
                'since': {t: cumulative[t]/initial*100 for t in tickers},
                'daily': {t: pnl[t]/previous_nav*100 for t in tickers}})
            previous_values, previous_nav = values, nav
    return rows, {'reference_date': snapshots[0]['reference_date'], 'tickers': tickers,
        'rebalance_dates': [s['reference_date'] for s in snapshots[1:]], 'rows': attribution}, boundaries


def completed_session(now, metadata):
    regular_end = metadata.get('currentTradingPeriod', {}).get('regular', {}).get('end')
    if regular_end is None:
        return now.hour >= 18
    session_end = datetime.fromtimestamp(regular_end, NY)
    return session_end.date() == now.date() and now >= session_end + timedelta(minutes=30)


def validate_reference_price(ticker, day, expected, observed):
    if observed is None or abs(round(observed, 2) - expected) > .011:
        raise ValueError(
            f'{ticker} on {day}: snapshot price {expected!r} '
            f'differs from feed close {observed!r}')


def parse_history(ticker, opening, now, result, cached_history=None):
    if result['meta'].get('currency') != 'USD':
        raise ValueError(f'{ticker}: unexpected currency')
    cached_history = cached_history or {}
    cached_closes = cached_history.get('closes', {})
    if any(not math.isfinite(v) or v <= 0 for v in cached_closes.values()):
        raise ValueError(f'{ticker}: invalid saved close')
    closes = {}
    for stamp, price in zip(result.get('timestamp', []), result['indicators']['quote'][0]['close']):
        date = datetime.fromtimestamp(stamp, NY).date()
        if date.isoformat() < opening:
            continue
        # Allow the regular-session closing bar to settle, including early closes.
        if date > now.date() or (date == now.date() and not completed_session(now, result['meta'])):
            continue
        if price is None or not math.isfinite(price) or price <= 0:
            if date.isoformat() not in cached_closes:
                error = MissingClose if price is None else ValueError
                raise error(f'{ticker}: invalid close on {date}')
            price = cached_closes[date.isoformat()]
        saved = cached_closes.get(date.isoformat())
        if saved is not None and abs(round(price, 2) - round(saved, 2)) > .011:
            raise ValueError(f'{ticker} on {date}: feed close {price!r} conflicts with validated close {saved!r}')
        closes[date.isoformat()] = price
    for day, price in cached_closes.items():
        date = datetime.fromisoformat(day).date()
        if day >= opening and date < now.date():
            closes.setdefault(day, price)
    events = result.get('events', {})
    dividends = {**cached_history.get('dividends', {}),
        **{datetime.fromtimestamp(v['date'], NY).date().isoformat(): v['amount'] for v in events.get('dividends', {}).values()}}
    if any(not math.isfinite(v) or v < 0 for v in dividends.values()):
        raise ValueError(f'{ticker}: invalid dividend')
    split_events = {str(v['date']): v for v in cached_history.get('splits', [])}
    split_events.update({str(v['date']): v for v in events.get('splits', {}).values()})
    splits = [v for v in split_events.values() if datetime.fromtimestamp(v['date'], NY).date().isoformat() > opening]
    return {'closes': closes, 'dividends': dividends, 'splits': splits}


def fetch_history(ticker, opening, now, reference_prices=None, cached_history=None):
    for attempt, host in enumerate(('query1', 'query2', 'query1')):
        # Include a calendar buffer so a provider's range boundary cannot omit the entry bar.
        first_day = datetime.fromisoformat(opening) - timedelta(days=(7, 14, 31)[attempt])
        start = int(first_day.replace(tzinfo=NY).timestamp())
        url = (f'https://{host}.finance.yahoo.com/v8/finance/chart/{ticker}'
               f'?period1={start}&period2={int(now.timestamp())}&interval=1d'
               f'&events=div%2Csplits&includeAdjustedClose=false&_={time.time_ns()}')
        try:
            request = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0', 'Cache-Control': 'no-cache', 'Pragma': 'no-cache'})
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.load(response)['chart']['result'][0]
            history = parse_history(ticker, opening, now, result, cached_history)
            for day, expected in reference_prices or []:
                try:
                    validate_reference_price(ticker, day, expected, history['closes'].get(day))
                except ValueError as exc:
                    raise ValueError(f'{exc}; returned dates: {sorted(history["closes"])}') from exc
            return history
        except Exception as exc:
            if attempt == 2:
                if isinstance(exc, ValueError):
                    raise
                raise RuntimeError(f'{ticker}: price download failed after three fresh requests') from exc
            print(f'{ticker}: {exc}; retrying a fresh price response ({attempt + 2}/3)', file=sys.stderr)
            time.sleep(2 ** attempt)


def holding_reference_prices(snapshots):
    references = {}
    for snapshot in snapshots:
        for ticker, holding in snapshot['positions'].items():
            references.setdefault(ticker, []).append((snapshot['reference_date'], holding['price']))
    return references


def holding_start_dates(snapshots):
    starts = {}
    for snapshot in snapshots:
        for ticker in snapshot['positions']:
            starts[ticker] = min(starts.get(ticker, snapshot['reference_date']), snapshot['reference_date'])
    return starts


def fetch_histories(tickers, opening, now, start_dates=None, reference_prices=None, cached_histories=None):
    tickers = sorted(tickers)
    start_dates = start_dates or {}
    reference_prices = reference_prices or {}
    cached_histories = cached_histories or {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        responses = pool.map(lambda ticker: fetch_history(
            ticker, start_dates.get(ticker, opening), now, reference_prices.get(ticker),
            cached_histories.get(ticker)), tickers)
        return dict(zip(tickers, responses))


def load_price_cache():
    path = ROOT / 'research/tracking/price-history.json'
    return json.loads(path.read_text())['histories'] if path.exists() else {}


def save_price_cache(histories, through):
    path = ROOT / 'research/tracking/price-history.json'
    state = {'validated_through': through,
        'basis': 'Completed USD daily closes; distributions checked against the documented issuer ledger. Missing older feed bars retain their previously validated closes.',
        'histories': {**load_price_cache(), **histories}}
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2, sort_keys=True) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--history-file', type=Path)
    args = parser.parse_args()
    snapshots = [json.loads((ROOT / f'research/tracking/{name}').read_text()) for name in
                 ('opening-positions.json', 'round2-positions.json', 'round3-positions.json')]
    positions = snapshots[0]
    ledger = json.loads((ROOT / 'research/tracking/verified-distributions.json').read_text())
    now = datetime.now(NY)
    tickers = {ticker for snapshot in snapshots for ticker in snapshot['positions']}
    saved = json.loads(args.history_file.read_text()) if args.history_file else None
    downloaded = saved if saved is not None else fetch_histories(
        tickers, positions['reference_date'], now, holding_start_dates(snapshots),
        holding_reference_prices(snapshots), load_price_cache())
    histories = {ticker: apply_verified_distributions(ticker,
        downloaded[ticker], ledger
    ) for ticker in sorted(tickers)}
    rows, attribution, _ = calculate_timeline(snapshots, histories)
    if (now.date() - datetime.fromisoformat(rows[-1][0]).date()).days > 4:
        raise ValueError('Latest complete valuation is stale; preserving published data')
    output = ROOT / 'dist/data/challenge-valuations.csv'
    old = list(csv.DictReader(io.StringIO(output.read_text())))
    if old and rows[-1][0] < old[-1]['date']:
        raise ValueError('Downloaded history ends before the published series')
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(['date', 'nav_usd', 'source'])
    writer.writerows(rows)
    groups = json.loads((ROOT / 'research/tracking/contribution-groups.json').read_text())
    grouped_tickers = [ticker for group in groups for item in group['items'] for ticker in item['tickers']]
    if len(grouped_tickers) != len(set(grouped_tickers)) or set(grouped_tickers) != set(attribution['tickers']):
        raise ValueError('Contribution groups must cover every ticker exactly once')
    attribution['groups'] = groups
    attribution_path = ROOT / 'dist/data/portfolio-contributions.json'
    attribution_temp = attribution_path.with_suffix('.tmp')
    attribution_temp.write_text(json.dumps(attribution, indent=2) + '\n')
    temporary = output.with_suffix('.tmp')
    temporary.write_text(buffer.getvalue())
    temporary.replace(output)
    attribution_temp.replace(attribution_path)
    if not args.history_file:
        save_price_cache(histories, rows[-1][0])
    print(f'Validated {len(rows)} valuations through {rows[-1][0]}')


if __name__ == '__main__':
    main()
