'use strict';
const assert = require('node:assert/strict');
const data = require('../sci-field-data.js');
const fields = {
  'su7-3': ['volume'],
  'su7-4': ['temperature', 'wind', 'rain'],
  'su7-5': ['cupsA', 'cupsB', 'peopleA', 'peopleB'],
};
const text = value => assert.ok(typeof value === 'string' && value.trim() && !/[<>"\n]/.test(value), value);
assert.deepEqual(Object.keys(data), Object.keys(fields));
for (const [id, names] of Object.entries(fields)) {
  const {title, task, prompt, labels, inputs, demo} = data[id];
  [title, task, prompt, ...labels].forEach(text);
  assert.deepEqual(Object.keys(inputs), names);
  assert.equal(labels.length, id === 'su7-3' ? 3 : 7);
  assert.equal(new Set(labels).size, labels.length);
  assert.equal(demo.length, labels.length);
  for (const [key, spec] of Object.entries(inputs)) {
    text(spec.label);
    if (key === 'wind') {
      assert.deepEqual(spec.options, ['北', '东北', '东', '东南', '南', '西南', '西', '西北', '静风']);
      continue;
    }
    assert.equal(spec.min, key === 'temperature' ? -90 : /people/.test(key) ? 1 : 0);
    assert.ok(Number.isInteger(spec.max) && spec.max > 0);
    assert.equal(spec.step, id === 'su7-5' ? 1 : 0.1);
  }
  for (const row of demo) {
    assert.deepEqual(Object.keys(row), names);
    for (const [key, value] of Object.entries(row)) {
      if (value === null) continue;
      const spec = inputs[key];
      if (key === 'wind') assert.ok(spec.options.includes(value));
      else {
        assert.ok(Number.isFinite(value) && value >= spec.min && value <= spec.max);
        assert.ok(Number.isInteger(value * (spec.step === 1 ? 1 : 10)));
      }
    }
  }
}
const weather = data['su7-4'].demo;
assert.ok(weather.some(row => row.rain === 0));
assert.ok(weather.slice(1, -1).some(row => row.temperature === null && row.rain === null));
const cups = data['su7-5'].demo;
assert.notEqual(cups.filter(row => row.cupsA !== null).length, cups.filter(row => row.cupsB !== null).length);
console.log('科学 · 地球家园三份观察手册数据校验通过');
