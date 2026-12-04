"""Calculations shared by the four Round 3 notebooks."""
from pathlib import Path
from types import SimpleNamespace
import json

import numpy as np
import pandas as pd


PRIMARY = 'MQ_Treasury_Gold'
CASE_NAMES = {
    PRIMARY: 'Implemented portfolio',
    'Momentum_control': 'Broad momentum',
    'Quality_control': 'Profitability',
    'VMQ_control': 'Value / momentum / profitability',
    'Treasury_only': '8% short Treasuries',
    'Longer_duration': 'IEF and gold',
    'Floating_credit': 'FLOT and gold',
    'Keep_all_HPQ': 'Keep all HPQ',
    'Half_quant': 'Half the quant allocation',
    'Withdrawn_allocation': 'Earlier fixed allocation',
    'Keep_Round2_unchanged': 'Keep Round 2 unchanged',
    'Core_instead_of_macro': 'Core instead of macro',
    'VGSH_instead_of_SHY': 'VGSH instead of SHY',
}


def load(root):
    root = Path(root)
    folder = root / 'data'
    tracking = root.parent / 'tracking'
    def frame(name):
        return pd.read_csv(folder / name, index_col=0, parse_dates=True)
    def record(name):
        return json.loads((folder / name).read_text())
    assumptions = record('assumptions.json')
    opening = json.loads((tracking / 'opening-positions.json').read_text())
    round2 = json.loads((tracking / 'round2-positions.json').read_text())
    securities = pd.read_csv(folder / 'securities.csv', index_col='ticker', float_precision='round_trip')
    prices = securities['close'].dropna()
    membership = securities.drop(columns=['close', 'name'])
    membership = membership[membership.gt(0).any(axis=1)]
    old = pd.DataFrame.from_dict({
        ticker: {'price': prices[ticker], 'old_shares': position['shares']}
        for ticker, position in round2['positions'].items()
    }, orient='index').sort_index()
    old.index.name = 'ticker'
    closes = frame('daily_closes.csv')
    actions = pd.read_csv(folder / 'corporate_actions.csv', float_precision='round_trip')
    dividends = {ticker: {} for ticker in closes.columns}
    for event in actions[actions.type.eq('dividend')].itertuples():
        dividends[event.ticker][event.date] = event.amount
    return SimpleNamespace(
        root=root, folder=folder, output=root / 'results/submission',
        assumptions=assumptions,
        saa=pd.Series(assumptions['benchmark_weights'], dtype=float),
        old=old, prices=prices, names=securities['name'].dropna(),
        membership=membership,
        closes=closes, adjusted=frame('daily_adjusted_prices.csv'),
        monthly=frame('monthly_total_returns.csv'),
        monthly_rf=frame('monthly_risk_free.csv').iloc[:, 0],
        replay_rf=frame('replay_monthly_risk_free.csv').iloc[:, 0],
        treasury=frame('fred_dgs1mo.csv').iloc[:, 0],
        dividends=dividends, sources=assumptions['sources'],
        round2=round2, opening=opening,
        macro=frame('macro_history.csv'),
    )


def save_table(data, table, filename, index=False):
    data.output.mkdir(parents=True, exist_ok=True)
    table.to_csv(data.output / filename, index=index)


def dividends_on_dates(data, names, dates):
    amounts = pd.DataFrame(0., index=dates, columns=names)
    for ticker in names:
        for date, amount in data.dividends[ticker].items():
            day = pd.Timestamp(date)
            if day in amounts.index:
                amounts.at[day, ticker] = amount
    return amounts


def value_recorded_book(data, record, end='2026-11-27'):
    quantities = pd.Series({t: p['shares'] for t, p in record['positions'].items()})
    entry = pd.Series({t: p['price'] for t, p in record['positions'].items()})
    prices = data.closes.loc[record['reference_date']:end, quantities.index].round(2).copy()
    prices.iloc[0] = entry
    distributions = dividends_on_dates(data, quantities.index, prices.index)
    distributions.iloc[0] = 0.
    wealth = (prices + distributions.cumsum()) @ quantities + record['cash_usd']
    return wealth, quantities, entry, distributions


