const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {test} = require('node:test');
const source = fs.readFileSync('dist/challenge-performance.js','utf8');
const groups = JSON.parse(fs.readFileSync('research/tracking/contribution-groups.json','utf8'));
const helper = source.slice(source.indexOf('    function contributionSections('),source.indexOf('    function inspect('));
const context = vm.createContext({contributionData:{groups}});
vm.runInContext(helper,context);
test('every holding contributes once and sector totals preserve the portfolio return',()=>{
  const tickers=groups.flatMap(g=>g.items.flatMap(item=>item.tickers));
  assert.equal(tickers.length,40); assert.equal(new Set(tickers).size,40);
  context.values=Object.fromEntries(tickers.map((ticker,i)=>[ticker,(i-20)/100]));
  const sections=vm.runInContext('contributionSections(values)',context);
  assert.ok(Math.abs(sections.reduce((sum,g)=>sum+g.total,0)-Object.values(context.values).reduce((a,b)=>a+b,0))<1e-12);
  const quant=groups.find(g=>g.label==='Quant sectors');
  assert.equal(quant.items.flatMap(item=>item.tickers).length,26);
  assert.equal(quant.items.length,7);
});
test('zero-contribution quant sectors stay out of earlier-round tooltips',()=>{
  context.values={DBC:-1,KR:.2,ALAB:0,SNDK:0,GLD:0};
  const sections=vm.runInContext('contributionSections(values)',context);
  assert.deepEqual(Array.from(sections,g=>g.label),['Core ETFs','Round 2 stocks']);
});
