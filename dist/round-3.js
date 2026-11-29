const round3 = JSON.parse(document.querySelector('#round3-data').textContent);
const percent = (value, digits = 2) => `${(Number(value) * 100).toFixed(digits)}%`;
const points = value => `${Number(value) >= 0 ? '+' : ''}${(Number(value) * 100).toFixed(2)} pp`;
const date = (value, month = 'short') => new Intl.DateTimeFormat('en-GB', {
  day: 'numeric', month, year: 'numeric', timeZone: 'UTC'
}).format(new Date(`${value}T12:00:00Z`));

function activate(button, selector) {
  document.querySelectorAll(selector).forEach(item => {
    item.setAttribute('aria-pressed', String(item === button));
  });
}

document.querySelectorAll('[data-allocation]').forEach(button => {
  button.addEventListener('click', () => {
    activate(button, '[data-allocation]');
    const measure = button.dataset.allocation;
    round3.allocations.forEach(group => {
      document.querySelector(`[data-allocation-value="${group.key}"]`).textContent = percent(group[measure]);
      document.querySelector(`[data-allocation-detail="${group.key}"]`).textContent = measure === 'after' ? group.detail : group.beforeDetail;
      document.querySelector(`[data-allocation-segment="${group.key}"]`).style.width = percent(group[measure], 8);
    });
    document.querySelector('#allocation-reading').textContent = measure === 'after'
      ? 'Whole-share weights after the 28 November rebalance, valued at the 27 November close.'
      : 'The Round 2 quantities immediately before the trades, valued at the same 27 November prices. This is the inherited book; the original SAA remains the benchmark.';
  });
});

const mainSignals = [
  ['Momentum + profitability', 'Momentum + profitability'],
  ['Momentum', 'Momentum'],
  ['Profitability', 'Profitability'],
  ['Low volatility', 'Low volatility'],
  ['Value + momentum + profitability', 'Value + momentum + profitability'],
];

function showSignals(sample) {
  const signals = mainSignals.map(([strategy, label]) => {
    const record = round3.quant.find(row => row.strategy === strategy && row.sample === sample);
    return {label, value: Number(record.Sharpe), selected: strategy === 'Momentum + profitability'};
  });
  const benchmark = round3.quantBenchmark[sample];
  document.querySelector('#quant-comparison').innerHTML = signals.map(signal => `
    <div class="r3-signal-row${signal.selected ? ' selected' : ''}">
      <strong>${signal.label}${signal.selected ? '<span class="sr-only">, selected rule</span>' : ''}</strong>
      <div class="r3-signal-track" aria-hidden="true"><span style="width:${signal.value / .9 * 100}%"></span></div>
      <b>${signal.value.toFixed(3)}</b>
    </div>`).join('') + `
    <div class="r3-signal-row benchmark"><strong>Russell 1000 benchmark</strong>
      <div class="r3-signal-track" aria-hidden="true"><span style="left:${benchmark / .9 * 100}%"></span></div>
      <b>${benchmark.toFixed(3)}</b></div>`;
  document.querySelector('#quant-sample-note').textContent = sample === 'Full history'
    ? 'November 2006–October 2026: 240 monthly returns. All strategies use equal weights and monthly reconstitution; returns are gross of costs. Every bar uses a 0–0.9 Sharpe scale.'
    : 'January 2021–October 2026: 70 monthly returns. The period changes which signal looks strongest. Every bar uses the same 0–0.9 Sharpe scale.';
}

document.querySelectorAll('[data-quant-sample]').forEach(button => {
  button.addEventListener('click', () => {
    activate(button, '[data-quant-sample]');
    showSignals(button.dataset.quantSample);
  });
});
showSignals('Full history');

const round2Chart = document.querySelector('#r3-round2-chart');
const round2Slider = document.querySelector('#r2-date-input');
const round2Series = round3.round2.map(row => ({
  date: row.date,
  portfolio: Number(row.Portfolio) / Number(round3.round2[0].Portfolio) * 100,
  saa: Number(row['SAA at Round 2 target weights']) / Number(round3.round2[0]['SAA at Round 2 target weights']) * 100,
}));