def round2_performance(data):
    actual, quantities, entry, dividends = value_recorded_book(data, data.round2)
    core = data.saa.index
    prices = data.closes.loc[actual.index, core].round(2)
    income = dividends_on_dates(data, core, actual.index).cumsum()
    benchmark = ((prices + income) / prices.iloc[0]) @ data.saa * actual.iloc[0]
    nav = pd.DataFrame({'Portfolio': actual, 'SAA at Round 2 target weights': benchmark})
    returns = nav.pct_change(fill_method=None).dropna()
    yields = data.treasury.reindex(data.treasury.index.union(returns.index)).ffill().reindex(returns.index)
    daily_rf = (1 + yields / 100) ** (1 / 252) - 1
    metrics = []
    for name, values in returns.items():
        excess = values - daily_rf
        drawdown = nav[name] / nav[name].cummax() - 1
        metrics.append({'series': name, 'sessions': len(values),
                        'return': nav[name].iloc[-1] / nav[name].iloc[0] - 1,
                        'annual_volatility': values.std(ddof=1) * np.sqrt(252),
                        'Sharpe': excess.mean() / excess.std(ddof=1) * np.sqrt(252),
                        'max_drawdown': drawdown.min()})
    attribution = pd.DataFrame({'shares': quantities, 'entry': entry,
                                'close': data.prices.reindex(quantities.index),
                                'dividend': dividends.sum()})
    attribution['pnl'] = quantities * (attribution.close - entry + attribution.dividend)
    attribution['weight'] = quantities * entry / actual.iloc[0]
    attribution['holding_return'] = (attribution.close + attribution.dividend) / entry - 1
    attribution['contribution_pp'] = attribution.pnl / actual.iloc[0] * 100
    attribution['active_contribution_pp'] = (
        attribution.weight - data.saa.reindex(attribution.index, fill_value=0)
    ) * attribution.holding_return * 100
    return nav, returns, daily_rf, pd.DataFrame(metrics).set_index('series'), attribution


def read_eqbt(path, sheet_name=0):
    raw = pd.read_excel(path, sheet_name=sheet_name)
    values = raw.iloc[:, 1:4].apply(pd.to_numeric, errors='raise') / 100
    values.columns = ['return', 'turnover', 'benchmark']
    values.index = pd.DatetimeIndex(pd.to_datetime(raw.iloc[:, 0])) + pd.offsets.MonthEnd(0)
    values = values.loc['2006-11-30':'2026-10-31']
    expected = pd.date_range('2006-11-30', '2026-10-31', freq='ME')
    if not values.index.equals(expected) or values.isna().any().any():
        raise ValueError(f'Incomplete monthly backtest: {path.name}')
    return values


def return_statistics(returns, risk_free, benchmark, annual_periods=12):
    joined = pd.concat({'portfolio': returns, 'rf': risk_free, 'benchmark': benchmark}, axis=1).dropna()
    r, rf, b = joined.portfolio, joined.rf, joined.benchmark
    excess, market, active = r - rf, b - rf, r - b
    volatility = r.std(ddof=1)
    design = np.column_stack([np.ones(len(joined)), market])
    alpha, beta = np.linalg.lstsq(design, excess, rcond=None)[0]
    residual = excess.to_numpy() - design @ np.array([alpha, beta])
    z = design * residual[:, None]
    meat = z.T @ z
    for lag in range(1, min(3, len(joined) - 1) + 1):
        cross = z[lag:].T @ z[:-lag]
        meat += (1 - lag / 4) * (cross + cross.T)
    inverse = np.linalg.pinv(design.T @ design)
    alpha_se = np.sqrt(max((inverse @ meat @ inverse)[0, 0], 0))
    wealth = np.r_[1., (1 + r).cumprod()]
    te = active.std(ddof=1)
    return {
        'observations': len(joined), 'annual_mean_return': r.mean() * annual_periods,
        'cagr': wealth[-1] ** (annual_periods / len(joined)) - 1,
        'annual_volatility': volatility * np.sqrt(annual_periods),
        'Sharpe': excess.mean() / volatility * np.sqrt(annual_periods),
        'annual_active_return': active.mean() * annual_periods,
        'annual_TE': te * np.sqrt(annual_periods),
        'IR': active.mean() / te * np.sqrt(annual_periods) if te > 1e-12 else np.nan,
        'beta': beta, 'annual_alpha': alpha * annual_periods,
        'alpha_HAC_t': alpha / alpha_se if alpha_se > 1e-12 else np.nan,
        'max_drawdown': (wealth / np.maximum.accumulate(wealth) - 1).min(),
        'one_month_VaR5': 1.6448536269514722 * volatility,
        'skew': r.skew(),
    }


