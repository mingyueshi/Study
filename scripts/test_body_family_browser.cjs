/* 通过学习广场和课程深链接验证。只使用 Playwright 临时访客。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {trails,lessons,expedition} = require('../content_sources/human-body.json');
const engine = process.argv[3] || 'chromium';
const home = new URL('/science/body/',process.argv[2] || 'http://127.0.0.1:8012').href;
const errors = [];
async function visitor(browser, width=1280) {
  const page = await browser.newPage({viewport:{width,height:860},reducedMotion:'reduce'});
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if (r.status()>=400) errors.push(r.status()+' '+r.url());});
  await page.addInitScript(()=>{window.print=()=>window.dispatchEvent(new Event('beforeprint'));});
  return page;
}
async function layout(p) {
  const bad = await p.evaluate(()=>[document.documentElement,...document.querySelectorAll(
    '.bf-home,.bf-book,.bf-guess,.bf-discovery,.bf-travel,.bf-relay,.bf-play,.body-workspace,.body-process,.body-check-question')]
    .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>[el.id||el.className,el.scrollWidth,el.clientWidth]));
  assert.deepEqual(bad,[],p.url()+' 横向溢出 '+JSON.stringify(bad));
}
async function print(p, expected) {
  await p.locator('[data-bf-print]').click();
  await p.emulateMedia({media:'print'});
  const sheet = p.locator('[data-bf-sheet]');
  assert.ok(await sheet.isVisible());
  assert.ok(await p.locator('.body-station').isHidden());
  assert.ok((await sheet.innerText()).includes(expected));
  assert.doesNotMatch(await sheet.innerText(),/脉搏手册测试文字/);
  await p.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
  await p.emulateMedia({media:'screen'});
  assert.equal(await sheet.count(),0);
}
async function pathways(p) {
  await p.goto(new URL('/?area=science',home).href);
  await p.locator('a[href="/science/body/"]').first().click();
  await p.locator('[data-bf-trail]').first().waitFor();
  await print(p,'今天的问题');
  const entries = new Set();
  for (const trail of trails) {
    await p.locator(`[data-bf-trail="${trail.id}"]`).click();
    for (const slug of trail.steps) {
      await p.waitForURL(home+slug+'/#together');
      await p.locator(`[data-body-activity="${slug}"] > section`).first().waitFor();
      await layout(p);
      const options=p.locator('[data-bf-vote]'), answer=p.locator('[data-bf-answer] summary');
      await options.nth(1).press('Enter');
      assert.match(await p.locator('.bf-poll').innerText(), /轮到家长/);
      assert.equal(await p.locator('[data-bf-picks]').textContent(),'');
      assert.ok(await p.locator('.bf-poll [role=status]').evaluate(el=>el===document.activeElement));
      if (slug==='breathing') {
        await answer.click();
        assert.ok(await options.first().isHidden());
        await p.locator('[data-bf-again]').click();
        await options.nth(1).click();
      }
      await options.first().click();
      assert.match(await p.locator('.bf-poll').innerText(),/想法不同/);
      assert.ok(await p.locator('[data-bf-picks]').isHidden());
      await p.locator('.bf-hint summary').click();
      await answer.click();
      assert.match(await p.locator('[data-bf-picks]').innerText(),/孩子选了.*家长选了/);
      await p.locator('[data-bf-entry] summary').click();
      const seen='线索 <'+slug+'> & 观察';
      await p.locator('[data-bf-field=seen]').fill(seen);
      await p.locator('[data-bf-field=idea]').fill('我还想问……');
      if (slug==='breathing') await print(p,seen);
      entries.add(slug);
      await p.locator('[data-bf-next]').click();
    }
    await p.waitForURL(home+'#relay-'+trail.id);
    await p.locator(`[data-bf-game="${trail.id}"][aria-current=true]`).waitFor();
    assert.equal(await p.locator('[data-bf-card]:visible').count(),entries.size);
    const used = new Set();
    for(let i=0;i<4;i++) {
      const clue=await p.locator('[data-bf-clue]').innerText();
      const solution=lessons.find(l=>l.family.clue===clue).slug;
      assert.ok(trail.steps.includes(solution) && !used.has(solution));
      used.add(solution);
      await p.locator(`[data-bf-pick]:not([data-bf-pick="${solution}"])`).first().click();
      assert.match(await p.locator('[data-bf-feedback]').innerText(),/再试一次/);
      await p.locator(`[data-bf-pick="${solution}"]`).press('Enter');
      await p.locator('[data-bf-deal]').click();
    }
    await p.locator('[data-bf-finale] summary').click();
    assert.ok((await p.locator('[data-bf-finale]').innerText()).includes(trail.explain));
    await p.locator('[data-bf-reset]').click();
    assert.match(await p.locator('[data-bf-turn]').innerText(),/第 1/);
  }
  await p.reload();
  await print(p,'线索 <sleep> & 观察');
  await p.locator('[data-bf-card=sleep] a').click();
  await p.locator('[data-bf-entry] summary').click();
  assert.equal(await p.locator('[data-bf-field=seen]').inputValue(),'线索 <sleep> & 观察');
  for(const key of ['seen','idea']) await p.locator(`[data-bf-field=${key}]`).fill('');
  await p.locator('.bf-tools a').click();
  await p.waitForURL(home+'#discoveries');
  assert.equal(await p.locator('[data-bf-card]:visible').count(),11);
}
async function legacy(p) {
  await p.goto(home);
  await p.evaluate(()=>{
    localStorage.setItem('study.body.pulse.v1',JSON.stringify({version:1,records:[{id:'demo-1',
      date:'2026-03-01T12:00:00Z',rest:38,active:48,recovery:null,note:'脉搏手册测试文字'}]}));
  });
  await p.locator('[data-atlas-select=skeleton]').click();
  assert.equal(await p.locator('[data-atlas-select=skeleton]').getAttribute('aria-pressed'),'true');
  await p.locator('[data-mission-mode=challenge]').click();
  const question=expedition.challenges[0];
  await p.locator(`[data-map-organ="${question.organ}"]`).click();
  assert.match(await p.locator('[data-challenge-feedback]').innerText(),/找到了/);
  await p.goto(home+'circulation/#notebook');
  assert.match(await p.locator('[data-notebook-list]').innerText(),/脉搏手册测试文字/);
  await print(p,'心脏怎样送血');
  await p.locator('[data-body-photo]').first().click();
  await p.locator('dialog[open] [data-large-photo]').waitFor();
  await p.keyboard.press('Escape');
  const q=lessons.find(l=>l.slug==='circulation').checkup[0];
  const option=i=>p.locator(`[data-body-question="${q.id}"] [data-check-option="${i}"]`);
  await option((q.answer+1)%q.options.length).click();
  assert.match(await p.locator('[data-current-progress]').innerText(),/0／3/);
  await option(q.answer).click();
  await p.reload();
  assert.match(await p.locator('[data-current-progress]').innerText(),/1／3/);
  await p.goto(home+'#passport');
  assert.match(await p.locator('[data-progress-summary]').innerText(),/1／36.*1／7/);
}
async function gallery(p) {
  await p.setViewportSize({width:390,height:820});
  for(const lesson of lessons) {
    await p.goto(home+lesson.slug+'/#gallery');
    for(const [index,photo] of lesson.gallery.entries()) {
      await p.locator('[data-body-photo]').nth(index).click();
      const image=p.locator('[data-large-photo]');
      await image.evaluate(el=>el.decode());
      await p.waitForFunction(()=>document.querySelector('.bf-viewport').style.getPropertyValue('--bf-ratio'));
      const w=(await image.boundingBox()).width;
      assert.ok((await p.locator('[data-bf-photo-task]').innerText()).includes(photo.clues[0]));
      await p.locator('[data-bf-find]').click();
      assert.ok((await p.locator('[data-bf-photo-task]').innerText()).includes(photo.clues[1]));
      await p.locator('[data-bf-zoom]').press('Enter');
      assert.ok(Math.abs((await image.boundingBox()).width-2*w)<3,photo.title);
      await p.locator('[data-bf-zoom]').click();
      assert.equal((await image.boundingBox()).width,w);
      await p.keyboard.press('Escape');
    }
  }
}
async function fallback(browser) {
  const p=await browser.newPage({javaScriptEnabled:false,viewport:{width:320,height:840}});
  for(const trail of trails) {
    await p.goto(home);
    await p.locator(`[data-bf-trail="${trail.id}"]`).click();
    for(const slug of trail.steps) {
      await p.waitForURL(home+slug+'/#together');
      assert.equal(await p.locator('a[href="#activity"]:visible,a[href="#notebook"]:visible,[data-bf-library]:visible').count(),0);
      assert.ok(await p.locator('.body-check-answer').first().isVisible());
      if (slug!==trail.steps.at(-1)) await p.locator('[data-bf-next]').click();
    }
    await p.locator('.bf-travel summary').click();
    assert.ok((await p.locator('.bf-travel').innerText()).includes(trail.explain));
    await p.locator('.bf-travel a:visible').click();
    await p.waitForURL(home+'#trails');
  }
}
async function mobile(browser) {
  const p=await visitor(browser,390);
  await p.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw Error('disabled');}}));
  for (const width of [390,768,320]) {
    await p.setViewportSize({width,height:840});
    for(const url of ['#trails','#relay-day','sleep/#together','circulation/#discovery']) {
      await p.goto(home+url);
      await layout(p);
    }
  }
  await p.locator('[data-bf-entry] summary').click();
  await p.locator('[data-bf-field=seen]').fill('我看到心室收缩');
  assert.match(await p.locator('[data-bf-message]').innerText(),/离开或刷新/);
  await print(p,'我看到心室收缩');
  await layout(p);
}
(async()=>{
  const browser=await playwright[engine].launch();
  try {
    const p=await visitor(browser);
    await pathways(p);
    await legacy(p);
    await gallery(p);
    await mobile(browser);
    await fallback(browser);
    assert.deepEqual(errors,[]);
    console.log(engine+' 人体奥秘站 12 课、3 条路线、接力赛、轮答、发现册、打印、定位、自测、图库、脉搏记录和窄屏通过');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
