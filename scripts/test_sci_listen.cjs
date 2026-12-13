'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {html, note, challenge, compare, schedule} = require('../content_sources/sci-listen.js');
const {listening} = require('../content_sources/sci-family-data.js');

test('试听区首屏只有控件，不嵌入自动播放的媒体，初始对比、停止和重听不可用', () => {
  const view = html();
  assert.ok(view.includes(listening.prompt));
  assert.doesNotMatch(view, /autoplay|<audio|<video/);
  assert.match(view, /data-listen-options hidden/);
  for (const action of ['compare', 'stop', 'replay']) assert.ok(view.includes('data-listen="' + action + '" disabled'));
});

test('频率和幅度分别取自课程的四档、三档，A/B 对比有控制变量反馈', () => {
  for (const [f, hz] of listening.hz.entries()) for (const [a, gain] of listening.gain.entries()) {
    assert.deepEqual(note(f + 1, a + 1), {frequency: f + 1, amplitude: a + 1, hz, gain});
  }
  assert.match(compare(note(1, 1), note(1, 1)), /设置相同/);
  assert.match(compare(note(2, 1), note(1, 2)), /都变了/);
  assert.match(compare(note(2, 2), note(3, 2)), /音调更高/);
  assert.match(compare(note(2, 2), note(1, 2)), /音调更低/);
  assert.match(compare(note(3, 2), note(3, 3)), /声音更响/);
  assert.match(compare(note(3, 2), note(3, 1)), /声音更轻/);
});

test('听辨题只改变一个条件，正确方向与实际信号一致，换题不连出同一答案', () => {
  let previous;
  for (let i = 0; i < 30; i++) {
    const {tones: [a, b], answer} = challenge(previous);
    assert.notEqual(answer, previous);
    assert.notEqual(a.hz === b.hz, a.gain === b.gain);
    assert.equal(answer, a.hz < b.hz ? 'higher' : a.hz > b.hz ? 'lower' : a.gain < b.gain ? 'louder' : 'softer');
    previous = answer;
  }
});

test('两段正弦波有淡入淡出、时长上限和停顿，末段自然结束时通知收尾', () => {
  const sources = [], gains = [];
  const context = {
    currentTime: 5,
    createOscillator() {
      const src = {frequency: {setValueAtTime(v) { src.hz = v; }}, connect() {},
        start(t) { this.from = t; }, stop(t) { this.to = t; }};
      sources.push(src);
      return src;
    },
    createGain() {
      const points = [];
      gains.push(points);
      return {connect() {}, gain: {
        setValueAtTime(v, t) { points.push([v, t]); },
        linearRampToValueAtTime(v, t) { points.push([v, t]); },
      }};
    },
  };
  const done = () => {};
  const tones = [note(1, 1), note(4, 3)];
  schedule(context, tones, done);
  assert.equal(sources.length, 2);
  for (const [i, src] of sources.entries()) {
    assert.equal(src.type, 'sine');
    assert.equal(src.hz, tones[i].hz);
    assert.ok(src.from >= context.currentTime && src.to - src.from < 1 && src.to > src.from);
    assert.deepEqual(gains[i].map(pt => pt[0]), [0, tones[i].gain, tones[i].gain, 0]);
    assert.ok(gains[i].every(([,time], j) => j === 0 || time > gains[i][j - 1][1]));
    assert.equal(gains[i][0][1], src.from);
    assert.equal(gains[i].at(-1)[1], src.to);
  }
  assert.ok(sources[1].from > sources[0].to);
  assert.equal(sources[0].onended, undefined);
  assert.equal(sources[1].onended, done);
});
