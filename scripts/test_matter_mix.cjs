'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const data = require('../content_sources/matter-mix-data.js');
const {sample,stageSVG,history,count,pairOf} = require('../content_sources/matter-mix.js');
const pairs = Object.entries(data.pairs).map(([key,{text}],i) => {
  const [a,b] = key.split('+');
  return {a,b,text,at:i};
});

test('45 种配对顺序不改变结果，预测和倒入阶段不提前出现结论', () => {
  assert.equal(pairs.length,45);
  for (const {a,b,text} of pairs) {
    assert.deepEqual(sample(a,b),sample(b,a));
    assert.equal(pairOf(b,a).text,text);
    for (const phase of ['select','pouring']) {
      const svg = stageSVG({a,b,phase});
      assert.ok(!svg.includes(text));
      assert.doesNotMatch(svg,/mx-bubble|undefined|NaN/);
    }
    const result = stageSVG({a,b,phase:'done'});
    assert.ok(result.includes(text));
    assert.doesNotMatch(result,/undefined|NaN/);
    assert.equal(result.includes('mx-bubble'),pairOf(a,b).kind==='gas');
  }
});

test('相同食用油遇水分层、肥皂水乳化、食盐沉底，固体干混不画液体', () => {
  const oil = data.reagents.find(r=>r.id==='oil');
  for (const id of ['water','cabbage','lemon','vinegar','soda']) {
    const glass = sample('oil',id);
    assert.ok(glass.layer);
    assert.equal(glass.liquid,oil.color);
    assert.equal(glass.bottom,data.reagents.find(r=>r.id===id).color);
  }
  assert.ok(sample('oil','soap').drops);
  for (const id of ['salt','sugar']) {
    assert.ok(sample('oil',id).grains);
    assert.ok(!sample('oil',id).layer);
    assert.ok(!sample('water',id).grains);
    assert.ok(!sample('nail',id).liquid);
  }
  assert.ok(!sample('sugar','salt').liquid);
  assert.ok(sample('sugar','salt').grains);
  assert.ok(sample('soap','vinegar').flakes);
  assert.notEqual(sample('cabbage','vinegar').liquid,sample('cabbage','soda').liquid);
});

test('原记录兼容、坏项跳过、重复混合不挤掉早先观察过的配对', () => {
  const legacy = Array.from({length:40},(_,i)=>({...pairs[0],text:'旧版记录',at:i}));
  assert.deepEqual(history(legacy),legacy);
  assert.deepEqual(history([null,{}, {...pairs[0],a:'missing'}, {...pairs[0],a:pairs[0].b}]),[]);
  assert.deepEqual(history('bad'),[]);
  const all = history([...legacy,...pairs]);
  assert.equal(count(all),45);
  assert.equal(all.length,84);
  assert.deepEqual(history(all),all);
  assert.equal(count(legacy),1);
});

test('对照任务不需要预先记录，明确给出两种可观察的差异', () => {
  for (const task of data.tasks) {
    const [a,b] = task.partners.map(id => sample(task.base,id));
    assert.notDeepEqual(a,b);
  }
});
