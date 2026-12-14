'use strict';
const assert = require('node:assert/strict');
const {lessons} = require('../human-body.json');
const cards = require('../../static/science/body-frames-data.js');
const processes = lessons.filter(l => l.animation);
assert.deepEqual(Object.keys(cards), processes.map(l => l.slug));
function prose(text) {
  assert.ok(typeof text === 'string' && text.trim());
  assert.doesNotMatch(text, /[<>\n"]/);
}
for (const lesson of processes) {
  const rounds = cards[lesson.slug];
  assert.equal(rounds.length, 2);
  assert.equal(new Set(rounds.map(r => r.question)).size, 2);
  for (const r of rounds) {
    [r.question, r.hint, r.why].forEach(prose);
    assert.ok([0, 1].includes(r.answer));
    assert.equal(r.shots.length, 2);
    assert.notEqual(r.shots[0].label, r.shots[1].label);
    const [a,b] = r.shots.map(s => [s.mode, s.phase, s.fraction]);
    assert.notDeepEqual(a,b);
    for (const s of r.shots) {
      [s.alt, s.label].forEach(prose);
      const mode = lesson.animation.modes.find(m => m.id === s.mode);
      assert.ok(mode?.phases.some(p => p.id === s.phase), lesson.slug+' / '+s.phase);
      assert.ok(Number.isFinite(s.fraction) && s.fraction >= 0 && s.fraction < 1);
    }
  }
}
console.log('人体定格侦探 · 6 课、12 道读图题和 24 个原动画时刻校验通过');