def allocate(data, quant=.12, macro=None, signal='MQ', hpq_fraction=.5, extra_hpq=0):
    a = data.assumptions
    nav, receivables = a['economic_nav'], a['dividend_receivables']
    macro = a['macro_targets'] if macro is None else macro
    fixed = dict(a['fixed_shares'])
    fixed['ADBE'] = int(np.floor(a['adobe_nav'] * nav / data.prices.ADBE))
    fixed['HPQ'] = int(data.old.at['HPQ', 'old_shares'] * hpq_fraction)
    fixed_value = sum(data.prices[t] * quantity for t, quantity in fixed.items())
    core_value = (data.old.loc[data.saa.index, 'old_shares'] * data.prices[data.saa.index]).sum()
    core_target = nav - receivables - fixed_value - nav * (quant + sum(macro.values()))
    scale = core_target / core_value
    if not 0 <= scale <= 1:
        raise ValueError('The core allocation must be a proportional reduction.')
    quantities = np.floor(data.old.loc[data.saa.index, 'old_shares'] * scale).astype(int).to_dict()
    quantities.update(fixed)
    quant_names = data.membership.index[data.membership[signal] > 0]
    for ticker in quant_names:
        quantities[ticker] = quantities.get(ticker, 0) + int(np.floor(quant * nav / len(quant_names) / data.prices[ticker]))
    for ticker, weight in macro.items():
        quantities[ticker] = quantities.get(ticker, 0) + int(np.floor(weight * nav / data.prices[ticker]))
    quantities['HPQ'] += extra_hpq
    rows = []
    for ticker in sorted(set(data.old.index) | set(quantities)):
        old = int(data.old.at[ticker, 'old_shares']) if ticker in data.old.index else 0
        shares = quantities.get(ticker, 0)
        component = ('Core ETF' if ticker in data.saa else 'Retained Round 2' if ticker in fixed
                     else 'Quant' if ticker in quant_names else 'Macro' if ticker in macro else 'Exit')
        rows.append({'ticker': ticker, 'component': component, 'price': data.prices[ticker],
                     'old_shares': old, 'target_shares': shares, 'trade_shares': shares - old,
                     'target_market_value': shares * data.prices[ticker],
                     'target_weight': shares * data.prices[ticker] / nav})
    positions = pd.DataFrame(rows).set_index('ticker')
    cash = nav - receivables - positions.target_market_value.sum()
    if cash < -.001:
        raise ValueError('The proposed quantities require borrowing.')
    info = {'NAV': nav, 'receivables': receivables, 'cash': cash,
            'principal': nav - receivables, 'core_quantity_trim': 1 - scale,
            'new_capital_target': quant + sum(macro.values()),
            'company_stocks': int(positions.loc[positions.target_shares.gt(0), 'component'].isin(['Quant', 'Retained Round 2']).sum())}
    return positions, info


def repaired_covariance(monthly):
    covariance = monthly.cov(min_periods=12)
    if covariance.isna().any().any():
        raise ValueError('At least twelve matched observations are needed for every covariance pair.')
    sd = np.sqrt(np.diag(covariance))
    correlation = covariance.to_numpy() / np.outer(sd, sd)
    eigenvalues, vectors = np.linalg.eigh((correlation + correlation.T) / 2)
    repaired = (vectors * np.maximum(eigenvalues, 1e-10)) @ vectors.T
    norm = np.sqrt(np.diag(repaired))
    repaired /= np.outer(norm, norm)
    result = pd.DataFrame(repaired * np.outer(sd, sd), index=monthly.columns, columns=monthly.columns)
    return result, {'minimum_eigenvalue': eigenvalues.min(),
                    'largest_correlation_change': np.abs(repaired - correlation).max()}


