'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {labs,scenes,roles,night,air,stages}=require('../static/science/body-rhythm-data.js');
const {initial,update,charts,html,countStage}=require('../static/science/body-rhythm.js');
const render=(id,state)=> {
  const view=charts[id](state);
  assert.match(view.figure,/^<svg .*role="img" aria-label="[^"]+"/);
  assert.doesNotMatch(view.figure,/NaN|undefined|Infinity|<animate|<script|https?:/);
  assert.ok(view.note.trim() && view.question.trim());
  return view;
};
test('三课都能独立加载，活动限本地操作，联网资料有标注',()=>{
  assert.equal(html('missing'),'');
  for (const [id,lab] of Object.entries(labs)){
    const markup=html(id);
    for (const keyword of [lab.title,lab.limit,lab.url,'需联网','data-brh-reset','role="status"']) assert.ok(markup.includes(keyword));
    assert.ok(!markup.includes('undefined'));
    render(id,initial(id));
  }
});
test('防御配对必须先答对才能走下一幅，不重复记分，最后一幅可以重玩',()=>{
  const select=(state,key,val)=>update('immunity',state,key,val);
  let state=initial('immunity');
  for (const [i,scene] of scenes.entries()){
    assert.equal(state.index,i);
    const before=render('immunity',state);
    state=select(state,'role',Object.keys(roles).find(k=>k!==scene.answer));
    assert.match(render('immunity',state).note,/再看/);
    assert.deepEqual(select(state,'next'),state);
    state=select(state,'role',scene.answer);
    const view=render('immunity',state);
    assert.ok(view.solved);
    assert.notEqual(before.figure,view.figure);
    assert.ok(view.note.includes(scene.detail));
    assert.equal(view.note.includes('配对完成'),i===scenes.length-1);
    assert.deepEqual(select(state,'role','wall'),state);
    state=select(state,'next');
  }
  assert.deepEqual(state,initial('immunity'));
});
test('汗液模型共用时间轴，只改右边湿度，模拟汗滴数与每格的读数相符',()=>{
  let state=initial('skin');
  for(let i=0;i<=3;i++){
    assert.equal(state.step,i);
    assert.equal(state.humidity,'humid');
    for(const humidity of ['humid','dry']){
      const side=update('skin',state,'air',humidity);
      const {figure,note}=render('skin',side);
      assert.ok(figure.includes('剩 '+air.dry.remaining[i]+' 滴汗。右边'+air[humidity].label+'，剩 '+air[humidity].remaining[i]+' 滴汗。'));
      if(i>0)assert.ok(note.includes(humidity==='dry'?'一样快':'吸收热'));
      assert.deepEqual(side,update('skin',update('skin',initial('skin'),'air',humidity),'heat',String(i)));
    }
    state=update('skin',state,'step');
  }
  assert.deepEqual(state,initial('skin'));
  assert.deepEqual(state,update('skin',state,'heat','10'));
});
test('睡眠轨迹可遍历及切换焦点，格数与图中前后半夜的内容一致',()=>{
  for(let i=1;i<=night.length;i++){
    const state=update('sleep',initial('sleep'),'night',String(i));
    assert.equal(update('sleep',state,'move','1').position,Math.min(night.length,i+1));
    assert.equal(update('sleep',state,'move','-1').position,Math.max(1,i-1));
    const view=render('sleep',state);
    assert.ok(view.question.includes(stages[night[i-1]].label));
    for (const focus of ['deep','rem']){
      const next=update('sleep',state,'find',focus);
      const marked=render('sleep',next);
      const [a,b]=countStage(focus);
      assert.ok(marked.note.includes('前半夜占 '+a+' 格，后半夜占 '+b+' 格'));
      assert.equal(a+b,night.filter(s=>s===focus).length);
      assert.equal(view.question,marked.question);
      assert.notEqual(view.figure,marked.figure);
      assert.deepEqual(update('sleep',next,'find',focus),state);
      assert.deepEqual(update('sleep',next,'reset'),initial('sleep'));
    }
  }
});