function plotRound2() {
  const width = Math.max(290, round2Chart.clientWidth);
  const height = 280;
  const left = 44, right = 12, top = 18, bottom = 38;
  const x = index => left + index / (round2Series.length - 1) * (width - left - right);
  const values = round2Series.flatMap(row => [row.portfolio, row.saa]);
  const low = Math.floor(Math.min(...values)), high = Math.ceil(Math.max(...values));
  const y = value => top + (high - value) / (high - low) * (height - top - bottom);
  const path = measure => round2Series.map((row, index) => `${index ? 'L' : 'M'}${x(index)},${y(row[measure])}`).join(' ');
  const selected = Number(round2Slider.value);
  const row = round2Series[selected];
  const ticks = Array.from({length: 4}, (_, i) => low + (high - low) * i / 3);
  round2Chart.setAttribute('viewBox', `0 0 ${width} ${height}`);
  round2Chart.innerHTML = `<title>Round 2 portfolio and SAA, 6–27 November 2026</title>
    <desc>Both series begin at 100. Move the valuation-date slider to read each observation.</desc>
    ${ticks.map(value => `<line class="r3-chart-grid" x1="${left}" x2="${width - right}" y1="${y(value)}" y2="${y(value)}"/><text class="r3-chart-axis" x="${left - 10}" y="${y(value) + 5}" text-anchor="end">${value.toFixed(1)}</text>`).join('')}
    <path class="r3-saa-line" d="${path('saa')}"/><path class="r3-portfolio-line" d="${path('portfolio')}"/>
    <line class="r3-chart-cursor" x1="${x(selected)}" x2="${x(selected)}" y1="${top}" y2="${height - bottom}"/>
    <circle cx="${x(selected)}" cy="${y(row.portfolio)}" r="4" fill="var(--navy)"/>
    <circle cx="${x(selected)}" cy="${y(row.saa)}" r="4" fill="var(--gold)"/>
    <text class="r3-chart-axis" x="${left}" y="${height - 8}">6 Nov</text>
    <text class="r3-chart-axis" x="${width - right}" y="${height - 8}" text-anchor="end">27 Nov 2026</text>`;
  document.querySelector('#r2-date').textContent = date(row.date);
  document.querySelector('#r2-date-output').textContent = date(row.date, 'long');
  document.querySelector('#r2-portfolio').textContent = row.portfolio.toFixed(2);
  document.querySelector('#r2-saa').textContent = row.saa.toFixed(2);
  round2Slider.setAttribute('aria-valuetext', `${date(row.date)}: portfolio ${row.portfolio.toFixed(2)}, SAA ${row.saa.toFixed(2)}`);
}
round2Slider.addEventListener('input', plotRound2);
round2Chart.addEventListener('pointermove', event => {
  if (event.pointerType === 'touch') return;
  const width = round2Chart.clientWidth;
  const fraction = (event.clientX - round2Chart.getBoundingClientRect().left - 44) / (width - 56);
  round2Slider.value = Math.max(0, Math.min(14, Math.round(fraction * 14)));
  plotRound2();
});
new ResizeObserver(plotRound2).observe(round2Chart);

const frozenChart = document.querySelector('#r3-frozen-chart');
const frozenSlider = document.querySelector('#frozen-window-input');
let frozenMode = 'nonoverlap';
let windows = [];

