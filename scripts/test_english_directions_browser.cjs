/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-directions/', base).href;

async function open(page, href) {
  assert.equal((await page.goto(href)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function route(page) {
  const active = page.locator('[data-way-step]:visible');
  const next = page.locator('[data-way-next]');
  const undo = page.locator('[data-way-undo]');
  const trail = page.locator('[data-way-trail]');
  const listen = page.locator('[data-way-listen]');
  const wrong = active.locator('[data-way-choice]:not([data-hint=""])');
  const pick = active.locator('[data-way-choice][data-hint=""]');
  const check = async (x, y, heading) => {
    const marker = page.locator('[data-way-marker]');
    // 用图中的实际位置和箭头旋转角度校验每一步。
    await page.waitForFunction(([x, y, angle]) => {
      const el = document.querySelector('[data-way-marker]');
      // 先统一到屏幕坐标，消除不同浏览器对根 SVG 的 viewBox 缩放差异。
      const transform = el.ownerSVGElement.getScreenCTM().inverse().multiply(el.getScreenCTM());
      return Math.abs(transform.e - x) < .1 && Math.abs(transform.f - y) < .1 &&
        Math.abs(transform.a - Math.cos(angle)) < .01 && Math.abs(transform.b - Math.sin(angle)) < .01;
    }, [x, y, heading * Math.PI / 180]);
    assert.ok(await marker.isVisible());
    assert.equal((await trail.getAttribute('points')).split(' ').at(-1), x + ',' + y);
  };
  await check(86, 134, 90);
  assert.ok(await undo.isDisabled());
  await page.evaluate(() => { window.failure = 'not-supported'; });
  await listen.press('Enter');
  assert.ok(await active.locator('[lang=en]').isVisible());
  assert.match(await page.innerText('#route [data-sp-audio]'), /已显示英文口令/);
  await page.evaluate(() => { window.failure = null; });
  await listen.press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), 'Walk to the fountain.');
  assert.ok(await active.locator('[lang=en]').isHidden());
  const routes = [
    [[294,134,90], [294,134,180], [294,333,180], [294,407,180], [294,407,90], [612,407,90], [702,407,90]],
    [[403,407,270], [294,407,270], [294,407,0], [294,172,0], [294,134,0], [294,134,270], [86,134,270]],
  ];
  for (const [direction, positions] of routes.entries()) {
    for (const [i, position] of positions.entries()) {
      const command = active.locator('[data-sp-say]');
      assert.equal(await page.evaluate(() => window.spoken), await command.getAttribute('data-sp-say'));
      assert.ok(await active.locator('.sp-zh').isHidden());
      const before = await trail.getAttribute('points');
      await wrong.press('Enter');
      assert.equal(await trail.getAttribute('points'), before);
      assert.ok(await page.innerText('[data-way-feedback]'));
      assert.ok(await next.isHidden());
      await pick.press('Enter');
      await check(...position);
      if (i === 1 && direction === 0) {
        await page.click('[data-way-tab=back]');
        await check(702, 407, 270);
        await page.click('[data-way-tab=out]');
        await check(...position);
        await undo.press('Enter');
        await check(...positions[0]);
        assert.equal(await pick.innerText(), '转向图下方');
        await pick.press('Enter');
      }
      if (i < 6) {
        assert.ok(await active.locator('.sp-zh').isVisible());
        await next.press('Enter');
      }
    }
    assert.equal(await active.count(), 7);
    assert.equal(await active.locator('.sp-zh:visible').count(), 7);
    assert.ok(await active.first().locator('[data-sp-say]:focus').isVisible());
    if (!direction) {
      assert.ok(await page.isHidden('[data-way-tip]'));
      await next.press('Enter');
      await check(702, 407, 270);
    }
  }
  assert.ok(await page.isVisible('[data-way-tip]'));
  await page.click('[data-way-reset]');
  assert.equal(await active.count(), 1);
  await check(702, 407, 270);
  await listen.click();
  await pick.press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), 'Pass the bakery.');
  assert.ok(await page.isHidden('[data-way-tip]'));
}

async function report(page) {
  const panel = page.locator('[data-report-panel]:visible');
  const count = page.locator('[data-report-count]');
  const scenes = {crossing: ['crosses', 'crossed'], bakery: ['passes', 'passed'], fountain: ['stops', 'stopped']};
  let done = 0;
  for (const [scene, words] of Object.entries(scenes)) {
    assert.equal(await panel.getAttribute('data-report-panel'), scene);
    const command = panel.locator('[data-report-command] [data-sp-say]');
    await command.press('Enter');
    assert.equal(await page.evaluate(() => window.spoken), await command.getAttribute('data-sp-say'));
    for (const [index, word] of words.entries()) {
      const row = panel.locator('[data-report-row]').nth(index);
      const wrong = row.locator('[data-report-pick]:not([data-hint=""])');
      await wrong.first().click();
      const hint = await row.locator('[data-report-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await row.locator('[data-report-feedback]').innerText(), hint);
      assert.equal(await row.locator('[data-retry]').count(), 2);
      await row.locator('[data-report-pick=' + word + ']').press('Enter');
      const answer = row.locator('[data-report-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (!index) {
        await page.locator('[data-report-next]').press('Enter');
        assert.ok(await panel.locator('[data-report-row=past] button:focus').isVisible());
      }
    }
    assert.ok(await panel.locator('[data-report-compare]').isVisible());
    if (done < 6) await page.click('[data-report-next]');
  }
  assert.ok(await page.isVisible('[data-report-tip]'));
  assert.ok(await page.isHidden('[data-report-next]'));
  await page.click('[data-report-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-report-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u6', '4a-u6', '4a-u6'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const lines = [];
    for (const line of await article.locator('[data-sp-say]').all()) {
      await line.click();
      const en = await line.getAttribute('data-sp-say');
      assert.equal(await page.evaluate(() => window.spoken), en);
      lines.push(en);
    }
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    for (const en of lines) {
      const original = page.locator(new URL(page.url()).hash + ' .bubble-en').filter({hasText: en});
      assert.equal(await original.textContent(), en);
    }
  }
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1920, height: 1080}, reducedMotion: 'reduce'});
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.url()); });
    await open(page, url + '#report-bakery');
    assert.ok(await page.isVisible('#report-bakery'));
    await page.goto('about:blank');
    await open(page, url + '#pair-bridge');
    assert.ok(await page.isVisible('#pair-bridge'));
    await route(page);
    await page.click('#word-turn + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await report(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-purpose"]');
    assert.equal(await page.locator('#pair-purpose .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=stop]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 15);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['bank', 'path', 'river'], 'pair-corner', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-way-step]', 14], ['[data-way-trip]', 2],
      ['[data-report-answer]', 6], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '双向地图、听口令、六句路线复述、词卡与对照、三篇课文、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
