'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const activity=require('../content_sources/microbe-habits.js');
const {scenes,review,rows,storeKey}=require('../content_sources/microbe-habits-data.js');
function mock(t,raw,failWrite=false){
  const prev=Object.getOwnPropertyDescriptor(global,'localStorage');
  Object.defineProperty(global,'localStorage',{configurable:true,value:{
    getItem(k){assert.equal(k,storeKey); return raw;},
    setItem(k,v){assert.equal(k,storeKey); if(failWrite)throw Error('quota'); raw=v;},
  }});
  t.after(()=>{if(prev)Object.defineProperty(global,'localStorage',prev);else delete global.localStorage;});
  return ()=>raw;
}
test('健康习惯四课只在指定课显示，插画与七处检查点齐备',()=>{
  assert.equal(activity.html('mm4-1'),'');
  for(let i=1;i<=4;i++)assert.match(activity.html('mm5-'+i),new RegExp('data-habits="mm5-'+i+'"'));
  assert.equal(activity.html('mm5-3').match(/data-mh-zone=/g).length,7);
  assert.equal(activity.html('mm5-3').match(/data-mh-mark=/g).length,7);
  for(const {visual} of [...scenes,...review]){
    const svg=activity.picture(visual);
    assert.match(svg,/<svg/);
    assert.doesNotMatch(svg,/undefined|NaN/);
  }
});
test('既有猜想和已看状态留在原记录，旧笔记只能作文本，亮片题独立解锁',t=>{
  const note='亲子笔记</textarea><b>旧</b>&';
  const id=rows[0].id;
  const saved=mock(t,JSON.stringify({[id]:{guess:'many',seen:true,note}}));
  const store=activity.notebook();
  const state=store.read(), html=activity.washColumn(rows[0],state);
  assert.equal(state[id].note,note);
  assert.equal(state[id].starGuess,'');
  assert.equal(state[id].starSeen,false);
  assert.doesNotMatch(html,/<b>旧|和你猜的一样/);
  assert.match(html,/&lt;\/textarea&gt;/);
  assert.equal(store.update(id,'reveal')[id].starSeen,false);
  store.update(id,'observe','新的蓝色笔记');
  store.update(id,'reason','看见两处不同');
  const after=JSON.parse(saved())[id];
  assert.equal(after.note,'新的蓝色笔记');
  assert.equal(after.originalNote,note);
  assert.equal(after.reason,'看见两处不同');
  assert.equal(after.guess,'many');
  assert.equal(after.seen,true);
});
test('三组独立揭晓，更改预测时收起参考结果，跨读取保留另一组的记录',t=>{
  mock(t,null);
  const first=activity.notebook(),second=activity.notebook();
  assert.equal(activity.overview(first.read()),'');
  for(const row of rows){
    const {id,answer}=row;
    first.update(id,'guess',answer);
    const shown=second.update(id,'reveal')[id];
    assert.ok(shown.starSeen);
    assert.match(activity.outcome(row,shown),/和你猜的一样/);
  }
  assert.equal(activity.overview(first.read()).match(/<svg/g).length,3);
  const another=first.update('soap-20','guess','many');
  assert.equal(activity.overview(another),'');
  assert.equal(another['soap-20'].starSeen,false);
  assert.equal(another['no-wash'].starSeen,true);
  assert.equal(another['water-only'].starSeen,true);
});
test('存储异常时页内保留，不用空表覆盖异常旧记录',t=>{
  for (const [raw,quota] of [['{',false],['null',false],['[]',false],['{}',true]]){
    const saved=mock(t,raw,quota);
    const store=activity.notebook();
    store.update('soap-20','observe','临时笔记');
    assert.equal(store.temporary,true);
    assert.equal(store.read()['soap-20'].note,'临时笔记');
    assert.equal(saved(),raw);
  }
});
