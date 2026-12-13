/* 从学习广场到亲子路线、图鉴和手册。只写临时访客的浏览器存储。 */
'use strict';
const assert=require('node:assert/strict');
const playwright=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const {trails,units}=require('../content_sources/microbes-data.js');
const {cardAt}=require('../content_sources/microbes-figures.js');
const base=new URL('/science/microbes/',process.argv[2]||'http://127.0.0.1:8012');
const engine=process.argv[3]||'chromium';
const errors=[];
const card=(p,id)=>p.locator('#lesson-'+id);
async function visitor(browser){
  const p=await browser.newPage({viewport:{width:1280,height:880},reducedMotion:'reduce'});
  p.setDefaultTimeout(5500);
  p.on('pageerror',e=>errors.push(e.message));
  p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
  return p;
}
async function layout(p){
  const bad=await p.evaluate(()=>[document.documentElement,...document.querySelectorAll(
    '.ma-desk,.mf-start,.ma-lab,.mf-votes,.mf-book,.kcard,.mf-entry,.mf-route')]
    .filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+1).map(el=>[el.id||el.className,el.clientWidth,el.scrollWidth]));
  assert.deepEqual(bad,[],p.url()+' 出现横向溢出 '+JSON.stringify(bad));
}
async function reach(p,id){
  await p.waitForURL(base.href+'#lesson-'+id);
  await p.waitForFunction(id=>{
    const box=document.getElementById('lesson-'+id)?.getBoundingClientRect();
    return box && box.top>=-20 && box.top<innerHeight/2;
  },id);
  return card(p,id);
}
async function family(p){
  await p.goto(new URL('/?area=science',base).href);
  await p.locator('a[href="/science/microbes/"]').first().click();
  await p.locator('.mf-start').waitFor();
  const first=card(p,'mm1-1');
  assert.equal(await p.locator('[data-mf-trail]').count(),3);
  const vote=i=>first.locator(`[data-mf-vote="${i}"]`);
  const reveal=first.locator('[data-mf-reveal] summary');
  const picks=first.locator('[data-mf-picks]');
  await vote(0).press('Enter');
  assert.match(await first.innerText(),/轮到家长/);
  assert.equal(await picks.textContent(),'');
  assert.ok(await first.locator('.mf-votes [role=status]').evaluate(el=>document.activeElement===el));
  assert.match(await reveal.innerText(),/跳过家长轮/);
  await reveal.click();
  assert.ok(await vote(1).isHidden());
  await first.locator('[data-mf-retry]').click();
  await vote(0).click();
  await vote(1).click();
  assert.match(await first.innerText(),/不一样/);
  assert.ok(await picks.isHidden());
  await reveal.click();
  assert.match(await picks.innerText(),/孩子选了「能」.*家长选了「不能」/);
  await first.locator('[data-mf-retry]').click();
  await first.locator('.mf-example summary').first().click();
  assert.ok(await first.locator('.mex-a').isHidden());
  await first.locator('[data-mf-only]').click();
  assert.equal(await p.locator('.kcard:visible').count(),1);
  await first.locator('.mf-entry summary').click();
  const seen=first.locator('[data-mf-field="seen"]');
  await seen.fill('四个<形状> & 一朵花');
  await first.locator('[data-mf-field="thought"]').fill('它会改变形状吗？');
  await first.locator('.mf-entry summary').click();
  await p.emulateMedia({media:'print'});
  await p.evaluate(()=>window.dispatchEvent(new Event('beforeprint')));
  assert.ok(await first.locator('.mex-a').isVisible());
  assert.equal(await first.locator('.mf-writing').first().innerText(),'四个<形状> & 一朵花');
  await p.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
  await p.emulateMedia({media:'screen'});
  assert.ok(await first.locator('.mex-a').isHidden());
  assert.ok(await first.locator('.mf-example details').first().evaluate(d=>d.open));
  await p.keyboard.press('Escape');
  assert.equal(await p.locator('.kcard:visible').count(),4);
  await first.locator('.learn-btn').click();
  await p.reload();
  assert.equal(await first.locator('.learn-btn').getAttribute('aria-pressed'),'true');
  assert.match(await p.locator('#stats').first().innerText(),/1 \/ 21/);
  await p.locator('[data-mf-notes]').click();
  const book=p.locator('#microbe-notes');
  await book.waitFor();
  assert.match(await book.innerText(),/四个<形状> & 一朵花/);
  assert.match(await book.innerText(),/它会改变形状吗/);
  await book.locator('h2 a').click();
  await reach(p,'mm1-1');
  await first.locator('.mf-entry summary').click();
  await seen.fill('');
  await first.locator('[data-mf-field="thought"]').fill('');
  await p.locator('#chips [data-id="notes"]').click();
  await book.waitFor();
  assert.equal(await book.locator('article').count(),0);
  await p.locator('#chips [data-id="facts"]').click();
  assert.equal(await p.locator('.formula-card .frow').count(),30);
  for(const [i,t] of trails.entries()){
    await p.locator(`[data-mf-trail="${i}"]`).click();
    for(const id of t.steps){
      const current=await reach(p,id);
      assert.ok((await current.locator('.mf-route').innerText()).includes(t.name));
      await current.locator('.mf-route a').first().click();
    }
    await reach(p,'mm5-4');
  }
  await p.evaluate(()=>new Promise(resolve=>{
    window.addEventListener('hashchange',()=>resolve(),{once:true});
    location.hash='lesson-mm3-3';
    const input=document.getElementById('search');
    input.value='消失的早餐标签';
    input.dispatchEvent(new Event('input',{bubbles:true}));
  }));
  assert.equal(await p.locator('.kcard').count(),1);
  assert.ok(await card(p,'mm3-1').isVisible());
  await p.locator('[data-mf-trail="1"]').click();
  await reach(p,'mm3-3');
  assert.equal(await p.locator('#search').inputValue(),'');
}
async function activities(p){
  for(const u of units){
    await p.goto(base.href+'#lesson-'+u.points[0].id);
    await card(p,u.points[0].id).waitFor();
    for(const {id} of u.points){
      const c=card(p,id);
      assert.equal(await c.locator('.mf-guess,.mf-talk,.mf-entry,.mf-example,.mf-review').count(),5);
      assert.equal(await c.locator('[data-atlas],[data-optics],[data-defense],[data-habits],[data-fig="microbe-scale-lab"]').count(),1,id);
    }
    await layout(p);
  }
  const defense=card(p,'mm4-1');
  await p.goto(base.href+'#lesson-mm4-1');
  await defense.locator('.mf-review summary').click();
  await defense.locator('.mf-review a[href="/science/body/immunity/"]').click();
  await p.waitForURL(new URL('/science/body/immunity/',base).href);
  assert.match(await p.locator('body').innerText(),/小擦伤旁，谁先赶来/);
  await p.goto(base.href+'#lesson-mm1-1');
  const pond=card(p,'mm1-1');
  for(const r of ['slipper','amoeba','alga','rod'])await pond.locator(`[data-resident="${r}"]`).click();
  assert.match(await pond.locator('[data-ma-found]').innerText(),/四位都找到了/);
  await pond.locator('[data-ma-frame]').click();
  assert.match(await pond.locator('[data-ma-frame]').innerText(),/2 \/ 3/);
  await pond.locator('[data-ma-names]').click();
  assert.match(await pond.locator('[data-resident="slipper"] b').innerText(),/草履虫/);
  await pond.locator('[data-ma-reset]').click();
  assert.match(await pond.locator('[data-ma-found]').innerText(),/0 \/ 4/);
  for(const id of ['mm1-2','mm1-3','mm1-4','mm3-1','mm3-4']){
    await p.goto(base.href+'#lesson-'+id);
    const current=card(p,id),next=current.locator('[data-ma-next]');
    const choose=k=>current.locator(`[data-ma-choice="${k}"]`).click();
    for(let i=0;i<cardAt(id,0).count;i++){
      const {answer,options,count}=cardAt(id,i);
      await choose(options.find(o=>o.key!==answer).key);
      assert.match(await current.locator('.ma-note').innerText(),/再想一想/);
      assert.ok(await next.isDisabled());
      await choose(answer);
      assert.ok((await current.locator('.ma-note').innerText()).includes(i===count-1?'本轮完成':'找对了'));
      await next.click();
    }
    assert.match(await current.locator('[data-ma-index]').innerText(),/线索 1/);
  }
  const bread=card(p,'mm3-3');
  for(const [depth,count] of [[-40,8],[0,15],[40,10]]){
    await bread.locator(`[data-mf-slice="${depth}"]`).click();
    assert.ok((await bread.locator('.ma-note').innerText()).includes('有 '+count+' 个孔'));
  }
  await bread.locator('[data-mf-depth]').press('ArrowLeft');
  assert.equal(await bread.locator('[data-mf-position]').innerText(),'39');
  await bread.locator('[data-mf-trace]').click();
  assert.match(await bread.locator('.ma-note').innerText(),/没有穿过/);
  await bread.locator('[data-mf-depth]').press('Home');
  assert.equal(await bread.locator('[data-mf-position]').innerText(),'-60');
  const milk=card(p,'mm3-2');
  await milk.locator('[data-mf-mode=yogurt]').click();
  await milk.locator('[data-mf-water]').click();
  assert.equal(await milk.locator('[data-mf-water]').getAttribute('aria-pressed'),'true');
  assert.match(await milk.locator('.ma-note').innerText(),/水/);
}
async function mobile(browser){
  const p=await visitor(browser);
  await p.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('blocked');}}));
  for(const width of [768,390,320]){
    await p.setViewportSize({width,height:850});
    for(const id of ['mm3-1','mm1-1']){
      await p.goto(base.href+'#lesson-'+id);
      await card(p,id).waitFor();
      await layout(p);
    }
    await p.locator('[data-ma-names]').click();
    for(let i=0;i<3;i++){
      await p.locator('[data-ma-frame]').click();
      await p.locator('[data-resident=amoeba]').click();
      assert.match(await p.locator('[data-ma-name]').innerText(),/变形虫/);
      await layout(p);
    }
  }
  const first=card(p,'mm1-1');
  assert.match(await p.locator('.sidebar-note').first().textContent(),/仅在本页保留/);
  await first.locator('.mf-entry summary').click();
  await first.locator('[data-mf-field=seen]').fill('边缘弯弯的');
  assert.match(await first.locator('.mf-entry').innerText(),/刷新后会丢失/);
  await p.locator('[data-mf-notes]').click();
  await p.locator('#microbe-notes').waitFor();
  assert.match(await p.locator('#microbe-notes').innerText(),/边缘弯弯的/);
  await layout(p);
}
(async()=>{
  const browser=await playwright[engine].launch();
  try{
    const p=await visitor(browser);
    await family(p);
    await activities(p);
    await mobile(browser);
    assert.deepEqual(errors,[]);
    console.log(engine+' 微生物 21 课、三条路线、亲子轮答、观察手册、图鉴、食品图示、打印和窄屏通过');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