def risk(data, weights):
    weights = pd.Series(weights, dtype=float)
    names = sorted(set(weights.index) | set(data.saa.index))
    w = weights.reindex(names, fill_value=0)
    active = w - data.saa.reindex(names, fill_value=0)
    monthly = data.monthly[names]
    covariance, repair = repaired_covariance(monthly)
    monthly_variance = w @ covariance @ w
    result = {'annual_TE': np.sqrt(active @ covariance @ active * 12),
              'annual_volatility': np.sqrt(monthly_variance * 12),
              'one_month_VaR5': 1.6448536269514722 * np.sqrt(monthly_variance),
              'minimum_history_months': monthly.notna().sum().min(), **repair}
    adjusted = data.adjusted[names].dropna().pct_change(fill_method=None).dropna()
    closes = data.closes[names].dropna()
    distributions = dividends_on_dates(data, names, closes.index)
    cash_returns = ((closes + distributions) / closes.shift(1) - 1).dropna()
    for length in [63, 252]:
        result[f'adjusted_daily_{length}_TE'] = (adjusted.tail(length) @ active).std(ddof=1) * np.sqrt(252)
        result[f'cash_daily_{length}_TE'] = (cash_returns.tail(length) @ active).std(ddof=1) * np.sqrt(252)
    short = monthly.columns[monthly.notna().sum() < 60]
    long = monthly.columns.difference(short)
    bound = (monthly[long] @ active[long]).std(ddof=1) * np.sqrt(12)
    ceilings = {}
    for ticker in short:
        r = data.adjusted[ticker].dropna().pct_change(fill_method=None).dropna()
        observed = max(monthly[ticker].std(ddof=1) * np.sqrt(12),
                       r.tail(63).std(ddof=1) * np.sqrt(252), r.tail(252).std(ddof=1) * np.sqrt(252))
        ceilings[ticker] = max(1., 1.25 * observed)
        bound += abs(active[ticker]) * ceilings[ticker]
    result['conditional_short_history_TE'] = bound
    return pd.Series(result), covariance, ceilings


def risk_sizing(data):
    rows = []
    for capital in data.assumptions['quant_sizing_grid']:
        try:
            positions, info = allocate(data, quant=capital)
        except ValueError as error:
            rows.append({'quant_NAV': capital, 'passes_risk_guard': False, 'reason': str(error)})
            continue
        estimates, _, _ = risk(data, positions.loc[positions.target_shares.gt(0), 'target_weight'])
        guarded = estimates[['annual_TE', 'adjusted_daily_63_TE', 'adjusted_daily_252_TE', 'conditional_short_history_TE']]
        allowed = (estimates.annual_TE <= data.assumptions['official_te_ceiling']
                   and guarded.max() <= data.assumptions['additional_risk_guard']
                   and info['new_capital_target'] <= data.assumptions['reallocation_ceiling']
                   and 20 <= info['company_stocks'] <= 30)
        rows.append({'quant_NAV': capital, 'passes_risk_guard': allowed, **estimates.to_dict()})
    return pd.DataFrame(rows)


