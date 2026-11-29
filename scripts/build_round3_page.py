"""Build the Round 3 research page from the submitted report and notebook tables."""

import argparse
import csv
import html
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/kybeka/meridian-capital"
CODE = f"{GITHUB}/tree/main/research/round-3"


def rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def percent(value, digits=2):
    return f"{float(value) * 100:.{digits}f}%"


def dollars(value):
    return f"${float(value):,.2f}"


def escape(value):
    return html.escape(str(value), quote=True)


def heading(identifier, title, intro):
    return f'<div class="editorial-heading"><h2 id="{identifier}">{title}</h2><p>{intro}</p></div>'


def update_home(dist, preview=True):
    path = dist / "index.html"
    page = path.read_text()
    panel = f'''<div id="round3-panel" role="tabpanel" aria-labelledby="round3-tab" class="round-panel">
<div class="library-status"><span class="stage">Round 3 research</span><p>Momentum and profitability, our macro view, and the funded portfolio's frozen holding-period tests.</p></div>
<ul class="document-list">
<li><span class="document-index">01</span><div><h3>Round 3 report</h3><p>Round 2 performance, the quant screen, SHY and gold, and the complete allocation. <a class="text-link" href="round-3.html">Explore the visual breakdown</a></p></div><a class="file-type text-link" href="materials/round-3-report.pdf">Read report (PDF)</a></li>
<li><span class="document-index">02</span><div><h3>Four research notebooks</h3><p>Round 2 review, quant signals, macro analysis and full-portfolio tests. <a class="text-link" href="round-3.html#notebooks">Choose a notebook</a></p></div><a class="file-type text-link" href="{CODE}/code">View notebooks</a></li>
<li><span class="document-index">03</span><div><h3>Portfolio model</h3><p>Joint risk, stress scenarios and the final whole-share positions. <a class="text-link" href="materials/round-3-model.xlsx" download>Download Excel model</a></p></div><a class="file-type text-link" href="data/round3-holdings.csv" download>Download holdings</a></li>
<li><span class="document-index">04</span><div><h3>Data and report source</h3><p>Saved Bloomberg exports, result tables and the LaTeX source for rebuilding the report</p></div><a class="file-type text-link" href="{CODE}">View Round 3 research</a></li>
</ul></div>'''
    page, count = re.subn(r'<div id="round3-panel".*?</div>(?=</div></section>)', panel, page, count=1, flags=re.S)
    if count != 1:
        raise ValueError("Cannot locate the Round 3 research panel")
    for number in (1, 2, 3):
        def tab_state(match):
            tag = re.sub(r' aria-selected="[^"]*"| tabindex="[^"]*"', '', match.group())
            selected = number == 3
            return tag[:-1] + f' aria-selected="{str(selected).lower()}" tabindex="{0 if selected else -1}">'

        def panel_state(match):
            tag = re.sub(r' hidden(?:="[^"]*")?', '', match.group())
            return tag if number == 3 else tag[:-1] + ' hidden>'

        page = re.sub(fr'<button id="round{number}-tab"[^>]*>', tab_state, page)
        page = re.sub(fr'<div id="round{number}-panel"[^>]*>', panel_state, page)
    page = re.sub(r'<div class="chapter-bar">.*?</div>', '<div class="chapter-bar"><span class="chapter-label">CURRENT ROUND</span><strong>03 · Quantitative &amp; macro investing</strong><span class="stage">Research ready for review</span><a href="round-3.html">Explore the Round 3 allocation</a></div>', page, count=1)
    page = page.replace('In Round 3, we’ll use quantitative signals and macroeconomic analysis to guide our positions, within the challenge’s tracking error limit.', 'We combine a momentum–profitability stock screen with short Treasuries and gold. <a class="text-link" href="round-3.html">Explore Round 3</a>')
    page = page.replace('<span>Current allocation</span><a class="text-link" href="round-2.html">', '<span>Round 2 tracker holdings</span><a class="text-link" href="round-2.html">')
    if not preview:
        page = page.replace("Research ready for review", "Report and notebooks available")
    path.write_text(page)


