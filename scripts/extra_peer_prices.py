"""Estimate additional public portfolios using their actual listings and USD FX rates."""
import json
import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo

FX = {'EUR':'EURUSD=X','CAD':'CADUSD=X','GBp':'GBPUSD=X'}


def market_history(symbol, opening, now):
    start = int((datetime.fromisoformat(opening)-timedelta(days=5)).replace(tzinfo=ZoneInfo('UTC')).timestamp())
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={start}&period2={int(now.timestamp())}&interval=1d&events=div%2Csplits&includeAdjustedClose=false'
    for attempt in range(3):
        try:
            request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(request,timeout=30) as response:
                raw=json.load(response)['chart']['result'][0]
            break
        except Exception:
            if attempt==2: raise
            time.sleep(2**attempt)
    zone=ZoneInfo(raw['meta'].get('exchangeTimezoneName','UTC'))
    day=lambda stamp:datetime.fromtimestamp(stamp,zone).date().isoformat()
    closes={day(stamp):price for stamp,price in zip(raw.get('timestamp',[]),raw['indicators']['quote'][0]['close']) if price is not None}
    if not closes or any(not math.isfinite(v) or v<=0 for v in closes.values()):raise ValueError(f'{symbol}: invalid price history')
    events=raw.get('events',{})
    return dict(currency=raw['meta'].get('currency'),closes=closes,
        dividends={day(v['date']):v['amount'] for v in events.get('dividends',{}).values()},
        splits=[dict(v,day=day(v['date'])) for v in events.get('splits',{}).values()])


def close_on(history, day):
    available=[d for d in history['closes'] if d<=day]
    if not available:raise ValueError(f'No price on or before {day}')
    found=max(available)
    if (datetime.fromisoformat(day)-datetime.fromisoformat(found)).days>4:raise ValueError(f'Stale market price on {day}')
    return history['closes'][found]


def basket_values(snapshot, dates, histories):
    start=snapshot['reference_date']
    result={day:snapshot['cash_usd'] for day in dates}
    for symbol,holding in snapshot['positions'].items():
        history=histories[symbol]
        if any(not math.isfinite(holding[k]) or holding[k]<=0 for k in ('shares','fx_rate')) or (holding['price'] is not None and (not math.isfinite(holding['price']) or holding['price']<=0)):
            raise ValueError('Invalid published holding')
        currency=holding['currency']
        if history['currency']!=currency:raise ValueError(f'{symbol}: expected {currency}, received {history["currency"]}')
        if any(start<e['day']<=dates[-1] for e in history['splits']):raise ValueError(f'{symbol}: split during holding requires review')
        p0=close_on(history,start)
        published=holding['price'] if holding['price'] is not None else p0
        divisor=100 if currency=='GBp' else 1
        basis=holding['shares']*published/divisor*holding['fx_rate']
        fx=histories[FX[currency]] if currency in FX else None
        if fx and fx['currency']!='USD':raise ValueError('FX quote must be USD per local currency')
        fx0=close_on(fx,start) if fx else 1
        for day in dates:
            distributions=sum(v for ex,v in history['dividends'].items() if start<ex<=day)
            if not math.isfinite(distributions) or distributions<0:raise ValueError('Invalid distributions')
            relative=(close_on(history,day)+distributions)/p0
            fx_relative=close_on(fx,day)/fx0 if fx else 1
            result[day]+=basis*relative*fx_relative
    return result


def estimate_series(team, dates, histories):
    snapshots=team['snapshots']
    if any(b['reference_date']<=a['reference_date'] for a,b in zip(snapshots,snapshots[1:])):raise ValueError('Snapshots out of order')
    path={}
    anchor=team.get('opening_index',100)
    for i,snapshot in enumerate(snapshots):
        start=snapshot['reference_date']
        end=snapshots[i+1]['reference_date'] if i+1<len(snapshots) else dates[-1]
        phase_dates=[d for d in dates if start<=d<=end]
        if not phase_dates or phase_dates[0]!=start:raise ValueError('Missing phase opening date')
        values=basket_values(snapshot,phase_dates,histories)
        if start in path:anchor=path[start]
        base=values[start]
        for day in phase_dates:path[day]=anchor*values[day]/base
    return dict(id=team['id'],name=team['name'],source_url=team['source_url'],
        holdings_verified_on=team['holdings_verified_on'],holdings_round=team['holdings_round'],
        holdings_count=len(snapshots[-1]['positions']),holdings_reference_date=snapshots[-1]['reference_date'],
        carry_forward=team['carry_forward'],estimated=True,
        estimate_basis='Published baskets, local-price relatives, daily USD FX and ex-date dividends; linked at known rebalances.',
        opening_index_note=team.get('opening_index_note'),
        values=[round(path[d],8) if d in path else None for d in dates])


def extend_comparison(data, teams, now, histories=None, known_histories=None):
    if histories is None:
        symbols={symbol for team in teams for snapshot in team['snapshots'] for symbol in snapshot['positions']}
        symbols|={FX[h['currency']] for team in teams for s in team['snapshots'] for h in s['positions'].values() if h['currency'] in FX}
        histories={t:{**h,'currency':'USD','splits':[{**e,'day':datetime.fromtimestamp(e['date'],ZoneInfo('America/New_York')).date().isoformat()} for e in h['splits']]} for t,h in (known_histories or {}).items() if t in symbols}
        missing=sorted(symbols-histories.keys())
        with ThreadPoolExecutor(max_workers=5) as pool:
            responses=pool.map(lambda symbol:market_history(symbol,data['dates'][0],now),missing)
            histories.update(zip(missing,responses))
    additions=[estimate_series(team,data['dates'],histories) for team in teams]
    return {**data,'series':data['series']+additions,
        'basis':data['basis']+' Additional portfolios use local listing returns and daily FX. Older published books are carried forward where Round 3 is unavailable. Trilac starts at its rounded published 6 November NAV; earlier points are absent.'}