def comparison_weights(data, selected):
    holdings = {PRIMARY: selected}
    for case, signal in [('Quality_control', 'Quality'), ('Momentum_control', 'Broad24'), ('VMQ_control', 'VMQ')]:
        holdings[case] = allocate(data, signal=signal)[0]
    for case, macro in [('Treasury_only', {'SHY': .08}),
                        ('Longer_duration', {'IEF': .05, 'GLD': .03}),
                        ('Floating_credit', {'FLOT': .05, 'GLD': .03})]:
        holdings[case] = allocate(data, macro=macro)[0]
    holdings['Keep_all_HPQ'] = allocate(data, hpq_fraction=1.)[0]
    half = selected.copy()
    quant = half.component.eq('Quant')
    half.loc[quant, 'target_shares'] = np.floor(half.loc[quant, 'target_shares'] / 2).astype(int)
    half['target_weight'] = half.target_shares * half.price / data.assumptions['economic_nav']
    holdings['Half_quant'] = half
    holdings['Withdrawn_allocation'] = pd.read_csv(data.folder / 'earlier_comparison_positions.csv', index_col='ticker')
    previous = data.old.copy()
    previous['target_shares'] = previous.old_shares
    previous['target_weight'] = previous.old_shares * data.prices / data.assumptions['economic_nav']
    holdings['Keep_Round2_unchanged'] = previous
    weights = pd.DataFrame({name: frame.loc[frame.target_shares.gt(0), 'target_weight'] for name, frame in holdings.items()}).fillna(0)
    core_control = weights[PRIMARY].copy()
    freed = core_control.reindex(['SHY', 'GLD']).sum()
    core_control.loc[['SHY', 'GLD']] = 0
    core_control.loc[data.saa.index] += core_control.loc[data.saa.index] / core_control.loc[data.saa.index].sum() * freed
    weights['Core_instead_of_macro'] = core_control
    substitute = weights[PRIMARY].copy()
    substitute['VGSH'] += substitute.SHY
    substitute['SHY'] = 0
    weights['VGSH_instead_of_SHY'] = substitute
    return weights


def daily_rf_for_replays(data, dates):
    previous_months = dates.to_period('M') - 1
    monthly = data.replay_rf.set_axis(data.replay_rf.index.to_period('M'))
    return np.array([(1 + monthly.loc[month]) ** (12 / 252) - 1 for month in previous_months])


def frozen_inputs(data, weights):
    names = sorted(set(weights.index) | set(data.saa.index))
    a = data.assumptions
    closes = data.closes.loc[a['common_replay_start']:a['common_replay_end'], names].dropna()
    cumulative_income = dividends_on_dates(data, names, closes.index).cumsum()
    w = weights.reindex(names, fill_value=0)
    benchmark = data.saa.reindex(names, fill_value=0)
    return closes, cumulative_income, w, benchmark


def path_statistics(wealth, risk_free):
    r = wealth[1:] / wealth[:-1] - 1
    sd = np.std(r, ddof=1)
    return {'return': wealth[-1] - 1, 'Sharpe': np.mean(r - risk_free) / sd * np.sqrt(252),
            'volatility': sd * np.sqrt(252),
            'drawdown': (wealth / np.maximum.accumulate(wealth) - 1).min()}


def frozen_windows(data, weights):
    closes, cumulative, weights, benchmark = frozen_inputs(data, weights)
    rf = daily_rf_for_replays(data, closes.index)
    rows = []
    def window(start, end, label, cases):
        relative = ((closes.iloc[start:end + 1] + cumulative.iloc[start:end + 1] - cumulative.iloc[start])
                    / closes.iloc[start]).to_numpy()
        benchmark_path = relative @ benchmark.to_numpy()
        b = path_statistics(benchmark_path, rf[start + 1:end + 1])
        for case in cases:
            w = weights[case]
            wealth = relative @ w.to_numpy() + 1 - w.sum()
            p = path_statistics(wealth, rf[start + 1:end + 1])
            pr = wealth[1:] / wealth[:-1] - 1
            br = benchmark_path[1:] / benchmark_path[:-1] - 1
            rows.append({'case': case, 'horizon': label, 'start': closes.index[start],
                         'end': closes.index[end], 'sessions': end - start,
                         'nonoverlapping': start % (end - start) == 0 if label != '30 calendar days' else False,
                         **{'portfolio_' + key: value for key, value in p.items()},
                         **{'SAA_' + key: value for key, value in b.items()},
                         'active_return': p['return'] - b['return'],
                         'Sharpe_difference': p['Sharpe'] - b['Sharpe'],
                         'annual_TE': np.std(pr - br, ddof=1) * np.sqrt(252)})
    for horizon in [19, 15, 23, 38]:
        cases = weights.columns if horizon == 19 else [PRIMARY]
        for start in range(len(closes) - horizon):
            window(start, start + horizon, f'{horizon} sessions', cases)
    for start, date in enumerate(closes.index):
        endpoint = date + pd.Timedelta(days=30)
        if endpoint <= closes.index[-1]:
            end = int(closes.index.searchsorted(endpoint, side='right')) - 1
            if end - start >= 15:
                window(start, end, '30 calendar days', [PRIMARY])
    return pd.DataFrame(rows)


