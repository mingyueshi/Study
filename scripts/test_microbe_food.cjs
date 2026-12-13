'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {html,dairy,bread,chambers,sections}=require('../content_sources/microbe-food.js');

test('成品结构图按课号渲染，切换酸奶和水分标记不增减微粒',()=>{
  assert.equal(html('mm3-1'),'');
  assert.match(html('mm3-2'),/data-mf-water/);
  assert.match(html('mm3-3'),/data-mf-depth/);
  for(const mode of ['milk','yogurt']) {
    const base=dairy(mode,false), shown=dairy(mode,true);
    assert.notEqual(base.art,shown.art);
    assert.match(shown.note,/水/);
    for(const {art} of [base,shown]){
      assert.equal((art.match(/#ffa850/g)||[]).length,21);
      assert.equal((art.match(/#2488c3/g)||[]).length,7);
      assert.equal((art.match(/<path d="M\d+ \d+L\d+ \d+"\/>/g)||[]).length,mode==='milk'?0:31);
    }
  }
});

test('面包的球状气室不相交，各个截面的孔数和半径由几何计算',()=>{
  for(const [i,c] of chambers.entries()){
    assert.ok(Math.abs(c.z)+c.r<80);
    for(const other of chambers.slice(i+1)){
      assert.ok(Math.hypot(c.x-other.x,c.y-other.y,c.z-other.z)>c.r+other.r);
    }
  }
  for(let z=-60;z<=60;z++) {
    const cut=sections(z);
    assert.equal(cut.length,chambers.filter(c=>Math.abs(c.z-z)<c.r).length);
    for(const circle of cut){
      const c=chambers[circle.index];
      assert.ok(Math.abs(Math.hypot(z-c.z,circle.r)-c.r)<1e-9);
      assert.equal(circle.x,c.x);
      assert.equal(circle.y,c.y);
    }
    assert.ok(bread(z,false).art.includes(cut.length+' 个孔'));
  }
  assert.equal(new Set([-40,0,40].map(z=>sections(z).length)).size,3);
});

test('中间气室的正中截面最大，相切时不多记一个孔',()=>{
  const center=z=>sections(z).find(item=>item.index===0);
  assert.equal(center(0).r,30);
  assert.equal(center(18).r,24);
  assert.equal(center(-18).r,24);
  assert.equal(center(30),undefined);
  assert.match(bread(-40,true).note,/没有穿过/);
  assert.match(bread(0,true).note,/穿过绿圈/);
});
