'use strict';
const assert = require('node:assert/strict');
const {units} = require('../matter-data.js');
const {rounds, trails, models, samples, materials, mysteries} = require('../matter-family-data.js');
const ids = units.flatMap(u => u.points.map(p=>p.id));
const line = value => assert.ok(typeof value === 'string' && value.trim() && !/[<>"\n]/.test(value),String(value));
assert.deepEqual(Object.keys(rounds), ids);
for (const {question,options,answer,evidence,hint,swap} of Object.values(rounds)) {
  assert.equal(new Set(options).size,2);
  assert.ok([0,1].includes(answer));
  [question,...options,evidence,hint,swap].forEach(line);
}
for(const key of ['question','hint','swap']) assert.equal(new Set(Object.values(rounds).map(r=>r[key])).size,21);
assert.equal(trails.length,3);
for (const {name,goal,steps} of trails) {
  line(name); line(goal);
  assert.equal(new Set(steps).size,3);
  steps.forEach(id=>assert.ok(ids.includes(id)));
}
assert.deepEqual(Object.keys(models),ids.filter(id=>/^mu[234]-/.test(id)&&!['mu3-3','mu4-5'].includes(id)));
for(const [id,info] of Object.entries(models)) {
  assert.ok(ids.includes(id));
  [info.title,info.task,info.limit,info.source.name].forEach(line);
  assert.equal(new URL(info.source.url).protocol,'https:');
  assert.doesNotMatch(info.source.url,/["<>\s]/);
}
assert.deepEqual(Object.keys(samples), ['lemon','vinegar','water','soda','soap','cleaner']);
for(const sample of Object.values(samples)) {
  [sample.name,sample.shade,sample.text].forEach(line);
  assert.match(sample.color,/^#[a-f0-9]{6}$/i);
  assert.ok(Number.isInteger(sample.ph) && sample.ph>=0 && sample.ph<=14);
}
assert.equal(samples.water.ph,7);
assert.deepEqual(materials.salt.limits,[36,36.5,37.5]);
assert.deepEqual(materials.sugar.limits,[204,241,288]);
for (const item of mysteries) {
  [item.title,item.clue,item.why].forEach(line);
  assert.ok(['bubbles','iron','salt','ice'].includes(item.scene));
  assert.ok([0,1].includes(item.answer));
}
assert.ok(mysteries.length>=4);
console.log('✅ 物质实验室 21 课亲子轮答、3 条路线、样品和实验模型校验通过');
