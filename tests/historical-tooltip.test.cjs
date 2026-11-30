const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {test} = require('node:test');
const source = fs.readFileSync('dist/challenge-performance.js', 'utf8');
const contributions = JSON.parse(fs.readFileSync('dist/data/portfolio-contributions.json','utf8'));
const declarations = source.slice(source.indexOf('    const declaredTickers ='),source.indexOf('    if (contributionData?.reference_date'));
const helper = source.slice(source.indexOf('    function contributionSections('),source.indexOf('    function inspect('));
const context = vm.createContext({contributionData:contributions});
vm.runInContext(declarations+helper,context);

test('later-round inspection keeps the original ticker list and historical contributors', () => {
  const initialTickers = Array.from(contributions.tickers);
  context.later = Object.fromEntries(initialTickers.map((ticker,i)=>[ticker,i/100]));
  for (let i=0;i<3;i++) {
    vm.runInContext('contributionSections(later)',context);
    for (const date of ['2026-10-26','2026-11-06']) {
      context.values=contributions.rows.find(row=>row.date===date).since;
      const shown=Array.from(vm.runInContext('contributionSections(values).flatMap(group=>group.items)',context),entry=>entry[0]);
      const expected=Object.keys(context.values).filter(ticker=>Math.abs(context.values[ticker])>1e-12);
      assert.deepEqual(shown.sort(),expected.sort());
      assert.ok(shown.every(ticker=>['SPY','EEMV','DBC','VGSH','SCHD','STIP'].includes(ticker)));
    }
  }
  assert.deepEqual(Array.from(vm.runInContext('holdingTickers',context)),initialTickers);
  assert.equal(vm.runInContext('Object.isFrozen(holdingTickers)',context),true);
});
