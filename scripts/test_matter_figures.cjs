'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const data = require('../content_sources/matter-family-data.js');
const elements = require('../content_sources/matter-elements-data.js');
const code = fs.readFileSync(require.resolve('../content_sources/matter-figures.js'), 'utf8');

// 隔离每轮的浏览器存储和文档委托，避免读写真实个人记录。
function setup(raw = null, failure = '') {
  const listeners = {};
  const context = {
    document:{addEventListener(name,fn) { listeners[name]=fn; }},
    window:{MatterFamilyData:data,MatterElementsData:elements},
    MutationObserver:class { observe() {} },
    localStorage:{
      getItem(key) {
        assert.equal(key,'matter_reactions_v1');
        if (failure==='read') throw Error('storage unavailable');
        return raw;
      },
      setItem(key,value) {
        assert.equal(key,'matter_reactions_v1');
        if (failure==='write') throw Error('quota');
        raw=value;
      },
    },
  };
  vm.runInNewContext(code,context);
  const {figHTML} = context.window.MatterFigures;
  const fig = {
    dataset:{}, querySelectorAll(){ return []; },
    querySelector(){ return {setAttribute(){},querySelector(){return {}}}; },
  };
  function click(dataset) {
    const target={dataset,closest(s){ return s==='.fig'?fig:this; }};
    listeners.click({target});
  }
  function type(mtAct,value) {
    listeners.input({target:{
      dataset:{row:'soda-vinegar',mtAct},value,
      closest(){return fig;},matches(){return true;},
    }});
  }
  return {figHTML,fig,click,type,raw:()=>raw,table:()=>figHTML('matter-reaction-table')};
}

test('pH 样品和颜色取自课程同一份数据，可以固定一杯再换当前样品',()=>{
  const {figHTML,fig,click}=setup();
  const html=figHTML('matter-ph-card');
  for(const [id,sample] of Object.entries(data.samples)) {
    assert.ok(html.includes(`data-ph-sample="${id}"`));
    assert.ok(html.includes(sample.name));
    assert.ok(html.includes(sample.color));
  }
  assert.equal((html.match(/data-ph-step=/g)||[]).length,15);
  assert.match(html,/data-ph-strip/);
  assert.match(html,/data-ph-readout/);
  assert.match(html,/25 ℃/);
  assert.match(html,/纯水/);
  click({phSample:'lemon'});
  click({phPin:''});
  click({phSample:'cleaner'});
  assert.equal(fig.dataset.phPick,'cleaner');
  assert.equal(fig.dataset.phFixed,'lemon');
  click({phPin:''});
  assert.ok(!fig.dataset.phFixed);
});

test('旧版观察表兼容，笔记和解释里的标记只当作文字',()=>{
  const state={'soda-vinegar':{guess:'bubbles',seen:true,note:'</textarea><strong>测试</strong>&mfig-arrow'}};
  const s=setup(JSON.stringify(state));
  assert.match(s.table(),/猜对了/);
  assert.doesNotMatch(s.table(),/<strong>测试/);
  assert.match(s.table(),/&lt;strong&gt;测试/);
  assert.match(s.table(),/&amp;mfig-arrow/);
  s.type('reason','我猜是 <b>气体</b>');
  const saved=JSON.parse(s.raw())['soda-vinegar'];
  assert.deepEqual(saved,{...state['soda-vinegar'],reason:'我猜是 <b>气体</b>'});
  assert.match(s.table(),/&lt;b&gt;气体/);
  assert.doesNotMatch(s.table(),/<b>气体/);
});

test('三组模拟先猜再看，换猜想收起揭晓，写入失败也能在本页继续',()=>{
  for (const [row,opt,other] of [['soda-vinegar','bubbles','nothing'],['nail-rust','rust','shiny'],['candle-burn','out','forever']]) {
    for (const [raw,fail] of [[null,'read'],[null,'write'],['[',''],['[]','']]) {
      const s=setup(raw,fail);
      const act=(mtAct,opt)=>s.click({row,mtAct,opt});
      assert.doesNotMatch(s.table(),/猜对了|参考解释/);
      act('reveal');
      assert.doesNotMatch(s.table(),/参考解释/);
      act('guess',opt);
      assert.doesNotMatch(s.table(),/参考解释/);
      act('reveal');
      assert.match(s.table(),/猜对了/);
      assert.match(s.table(),/参考解释/);
      s.type('observe','这是一条观察。');
      s.type('reason','这是我的解释。');
      act('guess',other);
      assert.doesNotMatch(s.table(),/参考解释/);
      assert.match(s.table(),/这是一条观察。/);
      assert.match(s.table(),/这是我的解释。/);
      assert.match(s.table(),/仅在本页/);
      assert.equal(s.raw(),raw);
    }
  }
});
test('备用图无图外标记、实操指令或错位元素，旧 API 与播放器保留',()=>{
  const {figHTML}=setup();
  const figs=require('../content_sources/matter-figures.js');
  for(const id of figs.FIG_IDS) {
    const html=figHTML(id);
    assert.doesNotMatch(html,/<figure[^>]*><defs>|家长点火|收火|蚊虫叮咬|摸起来滑腻|白泡＝二氧化碳|undefined|NaN/);
  }
  const mini=figHTML('matter-periodic-mini');
  assert.equal((mini.match(/data-periodic-number=/g)||[]).length,18);
  assert.doesNotMatch(mini,/>Fe<|>Cu<|>Ag</);
  assert.ok(figs.has('process-burn') && figs.has('process-filter') && figs.has('process-dissolve'));
  assert.equal(figHTML('not-a-figure'),'');
});
