'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const cards = require('../static/science/body-frames-data.js');
const {picture} = require('../static/science/body-frames.js');
const {locate, frameAt, createPlayer, armAngleAt} = require('../static/science/body-process.js');
const {lessons} = require('../content_sources/human-body.json');
const animated = lessons.filter(l => l.animation);

test('24 幅定格插画与原演示的模式、步骤和进度一一对应，重新定时后定位仍准确', () => {
  let count=0;
  for (const {slug,animation} of animated) {
    const retimed = animation.modes.map(m=>({...m,phases:m.phases.map((p,i)=>({...p,duration:p.duration+43*(i+1)}))}));
    for (const {shots} of cards[slug]) {
      assert.notEqual(...shots.map(picture));
      for (const shot of shots) {
        count++;
        const svg=picture(shot);
        assert.match(svg,/^<svg[^>]*viewBox="0 0 300 174"/);
        assert.doesNotMatch(svg,/NaN|Infinity|undefined|<script|href=|\sid=/);
        for (const modes of [animation.modes,retimed]) {
          const {mode,time} = locate(modes,shot);
          const frame=frameAt(mode.phases,time);
          assert.equal(mode.id,shot.mode);
          assert.equal(frame.phase.id,shot.phase);
          assert.ok(Math.abs(frame.fraction-shot.fraction)<1e-8);
        }
      }
    }
  }
  assert.equal(count,24);
});

test('未知模式、错位的步骤和越界的比例不会改变播放器', () => {
  const {modes} = animated[0].animation;
  const s=cards.breathing[0].shots[0];
  for (const bad of [null,{...s,mode:'x'},{...s,phase:'wrong'},...[1,-1,NaN,Infinity,'0.5'].map(fraction=>({...s,fraction}))]) {
    assert.equal(locate(modes,bad),null);
  }
});

test('屈伸对照题中的手臂角度相同，方向相反，播放器定位后旧时钟不会再前进', () => {
  const {modes} = animated.find(l=>l.slug==='movement').animation;
  const angles=[];
  let tick;
  const player=createPlayer({duration:modes[0].phases.reduce((t,p)=>t+p.duration,0),request:callback=>{tick=callback;return 1;},
    cancel(){},render(){}});
  for (const shot of cards.movement[1].shots) {
    const {mode,time}=locate(modes,shot);
    player.play();
    player.seek(time);
    tick(0);tick(100);
    assert.equal(player.state().playing,false);
    assert.equal(player.state().time,time);
    const frame=frameAt(mode.phases,time);
    assert.equal(frame.phase.id,shot.phase);
    angles.push(armAngleAt(frame));
    assert.ok(picture(shot).includes('rotate(-'+armAngleAt(frame)+' '));
  }
  assert.deepEqual(angles,[55,55]);
});
