/* 仅访问本地课程，测试记录写入临时访客上下文。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = new URL('/science/matter/', process.argv[2] || 'http://127.0.0.1:8012');
const engine = process.argv[3] || 'chromium';
const {rounds,trails} = require('../content_sources/matter-family-data.js');
const errors=[];
const card=(page,id)=>page.locator('#lesson-'+id);
const bench=(page,id,key,value)=>card(page,id).locator(`[data-bench-key="${key}"][data-val="${value}"]`);
async function layout(page) {
  const bad=await page.evaluate(()=>[document.documentElement,...document.querySelectorAll(
    '.mt-start,.kcard,.mt-round,.mb,.mb-inputs,.matter-phase,.mt-mix,[data-me],[data-mt-ph],[data-mt-reactions]')]
    .filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.className||el.tagName));
  assert.deepEqual(bad,[],page.url()+' 出现横向溢出 '+bad.join(','));
}
async function go(page,id) {
  await page.goto(base.href+'#lesson-'+id);
  await card(page,id).waitFor();
  await layout(page);
}
function observe(page) {
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if (r.status()>=400) errors.push(r.status()+' '+r.url());});
}

async function family(page) {
  await page.goto(new URL('/?area=science',base).href);
  await page.locator('a[href="/science/matter/"]').first().click();
  await page.locator('.mt-start').waitFor();
  const first=card(page,'mu1-1');
  assert.equal(await page.locator('[data-trail]').count(),3);
  await first.locator('[data-vote="0"]').press('Enter');
  assert.match(await first.innerText(),/轮到家长/);
  assert.equal(await first.locator('[data-votes]').textContent(),'');
  assert.match(await first.locator('[data-verdict] summary').innerText(),/跳过家长轮/);
  await first.locator('[data-verdict] summary').click();
  assert.ok(await first.locator('[data-vote="1"]').isHidden());
  await first.locator('[data-revote]').click();
  await first.locator('[data-vote="0"]').click();
  await first.locator('[data-vote="1"]').click();
  assert.match(await first.innerText(),/猜想不同/);
  assert.ok(await first.locator('[data-votes]').isHidden());
  await first.locator('[data-verdict] summary').click();
  assert.match(await first.locator('[data-votes]').innerText(),/孩子选了「能」.*家长选了/);
  await first.locator('[data-revote]').click();
  assert.ok(await first.locator('[data-votes]').isHidden());
  await first.locator('.mt-extra summary').first().click();
  assert.ok(await first.locator('.mex-a').isHidden());
  await first.locator('[data-mt-focus]').click();
  assert.equal(await page.locator('.kcard:visible').count(),1);
  await page.emulateMedia({media:'print'});
  await page.evaluate(()=>window.dispatchEvent(new Event('beforeprint')));
  assert.ok(await first.locator('.mex-a').isVisible());
  await page.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
  await page.emulateMedia({media:'screen'});
  assert.ok(await first.locator('.mex-a').isHidden());
  assert.ok(await first.locator('.mt-extra details').first().evaluate(d=>d.open));
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('.kcard:visible').count(),4);
  for(const [i,trail] of trails.entries()){
    await page.locator(`[data-trail="${i}"]`).click();
    for(const [j,id] of trail.steps.entries()){
      await page.waitForURL(base.href+'#lesson-'+id);
      const current=card(page,id);
      await current.waitFor();
      await page.waitForFunction(id=>{
        const box=document.getElementById('lesson-'+id)?.getBoundingClientRect();
        return box && box.top>=-20 && box.top<innerHeight/2;
      },id);
      assert.match(await current.locator('.mt-continue').innerText(),new RegExp(trail.name));
      if(j<2) await current.locator('.mt-continue a').first().click();
    }
  }
  // 在地址变化后、hashchange 送达前立即搜索，不能被稍后到达的事件清空。
  await page.evaluate(()=>new Promise(resolve=>{
    window.addEventListener('hashchange',()=>resolve(),{once:true});
    location.hash='lesson-mu4-1';
    const input=document.getElementById('search');
    input.value='我看到的，能证明吗';
    input.dispatchEvent(new Event('input',{bubbles:true}));
  }));
  assert.equal(await page.locator('#search').inputValue(),'我看到的，能证明吗');
  assert.equal(await page.locator('.kcard').count(),1);
  await page.locator('[data-trail="2"]').click();
  await card(page,'mu1-3').waitFor();
  assert.equal(await page.locator('#search').inputValue(),'');
  await card(page,'mu1-3').locator('.learn-btn').click();
  await page.reload();
  assert.equal(await card(page,'mu1-3').locator('.learn-btn').getAttribute('aria-pressed'),'true');
}

async function activities(page) {
  const ids=[];
  for(let i=1;i<=5;i++){
    await go(page,'mu'+i+'-1');
    const cards = page.locator('.kcard');
    ids.push(...await cards.evaluateAll(els=>els.map(c=>c.id.slice(7))));
    assert.equal(await page.locator('.mt-round').count(),await cards.count());
    assert.equal(await page.locator('.mt-swap').count(),await cards.count());
    assert.equal(await page.locator('.mt-extra .mex-a:visible').count(),0);
    if (i===1) {
      await card(page,'mu1-1').locator('[data-ph-from="vapor"]').click();
      await card(page,'mu1-1').locator('[data-ph-action="reverse"]').click();
      assert.match(await card(page,'mu1-1').locator('[data-ph-note]').innerText(),/汽化/);
      await card(page,'mu1-2').locator('[data-ph-action="warm"]').click();
      assert.match(await card(page,'mu1-2').locator('[data-ph-note]').innerText(),/0 ℃/);
      await page.locator('[data-ph-temperature="90"]').click();
      assert.match(await card(page,'mu1-3').locator('[data-ph-note]').innerText(),/高原/);
      await page.locator('[data-ph-guess="凝华"]').click();
      await card(page,'mu1-4').locator('[data-ph-action="next"]').click();
    }
    if (i===2) {
      await bench(page,'mu2-1','stage',2).click();
      assert.match(await card(page,'mu2-1').locator('.mb-reading').innerText(),/沙粒沉底/);
      await bench(page,'mu2-2','temperature',40).click();
      assert.match(await card(page,'mu2-2').locator('.mb-reading').innerText(),/3.5 克/);
      await page.locator('[data-range="amount"]').press('Home');
      assert.equal(await page.locator('[data-show="amount"]').innerText(),'0');
      for(const k of ['salt','water']) await bench(page,'mu2-3','pass',k).click();
      await bench(page,'mu2-3','action','filter').click();
      assert.match(await card(page,'mu2-3').locator('.mb-reading').innerText(),/找到了/);
      for(const k of ['filter','water','filter','evaporate']) await bench(page,'mu2-4','sort',k).click();
      assert.match(await card(page,'mu2-4').locator('.mb-reading').innerText(),/取回/);
    }
    if (i===3){
      await bench(page,'mu3-1','guess',2).click();
      await bench(page,'mu3-1','action','next').click();
      await bench(page,'mu3-1','guess',0).click();
      assert.match(await card(page,'mu3-1').locator('.mb-reading').innerText(),/猜对/);
      await bench(page,'mu3-2','sample','soap').click();
      assert.match(await card(page,'mu3-2').locator('.mb-reading').innerText(),/蓝绿色/);
      await page.locator('[data-ph-pin]').click();
      await page.locator('[data-ph-sample="vinegar"]').click();
      assert.match(await page.locator('[data-ph-readout]').innerText(),/低 4 格/);
      assert.equal(await page.locator('[data-ph-step]').count(),15);
      const baseSlider=page.locator('[data-range="base"]');
      for(const k of ['ArrowRight','ArrowRight']) await baseSlider.press(k);
      assert.match(await card(page,'mu3-4').locator('.mb-reading').innerText(),/接近中性/);
      await baseSlider.press('End');
      assert.match(await card(page,'mu3-4').locator('.mb-reading').innerText(),/偏碱/);
    }
    if(i===4) {
      await bench(page,'mu4-1','action','clue').click();
      await bench(page,'mu4-1','guess',0).click();
      assert.match(await card(page,'mu4-1').locator('.mb-reading').innerText(),/正确/);
      await bench(page,'mu4-2','step',3).click();
      assert.match(await card(page,'mu4-2').locator('.mb-reading').innerText(),/94 格/);
      await bench(page,'mu4-3','stage',2).click();
      await bench(page,'mu4-3','coat','yes').click();
      assert.match(await card(page,'mu4-3').locator('.mb-reading').innerText(),/涂层/);
      await bench(page,'mu4-4','scene',2).click();
      assert.match(await card(page,'mu4-4').locator('.mb-reading').innerText(),/不表示氧气全部耗尽/);
      const row=page.locator('[data-reaction-row="soda-vinegar"]');
      assert.ok(await row.locator('[data-mt-act="reveal"]').isDisabled());
      await row.locator('[data-opt="bubbles"]').click();
      await row.locator('[data-mt-act="reveal"]').click();
      await row.locator('[data-mt-act="observe"]').fill('杯里有气泡');
      await row.locator('[data-mt-act="reason"]').fill('有气体逸出');
      await page.reload();
      assert.equal(await row.locator('[data-mt-act="reason"]').inputValue(),'有气体逸出');
    }
    if (i===5) {
      for(const k of ['H','O','H']) await page.locator(`[data-me-atom="${k}"]`).click();
      assert.match(await card(page,'mu5-1').locator('[data-me-feedback]').innerText(),/氢/);
      await page.locator('[data-me-symbol="Fe"]').click();
      assert.equal(await page.locator('[data-me-cell]').count(),18);
      await page.locator('[data-me-cell="8"]').click();
      await page.locator('[data-me-detect="29"]').click();
      const link=await card(page,'mu5-4').locator('[data-me-link]').getAttribute('href');
      assert.match(link,/\/29\/$/);
      assert.equal((await page.request.get(new URL(link,base).href)).status(),200);
    }
    for(const summary of await page.locator('.mt-player > summary').all()) await summary.click();
    for (const panel of await page.locator('[data-sci-process]').all()){
      // 第一次步进从起点走完第 1 段，第二次才是第 2 段。
      await panel.locator('[data-process="next"]').click();
      await panel.locator('[data-process="next"]').click();
      assert.match(await panel.locator('[data-process-note]').innerText(),/^2 /);
    }
    await layout(page);
  }
  assert.deepEqual(ids,Object.keys(rounds));
}

async function mix(page) {
  await page.locator('.mt-mix-link').click();
  await page.locator('[data-matter-mix]').waitFor();
  for(const k of ['vinegar','soda']) await page.locator(`[data-mix-pick="${k}"]`).click();
  assert.ok(await page.locator('[data-mix-observe]').isHidden());
  await page.locator('[data-mix-predict="gas"]').click();
  await page.locator('[data-mix-start]').click();
  assert.match(await page.locator('.mt-mix-text').innerText(),/气泡/);
  await page.locator('[data-mix-keep]').click();
  await page.locator('[data-mix-pick="water"]').click();
  await page.locator('[data-mix-start]').click();
  assert.equal(await page.locator('[data-mix-samples] svg').count(),2);
  await page.locator('[data-mix-task="oil"]').click();
  await page.locator('[data-mix-start]').press('Enter');
  await page.locator('[data-mix-next]').click();
  await page.locator('[data-mix-start]').click();
  assert.equal(await page.locator('[data-mix-samples] svg').count(),2);
  await page.locator('[data-mix-conclusion] summary').click();
  await layout(page);
  await page.reload();
  await page.locator('[data-mix-records] tr').first().waitFor();
  assert.match(await page.locator('.mt-rec-count').innerText(),/4 \/ 45/);
  await page.locator('[data-mix-wipe]').click();
  await page.locator('[data-mix-cancel]').click();
  assert.equal(await page.locator('[data-mix-records] tbody tr').count(),4);
  await page.locator('[data-mix-wipe]').click();
  await page.locator('[data-mix-clear]').click();
  assert.equal(await page.locator('[data-mix-records] tbody tr').count(),0);
}

async function storage(browser,blocked) {
  const p=await browser.newPage({reducedMotion:'reduce'});
  observe(p);
  await p.addInitScript(disabled=>{
    if (disabled) Object.defineProperty(window,'localStorage',{get(){throw Error('no storage');}});
    else {
      localStorage.setItem('matterbook_v1',JSON.stringify({last:'mu4',learned:{'mu4-mu4-5':true}}));
      localStorage.setItem('matter_reactions_v1',JSON.stringify({'soda-vinegar':{guess:'bubbles',seen:true,note:'旧笔记</textarea><b>文本</b>'}}));
      localStorage.setItem('matter_mix_records_v1',JSON.stringify([{a:'salt',b:'water',text:'旧记录'}]));
    }
  },blocked);
  await p.goto(base.href+'#lesson-mu4-5');
  const note=p.locator('[data-mt-act="observe"]').first();
  if (blocked) {
    await note.fill('临时笔记');
    assert.match(await p.locator('[data-mt-reactions]').innerText(),/存储不可用/);
  } else {
    assert.equal(await note.inputValue(),'旧笔记</textarea><b>文本</b>');
    assert.equal(await card(p,'mu4-5').locator('.learn-btn').getAttribute('aria-pressed'),'true');
  }
  await p.locator('.mt-mix-link').click();
  if (blocked) {
    await p.locator('[data-mix-task="salt"]').click();
    await p.locator('[data-mix-start]').click();
    assert.match(await p.locator('[data-mix-storage]').innerText(),/无法保存/);
    await go(p,'mu4-5');
    assert.equal(await note.inputValue(),'临时笔记');
  } else assert.match(await p.locator('[data-mix-records]').textContent(),/旧记录/);
  await p.close();
}

(async()=>{
  const browser=await playwright[engine].launch();
  try{
    const p=await browser.newPage({reducedMotion:'reduce',viewport:{width:1280,height:880}});
    observe(p);
    await family(p);
    await activities(p);
    await mix(p);
    for(const width of [320,390,768]){
      await p.setViewportSize({width,height:810});
      for (let i=1;i<=5;i++) {
        await go(p,'mu'+i+'-1');
        if(i===2 && width===320) {
          const zoom=card(p,'mu2-1').locator('[data-mb-zoom]');
          await zoom.click();
          assert.ok(await card(p,'mu2-1').locator('[data-mb-art]').evaluate(el=>el.scrollWidth>el.clientWidth));
          await layout(p);
          await zoom.click();
        }
      }
      await p.goto(base.href+'#mix');
      await p.locator('[data-matter-mix]').waitFor();
      await layout(p);
    }
    await storage(browser,false);
    await storage(browser,true);
    assert.deepEqual(errors,[]);
    console.log(engine+' 物质实验室 · 21 课、路线、双杯、旧记录、无存储、窄屏和打印通过');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1;});
