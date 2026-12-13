/* 逐步操作物质实验室的四个三态模型，不访问数据库或网络。 */
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {html,panels,routeOf,boiling,initial,update} = require('../content_sources/matter-phase.js');
const {clues,places,routes} = require('../content_sources/matter-phase-data.js');

test('六条变化路线保持分子数，交换方向后热量方向相反', () => {
  const s = initial();
  const views = [];
  for (let i=0; i<4; i++) {
    const {visual}=panels['mu1-1'](s);
    views.push(visual);
    assert.equal((visual.match(/#ce501c/g)||[]).length,2);
    update(s,'action','tick');
  }
  assert.equal(new Set(views).size,4);
  assert.equal(panels['mu1-1'](s).visual,views[0]);
  for (const route of routes) {
    update(s,'from',route.from);
    update(s,'to',route.to);
    assert.equal(routeOf(s),route);
    const {visual,note} = panels['mu1-1'](s);
    assert.equal((visual.match(/data-ph-molecule/g)||[]).length,24);
    assert.ok(note.includes(route.name+'时'+route.heat));
    update(s,'action','reverse');
    assert.equal(s.to,route.from);
    assert.notEqual(routeOf(s).heat,route.heat);
    update(s,'to',s.from);
    assert.equal(routeOf(s),route);
  }
  assert.equal(s.seen.size,6);
  assert.equal(update(s,'action','reset').seen.size,1);
});

test('冰水模型中份数守恒，达到相变端点后不继续升温或降温', () => {
  const s=initial();
  for (const n of [3,4,4,3,2,1,0,0]) {
    update(s,'action',n>s.liquid || s.liquid===4 && n===4?'warm':'cool');
    assert.equal(s.liquid,n);
    const {visual,note} = panels['mu1-2'](s);
    assert.ok(visual.includes('冰 '+(4-n)+' 份，水 '+n+' 份，温度 0 ℃'));
    assert.match(note,/0 ℃/);
  }
  assert.equal(update(s,'action','reset').liquid,2);
});

test('20～100 ℃ 意向温度与实际温度分开，两个地点分别达到沸点才出现持续的水蒸气泡', () => {
  // NIST Antoine 系数，344～373 K，所得蒸气压单位是 bar。
  assert.ok(Math.abs(100*10**(5.08354-1663.125/(363.15-45.622))-70)<0.2);
  for (let t=20;t<=100;t++) {
    const s=update(initial(),'temperature',t);
    const {visual} = panels['mu1-3'](s);
    const boilingPlaces=places.filter(p=>boiling(t,p).active);
    assert.equal(boilingPlaces.length,Number(t>=90)+Number(t>=100));
    assert.equal(boiling(t,places[1]).actual,Math.min(90,t));
    assert.equal((visual.match(/data-ph-bubble/g)||[]).length,boilingPlaces.length*15);
  }
});

test('生活图谜首轮不提前显示原因，允许换答、逐题复习和重来', () => {
  const s=initial();
  const render=panels['mu1-4'];
  for (const [i,clue] of clues.entries()) {
    assert.equal(s.index,i);
    assert.ok(render(s).visual.includes(clue.question));
    assert.ok(!render(s).note.includes(clue.why));
    update(s,'guess',clues[(i+1)%clues.length].answer);
    assert.ok(render(s).note.includes(clue.hint));
    update(s,'action','next');
    assert.equal(s.index,i);
    update(s,'guess',clue.answer);
    assert.ok(render(s).note.includes(clue.why));
    assert.equal(s.solved.size,i+1);
    update(s,'action','next');
  }
  assert.equal(s.index,0);
  assert.ok(render(s).note.includes(clues[0].why));
  update(s,'action','reset');
  assert.equal(s.solved.size,0);
  assert.equal(s.guess,'');
  assert.equal(html('mu2-1'),'');
});
