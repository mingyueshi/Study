const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const wall = require('../static/study_topics/works/great-wall.js');
const palace = require('../static/study_topics/works/forbidden-city.js');
const { works } = require('../content_sources/great-works.json');

function play(model, actions, state = model.initial()) {
  return actions.split(' ').reduce((s, action) => model.step(Object.freeze(s), action), state);
}

test('长城要比较两条路线，并真正放大两种材料，重复查看同一材料不计两次', () => {
  const valley = play(wall, 'straight ridge earth stone');
  assert.equal(wall.describe(valley).solved, false);
  const stone = play(wall, 'lens lens lens', valley);
  assert.equal(wall.describe(stone).solved, false);
  assert.match(wall.describe(stone).message, /竖缝/);
  const both = play(wall, 'earth', stone);
  assert.match(wall.describe(both).message, /层纹/);
  assert.equal(wall.describe(both).solved, true);
  assert.deepEqual(wall.describe(both).pressed, ['ridge', 'earth']);
  const justLens = play(wall, 'earth lens stone');
  assert.equal(wall.describe(justLens).solved, false);
  assert.equal(wall.describe(play(wall, 'lens straight', justLens)).solved, true);
});

test('故宫堵在台边时不能越过排水口，疏通后沿原来的路继续前进', () => {
  assert.deepEqual(palace.describe(palace.initial()).disabled, ['next']);
  const stuck = play(palace, 'outlet rain next');
  assert.equal(stuck.position, 'outlet');
  assert.deepEqual(palace.step(stuck, 'next'), stuck);
  assert.deepEqual(palace.describe(stuck).disabled, ['next']);
  assert.equal(palace.describe(stuck).solved, false);
  const cleared = play(palace, 'outlet next', stuck);
  assert.equal(cleared.position, 'ground');
  assert.equal(palace.describe(cleared).solved, false);
  const end = play(palace, 'next axis', cleared);
  assert.equal(end.position, 'canal');
  assert.equal(palace.describe(end).solved, true);
  assert.ok(end.axis);
  assert.deepEqual(palace.describe(end).disabled, ['next']);
});

test('故宫台下的水不受后来堵塞影响，只有下一滴真正受阻才算完成对照', () => {
  const dry = play(palace, 'outlet outlet axis');
  assert.equal(dry.sawPool, false);
  const end = play(palace, 'rain next next outlet next', dry);
  assert.equal(end.position, 'canal');
  assert.equal(palace.describe(end).solved, false);
  const compared = play(palace, 'rain next', end);
  assert.equal(compared.position, 'outlet');
  assert.equal(palace.describe(compared).solved, true);
  assert.equal(palace.describe(palace.initial()).solved, false);
});

for (const [id, model] of [['great-wall', wall], ['forbidden-city', palace]]) {
  test(id + ' 每个可达状态都能在对应插图中绘制，所有按钮都来自课程源', () => {
    const markup = fs.readFileSync(path.join(__dirname, '../templates/study_topics/works', id + '.html'), 'utf8');
    const keys = works.find(work => work.id === id).lab.actions.map(([key]) => key);
    const svg = {
      querySelector(selector) {
        assert.ok(markup.includes('id="' + selector.slice(1) + '"'), selector);
        return { setAttribute(name, value) {
          assert.doesNotMatch(String(value), /undefined|NaN/);
          if (name === 'stroke') assert.ok(markup.includes('id="' + value.slice(5, -1) + '"'));
        } };
      },
    };
    const queue = [model.initial()];
    const seen = new Set();
    while (queue.length) {
      const state = Object.freeze(queue.pop());
      const tag = JSON.stringify(state);
      if (seen.has(tag)) continue;
      seen.add(tag);
      const info = model.describe(state);
      model.draw(svg, state);
      for (const key of [...(info.disabled || []), ...(info.pressed || []), ...Object.keys(info.labels)]) {
        assert.ok(keys.includes(key), key);
      }
      for (const key of keys) queue.push(model.step(state, key));
    }
  });
}
