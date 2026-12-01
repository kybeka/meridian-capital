const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {test}=require('node:test');
const source=fs.readFileSync('dist/challenge-performance.js','utf8');
const helper=source.slice(source.indexOf('  function linePath('),source.indexOf('  try {'));
const context=vm.createContext({});vm.runInContext(helper,context);
test('missing published history stays a gap rather than a zero or invented line',()=>{
 context.values=[null,null,99.09,100];
 assert.equal(vm.runInContext('linePath(values, i=>i, v=>v)',context).trim(),'M2,99.09 L3,100');
 context.values=[100,null,101];
 assert.equal(vm.runInContext('linePath(values, i=>i, v=>v)',context).trim(),'M0,100  M2,101');
});
test('peer labels are anonymous and the named directory is not loaded',()=>{
 const aliases=source.slice(source.indexOf('  const aliases ='),source.indexOf('  function linePath('));
 vm.runInContext(aliases+';this.labels=aliases',context);
 assert.equal(Object.values(context.labels).filter(v=>/^Team [A-I]$/.test(v)).length,9);
 assert.ok(!fs.readFileSync('dist/index.html','utf8').includes('team-directory.js'));
 assert.ok(!source.includes('peer-holdings-sources'));
 assert.ok(!source.includes('All five portfolios'));
});
