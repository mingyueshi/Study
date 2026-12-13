'use strict';
const assert = require('node:assert/strict');
const test = require('node:test');
const data = require('../content_sources/matter-elements-data.js');
const lab = require('../content_sources/matter-elements.js');

test('分子拼搭核对种类、数量、撤回与键角，错误原子不消耗空位', () => {
  const id='mu5-1';
  for (const [key, model] of Object.entries(data.molecules)) {
    let s=lab.reduce(id, lab.initial(), 'meMolecule', key);
    assert.ok(!lab.rounds[id](s).feedback.includes(model.formula));
    const incorrect = key==='carbon' ? 'H' : 'C';
    s = lab.reduce(id,s,'meAtom',incorrect);
    assert.equal(s.picked.length,0);
    assert.ok(s.mistake);
    for (const atom of model.atoms) s=lab.reduce(id,s,'meAtom',atom);
    assert.ok(s.solved);
    assert.ok(lab.rounds[id](s).feedback.includes(model.formula));
    assert.deepEqual(lab.reduce(id,s,'meAtom','O').picked,model.atoms);
    s = lab.reduce(id,s,'meAction','undo');
    assert.equal(s.solved,false);
    assert.equal(s.picked.length,model.atoms.length-1);
    assert.doesNotMatch(lab.rounds[id](s).feedback,/拼好了/);
    s = lab.reduce(id,s,'meAction','reset');
    assert.deepEqual(s,lab.initial());
  }
  const [[x1,y1],[x2,y2],[x3,y3]]=lab.positions('water');
  const angle = 2 * Math.atan2(x2-x1,y1-y2) * 180 / Math.PI;
  assert.ok(Math.abs(angle-104.5)<1e-6);
  assert.equal(y1,y3);
  assert.ok(Math.abs(x2-x1-(x3-x2))<1e-6);
  assert.equal(new Set(lab.positions('carbon').map(([x,y])=>y)).size,1);
});

test('元素配对和侦探每道均可先错后对、重玩，资料卡链接仅在解开后出现', () => {
  for (const [id,key,tasks] of [['mu5-2','meSymbol',data.matches],['mu5-4','meDetect',data.cases]]) {
    let s = lab.initial();
    const value = n=>id==='mu5-2'?data.elements.find(r=>r[0]===n)[1]:String(n);
    for(const [index, task] of tasks.entries()) {
      assert.equal(index,s.round);
      assert.ok(!lab.rounds[id](s).feedback.includes(task.explain));
      if (key==='meDetect') {
        const start = lab.rounds[id](s).body;
        assert.ok(start.includes(task.clues[0]) && !start.includes(task.clues[1]));
        s=lab.reduce(id,s,'meAction','clue');
        assert.ok(lab.rounds[id](s).body.includes(task.clues[1]));
      }
      s=lab.reduce(id,s,key,value(task.choices.find(n=>n!==task.target)));
      assert.ok(!s.solved);
      assert.doesNotMatch(lab.rounds[id](s).feedback,/data-me-link/);
      s=lab.reduce(id,s,key,value(task.target));
      assert.ok(s.solved);
      const feedback=lab.rounds[id](s).feedback;
      assert.ok(feedback.includes(task.explain));
      if (key==='meDetect') assert.ok(feedback.includes(`/science/elements/${task.target}/`));
      s=lab.reduce(id,s,'meAction','next');
    }
    assert.deepEqual(s,lab.initial());
  }
});

test('周期表前 18 种元素各占一格，省略空列后第 13 族至第 18 族位置正确', () => {
  const id='mu5-3';
  let s=lab.initial();
  const initial=lab.html(id);
  assert.equal((initial.match(/data-me-cell=/g)||[]).length,18);
  const places=new Set();
  for (const n of data.targets) {
    const [,,,period,group]=data.elements.find(row=>row[0]===n);
    const col=group<=2 ? group+1 : group-8;
    const cell=`grid-area:${period+1} / ${col}`;
    assert.ok(!places.has(cell));
    places.add(cell);
    assert.ok(initial.includes(`${cell}"\n        data-me-cell="${n}"`));
    assert.ok(lab.rounds[id](s).body.includes(`第 ${period} 周期、第 ${group} 族`));
    s=lab.reduce(id,s,'meCell',n===1?'2':'1');
    assert.ok(!s.solved);
    s=lab.reduce(id,s,'meCell',String(n));
    assert.ok(s.solved);
    assert.ok(lab.rounds[id](s).feedback.includes(`/science/elements/${n}/`));
    s=lab.reduce(id,s,'meAction','next');
  }
  assert.deepEqual(s,lab.initial());
});

test('活动独立按课加载，保留查元素周期表入口，无无效插值', () => {
  assert.equal(lab.html('mu4-4'),'');
  for (const id of Object.keys(data.lessons)) {
    const html=lab.html(id);
    assert.ok(html.includes(`data-me="${id}"`));
    assert.doesNotMatch(html,/undefined|NaN|<script/);
    assert.match(html,/data-me-feedback role="status"/);
    assert.match(html,/需联网/);
  }
  assert.match(lab.html('mu5-4'),/href="\/science\/elements\/"/);
});
