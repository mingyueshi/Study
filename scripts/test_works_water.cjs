const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const canal = require('../static/study_topics/works/grand-canal.js');
const irrigation = require('../static/study_topics/works/dujiangyan.js');
const { works } = require('../content_sources/great-works.json');

function actions(id) {
  return works.find(work => work.id === id).lab.actions.map(([key]) => key);
}

function play(model, state, keys) {
  return keys.split(' ').reduce((s, key) => model.step(Object.freeze(s), key), state);
}

// 用模板里的真实节点名检查 draw 的回退和重绘，不依赖浏览器。
function scene(id) {
  const markup = fs.readFileSync(path.join(__dirname, '../templates/study_topics/works', id + '.html'), 'utf8');
  const nodes = new Map();
  for (const [, name] of markup.matchAll(/\bid="([^"]+)"/g)) {
    nodes.set('#' + name, { style: {}, setAttribute(attr, value) { this[attr] = value; } });
  }
  return { querySelector: selector => nodes.get(selector) };
}

test('船闸必须进闸后升降水面，水面齐平才能驶出，去返两程衔接', () => {
  assert.deepEqual(actions('grand-canal'), ['left', 'fill', 'drain', 'right', 'sail']);
  const start = canal.initial();
  const open = canal.step(start, 'left');
  assert.equal(canal.describe(open).labels.left, '关左闸');
  assert.equal(canal.step(open, 'fill').level, 2);
  const inside = play(canal, open, 'sail left');
  assert.equal(inside.boat, 'inside');
  assert.equal(canal.describe(inside).labels.sail, '驶出闸室');
  assert.match(canal.describe(canal.step(inside, 'right')).message, /差 3 米/);
  const ready = play(canal, inside, 'fill fill fill right');
  assert.equal(ready.level, 5);
  assert.equal(canal.describe(ready).solved, false);
  const arrived = canal.step(ready, 'sail');
  assert.equal(arrived.boat, 'right');
  assert.equal(canal.describe(arrived).solved, true);
  assert.equal(canal.describe(arrived).labels.sail, '返航进闸');
  const returned = play(canal, arrived, 'sail right drain drain drain left sail');
  assert.equal(returned.boat, 'left');
  assert.equal(returned.level, 2);
  assert.equal(canal.describe(returned).solved, true);
  assert.deepEqual(canal.initial(), start);
});

test('枚举可达船闸状态，水位不越界、开门必齐平、船不能跳过闸室或穿门', () => {
  const keys = actions('grand-canal');
  const visited = new Set();
  const queue = [canal.initial()];
  while (queue.length) {
    const s = queue.pop();
    const id = [s.boat, s.level, s.target, s.gate, s.solved].join(',');
    if (visited.has(id)) continue;
    visited.add(id);
    assert.ok(Number.isInteger(s.level) && s.level >= 2 && s.level <= 5);
    if (s.gate) assert.equal(s.level, s.gate === 'left' ? 2 : 5);
    for (const key of keys) {
      const next = canal.step(Object.freeze(s), key);
      if (s.gate) assert.equal(next.level, s.level);
      if (s.boat !== next.boat) {
        assert.equal(key, 'sail');
        assert.ok(s.boat === 'inside' || next.boat === 'inside');
        assert.equal(s.gate, s.boat === 'inside' ? next.boat : s.boat);
      }
      queue.push(next);
    }
  }
});

test('都江堰必须追到两个终点，非丰水不示意越堰，调节来水本身不计完成', () => {
  assert.deepEqual(actions('dujiangyan'), ['low', 'normal', 'high', 'field', 'spill']);
  for (const water of ['low', 'normal']) {
    const blocked = play(irrigation, irrigation.initial(), water + ' field spill');
    assert.equal(blocked.route, 'blocked');
    assert.equal(blocked.spill, false);
    const high = irrigation.step(blocked, 'high');
    assert.equal(irrigation.describe(high).solved, false);
    assert.equal(irrigation.describe(irrigation.step(high, 'spill')).solved, true);
  }
  const twice = play(irrigation, irrigation.initial(), 'high spill spill');
  assert.equal(irrigation.describe(twice).solved, false);
  const both = play(irrigation, twice, 'field low');
  assert.equal(irrigation.describe(both).solved, true);
  assert.deepEqual(irrigation.describe(both).pressed, ['low']);
  assert.equal(irrigation.describe(irrigation.initial()).solved, false);
});

test('重绘把船和水面同步托高，回退后船与闸门复位', () => {
  const svg = scene('grand-canal');
  const start = canal.initial();
  canal.draw(svg, play(canal, start, 'left sail left fill fill fill right'));
  assert.equal(svg.querySelector('#gc-ship').style.transform, 'translate(280px, -90px)');
  assert.equal(svg.querySelector('#gc-pool').style.transform, 'translateY(-90px)');
  assert.equal(svg.querySelector('#gc-level').textContent, '闸室 5 米');
  assert.equal(svg.querySelector('#gc-right').style.opacity, '0');
  canal.draw(svg, start);
  assert.equal(svg.querySelector('#gc-ship').style.transform, 'translate(0px, 0px)');
  assert.equal(svg.querySelector('#gc-right').style.opacity, '1');
});

test('切换来水情境不能把之前的越堰路径画到少水图上', () => {
  const svg = scene('dujiangyan');
  const both = play(irrigation, irrigation.initial(), 'field high spill');
  irrigation.draw(svg, both);
  const shown = name => svg.querySelector('#djy-' + name).style.opacity === '1';
  assert.ok(shown('overflow') && shown('field') && shown('spill'));
  irrigation.draw(svg, play(irrigation, both, 'low spill'));
  assert.ok(shown('blocked'));
  assert.ok(!shown('spill') && !shown('field') && !shown('overflow'));
  irrigation.draw(svg, irrigation.initial());
  assert.ok(!shown('common') && !shown('blocked'));
});
