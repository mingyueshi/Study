'use strict';
const assert = require('node:assert/strict');
const {units, animalGroups} = require('../sci-data.js');
const {rounds, hints, scenes, listening} = require('../sci-family-data.js');
const ids = units.flatMap(u => u.points.map(p => p.id));
function line(s) {
  assert.ok(typeof s === 'string' && s.trim() && !/[<>"\n]/.test(s), String(s));
}
assert.deepEqual(animalGroups.map(group => group.cards.length), [5, 5]);
const animals = new Set();
for (const group of animalGroups) {
  line(group.title);
  for (const card of group.cards) {
    assert.equal(card.length, 4);
    card.forEach(line);
    animals.add(card[1]);
  }
}
assert.equal(animals.size, 10);
assert.deepEqual(Object.keys(rounds), ids);
assert.deepEqual(Object.keys(hints), ids);
assert.equal(new Set(Object.values(hints)).size, ids.length);
Object.values(hints).forEach(line);
for (const round of Object.values(rounds)) {
  const {ask, options, answer, why, teach} = round;
  assert.equal(options.length, 2);
  assert.notEqual(options[0], options[1]);
  assert.ok([0, 1].includes(answer));
  [ask, ...options, why, teach].forEach(line);
}
for (const key of ['ask', 'teach']) assert.equal(new Set(Object.values(rounds).map(r => r[key])).size, ids.length);
assert.deepEqual(Object.keys(scenes), ['su1-1', 'su6-1', 'su8-1']);
for (const {title, prompt, labels, notes, model, source} of Object.values(scenes)) {
  assert.equal(labels.length, notes.length);
  assert.equal(labels.length, 3);
  [title, prompt, ...labels, ...notes, model, source.title].forEach(line);
  assert.equal(new URL(source.url).protocol, 'https:');
  assert.doesNotMatch(source.url, /["<>\s]/);
}
assert.match(scenes['su1-1'].model, /示意/);
assert.equal(listening.hz.length, 4);
assert.equal(listening.gain.length, 3);
for (const levels of [listening.hz, listening.gain]) {
  levels.forEach((v,i) => assert.ok(Number.isFinite(v) && v > (levels[i-1] || 0)));
}
assert.ok(listening.gain.at(-1) <= .05);
line(listening.prompt);
console.log('✅ 科学亲子预测与换位题完整覆盖 39 课，观察场景和试听档位校验通过');
