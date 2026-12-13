'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {lessons,layers,people,roles,story,claims}=require('../content_sources/microbe-defense-data.js');
const {html,initial,update,view,picture}=require('../content_sources/microbe-defense.js');

test('第四室五课可独立渲染，默认内容不依赖网络和存储',()=>{
  for(const id in lessons){
    const card=html(id);
    assert.ok(card.includes(lessons[id].title));
    assert.ok(card.includes(`data-defense="${id}"`));
    assert.ok(card.includes('<svg'));
    assert.ok(card.includes('data-md-note role="status"'));
    assert.ok(card.includes(view(id,initial()).note));
    assert.doesNotMatch(card,/NaN|undefined|<img |<script|\sonclick/);
  }
  assert.equal(html('mm5-1'),'');
});

test('身体三扇窗和三位朋友按看过的内容计数，重选不重复增加，重来只重置当前卡',()=>{
  for(const [id,key,options] of [['mm4-1','layer',layers],['mm4-5','person',people]]){
    const start=initial();
    let s=start;
    for(const [choice,item] of Object.entries(options)){
      s=update(id,s,key,choice);
      assert.ok(view(id,s).note.includes(item.note));
      const repeated=update(id,s,key,choice);
      assert.deepEqual(s,repeated);
    }
    assert.match(view(id,s).progress,/3 \/ 3/);
    assert.equal(update(id,s,key,'missing'),s);
    assert.deepEqual(start,initial());
    assert.deepEqual(update(id,s,'reset'),initial());
  }
});

test('白细胞和体温记录可答错重试，答对才换题，末题后可重新开始',()=>{
  for(const [id,key,list] of [['mm4-2','cell',roles],['mm4-4','evidence',claims]]){
    let s=initial();
    for(const q of list){
      assert.equal(view(id,s).question,q.question);
      assert.ok(!view(id,s).note.includes(q.why));
      const wrong=list.find(row=>row.answer!==q.answer).answer;
      s=update(id,s,key,wrong);
      assert.equal(view(id,s).right,false);
      assert.ok(view(id,s).note.includes(q.hint));
      assert.ok(!view(id,s).note.includes(q.why));
      assert.equal(update(id,s,'next'),s);
      s=update(id,s,key,q.answer);
      assert.equal(view(id,s).right,true);
      assert.ok(view(id,s).note.includes(q.why));
      assert.equal(update(id,s,key,wrong),s);
      s=update(id,s,'next');
    }
    assert.deepEqual(s,initial());
  }
});

test('免疫记忆三页可来回翻看，当前图、文字与页码一致',()=>{
  let s=initial();
  const id='mm4-3';
  for(const index of [0,1,2,0]){
    s=update(id,s,'step',String(index));
    assert.ok(picture('step',s).includes(story[index].alt));
    assert.equal(view(id,s).note,story[index].note);
    assert.ok(view(id,s).progress.includes(`${index+1} / 3`));
  }
  assert.equal(new Set(story.map((_,i)=>picture('step',{choice:String(i)}))).size,3);
  assert.match(picture('evidence',initial()),/38.3 ℃/);
});
