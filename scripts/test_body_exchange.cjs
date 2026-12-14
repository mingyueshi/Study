'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {begin,step,scene}=require('../static/science/body-exchange.js');
const lessons=require('../static/science/body-exchange-data.js');

function check(slug,state){
  const {art,prompt,note}=scene(slug,state);
  assert.match(art,/^<svg .*role="img".*aria-label="[^"]+"/);
  assert.doesNotMatch(art,/NaN|undefined|Infinity|href=|<script/);
  assert.ok(note&&prompt);
}
test('饭前饭后双线索切换保留时间，重复检查不多计，重来恢复起点',()=>{
  const slug='endocrine';
  const initial=begin(slug);
  let state=initial;
  for(const i of [0,1,1,2]){
    state=step(slug,state,'time',String(i));
    const expected=lessons[slug].steps[i];
    for(const track of ['insulin','glucose']){
      state=step(slug,state,'track',track);
      assert.equal(state.time,i);
      const {art,note}=scene(slug,state);
      assert.equal(art.match(/#ffcb42/g).length,expected.glucose);
      assert.equal(art.match(/#5dbef3/g).length,expected.insulin);
      assert.ok(note.includes(expected[track+'Text']));
      check(slug,state);
      const checked=step(slug,state,'check');
      assert.equal(scene(slug,checked).note,expected.feedback);
      assert.equal(expected.feedback.includes('找到了'),i===1);
    }
  }
  assert.deepEqual(state.visited,[0,1,2]);
  assert.deepEqual(step(slug,state,'reset'),initial);
});
test('肾脏三条分路中的每一步都可以订正，走通以后才能换人',()=>{
  const slug='urinary';
  const initial=begin(slug);
  let state=initial;
  const opposite={stay:'pass',pass:'stay',out:'return',return:'out'};
  for(const item of lessons[slug].steps){
    assert.equal(state.level,0);
    for(const answer of item.route){
      check(slug,state);
      assert.equal(step(slug,state,'next'),state);
      const retry=step(slug,state,'pick',opposite[answer]);
      assert.equal(retry.level,state.level);
      assert.match(scene(slug,retry).note,/再试/);
      state=step(slug,retry,'pick',answer);
      assert.equal(state.wrong,false);
    }
    assert.ok(scene(slug,state).complete);
    assert.ok(scene(slug,state).note.includes(item.note));
    check(slug,state);
    state=step(slug,state,'next');
  }
  assert.match(scene(slug,state).note,/三条路都走通/);
  assert.deepEqual(step(slug,state,'reset'),initial);
});
test('午餐路线按任意顺序拼，错选不计数，重复答题可回看不累计',()=>{
  const slug='nutrition';
  const initial=begin(slug);
  let state=initial;
  const meals=lessons[slug].steps;
  for(const i of [2,1,0]){
    const item=meals[i];
    state=step(slug,state,'food',item.id);
    const start=scene(slug,state).art;
    assert.ok(start.includes(item.start));
    for(const other of meals.filter(m=>m!==item)){
      state=step(slug,state,'link',other.end);
      assert.equal(state.done.length,2-i);
      assert.ok(scene(slug,state).note.includes(item.hint));
      assert.equal(scene(slug,state).art,start);
    }
    state=step(slug,state,'link',item.end);
    const {art,note}=scene(slug,state);
    check(slug,state);
    assert.ok(art.includes(item.use)&&art.includes(item.option));
    assert.ok(note.includes(item.note));
    assert.equal(step(slug,state,'link',item.end),state);
  }
  assert.equal(state.done.length,3);
  assert.deepEqual(step(slug,state,'reset'),initial);
});
