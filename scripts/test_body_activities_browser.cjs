/* 使用本机课程和临时访客。核对实际画面、按钮、回跳、纠错与键盘。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = new URL('/science/body/', process.argv[2] || 'http://127.0.0.1:8012');
const engine = process.argv[3] || 'chromium';
const frames = require('../static/science/body-frames-data.js');
const exchange = require('../static/science/body-exchange-data.js');
const rhythm = require('../static/science/body-rhythm-data.js');
const errors = [];

async function layout(page) {
  const bad = await page.evaluate(()=>[document.documentElement,...document.querySelectorAll(
    '[data-body-activity],.body-process-stage,.body-process-player,.bfm-panel,.bfm-pair,.bfm-end,.bx-lab,.bx-board,.bx-panel,.bx-row,.brh-lab,.brh-console,.brh-buttons,[data-body-activity] button')]
    .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1)
    .map(el=>[el.className || el.tagName,el.clientWidth,el.scrollWidth]));
  assert.deepEqual(bad,[],page.url()+' 在 '+page.viewportSize().width+' 像素宽出现横向溢出 '+JSON.stringify(bad));
}
async function visit(page,slug) {
  await page.goto(new URL(slug+'/#activity',base).href);
  const lab = page.locator(`[data-body-activity="${slug}"]`);
  await lab.locator('svg').first().waitFor();
  await layout(page);
  return lab;
}

async function inspectFrames(page,slug) {
  const lab = await visit(page,slug);
  const original = page.locator('[data-body-process]');
  const slider = original.locator('[data-process-progress]');
  const next = lab.locator('[data-bfm-next]');
  const back = original.locator('[data-bfm-return]');
  const note = lab.locator('[data-bfm-note]');
  assert.ok(await original.locator('[data-process-play]').isDisabled(),'系统减少动效时保留手动检查');
  await original.locator('[data-process-next]').click();
  assert.ok(+await slider.inputValue()>0);
  await original.locator('[data-process-reset]').click();
  assert.equal(await slider.inputValue(),'0');
  for (const round of frames[slug]) {
    assert.equal(await lab.locator('h3').innerText(),round.question);
    await lab.locator(`[data-bfm-choice="${1-round.answer}"]`).click();
    assert.ok(await next.isDisabled());
    assert.ok((await note.innerText()).includes(round.hint));
    assert.match(await note.innerText(),/再看/);
    for (const [i,shot] of round.shots.entries()) {
      const seek = lab.locator(`[data-bfm-seek="${i}"]`);
      await seek.click();
      assert.equal(await original.getAttribute('data-process-mode'),shot.mode);
      assert.equal(await original.getAttribute('data-phase'),shot.phase);
      assert.equal(await original.getAttribute('data-playing'),'false');
      const time = await slider.getAttribute('aria-valuetext');
      assert.ok(time.endsWith('本步 '+Math.round(shot.fraction*100)+'％'),slug+' '+time);
      assert.ok(await back.isVisible());
      await back.press('Enter');
      assert.ok(await back.isHidden());
      assert.ok(await seek.evaluate(el=>el===document.activeElement));
      assert.ok(await next.isDisabled());
    }
    await lab.locator(`[data-bfm-choice="${round.answer}"]`).press('Space');
    assert.ok((await note.innerText()).includes(round.why));
    assert.ok(await next.isEnabled());
    await layout(page);
    await next.click();
  }
  assert.equal(await lab.locator('h3').innerText(),frames[slug][0].question);
  await lab.locator('[data-bfm-choice="0"]').click();
  await lab.locator('[data-bfm-reset]').click();
  assert.equal(await lab.locator('[data-bfm-choice][aria-pressed=true]').count(),0);
  assert.ok(await next.isDisabled());
}

async function meals(page) {
  const pancreas = await visit(page,'endocrine');
  await pancreas.locator('[data-bx-check]').click();
  assert.match(await pancreas.locator('[data-bx-note]').innerText(),/再比比/);
  await pancreas.locator('[data-bx-time="1"]').click();
  await pancreas.locator('[data-bx-check]').press('Enter');
  assert.match(await pancreas.locator('[data-bx-note]').innerText(),/找到了/);
  await pancreas.locator('[data-bx-track=insulin]').click();
  assert.match(await pancreas.locator('[data-bx-note]').innerText(),/蓝色信封/);
  await pancreas.locator('[data-bx-time="2"]').click();
  assert.match(await pancreas.locator('[data-bx-prompt]').innerText(),/3 \/ 3/);
  await pancreas.locator('[data-bx-reset]').click();
  assert.match(await pancreas.locator('[data-bx-prompt]').innerText(),/饭前/);

  const kidney = await visit(page,'urinary');
  const pick = key=>kidney.locator(`[data-bx-pick="${key}"]`);
  const next = kidney.locator('[data-bx-next]');
  for (const [i,item] of exchange.urinary.steps.entries()) {
    for (const action of item.route) {
      const wrong = {pass:'stay',stay:'pass',out:'return',return:'out'}[action];
      await pick(wrong).click();
      assert.ok(await next.isHidden());
      assert.match(await kidney.locator('[data-bx-note]').innerText(),/再试/);
      await pick(action).press('Enter');
    }
    assert.ok((await kidney.locator('[data-bx-note]').innerText()).includes(item.note));
    if (i<2) await next.click();
  }
  assert.match(await kidney.locator('[data-bx-note]').innerText(),/三条路/);
  await kidney.locator('[data-bx-reset]').click();
  assert.ok(await pick('stay').isVisible());

  const lunch = await visit(page,'nutrition');
  const menu = exchange.nutrition.steps;
  for (const [i,item] of menu.entries()) {
    await lunch.locator(`[data-bx-food="${item.id}"]`).click();
    await lunch.locator(`[data-bx-link="${menu[(i+1)%menu.length].end}"]`).click();
    assert.match(await lunch.locator('[data-bx-note]').innerText(),/再试/);
    await lunch.locator(`[data-bx-link="${item.end}"]`).press('Space');
    assert.ok((await lunch.locator('.bx-illustration svg').textContent()).includes(item.use));
    await layout(page);
  }
  assert.match(await lunch.locator('[data-bx-note]').innerText(),/三条路线/);
  await lunch.locator('[data-bx-reset]').click();
  assert.match(await lunch.locator('[data-bx-prompt]').innerText(),/0 \/ 3/);
}

async function daily(page) {
  const wall = await visit(page,'immunity');
  const next = wall.locator('[data-brh-next]');
  const feedback = wall.locator('[data-brh-feedback]');
  for (const scene of rhythm.scenes) {
    await wall.locator(`[data-brh-role]:not([data-brh-role="${scene.answer}"])`).first().click();
    assert.ok(await next.isDisabled());
    assert.match(await feedback.innerText(),/再看/);
    await wall.locator(`[data-brh-role="${scene.answer}"]`).press('Enter');
    assert.ok((await feedback.innerText()).includes(scene.detail));
    if (scene.answer!=='memory') await next.click();
  }
  assert.match(await feedback.innerText(),/配对完成/);
  await wall.locator('[data-brh-reset]').click();
  assert.ok(await next.isDisabled());

  const skin = await visit(page,'skin');
  const heat = skin.locator('[data-brh-heat]');
  assert.equal(await heat.inputValue(),'0');
  await skin.locator('[data-brh-step]').click();
  assert.equal(await heat.inputValue(),'1');
  await heat.press('End');
  assert.match(await skin.locator('[data-brh-question]').innerText(),/左 0 滴，右 3 滴/);
  await skin.locator('[data-brh-air=dry]').click();
  assert.match(await skin.locator('[data-brh-question]').innerText(),/左 0 滴，右 0 滴/);
  await skin.locator('[data-brh-air=humid]').click();
  assert.match(await skin.locator('[data-brh-feedback]').innerText(),/蒸发/);
  await skin.locator('[data-brh-reset]').click();
  assert.equal(await heat.inputValue(),'0');

  const sleep = await visit(page,'sleep');
  const night = sleep.locator('[data-brh-night]');
  assert.equal(await night.inputValue(),'1');
  await night.press('End');
  assert.equal(+await night.inputValue(),rhythm.night.length);
  assert.match(await sleep.locator('[data-brh-question]').innerText(),/后半夜/);
  for (const stage of ['deep','rem']) {
    const button = sleep.locator(`[data-brh-find="${stage}"]`);
    await button.click();
    assert.equal(await button.getAttribute('aria-pressed'),'true');
    const half = rhythm.night.length/2;
    const n = start=>rhythm.night.slice(start,start+half).filter(x=>x===stage).length;
    const note = await sleep.locator('[data-brh-feedback]').innerText();
    assert.ok(note.includes(`前半夜占 ${n(0)} 格，后半夜占 ${n(half)} 格`));
  }
  await sleep.locator('[data-brh-reset]').click();
  assert.equal(await night.inputValue(),'1');
}

(async()=>{
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport:{width:1280,height:880},reducedMotion:'reduce'});
    page.setDefaultTimeout(6500);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('response',r=>{ if(r.status()>=400) errors.push(r.status()+' '+r.url()); });
    for (const slug of Object.keys(frames)) await inspectFrames(page,slug);
    await meals(page);
    await daily(page);
    await page.locator('#reading-settings summary').click();
    await page.locator('button[data-reading-theme="dark"]').click();
    await page.locator('button[data-reading-size="large"]').click();
    await page.keyboard.press('Escape');
    for (const width of [320,390,768]) {
      await page.setViewportSize({width,height:860});
      for (const slug of [...Object.keys(frames),...Object.keys(exchange),...Object.keys(rhythm.labs)]) {
        const lab = await visit(page,slug);
        assert.ok(await page.locator('html[data-reading-theme="dark"][data-reading-size="large"]').count(),
          '跳转至 '+slug+' 应保留深色大字号');
        if (frames[slug]) {
          await lab.locator(`[data-bfm-choice="${frames[slug][0].answer}"]`).click();
          await layout(page);
        }
      }
      if (width===320) {
        await meals(page);
        await daily(page);
      }
    }
    assert.deepEqual(errors,[]);
    console.log(engine+' 人体奥秘站 · 12 课活动、24 个定格与原图、错选订正、重做、键盘和深色大字窄屏通过');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
