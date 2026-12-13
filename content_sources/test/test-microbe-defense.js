'use strict';
const assert = require('node:assert/strict');
const {units} = require('../microbes-data.js');
const {lessons,sources,layers,cells,roles,story,claims,people} = require('../microbe-defense-data.js');
const line = value => assert.ok(typeof value==='string' && value.trim() && !/[<>"\n]/.test(value), String(value));
assert.deepEqual(Object.keys(lessons),units.find(unit=>unit.id==='mm4').points.map(p=>p.id));
for(const {title,task,limit,refs} of Object.values(lessons)){
  [title,task,limit].forEach(line);
  assert.ok(refs.length && refs.every(key=>Object.hasOwn(sources,key)));
}
for(const {name,url} of Object.values(sources)){
  [name,url].forEach(line);
  assert.equal(new URL(url).protocol,'https:');
}
assert.deepEqual(Object.keys(layers),['barrier','patrol','memory']);
assert.deepEqual(Object.keys(cells),['eater','helper','plasma']);
assert.deepEqual(Object.keys(people),['lin','an','qiao']);
assert.equal(story.length,3);
for(const row of [...Object.values(layers), ...story, ...Object.values(people)]){
  [row.label,row.note,row.alt].forEach(line);
}
Object.values(cells).forEach(line);
for (const [list,keys] of [[roles,Object.keys(cells)],[claims,['read','infer']]]){
  assert.deepEqual(new Set(list.map(row=>row.answer)),new Set(keys));
  assert.ok(new Set(list.map(row=>row.question)).size===list.length);
  for (const row of list) [row.question,row.hint,row.why].forEach(line);
}
assert.equal(roles.length,3);
assert.equal(roles[0].answer,'eater');
assert.equal(claims.length,5);
assert.equal(claims[0].answer,'read');
assert.match(story[2].note,/通常/);
assert.match(people.an.note,/间接/);
assert.match(lessons['mm4-4'].limit,/诊断/);
assert.match(lessons['mm4-5'].limit,/传播/);
console.log('✅ 微生物免疫与疫苗 · 五课图解、细胞分工、发热读图及概念边界已校验');
