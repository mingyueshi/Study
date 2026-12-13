'use strict';
const assert = require('node:assert/strict');
const {units,trails,facts} = require('../microbes-data.js');
const atlas = require('../microbe-atlas-data.js');
const lessons=units.flatMap(u=>u.points);
const validLine=s=>assert.ok(typeof s==='string' && s.trim() && !/[<>"\n]/.test(s),String(s));
assert.equal(lessons.length,21);
assert.equal(facts.length,5);
for(const {family:f,example} of lessons) {
  assert.equal(f.options.length,2);
  assert.notEqual(...f.options);
  assert.ok([0,1].includes(f.answer));
  [f.question,...f.options,f.why,f.swap,example.hint].forEach(validLine);
}
for (const k of ['question','swap','why']) assert.equal(new Set(lessons.map(p=>p.family[k])).size,21);
assert.equal(new Set(lessons.map(p=>p.example.hint)).size,21);
assert.equal(trails.length,3);
for(const {name,goal,steps} of trails) {
  [name,goal].forEach(validLine);
  assert.equal(new Set(steps).size,3);
  for (const id of steps) assert.ok(lessons.some(p=>p.id===id));
}
assert.equal(new Set(trails.flatMap(t=>t.steps)).size,9);
const {labs,refs,pond,families,foods,judgments,market,claims}=atlas;
assert.deepEqual(Object.keys(labs),lessons.map(p=>p.id).filter(id=>/^mm[13]-/.test(id)));
for (const {title,task,limit,ref} of Object.values(labs)) {
  [title,task,limit].forEach(validLine);
  assert.ok(refs[ref]);
}
for (const [name,url] of Object.values(refs)) {
  validLine(name);
  assert.ok(/^https:\/\//.test(url) && !/[<>"'\s]/.test(url));
}
for (const rows of [pond,families,foods]) {
  assert.equal(rows.length,4);
  assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
  for(const r of rows) [r.name,r.clue,r.detail].forEach(validLine);
}
for(const rows of [judgments,market,claims]) {
  assert.ok(rows.length>=4);
  for(const r of rows) {
    [r.label,r.reason].forEach(validLine);
    assert.ok([0,1].includes(r.answer));
  }
  assert.equal(new Set(rows.map(r=>r.answer)).size,2);
}
console.log('微生物亲子轮答、提示、路线、图鉴和食物观察数据通过校验');