def build(root, preview=True):
    dist = root / "dist"
    research = root / "research/round-3"
    results = research / "results/submission"
    assumptions = json.loads((research / "data/submission/assumptions.json").read_text())
    positions = rows(results / "selected_positions.csv")
    nav = assumptions["economic_nav"]
    totals = defaultdict(float)
    old_totals = defaultdict(float)
    for position in positions:
        totals[position["component"]] += float(position["target_market_value"])
        old_totals[position["component"]] += float(position["old_shares"]) * float(position["price"])
    # Closed Round 2 holdings are still part of the pre-trade stock book.
    old_totals["Retained Round 2"] += old_totals.pop("Exit", 0)
    performance = rows(results / "round2_performance.csv")
    monthly_risk = {row[""]: float(row["value"]) for row in rows(results / "current_risk.csv")}
    attribution = sorted(rows(results / "round2_attribution.csv"), key=lambda row: float(row["contribution_pp"]))
    metrics = rows(results / "quant_backtest_metrics.csv")
    frozen = [row for row in rows(results / "frozen_windows.csv") if row["case"] == "MQ_Treasury_Gold" and row["horizon"] == "19 sessions"]
    summary = [row for row in rows(results / "frozen_summary.csv") if row["case"] == "MQ_Treasury_Gold" and row["horizon"] == "19 sessions"]
    cash = nav - sum(float(p["target_market_value"]) for p in positions) - assumptions["dividend_receivables"]
    non_security = (cash + assumptions["dividend_receivables"]) / nav
    allocations = [
        {"key": "core", "label": "Original ETF core", "after": totals["Core ETF"] / nav, "before": old_totals["Core ETF"] / nav, "detail": "Six ETF quantities trimmed proportionally"},
        {"key": "retained", "label": "Round 2 stocks", "after": totals["Retained Round 2"] / nav, "before": old_totals["Retained Round 2"] / nav, "detail": "KR, HRL, ADBE and HPQ retained"},
        {"key": "quant", "label": "Quant stocks", "after": totals["Quant"] / nav, "before": 0, "detail": "26 equally sized company positions"},
        {"key": "macro", "label": "Macro ETFs", "after": totals["Macro"] / nav, "before": 0, "detail": "5% SHY and 3% GLD"},
        {"key": "cash", "label": "Cash and receivables", "after": non_security, "before": (assumptions["opening_cash"] + assumptions["dividend_receivables"]) / nav, "detail": f"{dollars(cash)} cash; {dollars(assumptions['dividend_receivables'])} earned dividends"},
    ]
    before_details = {
        'core': 'Six current ETF positions before the funding sales',
        'retained': 'All six Round 2 stocks, including BMY and XOM',
        'quant': 'New quant positions have not yet been purchased',
        'macro': 'New macro positions have not yet been purchased',
        'cash': f"{dollars(assumptions['opening_cash'])} cash; {dollars(assumptions['dividend_receivables'])} earned dividends",
    }
    for allocation in allocations:
        allocation['beforeDetail'] = before_details[allocation['key']]
    allocation_rows = ''.join(f'''<div class="r3-allocation-row"><i class="r3-swatch {a['key']}"></i><div><strong>{a['label']}</strong><span data-allocation-detail="{a['key']}">{a['detail']}</span></div><b data-allocation-value="{a['key']}">{percent(a['after'])}</b></div>''' for a in allocations)
    segments = ''.join(f'<span class="{a["key"]}" data-allocation-segment="{a["key"]}" style="width:{a["after"] * 100:.8f}%"></span>' for a in allocations)
    performance_rows = ''.join(f'<tr><th scope="row">{escape("Round 2 portfolio" if i == 0 else "Original SAA")}</th><td>{percent(r["return"], 3)}</td><td>{percent(r["annual_volatility"])}</td><td>{float(r["Sharpe"]):.2f}</td></tr>' for i, r in enumerate(performance))
    attribution_rows = ''.join(f'''<div class="r3-attribution-row"><strong>{escape(r[''])}</strong><div class="r3-contribution-track" aria-hidden="true"><span class="{'negative' if float(r['contribution_pp']) < 0 else 'positive'}" style="width:{abs(float(r['contribution_pp'])) / 1.2 * 100:.3f}%"></span></div><span>{float(r['contribution_pp']):+.3f} pp</span></div>''' for r in attribution if r[''] in ['DBC', 'SPY', 'HPQ', 'KR', 'HRL'])
    decisions = [
        ('KR', 'Keep', 'Grocery demand and cash generation support the case. Results on 3 December will test margins and the fulfilment reset.'),
        ('HRL', 'Keep', 'Retain the recovery case ahead of 3 December results. Acquisition debt and dividend coverage remain the main risks.'),
        ('ADBE', 'Trim to 3.5%', 'Keep the 9 December earnings catalyst; reduce AI competition risk and overlap with the new technology stocks.'),
        ('HPQ', 'Trim', 'The price has reached our earlier earnings value. Keep part of the cash-flow case while reducing exposure to printing and PC costs.'),
        ('BMY', 'Close', 'Patent expiries and mixed pipeline evidence leave a thin valuation cushion. Some trial dates extend beyond the challenge.'),
        ('XOM', 'Close', 'Uaru has started production. The earlier earnings and multiple assumptions are sensitive, and DBC already adds commodity exposure.'),
    ]
    by_ticker = {p['ticker']: p for p in positions}
    decision_rows = ''.join(f'''<tr><th scope="row">{ticker}</th><td>{action}</td><td>{int(by_ticker[ticker]['target_shares']):,}</td><td>{text}</td></tr>''' for ticker, action, text in decisions)
    expressions = [
        ('EXP1', "RETURN_ON_ASSET(FUND_PER='LTM')", 'Latest twelve-month return on assets'),
        ('EXP2', 'PERCENTILERANK(EXP1,N,Y,Y,100)', 'Profitability percentile; higher is better'),
        ('EXP3', "TOTAL_RETURN(CALC_INTERVAL='1Y')", 'Twelve-month total return'),
        ('EXP4', "TOTAL_RETURN(CALC_INTERVAL='1M')", 'Latest one-month total return'),
        ('EXP5', '(1+EXP3/100)/(1+EXP4/100)-1', 'Twelve-month trend excluding the latest month'),
        ('EXP6', 'PERCENTILERANK(EXP5,N,Y,Y,100)', 'Momentum percentile; higher is better'),
        ('EXP7', '(EXP2+EXP6)/2', 'Equal average of the two ranks'),
        ('EXP8', 'PERCENTILERANK(EXP7,N,Y,Y,100)', 'Re-rank the combined score'),
    ]
    formula_rows = ''.join(f'<tr><th scope="row">{line}</th><td><code>{escape(expression)}</code></td><td>{description}</td></tr>' for line, expression, description in expressions)
    risk_labels = [('annual_TE', 'Monthly returns', 'Prescribed 60-month estimation window, where available'), ('cash_daily_63_TE', '63 daily sessions', 'Recent cash-distribution returns'), ('cash_daily_252_TE', '252 daily sessions', 'One-year cash-distribution returns'), ('conditional_short_history_TE', 'Short-history guard', 'Conditional on assumed volatility ceilings')]
    risk_rows = ''.join(f'''<div class="r3-risk-row"><div><strong>{label}</strong><span>{description}</span></div><div class="r3-risk-track" aria-hidden="true"><i style="width:{monthly_risk[key] / .08 * 100:.5f}%"></i><span class="r3-guard"></span><span class="r3-limit"></span></div><b>{percent(monthly_risk[key])}</b></div>''' for key, label, description in risk_labels)
    sizing_rows = ''.join(f'<tr><th scope="row">{percent(r["quant_NAV"], 0)}</th><td>{percent(r["conditional_short_history_TE"])}</td><td>{"Within guard" if r["passes_risk_guard"] == "True" else "Above guard"}</td></tr>' for r in rows(results / 'risk_sizing.csv')[:3])
    regime_names = {'IEF': 'Treasuries (IEF)', 'SPY': 'US stocks (SPY)', 'GLD': 'Gold (GLD)', 'DBC': 'Commodities (DBC)'}
    regime_table = {row['']: row for row in rows(results / 'macro_regime_context.csv')}
    macro_context_rows = ''.join(f'<tr><th scope="row">{regime_names[ticker]}</th><td>{float(regime_table[ticker]["Sharpe"]):.2f}</td><td>{float(regime_table[ticker]["t_statistic"]):.2f}</td></tr>' for ticker in regime_names)
    holdings_rows = ''.join(f'''<tr data-holding data-component="{escape(p['component'])}" data-search="{escape((p['ticker'] + ' ' + p['name'] + ' ' + p['identifier']).lower())}"><th scope="row">{escape(p['ticker'])}<span>{escape(p['name'])}</span></th><td>{escape(p['component'])}</td><td>{int(p['target_shares']):,}</td><td>{percent(p['target_weight'], 3)}</td><td>{int(p['trade_shares']):+,}</td><td>{dollars(p['price'])}</td></tr>''' for p in positions)
    notebook_specs = [
        ('01_round2_review.ipynb', 'Round 2 review', 'Rebuild the NAV, performance and attribution; review the six stock decisions and earlier valuation sensitivities.'),
        ('02_quant_strategy.ipynb', 'Quant strategy', 'Follow the exact FORM rule, the 26-stock selection and all eleven Bloomberg backtest comparisons.'),
        ('03_macro_strategy.ipynb', 'Macro strategy', 'Trace the overheating diagnosis, SHY and gold allocations, alternatives and conditions that would weaken the view.'),
        ('04_portfolio_and_risk.ipynb', 'Portfolio and risk', 'Recalculate capital sizing, whole-share trades, joint risk, frozen holding periods and stress scenarios.'),
    ]
    notebook_rows = ''.join(f'''<li><div><h3>{title}</h3><p>{description}</p></div><a class="text-link" href="{GITHUB}/blob/main/research/round-3/code/{filename}">Open notebook<span class="sr-only">: {title}</span></a></li>''' for filename, title, description in notebook_specs)
    header = re.search(r'<header class="site-header">.*?</header>', (dist / 'round-2.html').read_text(), re.S).group()
    footer = re.search(r'<footer>.*?</footer>', (dist / 'round-2.html').read_text(), re.S).group()
    preview_label = '<span class="r3-preview-label">Review preview · not published</span>' if preview else ''
    footer = footer.replace('https://github.com/kybeka/meridian-capital/tree/main/research/round-2', CODE).replace('Round 2 code &amp; data ↗', 'Round 3 code &amp; data').replace('Round 2 code & data ↗', 'Round 3 code &amp; data')
    page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Round 3 Research · Meridian Capital</title><meta name="description" content="Meridian Capital's Round 3 portfolio: momentum and profitability, short Treasuries, gold and frozen holding-period tests."><meta name="robots" content="{'noindex, nofollow' if preview else 'index, follow'}"><link rel="icon" href="favicon.svg?v=2" type="image/svg+xml"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="styles.css"><link rel="stylesheet" href="round-3.css"><script src="app.js" defer></script><script src="round-3.js" defer></script></head>
