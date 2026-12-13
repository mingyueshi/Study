/* 从本地微生物课程深链接进入。记录只写到 Playwright 临时访客上下文。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = new URL('/science/microbes/', process.argv[2] || 'http://127.0.0.1:8012');
const engine = process.argv[3] || 'chromium';
const defense = require('../content_sources/microbe-defense-data.js');
const habits = require('../content_sources/microbe-habits-data.js');
const errors = [];

async function viewport(page) {
  const overflow = await page.evaluate(()=>[document.documentElement,...document.querySelectorAll(
    '[data-optics],.mop-board,.mscale-section,.mscale-address,.mscale-questions fieldset,[data-defense],.md-body,[data-habits],.mh-grid,[data-handwash-row]'
  )].filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1)
    .map(el=>[el.id || el.className,el.clientWidth,el.scrollWidth]));
  assert.deepEqual(overflow,[],page.url()+' 出现横向溢出 '+JSON.stringify(overflow));
}
async function visit(page,id) {
  await page.goto(base.href+'#lesson-'+id);
  const card=page.locator('#lesson-'+id);
  await card.waitFor();
  await viewport(page);
  return card;
}
async function visitor(browser) {
  const page=await browser.newPage({viewport:{width:1280,height:860},reducedMotion:'reduce'});
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400) errors.push(r.status()+' '+r.url());});
  return page;
}

async function optics(page) {
  const tools=await visit(page,'mm2-1');
  await tools.locator('[data-op-tool=electron]').click();
  assert.doesNotMatch(await tools.locator('[data-op-note]').innerText(),/找对了/);
  await tools.locator('[data-op-tool=eye]').press('Enter');
  assert.match(await tools.locator('[data-op-note]').innerText(),/找对了/);
  await tools.locator('[data-op-action=next]').click();
  await tools.locator('[data-op-tool=light]').click();
  assert.match(await tools.locator('[data-op-note]').innerText(),/细胞/);

  const dots=await visit(page,'mm2-2');
  await dots.locator('[data-op-zoom="4"]').click();
  assert.match(await dots.locator('[data-op-note]').innerText(),/连在一起/);
  await dots.locator('[data-op-detail=high]').click();
  assert.match(await dots.locator('[data-op-note]').innerText(),/两颗/);

  const length=await visit(page,'mm2-3');
  await length.locator('[data-op-unit=nm]').press('Space');
  assert.match(await length.locator('[data-op-note]').innerText(),/70000 纳米/);
  await length.locator('[data-op-target=molecule]').click();
  await length.locator('[data-op-unit=mm]').click();
  assert.match(await length.locator('[data-op-note]').innerText(),/0\.0000003 毫米/);

  const scale=await visit(page,'mm2-4');
  assert.equal(await scale.locator('[data-level]').count(),5);
  assert.equal(await scale.locator('[data-question]').count(),6);
  await scale.locator('[data-level="0"]').click();
  await scale.locator('[data-scale-pin]').click();
  await scale.locator('[data-level="3"]').click();
  assert.match(await scale.locator('[data-scale-compare]').innerText(),/700 倍/);
  await scale.locator('[data-scale-slider]').press('End');
  assert.match(await scale.locator('[data-scale-info]').innerText(),/水分子/);
  assert.match(await scale.locator('[data-scale-stage]').textContent(),/0\.1 纳米/);
  const q=scale.locator('[data-question="hair-cell"]');
  assert.equal(await q.getAttribute('data-result'),'retry');
  await q.locator('[data-answer="0"]').press('Enter');
  assert.match(await scale.locator('.mscale-progress').innerText(),/首次答对 0 题 · 当前答对 1 题/);
  await page.reload();
  assert.equal(await q.getAttribute('data-result'),'correct');
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('microbe_scale_v1'))['hair-cell']),{first:2,last:0});
}

async function defenseQuestions(card,key,deck) {
  const next=card.locator('[data-md-next]');
  assert.ok(await next.isDisabled());
  for(const question of deck) {
    const button=card.locator(`[data-md-${key}="${question.answer}"]`);
    const wrong=card.locator(`[data-md-${key}]:not([data-md-${key}="${question.answer}"])`).first();
    await wrong.click();
    assert.ok(await next.isDisabled());
    assert.match(await card.locator('[data-md-note]').innerText(),/再想想/);
    await button.press('Enter');
    assert.ok(await next.isEnabled());
    assert.ok((await card.locator('[data-md-note]').innerText()).includes(question.why));
    await next.click();
  }
  assert.match(await card.locator('[data-md-progress]').innerText(),/第 1 /);
}
async function immunity(page) {
  const layers=await visit(page,'mm4-1');
  for(const key of ['patrol','memory']) await layers.locator(`[data-md-layer="${key}"]`).click();
  assert.match(await layers.locator('[data-md-progress]').innerText(),/3 \/ 3/);
  await layers.locator('[data-md-reset]').click();
  assert.match(await layers.locator('[data-md-progress]').innerText(),/1 \/ 3/);

  const cells=await visit(page,'mm4-2');
  await defenseQuestions(cells,'cell',defense.roles);
  await cells.locator('.md-compare summary').click();
  assert.match(await cells.locator('.md-compare').innerText(),/抗体/);

  const story=await visit(page,'mm4-3');
  for(const k of [1,2,0]) {
    await story.locator(`[data-md-step="${k}"]`).press('Enter');
    assert.ok((await story.locator('[data-md-note]').innerText()).includes(defense.story[k].note));
  }
  await defenseQuestions(await visit(page,'mm4-4'),'evidence',defense.claims);
  const friends=await visit(page,'mm4-5');
  for(const [id,friend] of Object.entries(defense.people)) {
    await friends.locator(`[data-md-person="${id}"]`).click();
    assert.ok((await friends.locator('[data-md-note]').innerText()).includes(friend.note));
  }
  assert.match(await friends.locator('[data-md-progress]').innerText(),/3 \/ 3/);
}

async function steps(card,deck) {
  const next=card.locator('[data-mh-next]');
  for(const [i,item] of deck.entries()) {
    await card.locator(`[data-mh-choice="${1-item.answer}"]`).click();
    assert.ok(await next.isDisabled());
    await card.locator(`[data-mh-choice="${item.answer}"]`).press('Space');
    assert.equal(await card.locator('.mh-earned').count(),i+1);
    if(i<deck.length-1) await next.click();
  }
  assert.match(await card.locator('[data-mh-feedback]').innerText(),/全部完成/);
  await next.click();
  assert.equal(await card.locator('.mh-earned').count(),0);
}
const legacy='原记录</textarea><b>符号</b>';
async function wash(page) {
  const card=await visit(page,'mm5-2');
  const older=card.locator('[data-handwash-row="water-only"]');
  const note=older.locator('[data-mb-act=observe]'), reason=older.locator('[data-mb-act=reason]');
  assert.equal(await note.inputValue(),legacy);
  await older.locator('.mh-older summary').click();
  assert.ok((await older.locator('.mh-older').innerText()).includes(legacy));
  for(const row of habits.rows) {
    const col=card.locator(`[data-handwash-row="${row.id}"]`);
    const reveal=col.locator('[data-mb-act=reveal]');
    assert.ok(await reveal.isDisabled(),'旧猜想不能提前揭晓新图');
    await col.locator(`[data-opt="${row.answer}"]`).press('Enter');
    await reveal.click();
    assert.ok((await col.locator('[data-mh-result]').innerText()).includes(row.result));
  }
  assert.equal(await card.locator('.mh-overview svg').count(),3);
  await note.fill('图里还有亮片');
  await reason.fill('这是预设的示意结果');
  assert.match(await card.locator('[data-mh-storage]').innerText(),/已揭晓 3 \/ 3 组 · 两栏都写了 1 组/);
  await card.locator('[data-mh-pair=different]').click();
  assert.match(await card.locator('[data-mh-feedback]').innerText(),/再想想/);
  await card.locator('[data-mh-pair=same]').click();
  assert.match(await card.locator('[data-mh-feedback]').innerText(),/找对了/);
  await page.reload();
  assert.equal(await note.inputValue(),'图里还有亮片');
  assert.equal(await reason.inputValue(),'这是预设的示意结果');
  const stored=await page.evaluate(()=>JSON.parse(localStorage.getItem('microbe_handwash_v1'))['water-only']);
  assert.equal(stored.originalNote,legacy);
  assert.equal(stored.guess,'many');
  assert.equal(stored.seen,true);
  assert.equal(stored.starGuess,'middle');
  assert.equal(stored.starSeen,true);
  await viewport(page);
}
async function routine(page) {
  await steps(await visit(page,'mm5-1'),habits.scenes);
  await wash(page);
  const map=await visit(page,'mm5-3');
  for(const z of habits.zones) await map.locator(`[data-mh-zone="${z.key}"]`).press('Enter');
  await map.locator('[data-mh-zone="内"]').click();
  assert.equal(await map.locator('[data-mh-mark].mh-done').count(),7);
  assert.match(await map.locator('[data-mh-feedback]').innerText(),/7 \/ 7/);
  await map.locator('[data-mh-reset]').click();
  assert.equal(await map.locator('[data-mh-mark].mh-done').count(),0);
  await steps(await visit(page,'mm5-4'),habits.review);
}

async function noStorage(browser) {
  const page=await visitor(browser);
  await page.addInitScript(()=>Object.defineProperty(window,'localStorage',{get(){throw new Error('unavailable');}}));
  const scale=await visit(page,'mm2-4');
  await scale.locator('[data-question="hair-cell"] [data-answer="0"]').click();
  assert.match(await scale.locator('.mscale-progress').innerText(),/暂时不能保存/);
  const card=await visit(page,'mm5-2');
  const note=card.locator('[data-handwash-row="no-wash"] [data-mb-act=observe]');
  await note.fill('本页临时记录');
  assert.match(await card.locator('[data-mh-storage]').innerText(),/存储不可用/);
  await visit(page,'mm2-4');
  assert.match(await scale.locator('.mscale-progress').innerText(),/当前答对 1 题/);
  await visit(page,'mm5-2');
  assert.equal(await note.inputValue(),'本页临时记录');
  await page.close();
}

(async()=>{
  const browser=await playwright[engine].launch();
  try {
    const page=await visitor(browser);
    await page.goto(base.href);
    await page.evaluate(old=>{
      localStorage.setItem('microbe_scale_v1',JSON.stringify({'hair-cell':{first:2,last:2}}));
      localStorage.setItem('microbe_handwash_v1',JSON.stringify({'water-only':{guess:'many',seen:true,note:old}}));
    },legacy);
    await optics(page);
    await immunity(page);
    await routine(page);
    for (const width of [320,390,768]) {
      await page.setViewportSize({width,height:840});
      for (const id of ['mm2-4','mm4-2','mm5-2']) await visit(page,id);
    }
    await noStorage(browser);
    assert.deepEqual(errors,[]);
    console.log(engine+' 微生物第二、四、五室 · 13 课、旧记录、禁用存储、键盘和窄屏通过');
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });
