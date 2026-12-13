'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {rounds,models,mysteries,materials} = require('../content_sources/matter-family-data.js');
const {html,lab,update,draw,solution,balance,weight} = require('../content_sources/matter-bench.js');

test('十一张实验台与课程一一对应，所有活动都可独立复原',()=>{
  assert.deepEqual(Object.keys(lab),Object.keys(models));
  assert.deepEqual(Object.keys(draw),Object.keys(models));
  for(const id in lab) {
    assert.ok(rounds[id]);
    assert.ok(html(id).includes(models[id].title));
    const snapshot=draw[id](lab[id]);
    assert.ok(snapshot.art && snapshot.note);
    assert.doesNotMatch(JSON.stringify(snapshot),/NaN|undefined/);
    const reset=update(id,{},'action','reset');
    assert.deepEqual(reset,lab[id]);
    assert.notEqual(reset,lab[id]);
  }
  assert.equal(html('mu1-1'),'');
});

test('溶解模型覆盖零加入、刚好饱和、超量和半克余量',()=>{
  for (const m in materials) for (const t of [20,40,60]) for(let n=0;n<=300;n++){
    const {limit,dissolved,rest}=solution(m,t,n);
    assert.ok(dissolved<=limit&&rest>=0);
    assert.equal(dissolved+rest,n);
    assert.equal(rest>0,n>limit);
  }
  assert.deepEqual(solution('salt',40,40),{limit:36.5,dissolved:36.5,rest:3.5});
  assert.match(draw['mu2-2']({material:'sugar',temperature:20,amount:204}).note,/刚好/);
});

test('滤纸不会拦住溶解的盐，选错步骤保留分离进度',()=>{
  const id='mu2-3', s={...lab[id]};
  for (const key of ['salt','water']) update(id,s,'pass',key);
  update(id,s,'action','filter');
  assert.match(draw[id](s).note,/两种都找到了/);
  assert.equal(update(id,s,'pass','sand').show,false);
  const sort='mu2-4', state={...lab[sort]};
  for(const key of ['filter','water','evaporate','filter','filter']) update(sort,state,'sort',key);
  assert.match(state.error,/再过滤/);
  update(sort,state,'sort','evaporate');
  assert.equal(state.step,3);
  assert.match(draw[sort](state).note,/晶体/);
});

test('等体积改变反应份数，读数与是否有剩余一致',()=>{
  for(let acid=1;acid<=6;acid++) for(let base=1;base<=6;base++){
    const b=balance(acid,base);
    assert.equal(b.acid+b.pairs,acid);
    assert.equal(b.base+b.pairs,base);
    assert.equal(b.acid*b.base,0);
    assert.match(draw['mu3-4']({acid,base}).note,acid>base?/偏酸/:acid<base?/偏碱/:/中性/);
  }
  assert.match(draw['mu3-2']({sample:'vinegar'}).note,/红色/);
  assert.match(draw['mu3-2']({sample:'soap'}).note,/蓝绿色/);
});

test('敞口杯总质量守恒，物质侦探题索取证据后才判断',()=>{
  for(let i=0;i<4;i++){
    const {scale,escaped}=weight(i);
    assert.equal(scale+escaped,100);
    assert.equal(escaped,2*i);
  }
  const id='mu4-1';
  let state={...lab[id]};
  for(const c of mysteries){
    assert.ok(!draw[id](state).note.includes(c.why));
    update(id,state,'action','clue');
    assert.ok(draw[id](state).note.includes(c.clue));
    update(id,state,'guess',String(c.answer));
    assert.match(draw[id](state).note,/正确/);
    state=update(id,state,'action','next');
  }
  assert.deepEqual(state,lab[id]);
});

test('三个熄灭情境分别只改变一个条件',()=>{
  const scene=draw['mu4-4'];
  assert.doesNotMatch(scene({scene:0}).art,/×/);
  for(const i of [1,2,3]) {
    const {art,note}=scene({scene:i});
    assert.equal(art.split('×').length,2);
    assert.match(art,/熄灭/);
    assert.match(note,[null,/可燃物/,/氧气/,/温度/][i]);
  }
});
