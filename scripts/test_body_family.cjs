'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {lessons} = require('../content_sources/human-body.json');
const {notebook, order} = require('../static/science/body-family.js');
const ids = lessons.map(l => l.slug);
const key = 'study.body.discoveries.v1';

test('跨课更新合并，空白与未知课不入册，保留其他手册', () => {
  const saved = new Map([['study.body.progress.v1','progress'],['study.body.pulse.v1','pulse']]);
  const storage = () => ({getItem:k => saved.get(k), setItem:(k,v) => saved.set(k,v)});
  const tab = notebook(ids,storage), other = notebook(ids,storage);
  tab.write('sleep','前半夜有深睡','更多吗？');
  other.write('skin','一滴汗','');
  tab.write('unknown','未知','');
  assert.deepEqual(Object.keys(other.read()), ['skin','sleep']);
  tab.write('sleep','  ','\n');
  assert.deepEqual(JSON.parse(saved.get(key)), {skin:{seen:'一滴汗',idea:''}});
  assert.equal(saved.get('study.body.progress.v1'),'progress');
  assert.equal(saved.get('study.body.pulse.v1'),'pulse');
});

test('只保留本课两栏的限长文本', () => {
  const input = {sleep:{seen:['时间'],idea:'好'.repeat(350),name:'名字'}, movement:{seen:''}, other:{seen:'a'}};
  const notes = notebook(ids,()=>({getItem:()=>JSON.stringify(input)}));
  assert.deepEqual(notes.read(), {sleep:{seen:'',idea:'好'.repeat(320)}});
});

test('发现册遇到禁用、损坏或超额时保留本页草稿', () => {
  for(const storage of [()=>{throw Error('blocked');},()=>({getItem:()=>'{' }),()=>({getItem:()=>'[]'}),
    ()=>({getItem:()=>null,setItem(){throw Error('quota');}})]) {
    const notes = notebook(ids, storage);
    notes.write('sleep','好几段','为什么');
    assert.equal(notes.temporary,true);
    assert.equal(notes.read().sleep.idea,'为什么');
    notes.write('sleep','','');
    assert.deepEqual(notes.read(),{});
  }
});

test('接力线索一轮四张，不漏不重，答案位置随题变化', () => {
  const results = [0,0.1,0.4,0.56,0.9].map(v=>order(4,()=>v));
  for(const ids of results) assert.deepEqual([...ids].sort(),[0,1,2,3]);
  assert.ok(new Set(results.map(ids=>ids.join())).size>1);
});
