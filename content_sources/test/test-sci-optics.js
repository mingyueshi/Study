'use strict';
const assert = require('node:assert/strict');
const data = require('../sci-optics-data.js');

function text(value) {
  assert.ok(typeof value === 'string' && value.trim() && !/["<>\n]/.test(value), value);
}
function range(value, min, max) {
  text(value.label);
  assert.equal(value.min, min);
  assert.equal(value.max, max);
  assert.ok(Number.isInteger(value.initial) && value.initial >= min && value.initial <= max);
}

assert.deepEqual(Object.keys(data), ['pinhole', 'shadow']);
for (const experiment of Object.values(data)) {
  for (const field of ['title', 'prompt', 'challenge', 'model']) text(experiment[field]);
  text(experiment.source.title);
  assert.equal(new URL(experiment.source.url).protocol, 'https:');
  assert.doesNotMatch(experiment.source.url, /["<>\s]/);
}
const {pinhole, shadow} = data;
assert.equal(pinhole.height, 6);
assert.deepEqual(Object.keys(pinhole.guesses), ['above', 'level', 'below']);
Object.values(pinhole.guesses).forEach(text);
range(pinhole.lift, -4, 4);
range(pinhole.object, 15, 24);
range(pinhole.screen, 12, 24);
assert.match(pinhole.model, /屏距.*物距/);
range(shadow.angle, 20, 80);
assert.match(shadow.model, /水平/);
assert.match(shadow.model, /平行/);
console.log('✅ 小孔成像和影子实验的条件、预测、原理与来源校验通过');