def summarize_windows(windows):
    rows = []
    for (case, horizon), values in windows.groupby(['case', 'horizon'], sort=False):
        samples = [('All overlapping', values), ('Non-overlapping', values[values.nonoverlapping]),
                   ('2025', values[values.end < '2026-01-01']), ('2026', values[values.start >= '2026-01-01']),
                   ('After DBC change', values[values.start >= '2025-11-10'])]
        for label, sample in samples:
            if sample.empty:
                continue
            rows.append({'case': case, 'horizon': horizon, 'sample': label, 'windows': len(sample),
                         'return_wins': int(sample.active_return.gt(0).sum()),
                         'return_win_fraction': sample.active_return.gt(0).mean(),
                         'Sharpe_wins': int(sample.Sharpe_difference.gt(0).sum()),
                         'Sharpe_win_fraction': sample.Sharpe_difference.gt(0).mean(),
                         'mean_active_return': sample.active_return.mean(),
                         'worst_active_return': sample.active_return.min(),
                         'worst_drawdown': sample.portfolio_drawdown.min()})
    return pd.DataFrame(rows)


def uncertainty(data, windows):
    primary = windows[windows.case.eq(PRIMARY) & windows.horizon.eq('19 sessions')]
    rng = np.random.default_rng(data.assumptions['bootstrap_seed'])
    rows = []
    for label, sample in [('All', primary), ('2026 evaluation', primary[primary.start >= '2026-01-01'])]:
        values = sample[['active_return', 'Sharpe_difference']].to_numpy()
        length = len(values)
        for block in [19, 38]:
            starts = rng.integers(0, length, size=(4000, int(np.ceil(length / block))))
            indices = ((starts[:, :, None] + np.arange(block)) % length).reshape(4000, -1)[:, :length]
            means = values[indices].mean(axis=1)
            for column, measure in enumerate(['mean_active_return', 'mean_Sharpe_difference']):
                lower, upper = np.quantile(means[:, column], [.025, .975])
                rows.append({'sample': label, 'block_start_dates': block, 'measure': measure,
                             'estimate': values[:, column].mean(), 'CI_low': lower, 'CI_high': upper, 'draws': 4000})
    return pd.DataFrame(rows)


def starting_offsets(windows):
    primary = windows[windows.case.eq(PRIMARY) & windows.horizon.eq('19 sessions')]
    rows = []
    for offset in range(19):
        sample = primary.iloc[offset::19]
        rows.append({'offset': offset, 'windows': len(sample),
                     'Sharpe_win_fraction': sample.Sharpe_difference.gt(0).mean(),
                     'return_win_fraction': sample.active_return.gt(0).mean(),
                     'mean_active_return': sample.active_return.mean()})
    return pd.DataFrame(rows)


def long_frozen_control(data, weights):
    closes, cumulative, weights, benchmark = frozen_inputs(data, weights)
    relative = (closes + cumulative - cumulative.iloc[0]) / closes.iloc[0]
    portfolio = relative @ weights[PRIMARY] + 1 - weights[PRIMARY].sum()
    saa = relative @ benchmark
    monthly = pd.DataFrame({'Portfolio': portfolio, 'SAA': saa}).resample('ME').last().pct_change(fill_method=None).dropna()
    monthly = monthly.loc[:'2026-10-31']
    rows = {name: return_statistics(values, data.replay_rf, monthly.SAA) for name, values in monthly.items()}
    return pd.DataFrame(rows).T


