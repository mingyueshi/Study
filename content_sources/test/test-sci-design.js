/* 三个亲子操作台。各场景的画幅、单位和素材与这些选项及取值范围配套。 */
'use strict';
const assert = require('node:assert/strict');
const data = require('../sci-design-data.js');
const text = s => assert.ok(typeof s === 'string' && s.trim() && !/[<>"\n]/.test(s), s);
const ids = ['su3-1', 'su3-4', 'su8-3'];
assert.deepEqual(Object.keys(data), ids);
const [ball, river, room] = ids.map(id => data[id]);
for (const d of Object.values(data)) {
  for (const key of ['title', 'prompt', 'model']) text(d[key]);
  assert.ok(d.sources.length);
  for (const s of d.sources) {
    text(s.label);
    assert.equal(new URL(s.url).protocol, 'https:');
  }
  for (const group of Object.values(d.groups)) {
    text(group.label);
    assert.ok(group.options.some(opt => opt.id === group.initial));
    group.options.forEach(opt => text(opt.label));
  }
}
function choices(d, key, ids) {
  const options = d.groups[key].options;
  assert.deepEqual(options.map(o => o.id), ids);
  return options;
}
assert.equal(ball.seconds, 4);
assert.equal(ball.deceleration, 1);
assert.deepEqual(choices(ball, 'kick', ['light', 'strong']).map(o => o.speed), [2, 4]);
assert.deepEqual(choices(ball, 'track', ['grass', 'ideal']).map(o => o.deceleration), [2, 0]);
for (const key of ['start', 'stopped', 'rolling', 'ideal']) text(ball.feedback[key]);
assert.equal(river.seconds, 5);
assert.equal(river.raftSpeed, 2);
choices(river, 'view', ['shore', 'raft']);
assert.deepEqual(choices(river, 'boat', ['slow', 'same', 'fast']).map(o => o.speed), [1, 2, 3]);
for (const key of ['start', 'shore', 'raft', 'slow', 'same', 'fast']) text(river.feedback[key]);
const tasks = choices(room, 'task', ['bird', 'art', 'stars']);
const panes = choices(room, 'pane', ['clear', 'frost', 'panel']);
const frames = choices(room, 'frame', ['wood', 'pvc', 'aluminum']);
for (const part of [...panes, ...frames]) {
  text(part.note);
  assert.ok(part.properties.length);
  for (const prop of part.properties) assert.ok(tasks.some(t => t.pane === prop || t.frame === prop));
}
for (const task of tasks) {
  text(task.needPane);
  text(task.needFrame);
  const pane = panes.filter(o => o.properties.includes(task.pane));
  const frame = frames.filter(o => o.properties.includes(task.frame));
  assert.equal(pane.length, 1);
  assert.ok(frame.length > 0 && frame.length < frames.length);
}
assert.equal(frames.filter(o => o.properties.includes(tasks[0].frame)).length, 2);
text(room.success);
text(room.retry);
text(room.bothMissing);
console.log('✅ 科学操作台：球场、江上竹排、三种选材任务及模型出处校验通过');
