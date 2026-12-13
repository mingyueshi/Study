'use strict';
const assert = require('node:assert/strict');
const scale = require('../microbe-scale-data.js');
const {lessons,tools,missions,units} = require('../microbe-optics-data.js');
const {units:course} = require('../microbes-data.js');
const ids = course.flatMap(u=>u.points.map(p=>p.id));
const valid = s=>assert.ok(typeof s==='string' && s.trim() && !/[<>\n"]/.test(s),String(s));
assert.equal(scale.storeKey,'microbe_scale_v1');
assert.deepEqual(scale.levels.map(l=>l.nm),[70000,30000,2000,100,.3]);
assert.deepEqual(scale.levels.map(l=>l.id),['hair','cell','bacteria','virus','molecule']);
assert.deepEqual(scale.challenges.map(q=>[q.id,q.answer]),[
  ['hair-cell',0],['virus-see',1],['virus-life',1],['pond',1],['yogurt',1],['vaccine',1],
]);
for (const item of [...scale.levels,...scale.challenges]) {
  assert.ok(ids.includes(item.link.slice('#lesson-'.length)), item.link);
}
for (const l of scale.levels) {
  assert.ok(l.markNm>0 && l.markNm<=l.nm);
  [l.sizeLabel,l.text,l.tool,l.compare,l.markLabel].forEach(valid);
}
for(const s of Object.values(scale.sources)) {
  valid(s.name);
  assert.equal(new URL(s.url).protocol,'https:');
  assert.doesNotMatch(s.url,/["<>\s]/);
}
assert.deepEqual(Object.keys(lessons),['mm2-1','mm2-2','mm2-3']);
for(const l of Object.values(lessons)){
  [l.title,l.prompt,l.limit].forEach(valid);
  assert.ok(scale.sources[l.source]);
}
assert.deepEqual(Object.keys(tools),['eye','light','electron']);
assert.deepEqual(missions.map(m=>m.target),['hair','cell','virus','bacteria']);
for(const m of missions){
  assert.ok(tools[m.answer]);
  assert.ok(scale.levels.some(l=>l.id===m.target));
  [m.task,m.reason].forEach(valid);
}
assert.deepEqual(Object.values(units).map(x=>x.nm),[1000000,1000,1]);
console.log('✅ 微生物第二室 · 工具、单位、五级标尺、挑战旧键和回链通过');