<body class="research-page round3-page"><a class="skip" href="#main">Skip to content</a>{header}
<main id="main"><div class="research-back"><a class="text-link" href="index.html#research">Back to research library</a>{preview_label}</div><div class="section allocation-section">
<div class="section-top"><div><p class="eyebrow">Round 3 / Quantitative &amp; macro investing</p><h1 class="research-title">Signals, macro and the whole portfolio.</h1></div><p class="snapshot-note">Entered 28 November 2026<br>Prices: 27 November close<br>Hold through 27 December</p></div>
<p class="allocation-intro">We put 12% of NAV into 26 momentum–profitability (MQ) stocks, 5% into short US Treasuries and 3% into gold. We keep our Kroger and Hormel positions, reduce Adobe and HPQ, and fund the rest with proportional sales of the original ETFs.</p>
<div class="submission-links" aria-label="Round 3 materials"><a class="button" href="materials/round-3-report.pdf">Read final report (PDF)</a><a class="text-link" href="#notebooks">Explore the four notebooks</a><a class="text-link" href="materials/round-3-model.xlsx" download>Download Excel model</a></div>
<nav class="research-sections" aria-label="On this page"><span>On this page</span><a href="#allocation" aria-current="location">Allocation</a><a href="#round2-review">Round 2</a><a href="#quant">Quant signals</a><a href="#macro">Macro view</a><a href="#risk">Risk</a><a href="#frozen-tests">Holding-period tests</a><a href="#holdings">Holdings</a><a href="#notebooks">Notebooks</a></nav>

