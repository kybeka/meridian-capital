const assert = require('node:assert/strict');
const fs = require('node:fs');
const {test} = require('node:test');
const directory = JSON.parse(fs.readFileSync('dist/data/team-directory.json','utf8'));
test('ten-team directory keeps older books out of the current performance chart', () => {
  assert.equal(directory.teams.length,10);
  assert.equal(new Set(directory.teams.map(t=>t.id)).size,10);
  const chart = JSON.parse(fs.readFileSync('dist/data/peer-valuations.json','utf8'));
  assert.deepEqual(directory.teams.filter(t=>t.chart_included).map(t=>t.id).sort(),chart.series.map(t=>t.id).sort());
  for (const team of directory.teams) {
    assert.ok(team.positions.length>0);
    assert.ok(team.cash_usd>=0);
    assert.ok(team.positions.every(p=>Number.isFinite(p.shares)&&p.shares>0));
    assert.equal(new Set(team.positions.map(p=>p.ticker)).size,team.positions.length);
    assert.equal(new URL(team.source_url).protocol,'https:');
    if(team.chart_included) assert.equal(team.round,3);
  }
  const duck=directory.teams.find(t=>t.id==='duck');
  assert.equal(duck.positions.length,55);
  assert.equal(duck.positions.find(p=>p.ticker==='TBF US').shares,556209);
  const rabbit=directory.teams.find(t=>t.id==='whiterabbit');
  assert.equal(rabbit.positions.find(p=>p.ticker==='IMB LN').currency,'GBp');
  const quontech=directory.teams.find(t=>t.id==='quontech');
  assert.equal(quontech.chart_included,false);
  assert.equal(quontech.reported_performance.through,'2026-11-27');
  const csv=fs.readFileSync('dist/data/team-holdings.csv','utf8').trim().split(/\r?\n/);
  assert.equal(csv.length-1,directory.teams.reduce((n,t)=>n+t.positions.length,0));
});
