'use strict';
const assert = require('node:assert/strict');
const lessons = require('../human-body.json').lessons;
const labs = require('../../static/science/body-exchange-data.js');

function line(value) {
  assert.ok(typeof value === 'string' && value.trim().length && !/[<>"\n]/.test(value), String(value));
}
assert.deepEqual(Object.keys(labs).sort(), ['endocrine','nutrition','urinary']);
for (const [slug, lab] of Object.entries(labs)) {
  const original = lessons.find(l=>l.slug===slug);
  assert.ok(original?.sources.length);
  [lab.title,lab.task,lab.limit].forEach(line);
  assert.equal(new Set(lab.steps.map(step=>step.label)).size,3);
  for(const step of lab.steps) [step.label,step.note].forEach(line);
}
const {endocrine,urinary,nutrition}=labs;
endocrine.steps.forEach(step=>line(step.feedback));
for (const mark of ['glucose','insulin']) {
  const counts=endocrine.steps.map(step=>{
    line(step[mark+'Text']);
    const count=step[mark];
    assert.ok(Number.isInteger(count) && count>0 && count<=10);
    return count;
  });
  assert.ok(counts[1]>counts[0] && counts[1]>counts[2]);
}
assert.deepEqual(urinary.steps.map(item=>item.route),[['stay'],['pass','return'],['pass','out']]);
for(const step of urinary.steps) {
  assert.equal(step.hints.length,step.route.length);
  step.hints.forEach(line);
  if(step.route.length===2) line(step.clue);
}
assert.deepEqual(nutrition.steps.map(item=>[item.id,item.end]),[['rice','sugar'],['tofu','amino'],['greens','fiber']]);
for(const item of nutrition.steps) [item.start,item.option,item.hint,item.use].forEach(line);
console.log('人体奥秘站 · 胰岛素对照、肾脏分路及营养线索通过校验');