<section id="allocation" aria-labelledby="allocation-title">
{heading('allocation-title', '20% of NAV for the new strategies', 'The original strategic asset allocation (SAA) remains our benchmark. We reduce each current core ETF quantity by the same proportion before rounding to whole shares.')}
<div class="r3-allocation-heading"><h3>Where the capital goes</h3><div class="allocation-toggle" role="group" aria-label="Allocation at the same closing prices"><button type="button" data-allocation="after" aria-pressed="true">Round 3</button><button type="button" data-allocation="before" aria-pressed="false">Before trades</button></div></div>
<p class="chart-description" id="allocation-reading" aria-live="polite">Whole-share weights after the 28 November rebalance, valued at the 27 November close.</p>
<div class="r3-capital-bar" aria-hidden="true">{segments}</div>
<div class="r3-allocation-layout"><div>{allocation_rows}</div><div class="r3-funding-note"><h3>Same core proportions, less capital</h3><p>Approximately seven percentage points of NAV come from core ETF sales and thirteen from Round 2 stock reductions. The core quantities fall by about <strong>10.64%</strong> before whole-share rounding.</p><p>The resulting book has <strong>30 company stocks and eight ETFs</strong>. The new quant and macro strategies use 20% of NAV, within the one-third allowance.</p><a class="text-link" href="#holdings">See every position and trade</a></div></div>
<dl class="r3-nav-accounting"><div><dt>Economic NAV</dt><dd>{dollars(nav)}</dd></div><div><dt>Bloomberg principal</dt><dd>{dollars(nav - assumptions['dividend_receivables'])}</dd></div><div><dt>Earned dividends</dt><dd>{dollars(assumptions['dividend_receivables'])}</dd></div><div><dt>Cash after trades</dt><dd>{dollars(cash)}</dd></div></dl>
<p class="source-note">Economic NAV includes the Kroger and Exxon dividend receivables. Bloomberg principal includes securities and cash. Quantities use this post-loss NAV and zero fees.</p>
</section>

<section class="editorial-section" id="round2-review" aria-labelledby="review-title">
{heading('review-title', 'What we carried forward from Round 2', 'From 6 to 27 November, the portfolio lost 0.651%, against 1.994% for the original SAA invested at its target weights at the start of the round. The stocks and smaller commodity position helped limit the loss.')}
<figure class="r3-performance"><div class="r3-chart-title"><h3>Round 2, value of $100</h3><span id="r2-date">27 Nov 2026</span></div><div class="r3-legend"><span><i class="portfolio"></i>Our portfolio <strong id="r2-portfolio">99.35</strong></span><span><i class="benchmark"></i>Original SAA <strong id="r2-saa">98.01</strong></span></div><svg id="r3-round2-chart" role="img" aria-label="Round 2 portfolio and SAA values from 6 to 27 November 2026"></svg><label class="r3-scrubber" for="r2-date-input">Valuation date<input id="r2-date-input" type="range" min="0" max="14" value="14" step="1"><output for="r2-date-input" id="r2-date-output">27 November 2026</output></label><figcaption>Both series start at 100 on 6 November. Dividends are cash or receivables; quantities are held fixed.</figcaption></figure>
<div class="r3-two-column"><div><table class="backtest-table"><caption>Fourteen daily returns, 6–27 November 2026</caption><thead><tr><th scope="col">Portfolio</th><th scope="col">Return</th><th scope="col">Annual vol.</th><th scope="col">Sharpe</th></tr></thead><tbody>{performance_rows}</tbody></table><p class="source-note">Sharpe uses a daily one-month Treasury proxy. This short period gives very unstable annualised ratios.</p><h3 class="r3-subheading">What drove the result?</h3><p>DBC lost about $1.10 million and SPY $160,000. HPQ, Kroger and Hormel together gained about $943,000. We keep KR and HRL unchanged; DBC falls to 15.14% of NAV through the proportional core trim.</p></div><figure class="r3-attribution"><h3>Largest contributions to NAV</h3><p class="chart-description">Percentage points of the 6 November portfolio value.</p>{attribution_rows}<figcaption>Bars show absolute contribution size on a common scale. The sign gives the direction.</figcaption></figure></div>
<div class="r3-table-scroll" role="region" aria-label="Round 2 stock decisions" tabindex="0"><table class="backtest-table r3-decisions"><caption>Keep the investment case under review</caption><thead><tr><th scope="col">Stock</th><th scope="col">Decision</th><th scope="col">Final shares</th><th scope="col">Reason and next catalyst</th></tr></thead><tbody>{decision_rows}</tbody></table></div>
<p class="chart-takeaway">Kroger and Hormel together remain about 15.54% of NAV and both report on 3 December. Keeping their quantities also keeps that concentration in earnings risk.</p>
</section>

