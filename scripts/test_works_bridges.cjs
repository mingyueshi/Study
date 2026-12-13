const test = require('node:test');
const assert = require('node:assert/strict');
const arch = require('../static/study_topics/works/zhaozhou-bridge.js');
const crossing = require('../static/study_topics/works/hzmb.js');

function walk(model, ...actions) {
  return actions.reduce((state, action) => model.step(Object.freeze(state), action), model.initial());
}

test('赵州桥按水位比较过水小拱。填石不会改变水面高度', () => {
  for (const [water, count] of [['low', 0], ['middle', 2], ['high', 4]]) {
    const open = walk(arch, water);
    const filled = arch.step(open, 'solid');
    assert.equal(arch.describe(open).readings[2], '过水小拱 ' + count + ' 个');
    assert.equal(arch.describe(filled).readings[2], '过水小拱 0 个');
    assert.deepEqual(arch.describe(filled).pressed, [water, 'solid']);
    assert.equal(arch.describe(open).solved, false);
    assert.equal(arch.describe(filled).solved, water === 'high');
  }
});

test('赵州桥在两种桥肩下都看过高水位才完成，先填后开同样有效', () => {
  const filled = walk(arch, 'middle', 'solid', 'high');
  assert.equal(arch.describe(filled).solved, false);
  const compared = arch.step(filled, 'open');
  assert.equal(arch.describe(compared).solved, true);
  assert.equal(arch.describe(arch.step(compared, 'low')).solved, true);
  assert.equal(arch.describe(arch.initial()).solved, false);
});

test('港珠澳大桥切换方案回到起点，假设桥段分别受净空和限高约束', () => {
  for (const [scheme, conflict] of [['low', '桥下空间不足'], ['high', '桥塔超出限高']]) {
    const trial = walk(crossing, 'next', 'next', scheme);
    assert.equal(trial.stop, 0);
    const view = crossing.describe(trial);
    assert.ok(view.readings.includes(conflict));
    assert.deepEqual(view.disabled, ['next']);
    assert.deepEqual(crossing.step(trial, 'next'), trial);
    assert.equal(view.solved, false);
  }
});

test('港珠澳大桥在人工岛升降、海床下交错，走完四步并比较另一方案才完成', () => {
  const trip = ['next', 'next', 'next', 'next'];
  const halfway = walk(crossing, 'low', 'tunnel', 'next', 'next');
  assert.ok(crossing.describe(halfway).readings.includes('车在海床下方'));
  assert.equal(crossing.describe(halfway).solved, false);
  const arrived = walk(crossing, 'high', 'tunnel', ...trip);
  assert.equal(crossing.describe(arrived).solved, true);
  assert.equal(crossing.describe(arrived).labels.next, '重新出发');
  const replay = crossing.step(arrived, 'next');
  assert.equal(replay.stop, 0);
  assert.equal(crossing.describe(replay).solved, true);
  assert.equal(crossing.describe(walk(crossing, ...trip)).solved, false);
  assert.equal(crossing.describe(walk(crossing, ...trip, 'low')).solved, true);
  assert.equal(crossing.describe(crossing.initial()).solved, false);
});