function plotFrozen() {
  const width = Math.max(290, frozenChart.clientWidth);
  const height = 280, left = 48, right = 12, top = 20, bottom = 38;
  const step = (width - left - right) / windows.length;
  const max = Math.max(...windows.map(row => Math.abs(Number(row.active_return)))) * 100;
  const extent = Math.ceil(max * 2) / 2;
  const y = value => top + (extent - value) / (2 * extent) * (height - top - bottom);
  const selected = Number(frozenSlider.value);
  frozenChart.setAttribute('viewBox', `0 0 ${width} ${height}`);
  frozenChart.innerHTML = `<title>Frozen nineteen-session active returns, ${frozenMode === 'all' ? '327 overlapping windows' : '18 non-overlapping windows'}</title>
    <desc>Bars above zero beat the SAA return. Negative bars trail it. Use the period slider to inspect returns and Sharpe ratios.</desc>
    ${[-extent, 0, extent].map(value => `<line class="r3-chart-grid" x1="${left}" x2="${width - right}" y1="${y(value)}" y2="${y(value)}"/><text class="r3-chart-axis" x="${left - 10}" y="${y(value) + 5}" text-anchor="end">${value > 0 ? '+' : ''}${value.toFixed(1)}</text>`).join('')}
    ${windows.map((row, i) => {
      const value = Number(row.active_return) * 100;
      const barWidth = Math.max(.5, step - (frozenMode === 'all' ? 0 : 3));
      return `<rect x="${left + i * step + (step - barWidth) / 2}" y="${y(Math.max(0, value))}" width="${barWidth}" height="${Math.max(.75, Math.abs(y(value) - y(0)))}" fill="${value >= 0 ? 'var(--r3-positive)' : 'var(--r3-negative)'}" opacity="${i === selected ? 1 : .75}"/>`;
    }).join('')}
    <line x1="${left + (selected + .5) * step}" x2="${left + (selected + .5) * step}" y1="${top}" y2="${height - bottom}" class="r3-chart-cursor"/>
    <text class="r3-chart-axis" x="${left}" y="${height - 8}">Jul 2025 starts</text>
    <text class="r3-chart-axis" x="${width - right}" y="${height - 8}" text-anchor="end">Oct 2026 starts</text>`;
  const row = windows[selected];
  document.querySelector('#frozen-window-output').textContent = `${date(row.start)} – ${date(row.end)}`;
  document.querySelector('#window-portfolio').textContent = percent(row.portfolio_return);
  document.querySelector('#window-saa').textContent = percent(row.SAA_return);
  document.querySelector('#window-active').textContent = points(row.active_return);
  document.querySelector('#window-sharpe').textContent = `${Number(row.portfolio_Sharpe).toFixed(2)} / ${Number(row.SAA_Sharpe).toFixed(2)}`;
  frozenSlider.setAttribute('aria-valuetext', `${date(row.start)} to ${date(row.end)}, active return ${points(row.active_return)}`);
}

function showWindows(mode) {
  frozenMode = mode;
  windows = round3.windows.filter(row => mode === 'all' || row.nonoverlapping === 'True');
  frozenSlider.max = windows.length - 1;
  frozenSlider.value = windows.length - 1;
  const sample = mode === 'all' ? 'All overlapping' : 'Non-overlapping';
  const stats = round3.summaries.find(row => row.sample === sample);
  document.querySelector('#frozen-description').textContent = mode === 'all'
    ? 'All overlapping windows. Adjacent starts share eighteen of nineteen daily returns; they are not independent observations. Bars show active return in percentage points.'
    : 'First non-overlapping sequence. Each bar is a nineteen-session holding period, in percentage points above or below SAA.';
  document.querySelector('#frozen-sharpe-wins').textContent = `${stats.Sharpe_wins} / ${stats.windows}`;
  document.querySelector('#frozen-return-wins').textContent = `${stats.return_wins} / ${stats.windows}`;
  document.querySelector('#frozen-active').textContent = points(stats.mean_active_return);
  plotFrozen();
}

document.querySelectorAll('[data-windows]').forEach(button => {
  button.addEventListener('click', () => {
    activate(button, '[data-windows]');
    showWindows(button.dataset.windows);
  });
});
frozenSlider.addEventListener('input', plotFrozen);
frozenChart.addEventListener('pointermove', event => {
  if (event.pointerType === 'touch') return;
  const fraction = (event.clientX - frozenChart.getBoundingClientRect().left - 48) / (frozenChart.clientWidth - 60);
  frozenSlider.value = Math.max(0, Math.min(windows.length - 1, Math.floor(fraction * windows.length)));
  plotFrozen();
});
showWindows('nonoverlap');
new ResizeObserver(plotFrozen).observe(frozenChart);

const search = document.querySelector('#holding-search');
const group = document.querySelector('#holding-group');
function filterHoldings() {
  const query = search.value.trim().toLowerCase();
  let count = 0, held = 0, weight = 0;
  document.querySelectorAll('[data-holding]').forEach((row, i) => {
    const shown = row.dataset.search.includes(query) && (group.value === 'all' || row.dataset.component === group.value);
    row.hidden = !shown;
    if (shown) {
      count += 1;
      held += Number(round3.positions[i].target_shares) > 0 ? 1 : 0;
      weight += Number(round3.positions[i].target_weight);
    }
  });
  document.querySelector('#holdings-count').textContent = `${count} ${count === 1 ? 'record' : 'records'} · ${held} held ${held === 1 ? 'position' : 'positions'} · ${percent(weight)} of NAV`;
  document.querySelector('#holdings-empty').hidden = count > 0;
}
search.addEventListener('input', filterHoldings);
group.addEventListener('change', filterHoldings);
filterHoldings();