<section class="editorial-section" id="quant" aria-labelledby="quant-title">
{heading('quant-title', 'Price momentum, backed by profitability', 'Momentum looks for persistent price trends. Return on assets adds an operating-performance check, so the combined score rewards both recent leadership and profitability.')}
<div class="r3-screen-flow" aria-label="Screen construction"><div class="r3-universe"><h3>Active Russell 1000 stocks</h3><p>Exclude Financials before ranking</p></div><div class="r3-factor-pair"><div><h3>Profitability</h3><p>Latest twelve-month return on assets (ROA)<br>Convert to a percentile rank</p></div><div><h3>Momentum</h3><p>Twelve-month total return, excluding the latest month<br>Convert to a percentile rank</p></div></div><div class="r3-selected"><p>Average the ranks equally, then rank the combined score</p><strong>EXP8 ≥ 98</strong><p>26 stocks · 12% of NAV · about 0.462% each</p></div></div>
<p class="source-note">Percentile ties leave 26 passing names. ROA is a profitability proxy; it does not capture every measure used in a broader quality factor.</p>
<details class="formula-details"><summary>Exact Bloomberg FORM expressions</summary><div class="r3-table-scroll" role="region" aria-label="Bloomberg FORM expressions" tabindex="0"><table class="backtest-table r3-formula-table"><caption>EQS criterion: EXP8 ≥ 98 after the universe and sector filters</caption><thead><tr><th scope="col">Line</th><th scope="col">Expression</th><th scope="col">Role</th></tr></thead><tbody>{formula_rows}</tbody></table></div></details>
<div class="r3-comparison-heading"><div><h3>How the signals compared</h3><p class="chart-description">Standalone equity strategy Sharpe ratios from Bloomberg EQBT.</p></div><div class="allocation-toggle" role="group" aria-label="Quant backtest period"><button type="button" data-quant-sample="Full history" aria-pressed="true">2006–2026</button><button type="button" data-quant-sample="2021 onward" aria-pressed="false">2021–2026</button></div></div>
<div id="quant-comparison" aria-live="polite"></div>
<p class="source-note" id="quant-sample-note">November 2006–October 2026: 240 monthly returns. All strategies use equal weights and monthly reconstitution; returns are gross of costs.</p>
<div class="r3-two-column r3-quant-reasoning"><div><h3>Why this rule, at 12%?</h3><p>The economic case combines delayed price adjustment with operating strength. We tested momentum, profitability, low volatility, a value blend and narrower screens. MQ has no clear historical lead, so we limit its capital and judge its risk in the funded portfolio.</p><p>A 14% or 16% allocation breaches our additional short-history guard. At 12%, the conditional estimate is about 6.08%, below that 6.5% guard.</p></div><div><h3>Where the evidence is weaker</h3><p>MQ's full-history Sharpe is 0.461, against Russell 1000's 0.647. Its regression alpha is −1.26% a year, with a robust t-statistic of −0.44. A positive alpha is not established.</p><p>Fifteen selected companies are in technology, about 6.9% of NAV. The screen also adds energy and commodity exposure. Equal position sizes spread company risk while leaving these sector links.</p></div></div>
<p class="chart-takeaway">Bloomberg reapplies the rule monthly in the historical strategy test. For the challenge, we buy the current 26 names once and freeze their quantities. The full-portfolio tests below use that frozen implementation.</p>
</section>

