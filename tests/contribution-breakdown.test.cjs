const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {test} = require('node:test');
const source = fs.readFileSync('dist/challenge-performance.js','utf8');
const helper = source.slice(source.indexOf('    function contributionItems('),source.indexOf('    function inspect('));
const context = vm.createContext({});
vm.runInContext(helper,context);

test('a large book keeps every contribution in the displayed total',()=>{
  const values = Object.fromEntries(Array.from({length:40},(_,i)=>['T'+i,(i-20)/100]));
  context.values=values;
  const result=vm.runInContext('contributionItems(values)',context);
  assert.equal(result.items.length,11);
  assert.equal(result.combined,29);
  const sum = list => list.reduce((total,[,value])=>total+value,0);
  assert.ok(Math.abs(sum(result.items)-sum(Object.entries(values)))<1e-12);
  assert.ok(result.items.some(([ticker])=>ticker==='Other'));
});

test('stocks with no return contribution stay out of earlier-round tooltips',()=>{
  context.values={DBC:-1,KR:.2,ALAB:0,SNDK:0,GLD:0};
  const result=vm.runInContext('contributionItems(values)',context);
  assert.deepEqual(Array.from(result.items,entry=>entry[0]),['KR','DBC']);
  assert.equal(result.combined,0);
});
