"""Track each team's published holdings across the three challenge rounds."""
import argparse
import json
import math
from datetime import datetime
from pathlib import Path
from update_challenge_prices import ROOT, NY, calculate, calculate_timeline, fetch_histories, apply_verified_distributions, holding_start_dates, holding_reference_prices, load_price_cache, save_price_cache


def build_comparison(teams, histories):
    dates = None
    series = []
    for team in teams:
        if team['reference_date'] != '2026-10-16':
            raise ValueError('All portfolios must share the opening date')
        selected = {ticker: histories[ticker] for ticker in team['positions']}
        initial = team['cash_usd']
        for ticker, p in team['positions'].items():
            if not math.isfinite(p['shares']) or p['shares'] <= 0 or not math.isfinite(p['price']) or p['price'] <= 0:
                raise ValueError('Invalid opening holding')
            initial += p['shares'] * p['price']
            opening = selected[ticker]['closes'].get(team['reference_date'])
            if opening is None or abs(opening - p['price']) > .011:
                raise ValueError(f'{ticker}: opening price basis differs from published holdings')
        # Some sites publish residual cash rounded to whole dollars. Preserve it.
        if abs(initial - team['capital_usd']) > 1:
            raise ValueError(f"{team['name']}: opening capital fails reconciliation")
        normalized = {**team, 'capital_usd': initial}
        boundaries = []
        snapshots = [normalized] + [team[key] for key in ('round2', 'round3') if team.get(key)]
        if len(snapshots) > 1:
            rows, _, boundaries = calculate_timeline(snapshots, histories, link_rounds=team['id'] != 'meridian')
        else:
            rows = calculate(normalized, selected)
        current_dates = [row[0] for row in rows]
        if dates is not None and current_dates != dates:
            raise ValueError('Teams have different valuation dates')
        dates = current_dates
        series.append({key: team[key] for key in ('id', 'name', 'source_url', 'holdings_verified_on')} | {
            'holdings_round': len(snapshots),
            'holdings_count': len(snapshots[-1]['positions']),
            'holdings_reference_date': snapshots[-1]['reference_date'],
            'source_url': snapshots[-1].get('source_url', team['source_url']),
            'rebalance_reconciliation': boundaries,
            'opening_reconciliation_usd': round(initial - team['capital_usd'], 2),
            'values': [round(float(row[1]) / initial * 100, 8) for row in rows],
        })
    return {'dates': dates, 'series': series,
        'rebalance_dates': sorted({boundary['date'] for item in series for boundary in item['rebalance_reconciliation']}),
        'basis': 'Published holdings through Round 3; daily USD closes and ex-date dividends. Peer round returns are linked at each rebalance to avoid jumps from differing published NAV bases.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--history-file', type=Path, help='Use saved public-price responses for reproducible checks')
    args = parser.parse_args()
    own = json.loads((ROOT / 'research/tracking/opening-positions.json').read_text())
    own.update(id='meridian', name='Meridian Capital', source_url='https://github.com/kybeka/meridian-capital/blob/main/research/tracking/opening-positions.json', holdings_verified_on='2026-10-16')
    own['round2'] = json.loads((ROOT / 'research/tracking/round2-positions.json').read_text())
    own['round3'] = json.loads((ROOT / 'research/tracking/round3-positions.json').read_text())
    own['holdings_verified_on'] = own['round3']['holdings_verified_on']
    teams = [own] + json.loads((ROOT / 'research/tracking/peer-positions.json').read_text())
    updates = json.loads((ROOT / 'research/tracking/peer-round2-positions.json').read_text())
    round3_updates = json.loads((ROOT / 'research/tracking/peer-round3-positions.json').read_text())
    for team in teams[1:]:
        team['round2'] = updates[team['id']]
        team['round3'] = round3_updates[team['id']]
        team['holdings_verified_on'] = team['round3']['holdings_verified_on']
    now = datetime.now(NY)
    additions = json.loads((ROOT / 'research/tracking/additional-peer-positions.json').read_text())
    phases = [phase for team in teams for phase in (team, team['round2'], team['round3'])]
    references = holding_reference_prices(phases)
    phases += [phase for team in additions for phase in team['snapshots']]
    tickers = {t for team in teams for phase in (team, team['round2'], team['round3']) for t in phase['positions']}
    histories = json.loads(args.history_file.read_text()) if args.history_file else fetch_histories(
        tickers, own['reference_date'], now, holding_start_dates(phases), references, load_price_cache())
    ledger = json.loads((ROOT / 'research/tracking/verified-distributions.json').read_text())
    ledger += json.loads((ROOT / 'research/tracking/peer-distributions.json').read_text())
    histories = {t: apply_verified_distributions(t, h, ledger) for t, h in histories.items()}
    data = build_comparison(teams, histories)
    from extra_peer_prices import extend_comparison
    data = extend_comparison(data, additions, now, known_histories=histories)
    if (now.date() - datetime.fromisoformat(data['dates'][-1]).date()).days > 4:
        raise ValueError('Stale prices; preserving comparison')
    output = ROOT / 'dist/data/peer-valuations.json'
    if output.exists() and json.loads(output.read_text())['dates'][-1] > data['dates'][-1]:
        raise ValueError('History ends before published comparison')
    temp = output.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2) + '\n')
    temp.replace(output)
    if not args.history_file:
        save_price_cache(histories, data['dates'][-1])
    print(f"Validated {len(data['series'])} portfolios through {data['dates'][-1]}")


if __name__ == '__main__':
    main()
