'use strict';
const assert = require('node:assert/strict');
const course = require('../human-body.json');
const {labs, roles, scenes, air, stages, night} = require('../../static/science/body-rhythm-data.js');
const valid = value => assert.ok(typeof value === 'string' && value.trim() && !/[<>"\n]/.test(value), String(value));
assert.deepEqual(Object.keys(labs), ['immunity','skin','sleep']);
for (const [slug,lab] of Object.entries(labs)) {
  assert.ok(course.lessons.some(l=>l.slug===slug && l.route_title));
  [lab.title,lab.prompt,lab.limit,lab.source,lab.url].forEach(valid);
  assert.equal(new URL(lab.url).protocol,'https:');
}
assert.deepEqual(Object.keys(roles),['wall','eat','memory']);
Object.values(roles).forEach(valid);
assert.deepEqual(scenes.map(s=>s.answer),Object.keys(roles));
for (const s of scenes) [s.question,s.hint,s.alt,s.detail].forEach(valid);
assert.deepEqual(Object.keys(air),['dry','humid']);
for (const item of Object.values(air)) {
  valid(item.label);
  assert.equal(item.remaining.length,4);
  for (const [i,n] of item.remaining.entries()){
    assert.ok(Number.isInteger(n) && n>=0);
    if (i) assert.ok(item.remaining[i-1]>n);
  }
}
assert.equal(air.dry.remaining[0],air.humid.remaining[0]);
for (let i=1;i<4;i++) assert.ok(air.dry.remaining[i]<air.humid.remaining[i]);
assert.deepEqual(Object.keys(stages),['rem','light','deep']);
for (const s of Object.values(stages)) [s.label,s.detail].forEach(valid);
assert.ok(night.length % 2 === 0 && night[0]==='light');
assert.deepEqual(new Set(night),new Set(Object.keys(stages)));
const count = (id,second)=>night.slice(second?night.length/2:0,second?night.length:night.length/2).filter(key=>key===id).length;
assert.ok(count('deep',false)>count('deep',true));
assert.ok(count('rem',false)<count('rem',true));
assert.ok(night.filter((s,i)=>s==='rem' && night[i-1]!=='rem').length>=4);
console.log('人体奥秘站免疫分工、汗液蒸发对照和睡眠轨迹内容校验通过');
