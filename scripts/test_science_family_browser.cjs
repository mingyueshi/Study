/* 本地 Django + Playwright，游客新上下文，仅读网站，不与日常浏览器共享记录。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = new URL('/science/lab/', process.argv[2] || 'http://127.0.0.1:8012');
const engine = process.argv[3] || 'chromium';
const lesson = id => base.href + '#lesson-' + id;

async function layout(p) {
  const overflow = await p.evaluate(() => [document.documentElement,...document.querySelectorAll('.sf-round, .sf-scene, .sf-welcome, .sci-listen, .sci-design, .sci-optics, .sfield, .sf-animals')]
    .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName));
  assert.deepEqual(overflow,[],p.url() + ' 页面或活动溢出 ' + overflow.join(','));
}
async function visit(p,id) {
  await p.goto(lesson(id));
  await p.waitForSelector('#lesson-'+id+' .sf-turn');
}
async function range(p,selector,key) {
  const input = p.locator(selector);
  await input.press(key);
}

async function family(p) {
  await p.goto(new URL('/?area=science',base).href);
  await p.locator('a[href="/science/lab/"]').first().click();
  await p.waitForSelector('.sf-welcome');
  const card = p.locator('#lesson-su1-1');
  assert.ok(await card.locator('.mex-a').isHidden());
  await card.locator('[data-pick="0"]').press('Enter');
  assert.match(await card.innerText(),/换家长选/);
  assert.ok(await card.locator('.sf-outcome').isHidden());
  await card.locator('[data-pick="1"]').click();
  assert.match(await card.innerText(),/想法不同/);
  assert.doesNotMatch(await card.innerText(),/参考选择/);
  await card.locator('[data-scene-step="2"]').click();
  assert.match(await card.locator('.sf-note').innerText(),/水位又低/);
  await card.locator('[data-check]').click();
  assert.match(await card.innerText(),/参考选择是「敞口的」/);
  await card.locator('[data-retry]').click();
  await card.locator('.sf-example summary').first().click();
  assert.ok(await card.locator('.mex-a').isHidden());
  assert.ok(await card.locator('.sf-example .mex-steps').first().isVisible());
  await card.locator('.sf-teach summary').click();
  assert.ok(await card.locator('.sf-teach p').isVisible());
  await card.locator('[data-focus-lesson]').click();
  assert.equal(await p.locator('.kcard:visible').count(),1);
  await p.emulateMedia({media:'print'});
  await p.evaluate(()=>window.dispatchEvent(new Event('beforeprint')));
  assert.ok(await card.locator('.mex-a').isVisible());
  assert.ok(await card.locator('.sf-guide .k-overview').isVisible());
  assert.ok(await card.locator('.sf-focus').isHidden());
  await p.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
  await p.emulateMedia({media:'screen'});
  assert.ok(await card.locator('.mex-a').isHidden());
  assert.ok(await card.locator('.sf-teach p').isVisible());
  await p.keyboard.press('Escape');
  assert.equal(await p.locator('.kcard:visible').count(),4);
  assert.equal(await card.locator('[data-scene-step="2"]').getAttribute('aria-pressed'),'true');
  const learned = card.locator('.learn-btn');
  assert.equal(await learned.getAttribute('aria-pressed'),'false');
  await learned.click();
  await p.reload();
  assert.equal(await learned.getAttribute('aria-pressed'),'true');
  assert.equal(await p.evaluate(()=>JSON.parse(localStorage.scibook_v1).learned['su1-su1-1']),true);
  await p.fill('#search','给夜读角');
  await p.waitForSelector('#lesson-su8-1');
  await p.click('[data-scene-step="1"]');
  assert.match(await p.innerText('.sf-note'),/9 瓦时/);
  await p.click('.sf-welcome [href="#lesson-su4-1"]');
  await p.waitForSelector('[data-optics]');
  assert.equal(await p.inputValue('#search'),'');
}

async function optics(p) {
  const panel = p.locator('[data-opt-panel=pinhole]');
  const paths = panel.locator('[data-opt-paths]');
  assert.equal(await paths.getAttribute('display'),'none');
  await panel.locator('[data-opt-guess=below]').click();
  await panel.locator('[data-opt-action=reveal]').click();
  await panel.locator('[data-opt-action=save]').click();
  await range(p,'[data-opt-input=object]','Home');
  await range(p,'[data-opt-input=screen]','End');
  await range(p,'[data-opt-input=lift]','Home');
  const rays = await panel.evaluate(el=>{
    const h = el.querySelector('[data-opt-hole]');
    const x = +h.getAttribute('cx'), y = +h.getAttribute('cy');
    return [...el.querySelectorAll('[data-opt-ray]')].map(line=>{
      const [x1,y1,x2,y2] = ['x1','y1','x2','y2'].map(k=>+line.getAttribute(k));
      return {error:Math.abs((x-x1)*(y2-y1)-(y-y1)*(x2-x1)), crossed:(y1-y)*(y2-y)<0, y2};
    });
  });
  assert.equal(rays.length,2);
  assert.ok(rays.every(r=>r.error<1e-6 && r.crossed));
  assert.equal(Math.abs(rays[0].y2-rays[1].y2),96);
  assert.ok(await panel.locator('[data-opt-prior]').count());
  await p.click('[data-opt-tab=shadow]');
  await p.locator('[data-opt-input=angle]').fill('45');
  const shadow = p.locator('[data-opt-panel=shadow]');
  assert.match(await shadow.innerText(),/1 米/);
  await shadow.locator('[data-opt-action=flip]').click();
  assert.match(await shadow.innerText(),/1 米/);
  await p.click('[data-opt-tab=pinhole]');
  assert.equal(await p.inputValue('[data-opt-input=lift]'),'-4');
  await layout(p);
}

async function listen(p) {
  await visit(p,'su4-5');
  assert.ok(await p.isVisible('[data-listen=save]'));
  await p.click('[data-listen=save]');
  await range(p,'[data-experiment-input=frequency]','End');
  assert.match(await p.innerText('[data-listen-now]'),/550/);
  assert.match(await p.innerText('[data-listen-a]'),/330/);
  await p.click('[data-listen=compare]');
  await p.locator('[data-listen-status]').filter({hasText:'音调更高'}).waitFor();
  await p.click('[data-listen=challenge]');
  await p.waitForSelector('[data-listen-options]:visible');
  for (const answer of ['higher','lower','louder','softer']) {
    await p.click(`[data-listen-answer=${answer}]`);
    if (await p.isHidden('[data-listen-options]')) break;
  }
  assert.match(await p.innerText('[data-listen-status]'),/听出来了/);
  await p.click('[data-listen=play]');
  await p.click('[data-listen=stop]');
  assert.match(await p.innerText('[data-listen-status]'),/停止/);
  assert.ok(await p.locator('#lesson-su4-5 a[href="/mysteries/whale-song/"]').count());
  await layout(p);
}

async function handsOn(p) {
  await visit(p,'su3-4');
  const raft = p.locator('[data-design="su3-4"]');
  await raft.locator('[data-design-choice=slow]').click();
  await raft.locator('[data-design-choice=raft]').click();
  await raft.locator('[data-design-step="1"]').click();
  assert.match(await raft.innerText(),/帆船落后 1 米/);
  await visit(p,'su8-3');
  const drawing = p.locator('#lesson-su8-2 .sf-viewport');
  const zoom = p.locator('#lesson-su8-2 .sf-zoom');
  await zoom.press('Enter');
  assert.ok(await drawing.evaluate(e=>e.scrollWidth > e.clientWidth && e.tabIndex === 0));
  await zoom.press('Enter');
  assert.ok(await drawing.evaluate(e=>e.scrollWidth <= e.clientWidth + 1));
  await p.click('[data-design-choice=art]');
  await p.click('[data-design-choice=frost]');
  await p.click('[data-design-choice=wood]');
  assert.equal(await p.locator('[data-met=true]').count(),2);
  assert.ok(await p.locator('#lesson-su8-5 a[href="/interdisciplinary/great-works/hzmb/"]').count());
  await visit(p,'su6-3');
  const animals = p.locator('.sf-animals details');
  assert.equal(await animals.count(),10);
  await animals.nth(3).locator('summary').click();
  await animals.nth(4).locator('summary').click();
  assert.match(await animals.nth(3).innerText(),/鸟类/);
  assert.match(await animals.nth(4).innerText(),/哺乳类/);
  await visit(p,'su5-2');
  await p.click('#lesson-su5-2 [data-focus-lesson]');
  await p.click('#lesson-su5-2 [data-experiment-jump]');
  await p.click('[data-fig-act=sci-circuit][data-v=parallel]');
  await p.click('[data-fig-act=sci-switch][data-v="1"]');
  assert.equal(await p.getAttribute('[data-fig=demo-sci-circuit]','data-circuit-mode'),'parallel');
  assert.equal(await p.getAttribute('[data-fig=demo-sci-circuit]','data-switch-one'),'false');
  await p.keyboard.press('Escape');
  await visit(p,'su7-4');
  const weather = p.locator('[data-field="su7-4"]');
  await weather.locator('[data-mode=mine]').click();
  const temp = weather.locator('[data-name=temperature]');
  await temp.fill('0');
  await weather.locator('[data-name=wind]').selectOption('西北');
  await weather.locator('[data-day="1"]').click();
  assert.equal(await temp.inputValue(),'');
  await p.reload();
  assert.equal(await temp.inputValue(),'0');
  assert.equal(await weather.locator('[data-name=wind]').inputValue(),'西北');
  await weather.locator('[data-mode=demo]').click();
  assert.equal(await temp.inputValue(),'18');
  await weather.locator('[data-mode=mine]').click();
  assert.equal(await temp.inputValue(),'0');
  await p.click('[data-metric=total]');
  await p.click('[data-metric=daily]');
  await p.click('#chips [data-id=facts]');
  await p.waitForSelector('.formula-card');
  await p.click('#chips [data-id=clinic]');
  await p.waitForSelector('.mistake-card');
  await p.click('[data-act=surprise]');
  await p.waitForSelector('.kcard');
}

async function visitWithoutFamily(p) {
  await p.goto(lesson('su3-3'));
  const card = p.locator('#lesson-su3-3');
  await card.locator('.sf-example').waitFor();
  assert.equal(await card.locator('.sf-example summary').count(), 1);
  assert.equal(await card.locator('.sf-example summary').innerText(), '看参考答案');
  assert.ok(await card.locator('.mex-a').isHidden());
  assert.ok(await card.locator('[data-sci-arrow]').first().isVisible());
  await card.locator('.sf-guide summary').click();
  assert.match(await card.innerText(),/地面对脚的摩擦力就向前/);
}

async function coverage(p) {
  for (const width of [320,390,820,1360]) {
    await p.setViewportSize({width,height:900});
    let count=0;
    for (let u=1;u<=8;u++) {
      await visit(p,'su'+u+'-1');
      await layout(p);
      const cards = await p.locator('.kcard').evaluateAll(list=>list.map(card=>({
        id:card.id, diagram:!!card.querySelector('svg'), round:!!card.querySelector('.sf-round'),
        answer:!!card.querySelector('.sf-example details:not([open]) .mex-a'),
        teacher:!!card.querySelector('.sf-teach'),
      })));
      assert.equal(cards.length,u===1 ? 4 : 5);
      for (const c of cards) assert.ok(c.diagram && c.round && c.answer && c.teacher,JSON.stringify(c));
      count+=cards.length;
    }
    assert.equal(count,39);
  }
}

(async()=>{
  const browser=await playwright[engine].launch();
  try {
    const errors=[];
    const p=await browser.newPage({viewport:{width:1360,height:950},reducedMotion:'reduce'});
    p.setDefaultTimeout(7000);
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{ if (r.status()>=400) errors.push(r.url()); });
    await p.route('**/*',route=>new URL(route.request().url()).origin===base.origin && route.request().method()==='GET' ? route.continue() : route.abort());
    for (const step of [family,optics,listen,handsOn,coverage]) {
      await step(p);
      console.log(engine,step.name,'OK');
    }
    await p.addInitScript(()=>{
      Object.defineProperty(window,'localStorage',{get(){throw new Error('disabled');}});
      window.AudioContext=window.webkitAudioContext=undefined;
    });
    await p.goto('about:blank');
    await visit(p,'su4-5');
    assert.ok(await p.isDisabled('[data-listen=play]'));
    assert.ok(await p.isVisible('[data-experiment-input=frequency]'));
    await visit(p,'su7-4');
    await p.click('[data-field="su7-4"] [data-mode=mine]');
    await p.fill('[data-name=temperature]','15');
    assert.match(await p.innerText('[data-field="su7-4"] [data-field-status]'),/无法保存/);
    await p.route('**/sci-family-data.js*',route=>route.abort());
    await p.goto('about:blank');
    await visitWithoutFamily(p);
    assert.deepEqual(errors,[]);
    console.log(engine,'fallback OK');
  } finally { await browser.close(); }
})().catch(error=>{ console.error(error); process.exitCode=1; });
