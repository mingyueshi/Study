'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const course = require('../content_sources/microbes-data.js');
const family = require('../content_sources/microbe-family.js');
const atlas = require('../content_sources/microbe-atlas-data.js');
const art = require('../content_sources/microbe-art.js');
const figures = require('../content_sources/microbes-figures.js');

test('每课两人轮答，证据与原题对应，路线终点接五室接力赛',()=>{
  for(const p of course.units.flatMap(u=>u.points)) {
    const vote=family.guess(p), result=family.result(p);
    assert.equal(vote.match(/data-mf-vote=/g).length,2);
    assert.ok(!vote.includes(p.family.why));
    assert.ok(result.includes(p.family.options[p.family.answer]+'。'));
    assert.ok(result.includes(p.family.why) && result.includes(p.family.swap));
    assert.ok(!result.includes('<details open'));
    assert.ok(figures.has(p.fig));
  }
  for(const {steps} of course.trails) steps.forEach((id,i)=>{
    assert.ok(family.trail(id).includes('#lesson-'+(steps[i+1]||'mm5-4')));
  });
  assert.equal(family.trail('mm5-4'),'');
});

test('五套线索卡每题有唯一匹配，四选项按另一种次序展示',()=>{
  for(const id of ['mm1-2','mm1-3','mm1-4','mm3-1','mm3-4']) {
    const {count}=figures.cardAt(id,0);
    const positions=new Set();
    for(let i=0;i<count;i++){
      const {options,row,answer}=figures.cardAt(id,i);
      assert.equal(options.filter(o=>o.key===answer).length,1);
      assert.equal(answer,options.length===4?row.id:String(row.answer));
      assert.ok(row.detail||row.reason);
      positions.add(options.findIndex(o=>o.key===answer));
    }
    assert.equal(positions.size,figures.cardAt(id,0).options.length);
  }
});

test('所有插画在三帧中都能离线绘制，超出范围回到第一帧',()=>{
  const ids=new Set([atlas.pond,atlas.families,atlas.foods,atlas.judgments,atlas.claims,atlas.market].flat().map(r=>r.id));
  assert.equal(ids.size,12);
  for(const id of ids) {
    for(const t of [0,1,2]){
      const svg=art.draw(id,t);
      assert.match(svg,/^<g/);
      assert.doesNotMatch(svg,/NaN|undefined|Infinity|href=|<script/);
    }
    assert.equal(art.draw(id,10),art.draw(id,0));
  }
  assert.notEqual(art.draw('amoeba',1),art.draw('amoeba',0));
  assert.equal(art.draw('unknown'),'');
});

test('观察手册按课保存，限定长度，移除空白和未知课，合并其他课的更新',()=>{
  const db=new Map();
  const store=()=>({getItem:k=>db.get(k),setItem:(k,v)=>db.set(k,v)});
  const book=family.notebook(store),other=family.notebook(store);
  book.write('unknown','a','b');
  assert.equal(db.size,0);
  book.write('mm1-1','有四位住客','');
  other.write('mm1-2',' ','a'.repeat(800));
  assert.equal(book.read()['mm1-2'].thought.length,400);
  book.write('mm1-1',' ','\n');
  assert.deepEqual(Object.keys(other.read()),['mm1-2']);
  assert.deepEqual([...db.keys()],['microbe_notebook_v1']);
  assert.deepEqual(family.clean({junk:{seen:'1'},'mm5-4':{seen:1,thought:'线索'}}),{'mm5-4':{seen:'',thought:'线索'}});
});

test('禁存储、解析失败或写入失败时只保留本页文字',()=>{
  for(const store of [()=>{throw Error('disabled');},()=>({getItem:()=>'{'}),()=>({getItem:()=>null,setItem(){throw Error('quota');}})]) {
    const book=family.notebook(store);
    book.write('mm3-3','一个气室','想再看看');
    assert.ok(book.temporary);
    assert.equal(book.read()['mm3-3'].seen,'一个气室');
    book.write('mm3-3','','');
    assert.deepEqual(book.read(),{});
  }
});
