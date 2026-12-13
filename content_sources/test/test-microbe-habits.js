'use strict';
const assert = require('node:assert/strict');
const {lessons,scenes,review,rows,options,zones,storeKey,sources} = require('../microbe-habits-data.js');
const {units} = require('../microbes-data.js');
const valid = value => assert.ok(typeof value==='string' && value.trim() && !/[<>"\n]/.test(value),String(value));
assert.deepEqual(Object.keys(lessons),units.find(u=>u.id==='mm5').points.map(p=>p.id));
for (const lesson of Object.values(lessons)){
  [lesson.title,lesson.intro,lesson.limit].forEach(valid);
  assert.ok(lesson.refs.length && lesson.refs.every(key=>Object.hasOwn(sources,key)));
}
for (const {name,url} of Object.values(sources)){
  valid(name);
  assert.match(url,/^https:\/\/www\.(cdc\.gov|ndcpa\.gov\.cn|who\.int)\/[^"'<>\s]+$/);
}
assert.equal(scenes.length,3);
assert.equal(review.length,5);
assert.deepEqual([...scenes,...review].map(q=>q.visual),['sneeze','tissue','snack','drop','scale','bread','defense','hands']);
for (const q of [...scenes,...review]){
  assert.equal(q.options.length,2);
  assert.notEqual(...q.options);
  assert.ok([0,1].includes(q.answer));
  [q.name,q.task,...q.options,q.hint,q.explain].forEach(valid);
}
assert.equal(storeKey,'microbe_handwash_v1');
assert.deepEqual(rows.map(r=>r.id),['no-wash','water-only','soap-20']);
assert.deepEqual(Object.keys(options),['many','middle','few']);
assert.deepEqual(rows.map(r=>r.answer),Object.keys(options));
Object.values(options).forEach(valid);
rows.forEach(({name,result})=>[name,result].forEach(valid));
assert.equal(zones.map(z=>z.key).join(''),'内外夹弓大立腕');
assert.equal(new Set(zones.map(z=>z.label)).size,7);
zones.forEach(({label,action})=>[label,action].forEach(valid));
console.log('✅ 微生物健康习惯室 3 幅日常情境、3 组亮片示意、7 个部位和 5 题亲子回顾通过校验');