<section class="editorial-section" id="macro" aria-labelledby="macro-title">
{heading('macro-title', 'Overheating, with stagflation risk', 'Short Treasury income and a modest gold allocation balance our cyclical holdings ahead of the 9 December Fed decision and 10 December CPI release. Manufacturing is expanding and inflation is above its year-earlier level; broader activity is less convincing.')}
<div class="r3-macro-layout"><figure class="r3-regime"><div class="r3-regime-axis">Inflation rising year on year</div><div class="r3-regime-grid"><div><h3>Stagflation</h3><p>Contracting activity<br>Rising inflation</p></div><div class="r3-regime-current"><span>Our baseline</span><h3>Overheating</h3><p>PMI: Sep 54.5; Oct 55.5<br>Sep CPI: 3.7% &gt; 3.0% a year earlier</p></div><div><h3>Recession</h3><p>Contracting activity<br>Falling inflation</p></div><div><h3>Recovery</h3><p>Expanding activity<br>Falling inflation</p></div></div><div class="r3-growth-axis"><span>Activity contracting</span><span>Activity expanding</span></div><figcaption>The Purchasing Managers’ Index (PMI) measures manufacturing activity. September 2026 is the latest complete PMI/Consumer Price Index (CPI) pair. October's year-on-year CPI comparison is unavailable.</figcaption></figure><div class="r3-macro-evidence"><h3>Cross-check the diagnosis</h3><dl><div><dt>October manufacturing PMI</dt><dd>55.5<span>Still above the 50 expansion threshold</span></dd></div><div><dt>October PCE / core PCE inflation</dt><dd>3.8% / 3.3%<span>Personal consumption expenditures; year-on-year inflation</span></dd></div><div><dt>Aug–Oct CFNAI average</dt><dd>−0.047<span>Chicago Fed National Activity Index: close to trend, slightly below</span></dd></div></dl><p>That mixed growth evidence adds stagflation risk. The portfolio already has about 56.4% in equities and 15.1% in DBC, so we use the macro budget for short Treasury income and some gold protection.</p></div></div>
<div class="r3-macro-trades"><article><div class="r3-instrument"><strong>5%</strong><h3>SHY<span>1–3 year US Treasuries</span></h3></div><p>Income drives the return case. The 4.55% SEC yield and duration of 1.77 years provide Treasury income with modest rate sensitivity. Further yield rises can still outweigh income over our short holding period.</p><p><strong>Risk:</strong> a one-percentage-point yield rise costs approximately 1.77% in SHY's price, or 0.09% of portfolio NAV, before income.</p></article><article><div class="r3-instrument"><strong>3%</strong><h3>GLD<span>Physical gold exposure</span></h3></div><p>Central-bank and investment demand support a modest allocation for policy and fiscal uncertainty. We use a smaller weight because gold has no income and can fall when real yields or the dollar rise.</p><p><strong>Risk:</strong> a 15% gold fall costs about 0.45% of portfolio NAV in GLD alone. Gold also fell about 10.2% during Round 2.</p></article></div>
<details class="formula-details"><summary>Alternatives and conditions that would weaken the view</summary><p>STIP already provides short inflation-linked exposure at <strong>17.39% of current NAV</strong>, against 29.03% in the SAA benchmark. SHY overlaps VGSH; substitution barely changes the frozen tests. IEF adds duration, FLOT adds credit risk, and miners add operating risk; the quant basket includes AUGO.</p><div class="r3-table-scroll" role="region" aria-label="TA overheating comparison" tabindex="0"><table class="backtest-table"><caption>The TA’s saved overheating example, recalculated in Notebook 3</caption><thead><tr><th scope="col">Asset</th><th scope="col">Sharpe</th><th scope="col">t-statistic</th></tr></thead><tbody>{macro_context_rows}</tbody></table></div><p>IEF and gold have weak t-statistics, and IEF has longer maturity than SHY. This illustration provides limited historical context for the choice of exposures.</p><p>Core CPI on 10 December or core PCE on 23 December at least 0.4% month-on-month would raise the risk that yield losses outweigh short-horizon income. Our combined GLD condition is a positive three-month CFNAI average on 21 December together with published core PCE at or below 3.1% year-on-year on 23 December. Improving growth and easing inflation would weaken the stress-protection case. These are judgement-based monitoring thresholds; holdings remain frozen during the challenge.</p><p>The 5:3 SHY/GLD mix has a 0.513 Sharpe in a monthly exposure diagnostic, against SAA's 0.627. In the complete frozen portfolio, returning the macro capital to the core gives the same 11-of-18 Sharpe win count and slightly higher mean active return. Macro lowers estimated total volatility from 9.95% to 9.55%; these tests establish no clear Sharpe gain from adding it.</p><p>In the whole-portfolio inflation/real-yield scenario, the portfolio loses 6.94% versus 0.93% for SAA. SHY and GLD contribute 0.525 percentage points of that loss. Neither position guarantees protection from rising real yields.</p></details>
<p class="source-note">Dated inputs: SHY yield and duration as of 25 November; economic releases available by the 27 November close. <a href="https://www.ismworld.org/supply-management-news-and-reports/reports/ism-pmi-reports/pmi/october/">ISM PMI</a>, <a href="https://www.bls.gov/charts/consumer-price-index/">BLS CPI</a>, <a href="https://www.bea.gov/news/2026/personal-income-and-outlays-october-2026">BEA PCE</a>, <a href="https://fred.stlouisfed.org/series/CFNAI">CFNAI</a>, <a href="https://www.ishares.com/us/products/239452/ishares-13-year-treasury-bond-etf">SHY</a>, <a href="https://www.spdrgoldshares.com/usa/gld/">GLD</a>.</p>
</section>

