'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const scale=require('../content_sources/microbe-scale-data.js');
const optics=require('../content_sources/microbe-optics-data.js');
const {levels,challenges}=scale;
const {levelRatios,cleanProgress,picture,compare,markWidth,render}=require('../content_sources/microbe-scale.js');
const {html,initial,update,convert,view}=require('../content_sources/microbe-optics.js');

test('第二室三张任务卡独立起步，四种对象按指定轮廓判断工具',()=>{
  const ids=Object.keys(optics.lessons);
  for(const id of ids) assert.ok(html(id).includes(optics.lessons[id].title));
  assert.equal(html('mm2-4'),'');
  let state=initial();
  for(const mission of optics.missions){
    for(const key in optics.tools) {
      const scene=view['mm2-1'](update(state,'tool',key));
      assert.equal(scene.task,mission.task);
      assert.equal(scene.text.includes('找对了'),mission.answer===key);
    }
    state=update(state,'action','next');
  }
  assert.deepEqual(state,initial());
});
test('屏幕放大保持图像块数量，切换高分辨率原图才出现两颗亮点',()=>{
  const panel=view['mm2-2'];
  const source=initial(), larger=update(source,'zoom','4'), fine=update(larger,'detail','high');
  const pixels=s=>panel(s).art.match(/<rect/g).length;
  assert.notEqual(panel(larger).art,panel(source).art);
  assert.equal(pixels(source),pixels(larger));
  assert.ok(pixels(fine)>pixels(larger));
  assert.match(panel(fine).text,/两颗亮点/);
  assert.deepEqual(update(fine,'action','reset'),source);
});
test('五级尺寸按同一份纳米值换算，最小读数保留小数',()=>{
  assert.equal(convert(70000,'nm'),'70000');
  assert.equal(convert(70000,'mm'),'0.07');
  assert.equal(convert(.3,'mm'),'0.0000003');
  assert.equal(convert(100,'um'),'0.1');
  for(const l of levels) for(const k in optics.units) {
    assert.ok(Math.abs(Number(convert(l.nm,k))*optics.units[k].nm-l.nm)<1e-10);
  }
});
test('每幅图的 216 单位参考宽度与图中标尺及对应数字一致，双站比值对称',()=>{
  assert.deepEqual(levelRatios(levels),[2,15,20,333]);
  for(const l of levels){
    assert.ok(Math.abs(markWidth(l)/216-l.markNm/l.nm)<1e-10);
    const svg=picture(l);
    assert.ok(svg.includes('h'+markWidth(l)+'m0-8v16'));
    assert.ok(svg.includes(l.markLabel));
    assert.doesNotMatch(svg,/NaN|undefined/);
  }
  assert.match(compare(levels[0],levels[3]),/700 倍/);
  assert.match(compare(levels[3],levels[0]),/700 倍/);
  assert.match(compare(levels[2],levels[1]),/15 倍/);
  assert.match(compare(levels[0],levels[0]),/再选/);
});
test('六题保留首次和订正，丢弃越界、非法及未知记录',()=>{
  const first={first:2,last:0};
  assert.deepEqual(cleanProgress({'hair-cell':first,'virus-see':{first:-1,last:0},pond:{first:0,last:3},virus:first,vaccine:{first:'1',last:1}},challenges),{'hair-cell':first});
  const markup=render();
  for(const q of challenges) assert.ok(markup.includes('data-question="'+q.id+'"'));
  assert.equal(markup.match(/data-answer=/g).length,18);
});
