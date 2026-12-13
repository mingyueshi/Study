/* 从发布脚本验证 39 课合并结果、无图课和亲子轮答。运行浏览器回归另见 test_science_family_browser.cjs。 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
const dir = path.join(__dirname,'../static/study_topics/sci');
function load() {
  const window = {addEventListener() {}};
  const document = {addEventListener() {}};
  const context = vm.createContext({window,document});
  for (const file of ['../connections-data','sci-family-data','sci-family','sci-scenes','sci-design-data','sci-design','sci-field-data','sci-field']) {
    vm.runInContext(fs.readFileSync(path.join(dir,file+'.js'),'utf8'),context);
  }
  return window;
}

test('读入专题关联后，39 课有独立亲子题和换位任务，缺图 9 课各有一个实验', () => {
  const win = load();
  const points = require(path.join(dir,'sci-data.js')).units.flatMap(u => u.points);
  const {rounds,hints} = win.SciFamilyData;
  let added = 0;
  for (const p of points) {
    const {id,fig,example} = {...p, ...win.STUDY_TOPIC_CONNECTIONS.lessonEdits[p.id]};
    const modules = [win.SciDesign,win.SciField,win.SciScenes].map(m => m.html(id)).filter(Boolean);
    assert.equal(modules.length,fig ? 0 : 1,id);
    if (!fig) {
      ++added;
      assert.match(modules[0],/<button/);
    }
    const html = win.SciFamily.roundHTML(id);
    assert.ok(html.includes(rounds[id].ask));
    assert.ok(!html.includes(rounds[id].why));
    assert.ok(win.SciFamily.teaching(id).includes(rounds[id].teach));
    assert.notEqual(hints[id],example.steps);
    assert.ok(win.SciFamily.search(id).includes(rounds[id].ask));
  }
  assert.equal(added,9);
  assert.equal(points.length,39);
});

test('第一票隐藏，第二票只比较猜想，点按后才揭晓，可重来和单人查看', () => {
  const {SciFamily,SciFamilyData} = load();
  const nodes = {};
  function get(key) {
    return nodes[key] ||= {dataset:{},focus(){},hasAttribute(k){return k==='data-pick' && this.dataset.pick != null;}};
  }
  let listener;
  const root = {dataset:{round:'su1-1'},querySelector:get,addEventListener:(type,fn)=>{listener=fn;}};
  SciFamily.mount({querySelectorAll:s=>s==='[data-round]'?[root]:[]});
  function click(key,pick) {
    const b = get(key);
    b.dataset.pick = pick;
    listener({target:{closest:()=>b}});
  }
  const why = SciFamilyData.rounds['su1-1'].why;
  click('[data-pick]','0');
  assert.match(get('[data-role-prompt]').textContent,/换家长/);
  assert.ok(!get('.sf-outcome').textContent);
  click('[data-pick]','1');
  assert.match(get('.sf-outcome').textContent,/孩子选了「盖紧的」，家长选了「敞口的」/);
  assert.ok(!get('.sf-outcome').textContent.includes(why));
  click('[data-check]');
  assert.ok(get('.sf-outcome').textContent.includes(why));
  click('[data-retry]');
  assert.ok(get('.sf-outcome').hidden);
  assert.ok(!get('.sf-turn').hidden);
  click('[data-reveal]');
  assert.ok(get('.sf-outcome').textContent.includes(why));
  assert.doesNotMatch(get('.sf-outcome').textContent,/选了/);
});

test('受力和流程箭头有可见箭头尖，起跑摩擦力与向右滑块摩擦力相反', () => {
  const figures = require(path.join(dir,'sci-figures.js'));
  const friction = figures.figHTML('sci-friction');
  assert.match(friction,/translate\(37 107\) rotate\(180\)/);
  assert.match(friction,/translate\(399 107\) rotate\(0\)/);
  const point = require(path.join(dir,'sci-data.js')).units.flatMap(u=>u.points).find(p=>p.id==='su3-3');
  assert.match(point.items.join(''),/相对滑动/);
  for (const id of ['sci-method','sci-friction','sci-static','sci-engineer']) {
    const markup = figures.figHTML(id);
    assert.match(markup,/<g data-sci-arrow/);
    assert.doesNotMatch(markup,/<figure[^>]*><defs>/);
  }
});
