'use strict';
const assert = require('node:assert/strict');
const { test } = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');
const data = require('../content_sources/sci-design-data.js');
const { html, roll, riverModel, windowChoice, render } = require('../content_sources/sci-design.js');

test('三张知识卡有图、有手动操作、无自动播放；数据缺失时脚本可跳过', () => {
  const code = fs.readFileSync(require.resolve('../content_sources/sci-design.js'), 'utf8');
  const window = {};
  vm.runInNewContext(code, { window });
  assert.equal(window.SciDesign, undefined);
  window.SciDesignData = data;
  vm.runInNewContext(code, { window });
  assert.equal(html('su3-2'), '');
  assert.equal(html('constructor'), '');
  for (const [id, d] of Object.entries(data)) {
    const markup = html(id);
    assert.equal(window.SciDesign.html(id), markup);
    assert.match(markup, /<svg data-reading-preserve role="img" aria-label="/);
    assert.equal((markup.match(/aria-pressed="true"/g) || []).length, Object.keys(d.groups).length);
    assert.equal(markup.includes('data-design-time'), Boolean(d.seconds));
    assert.doesNotMatch(markup, /undefined|NaN|Infinity|<animate/);
  }
});

test('足球按相同初速比较，停车后不倒滚，无阻力的球不减速', () => {
  const d = data['su3-1'];
  assert.deepEqual(roll(4, 1, 2), { speed: 2, distance: 6 });
  assert.deepEqual(roll(4, 2, 2), { speed: 0, distance: 4 });
  assert.deepEqual(roll(2, 2, 4), { speed: 0, distance: 1 });
  for (const kick of d.groups.kick.options) {
    for (const track of d.groups.track.options) {
      for (let t = 0; t <= d.seconds; t += .5) {
        const top = roll(kick.speed, d.deceleration, t);
        const bottom = roll(kick.speed, track.deceleration, t);
        assert.ok(top.speed >= 0 && bottom.speed >= 0);
        assert.ok(top.distance <= 16 && bottom.distance <= 16);
        if (track.id === 'ideal') {
          assert.equal(bottom.speed, kick.speed);
          assert.equal(bottom.distance, t * kick.speed);
        } else {
          assert.ok(top.distance >= bottom.distance);
          assert.ok(top.speed >= bottom.speed);
        }
        const output = render['su3-1'](d, { kick: kick.id, track: track.id }, t);
        assert.ok(output.readout.includes(top.distance + ' 米'));
        assert.ok(output.readout.includes(bottom.distance + ' 米'));
      }
    }
  }
});

test('以岸和竹排为参照切换同一时刻，画面、速度、相对距离均同步', () => {
  const d = data['su3-4'];
  for (const b of d.groups.boat.options) {
    for (let t = 0; t <= d.seconds; t += .5) {
      const shore = riverModel(d.raftSpeed, b.speed, false, t);
      const raft = riverModel(d.raftSpeed, b.speed, true, t);
      assert.equal(shore.shore.speed, 0);
      assert.equal(raft.raft.displacement, 0);
      assert.equal(raft.shore.speed, -d.raftSpeed);
      assert.equal(raft.boat.speed, b.speed - d.raftSpeed);
      assert.equal(shore.boat.displacement - shore.raft.displacement, raft.boat.displacement);
      if (b.id === 'same') assert.equal(raft.boat.displacement, 0);
      const positions = ['shore', 'raft'].map(view => {
        const { svg } = render['su3-4'](d, { boat: b.id, view }, t);
        const x = [...svg.matchAll(/data-design-object="(\w+)" transform="translate\((-?\d+)/g)];
        const point = Object.fromEntries(x.map(([, key, value]) => [key, Number(value)]));
        assert.ok(point.boat >= 56 && point.boat <= 664);
        assert.ok(point.raft >= 77 && point.raft <= 643);
        return point;
      });
      const translation = positions[0].shore - positions[1].shore;
      assert.equal(translation, 28 * t * d.raftSpeed);
      assert.equal(positions[0].boat - positions[1].boat, translation);
      assert.equal(positions[0].raft - positions[1].raft, translation);
      assert.equal(positions[1].boat - positions[1].raft, 28 * raft.boat.displacement);
    }
  }
});

test('三间小屋共 27 种搭配，逐条检验需求，保留不止一种合适的方案', () => {
  const d = data['su8-3'];
  const expected = {
    bird: ['clear/pvc', 'clear/aluminum'],
    art: ['frost/wood'],
    stars: ['panel/wood', 'panel/pvc']
  };
  for (const task of Object.keys(expected)) {
    const matches = [];
    for (const pane of ['clear', 'frost', 'panel']) {
      for (const frame of ['wood', 'pvc', 'aluminum']) {
        const state = { task, pane, frame };
        const { paneOK, frameOK } = windowChoice(d, state);
        if (paneOK && frameOK) matches.push(pane + '/' + frame);
        const result = render['su8-3'](d, state);
        assert.equal(result.note.endsWith(d.success), paneOK && frameOK);
        assert.equal(result.note.endsWith(d.bothMissing), !paneOK && !frameOK);
        assert.equal((result.readout.match(/data-met="true"/g) || []).length, Number(paneOK) + Number(frameOK));
        assert.equal(result.svg.includes('filter="url(#sd-frost)"'), pane === 'frost');
      }
    }
    assert.deepEqual(matches, expected[task]);
  }
});
