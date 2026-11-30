(async () => {
  const anchor = document.querySelector('#portfolio .performance-footnote');
  if (!anchor) return;
  try {
    const response = await fetch('data/team-directory.json', {cache: 'no-cache'});
    if (!response.ok) return;
    const directory = await response.json();
    if (!Array.isArray(directory.teams) || !directory.teams.length) return;
    const teams = directory.teams;
    const tracked = teams.filter(team => team.chart_included).length;
    const panel = document.createElement('details'); panel.className = 'team-directory';
    const summary = document.createElement('summary');
    summary.textContent = `All ${teams.length} challenge teams · holdings and coverage`;
    const intro = document.createElement('p');
    intro.textContent = `The official directory lists ${teams.length} teams. Our common-price chart covers ${tracked}. The other published books are listed below with their dates and the data still needed for a comparable performance line. This is not the official challenge ranking.`;
    const links = document.createElement('p'); links.className = 'source-note';
    function link(label, url) {
      const parsed = new URL(url, location.href);
      if (parsed.protocol !== 'https:' && parsed.origin !== location.origin) throw Error('Invalid team source');
      const a = document.createElement('a'); a.textContent = label; a.href = parsed.href;
      a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
    }
    links.append(link('Official team directory', directory.official_directory_url), ' · ',
      link('Download all published holdings (CSV)', 'data/team-holdings.csv'),
      ` · Checked ${directory.checked_on}`);
    panel.append(summary, intro, links);
    const list = document.createElement('div'); list.className = 'team-directory-list';
    const number = new Intl.NumberFormat('en-US', {maximumFractionDigits: 3});
    teams.forEach(team => {
      const item = document.createElement('details'); item.className = 'team-directory-item';
      const heading = document.createElement('summary');
      const name = document.createElement('strong'); name.textContent = team.name;
      const status = document.createElement('span');
      status.textContent = `${team.chart_included ? 'On chart' : 'Source only'} · Round ${team.round} · ${team.positions.length} positions`;
      heading.append(name, status);
      const note = document.createElement('p'); note.textContent = team.note;
      const source = document.createElement('p'); source.className = 'source-note';
      source.append(`Holdings dated ${team.reference_date} · `, link('Published source', team.source_url), ' · ', link('Team website', team.website));
      const wrap = document.createElement('div'); wrap.className = 'team-holdings-table'; wrap.tabIndex = 0;
      const table = document.createElement('table');
      const caption = document.createElement('caption'); caption.textContent = `${team.name} · published Round ${team.round} holdings`;
      const head = document.createElement('thead');
      const labels = document.createElement('tr');
      ['Ticker / listing', 'Shares', 'Currency'].forEach(text => {const th = document.createElement('th'); th.scope = 'col'; th.textContent = text; labels.append(th);});
      head.append(labels);
      const body = document.createElement('tbody');
      team.positions.forEach(position => {
        const row = document.createElement('tr');
        [position.ticker, number.format(position.shares), position.currency].forEach(text => {const cell = document.createElement('td'); cell.textContent = text; row.append(cell);});
        body.append(row);
      });
      table.append(caption, head, body); wrap.append(table);
      const cash = document.createElement('p'); cash.className = 'source-note';
      cash.textContent = `Published residual cash: ${new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD'}).format(team.cash_usd)}. Cash and any separately recorded dividend receivables follow each source’s convention.`;
      item.append(heading, note, source, wrap, cash); list.append(item);
    });
    panel.append(list); anchor.before(panel);
  } catch (error) {
    console.info('Team directory unavailable; portfolio chart remains available.');
  }
})();