<section class="editorial-section" id="risk" aria-labelledby="risk-title">
{heading('risk-title', 'Budget the risk across the entire book', 'Tracking error (TE) measures the volatility of portfolio returns relative to the unchanged SAA. We estimate retained stocks, new stocks, macro ETFs and funding sales together.')}
<div class="r3-risk-legend"><span><i class="guard"></i>Our additional guard: 6.5%</span><span><i class="limit"></i>Written monthly TE ceiling: 7%</span></div>{risk_rows}
<div class="r3-two-column r3-risk-detail"><div><h3>Why stop at 12% quant?</h3><table class="backtest-table"><caption>Before the final 125-share HPQ cash adjustment</caption><thead><tr><th scope="col">Quant NAV</th><th scope="col">Short-history TE</th><th scope="col">6.5% guard</th></tr></thead><tbody>{sizing_rows}</tbody></table><p class="source-note">AUGO has 15 monthly observations and SNDK 20. The conditional guard raises the assumed volatility of short-history stocks; it depends on those assumed ceilings.</p></div><div><h3>Compliance still leaves downside</h3><table class="backtest-table"><caption>Annualised monthly covariance estimates</caption><thead><tr><th scope="col">Risk</th><th scope="col">Round 3</th><th scope="col">SAA</th></tr></thead><tbody><tr><th scope="row">Volatility</th><td>{percent(monthly_risk['annual_volatility'])}</td><td>7.89%</td></tr><tr><th scope="row">One-month 5% VaR</th><td>{percent(monthly_risk['one_month_VaR5'])}</td><td>3.74%</td></tr></tbody></table><p class="source-note">Value at Risk (VaR) uses a zero-mean normal approximation. Correlation estimates need repair because company histories differ. Losses can exceed these figures.</p></div></div>
<details class="formula-details"><summary>Assumed stress scenarios</summary><div class="r3-table-scroll" role="region" aria-label="Stress scenario results" tabindex="0"><table class="backtest-table"><caption>Assumed simultaneous moves; no probabilities assigned</caption><thead><tr><th scope="col">Scenario</th><th scope="col">Round 3</th><th scope="col">SAA</th></tr></thead><tbody>{''.join(f'<tr><th scope="row">{escape(r["scenario"])}</th><td>{percent(r["portfolio_return"])}</td><td>{percent(r["SAA_return"])}</td></tr>' for r in rows(results / 'stress_results.csv')[:3])}</tbody></table></div><p>Disappointing earnings across KR, HRL and Adobe cost about 5.29% of NAV in the saved scenario. A one-percentage-point rise in short yields combined with a 15% gold fall costs about 0.54% in SHY and GLD, before income.</p></details>
<p class="chart-takeaway">There is no written minimum TE for Round 3. The 7% ceiling limits active risk; using more of that allowance does not automatically improve performance. Our estimated total volatility remains above SAA's.</p>
</section>

<section class="editorial-section" id="frozen-tests" aria-labelledby="frozen-title">
{heading('frozen-title', 'Buy once. Test the period we will hold.', 'The remaining challenge has nineteen trading sessions, through the 24 December close. Each replay freezes quantities, keeps dividends as cash and compares both portfolios over identical dates.')}
<div class="r3-test-heading"><h3>Return above or below SAA</h3><div class="allocation-toggle" role="group" aria-label="Frozen holding-period windows"><button type="button" data-windows="nonoverlap" aria-pressed="true">18 non-overlapping</button><button type="button" data-windows="all" aria-pressed="false">327 overlapping</button></div></div>
<p class="chart-description" id="frozen-description">First non-overlapping sequence. Each bar is a nineteen-session holding period, in percentage points above or below SAA.</p>
<svg id="r3-frozen-chart" role="img" aria-label="Active return of frozen nineteen-session portfolios"></svg>
<label class="r3-scrubber" for="frozen-window-input">Inspect a period<input id="frozen-window-input" type="range" min="0" max="17" value="17" step="1"><output for="frozen-window-input" id="frozen-window-output"></output></label>
<div class="r3-window-reading" aria-live="polite"><div><span>Portfolio return</span><strong id="window-portfolio"></strong></div><div><span>SAA return</span><strong id="window-saa"></strong></div><div><span>Active return</span><strong id="window-active"></strong></div><div><span>Sharpe, portfolio / SAA</span><strong id="window-sharpe"></strong></div></div>
<div class="r3-test-results" aria-live="polite"><p><strong id="frozen-sharpe-wins">11 / 18</strong><span>Higher Sharpe than SAA</span></p><p><strong id="frozen-return-wins">13 / 18</strong><span>Higher return than SAA</span></p><p><strong id="frozen-active">+0.28 pp</strong><span>Mean active return</span></p></div>
<div class="research-caveat"><h3>What these tests leave uncertain</h3><p>Changing the non-overlapping starting offset gives Sharpe win rates from 47.1% to 70.6%. A paired block interval for mean active return spans approximately −0.06 to +0.71 percentage points. The longer frozen control, August 2025–October 2026, has Sharpe <strong>1.455 versus SAA's 1.943</strong>.</p><p>The replays use today's selected companies and reused research periods. Overlapping windows share most of their returns. These results give a range of past outcomes; they do not establish an independent future Sharpe advantage.</p></div>
<p class="source-note">Common daily history: 16 July 2025–27 November 2026. Notebook 4 includes every starting offset, alternative holding lengths, forward risk validation and the longer control.</p>
</section>