def forward_risk(data, weights, horizon=19):
    names = sorted(set(weights.index) | set(data.saa.index))
    levels = data.adjusted[names].dropna()
    w = weights.reindex(names, fill_value=0).to_numpy()
    b = data.saa.reindex(names, fill_value=0).to_numpy()
    returns = levels.pct_change(fill_method=None)
    active_returns = pd.Series(returns.to_numpy() @ (w - b), index=levels.index)
    forecasts = active_returns.rolling(252).std(ddof=1) * np.sqrt(252)
    rows = []
    for start in range(252, len(levels) - horizon):
        forecast = forecasts.iloc[start]
        relative = levels.iloc[start:start + horizon + 1].to_numpy() / levels.iloc[start].to_numpy()
        p = relative @ w + 1 - w.sum()
        benchmark = relative @ b + 1 - b.sum()
        realised = np.std(p[1:] / p[:-1] - benchmark[1:] / benchmark[:-1], ddof=1) * np.sqrt(252)
        rows.append({'start': levels.index[start], 'end': levels.index[start + horizon],
                     'forecast_TE': forecast, 'realised_TE': realised,
                     'realised_forecast_ratio': realised / forecast,
                     'nonoverlapping': (start - 252) % horizon == 0})
    return pd.DataFrame(rows)


def covariance_sensitivities(data, weights):
    names = sorted(set(weights.index) | set(data.saa.index))
    monthly = data.monthly[names]
    w = weights.reindex(names, fill_value=0).to_numpy()
    active = w - data.saa.reindex(names, fill_value=0).to_numpy()
    repaired, _ = repaired_covariance(monthly)
    common = monthly.dropna()
    sd = monthly.std(ddof=1).to_numpy()
    estimates = {
        'Available-history covariance with repair': repaired.to_numpy(),
        'Common-history covariance': common.cov().to_numpy(),
        'Available volatilities / common correlations': common.corr().to_numpy() * np.outer(sd, sd),
    }
    for fraction in [.25, .50]:
        covariance = repaired.to_numpy()
        estimates[f'{fraction:.0%} shrinkage towards diagonal'] = (1 - fraction) * covariance + fraction * np.diag(np.diag(covariance))
    rows = []
    for name, covariance in estimates.items():
        rows.append({'estimator': name, 'annual_TE': np.sqrt(active @ covariance @ active * 12),
                     'annual_volatility': np.sqrt(w @ covariance @ w * 12),
                     'one_month_VaR5': 1.6448536269514722 * np.sqrt(w @ covariance @ w)})
    return pd.DataFrame(rows)


def stress_tests(data, weights):
    shocks = pd.read_csv(data.folder / 'stress_assumptions.csv')
    rows = []
    for scenario, group in shocks.groupby('scenario', sort=False):
        returns = group.set_index('ticker').assumed_return
        p = weights.reindex(returns.index, fill_value=0) @ returns
        benchmark = data.saa.reindex(returns.index, fill_value=0) @ returns
        rows.append({'scenario': scenario, 'portfolio_return': p, 'SAA_return': benchmark,
                     'active_return': p - benchmark})
    return pd.DataFrame(rows)


def mq_screen(data):
    result = pd.read_csv(data.folder / 'bloomberg/mq_screen.csv')
    result['ticker'] = result.Ticker.str.split().str[0]
    return result.set_index('ticker')


def chronological_comparison(windows):
    nineteen = windows[windows.horizon.eq('19 sessions')]
    excluded = ['Withdrawn_allocation', 'Keep_Round2_unchanged', 'Core_instead_of_macro', 'VGSH_instead_of_SHY']
    allowed = nineteen[~nineteen.case.isin(excluded)]
    training = allowed[allowed.end < '2026-01-01'].groupby('case').Sharpe_difference.mean()
    pick = training.idxmax()
    evaluation = nineteen[nineteen.case.eq(pick) & nineteen.start.ge('2026-01-01')]
    return training.sort_values(ascending=False), pd.Series({
        'chosen_case': pick, 'evaluation_windows': len(evaluation),
        'evaluation_Sharpe_win_fraction': evaluation.Sharpe_difference.gt(0).mean(),
        'evaluation_mean_active_return': evaluation.active_return.mean(),
    })
