'use strict';
const assert = require('node:assert/strict');
const data = require('../matter-mix-data.js');
const ids = data.reagents.map(r => r.id);
const line = text => assert.ok(typeof text === 'string' && text.trim() && !/[<>"\n]/.test(text), text);
assert.equal(data.storeKey, 'matter_mix_records_v1');
assert.deepEqual(ids, ['water','vinegar','lemon','soda','soap','salt','sugar','oil','cabbage','nail']);
assert.deepEqual(Object.keys(data.predictions), ['gas','red','blue','layer','cloudy','dissolve','quiet']);
Object.values(data.predictions).forEach(line);
assert.match(data.safety, /屏幕/);
assert.match(data.safety, /敞口/);
assert.doesNotMatch(JSON.stringify(data), /试喝|尝一尝|摸起来|真实验|必定中性|完全中和|一定中性/);
assert.deepEqual(data.tasks.map(t => t.base), ['oil','cabbage','soda','salt']);
for (const task of data.tasks) {
  [task.name, task.question, task.prompt, task.explanation].forEach(line);
  assert.equal(task.partners.length, 2);
  const choices = [task.base, ...task.partners];
  assert.equal(new Set(choices).size, 3);
  assert.ok(choices.every(id => ids.includes(id)));
  const answers = task.partners.map(id => data.pairs[[id,task.base].sort().join('+')].prediction);
  assert.notEqual(answers[0], answers[1]);
}
assert.equal(Object.keys(data.pairs).length,45);
for (const [key, pair] of Object.entries(data.pairs)) {
  assert.ok(data.kinds[pair.kind], key);
  assert.ok(data.predictions[pair.prediction], key);
  line(pair.text); line(pair.why);
  if (pair.kind === 'gas') assert.equal(pair.prediction,'gas');
  if (pair.kind === 'neutral') {
    assert.match(pair.why, /脂肪酸/);
    assert.equal(pair.prediction,'cloudy');
  }
}
for (const {label,url} of data.sources) {
  line(label);
  assert.equal(new URL(url).protocol, 'https:');
  assert.doesNotMatch(url, /["<>\s]/);
}
assert.ok(data.sources.length >= 3);
console.log('✅ 混合实验台 45 组观察与预判、四组亲子对照任务及模型说明完整');
