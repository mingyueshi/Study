'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const lib = require('../content_sources/sci-optics.js');
const data = require('../content_sources/sci-optics-data.js');
const figures = require('../content_sources/sci-figures.js');
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-8, `${actual} != ${expected}`);

// 校验实际绘制的两个端点，避免计算正确而手写光路或光屏画偏。
function verifyDiagram(svg) {
  const [, x, y] = svg.match(/data-opt-hole cx="([\d.]+)" cy="([\d.]+)"/).map(Number);
  const [, screen, top, bottom] = svg.match(/data-opt-screen d="M([\d.]+) ([\d.]+)V([\d.]+)"/).map(Number);
  const rays = [...svg.matchAll(/<line data-opt-ray="\w+" x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"/g)]
    .map(match => match.slice(1).map(Number));
  assert.equal(rays.length, 2);
  for (const [x1, y1, x2, y2] of rays) {
    assert.ok(x1 < x && x < x2);
    near(y1 + (y2 - y1) * (x - x1) / (x2 - x1), y);
    near(x2, screen);
    assert.ok(y2 >= top && y2 <= bottom);
  }
  const [tip, tail] = rays;
  near(tip[0], tail[0]);
  assert.ok(tip[1] < tail[1] && tip[3] > tail[3]);
  return {tip, tail};
}

test('脚本或数据缺失时保留小孔、光屏、倒像和两条直线', () => {
  const sandbox = {window: {}};
  for (const name of ['sci-optics', 'sci-figures']) {
    vm.runInNewContext(fs.readFileSync(require.resolve('../content_sources/' + name + '.js'), 'utf8'), sandbox);
  }
  const fallback = sandbox.window.SciFigures.figHTML('sci-light-ray');
  assert.equal(fallback, figures.figHTML('sci-light-ray'));
  assert.match(fallback, /倒像/);
  const {tip, tail} = verifyDiagram(fallback);
  assert.deepEqual(tip, [374, 61, 574, 139]);
  assert.deepEqual(tail, [374, 139, 574, 61]);
  sandbox.window.SciOptics = lib;
  assert.match(sandbox.window.SciFigures.figHTML('sci-light-ray'), /data-optics/);
  assert.equal(lib.html('su4-2'), '');
});

test('全量位置、物距、屏距组合中两线共孔、物像端点匹配且放大率正确', () => {
  const {lift, object, screen} = data.pinhole;
  for (let a = lift.min; a <= lift.max; a++)
    for (let b = object.min; b <= object.max; b++)
      for (let c = screen.min; c <= screen.max; c++) {
        const m = lib.pinholeModel({lift: a, object: b, screen: c});
        const svg = lib.pinholeScene(m, {shown: true});
        const {tip, tail} = verifyDiagram(svg);
        assert.equal(m.answer, a === -3 ? 'level' : a < -3 ? 'above' : 'below');
        near(158 - (tip[1] + tail[1]) / 2, a * 10);
        near(300 - tip[0], b * 10);
        near(tip[2] - 300, c * 10);
        near((tip[3] - tail[3]) / (tail[1] - tip[1]), c / b);
        near(m.height, 6 * c / b);
        const arrows = [...svg.matchAll(/data-opt-arrow="(image|object)" transform="translate\(([\d.]+) ([\d.]+)\) scale\(1 (-?1)\)"/g)];
        assert.equal(arrows.length, 2);
        for (const [, key, x, y, sign] of arrows) {
          const i = key === 'image' ? 2 : 0;
          near(Number(x), tip[i]);
          near(Number(y), tip[i + 1]);
          near(Number(sign) * Math.abs(tail[i + 1] - tip[i + 1]), tail[i + 1] - Number(y));
        }
      }
});

test('预测时藏起像和光线，揭晓后讲方向和大小，对照只归因于单独改变的条件', () => {
  const m = lib.pinholeModel({});
  assert.match(lib.pinholeScene(m, {}), /data-opt-paths display="none"/);
  assert.doesNotMatch(lib.pinholeScene(m, {shown:true}), /data-opt-paths display="none"/);
  const feedback = (changes, state = {}) => lib.comment('pinhole', lib.pinholeModel(changes), {shown:true, saved:m, ...state});
  assert.match(feedback({}, {guess:'below'}), /猜中了/);
  assert.doesNotMatch(feedback({}, {guess:'above'}), /猜中了/);
  assert.match(feedback({lift: 1}), /向下移/);
  assert.match(feedback({object: 15}), /变大/);
  assert.match(feedback({screen: 15}), /变小/);
  assert.match(feedback({screen: 15, object: 15}), /一次只改一个条件/);
  assert.equal(lib.pinholeModel({object: 0}).object, data.pinhole.object.min);
  assert.equal(lib.pinholeModel({screen: NaN}).screen, data.pinhole.screen.initial);
});

test('影子指向来光的对面，光线经过杆顶，升高太阳只缩短影子，换边只改变方向', () => {
  for (const side of [1, -1]) {
    let previous = Infinity;
    for (let angle = data.shadow.angle.min; angle <= data.shadow.angle.max; angle++) {
      const m = lib.shadowModel({angle, side});
      assert.ok(m.length > 0 && m.length < previous);
      previous = m.length;
      near(m.length, lib.shadowModel({angle, side:-side}).length);
      if (angle === 45) near(m.length, 1);
      const {sun, end} = m;
      assert.ok(end.x > 0 && end.x < 600 && (sun.x - 300) * (end.x - 300) < 0);
      near((end.x - 300) / (end.y - 150), (sun.x - 300) / (sun.y - 150));
      near(Math.abs(end.x - 300) / 86, m.length);
      assert.ok(lib.shadowScene(m, {}).includes(`M${sun.x} ${sun.y}L${end.x} ${end.y}`));
    }
  }
  const saved = lib.shadowModel({angle:45});
  assert.match(lib.comment('shadow', lib.shadowModel({angle:45, side:1}), {saved}), /没变，方向换了/);
  assert.equal(lib.shadowModel({angle:0}).angle, data.shadow.angle.min);
});