<section class="editorial-section" id="holdings" aria-labelledby="holdings-title">
{heading('holdings-title', 'The implemented positions', 'Final quantities at the 27 November closing prices. Trade quantities are changes from the Round 2 book; BMY and XOM are included to show the exits.')}
<div class="r3-holdings-tools"><label for="holding-search">Find a ticker or company<input id="holding-search" type="search" placeholder="e.g. KR or Kroger" autocomplete="off"></label><label for="holding-group">Portfolio group<select id="holding-group"><option value="all">All positions and exits</option value="Core ETF">Original ETF core</option><option value="Retained Round 2">Retained Round 2 stocks</option><option value="Quant">Quant stocks</option><option value="Macro">Macro ETFs</option><option value="Exit">Closed positions</option></select></label><a class="text-link" href="data/round3-holdings.csv" download>Download holdings (CSV)</a></div>
<p id="holdings-count" class="source-note" role="status">40 records · 38 held positions and two exits</p>
<div class="r3-table-scroll" role="region" aria-label="Round 3 holdings and trades" tabindex="0"><table class="backtest-table r3-holdings"><caption>28 November 2026 trade date · USD · no fees</caption><thead><tr><th scope="col">Security</th><th scope="col">Group</th><th scope="col">Final shares</th><th scope="col">NAV weight</th><th scope="col">Trade shares</th><th scope="col">Entry price</th></tr></thead><tbody>{holdings_rows}</tbody></table></div><p id="holdings-empty" hidden>No positions match that search.</p>
<p class="source-note">HPQ includes the additional 125 shares bought with rounding cash, leaving {dollars(cash)}. Displayed weights are rounded; the CSV and Excel retain the calculation precision.</p>
</section>

<section class="editorial-section" id="notebooks" aria-labelledby="notebooks-title">
{heading('notebooks-title', 'Follow the calculations', 'The four notebooks use saved inputs and run independently. Read them in this order to follow the review, selection, macro view and final portfolio construction.')}
<ol class="r3-notebook-list">{notebook_rows}</ol>
<div class="r3-downloads"><a class="text-link" href="materials/round-3-report.pdf">Final report (PDF)</a><a class="text-link" href="materials/round-3-model.xlsx" download>Excel model</a><a class="text-link" href="data/round3-holdings.csv" download>Holdings (CSV)</a><a class="text-link" href="{CODE}/submission/latex">Report LaTeX</a><a class="text-link" href="{CODE}">All Round 3 research</a></div>
<p class="source-note">Analysis as of 27 November 2026. The report and this page describe the same 28 November implementation. The notebook folder includes Bloomberg exports, daily and monthly histories, shared calculations and run instructions.</p>
</section>
</div></main>{footer}
<script id="round3-data" type="application/json">__DATA__</script></body></html>'''
    import sys
    sys.path.insert(0, str(research / 'code'))
    import round3
    inputs = round3.load(research)
    benchmark_returns = round3.read_eqbt(inputs.folder / 'bloomberg/eqbt_001_MomentumAndQuality.xlsx').benchmark
    benchmark_metrics = {}
    for label, sample in [('Full history', benchmark_returns), ('2021 onward', benchmark_returns.loc['2021':])]:
        benchmark_metrics[label] = round3.return_statistics(sample, inputs.monthly_rf, sample)['Sharpe']
    data = {
        'allocations': allocations,
        'round2': rows(results / 'round2_nav.csv'),
        'quant': metrics,
        'quantBenchmark': benchmark_metrics,
        'windows': frozen,
        'summaries': summary,
        'positions': positions,
    }
    page = page.replace('__DATA__', json.dumps(data, separators=(',', ':'), allow_nan=False).replace('</', '<\\/'))
    (dist / 'round-3.html').write_text(page)
    shutil.copyfile(research / 'submission/AMC3_Report.pdf', dist / 'materials/round-3-report.pdf')
    shutil.copyfile(results / 'Meridian_Round3_Model.xlsx', dist / 'materials/round-3-model.xlsx')
    shutil.copyfile(results / 'selected_positions.csv', dist / 'data/round3-holdings.csv')
    update_home(dist, preview=preview)
    print(f"Prepared Round 3 {'review preview' if preview else 'page'}: {len(positions)} records, NAV {dollars(nav)}, cash {dollars(cash)}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--release', action='store_true', help='Remove the review label when publication has been approved')
    arguments = parser.parse_args()
    build(arguments.root.resolve(), preview=not arguments.release)
