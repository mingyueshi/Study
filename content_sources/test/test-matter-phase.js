'use strict';
const assert = require('node:assert/strict');
const {units} = require('../matter-data.js');
const {states, routes, lessons, places, clues, sources} = require('../matter-phase-data.js');
const line = s => assert.ok(typeof s === 'string' && s.trim() && !/[<>"\n]/.test(s), String(s));
assert.deepEqual(Object.keys(lessons),units[0].points.map(p=>p.id));
for (const {title,task,model,refs} of Object.values(lessons)) {
  [title,task,model].forEach(line);
  assert.ok(refs.length && refs.every(id=>Object.hasOwn(sources,id)));
}
for (const [title,url] of Object.values(sources)) {
  [title,url].forEach(line);
  assert.equal(new URL(url).protocol,'https:');
}
assert.deepEqual(Object.keys(states),['ice','water','vapor']);
for (const state of Object.values(states)) [state.label,state.detail].forEach(line);
assert.equal(routes.length,6);
for (const [key,name,heat] of [
  ['ice-water','熔化','吸热'],['water-ice','凝固','放热'],
  ['water-vapor','汽化','吸热'],['vapor-water','液化','放热'],
  ['ice-vapor','升华','吸热'],['vapor-ice','凝华','放热'],
]) {
  const item = routes.find(r=>r.from+'-'+r.to===key);
  assert.equal(item.name,name);
  assert.equal(item.heat,heat);
  line(item.example);
}
assert.equal(clues.length,6);
assert.deepEqual(new Set(clues.map(c=>c.answer)),new Set(routes.map(r=>r.name)));
assert.deepEqual(clues.map(c=>c.scene),['frost','bottle','pond','melt','dry','snow']);
for (const {question,hint,why} of clues) [question,hint,why].forEach(line);
assert.equal(places.length,2);
for (const {name,pressure} of places) [name,pressure].forEach(line);
assert.deepEqual(places.map(p=>p.boil),[100,90]);
assert.match(places[0].pressure,/标准大气压/);
assert.match(places[1].pressure,/70/);
assert.match(lessons['mu1-2'].model,/纯水/);
assert.match(lessons['mu1-3'].model,/气压/);
console.log('✅ 三态六变、吸放热、两地沸点与六个生活谜题校验通过');
