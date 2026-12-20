/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-clean/', base).href;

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

async function desk(page) {
  const picture = page.locator('.desk-picture');
  const state = page.locator('[data-desk-state]:visible');
  const feedback = page.locator('[data-desk-feedback]');
  const next = page.locator('[data-desk-next]');
  const reset = page.locator('[data-desk-reset]');
  const history = page.locator('[data-desk-did]:visible [lang=en]');
  const act = action => page.locator('[data-desk-action=' + action + ']').press('Enter');
  const check = async (id, tidy, clean) => {
    assert.equal(await state.getAttribute('data-desk-state'), id);
    assert.deepEqual(await picture.evaluate(el => [el.hasAttribute('data-tidy'), el.hasAttribute('data-clean')]), [tidy, clean]);
    // 全站的减少动效设置仍会在下一帧完成极短的过渡。
    await page.waitForFunction(opacity =>
      getComputedStyle(document.querySelector('.desk-dirt')).opacity === opacity, clean ? '0' : '1');
    assert.equal(await picture.getAttribute('aria-label'), await page.innerText('[data-desk-caption]'));
    if (id !== 'start') assert.equal(await page.evaluate(() => window.spoken), await state.locator('[lang=en]').textContent());
  };
  await check('start', false, false);
  const original = await picture.locator('.desk-green').evaluate(el => getComputedStyle(el).transform);
  await act('clean');
  await check('clean', false, true);
  assert.match(await feedback.innerText(), /杯印消失/);
  assert.ok(await next.isHidden());
  assert.ok(await page.isVisible('[data-desk-reset]:focus'));
  await page.keyboard.press('Enter');
  await act('tidy');
  await check('tidy', true, false);
  await page.waitForFunction(before =>
    getComputedStyle(document.querySelector('.desk-green')).transform !== before, original);
  assert.deepEqual(await history.allTextContents(), ['I tidied the desk.']);
  await next.press('Enter');
  await act('tidy');
  assert.match(await feedback.innerText(), /杯印却还在/);
  await reset.click();
  await act('clean');
  await check('clean', false, true);
  await next.press('Enter');
  for (const first of ['clean', 'tidy']) {
    const second = first === 'tidy' ? 'clean' : 'tidy';
    await act(first);
    assert.ok(await page.isVisible('[data-desk-action=' + second + ']:focus'));
    await page.keyboard.press('Enter');
    await check('both', true, true);
    const order = ['I cleaned the desk.', 'I tidied the desk.'];
    assert.deepEqual(await history.allTextContents(), first === 'clean' ? order : order.reverse());
    assert.ok(await page.isVisible('[data-desk-tip]'));
    assert.equal(await page.locator('[data-desk-tab] span:visible').count(), 3);
    assert.ok(await next.isHidden());
    await reset.click();
  }
  await page.click('[data-desk-restart]');
  await check('start', false, false);
  assert.equal(await history.count(), 0);
  assert.equal(await page.locator('[data-desk-tab] span:visible').count(), 0);
  assert.ok(await page.isHidden('[data-desk-tip]'));
}

async function methods(page) {
  const panel = page.locator('[data-method-panel]:visible');
  const count = page.locator('[data-method-count]');
  let done = 0;
  for (const scene of ['hands', 'table', 'floor']) {
    assert.equal(await panel.getAttribute('data-method-panel'), scene);
    for (const row of await panel.locator('[data-method-row]').all()) {
      const role = await row.getAttribute('data-method-row');
      const question = row.locator('.method-question');
      await question.press('Enter');
      const prompt = await question.getAttribute('data-sp-say');
      assert.equal(await page.evaluate(() => window.spoken), prompt);
      await row.locator('[data-method-pick=' + (role === 'tool' ? 'action' : 'tool') + ']').click();
      assert.ok(await row.locator('[data-retry]').isVisible());
      assert.ok(await row.locator('[data-method-feedback]').innerText());
      assert.equal(await page.evaluate(() => window.spoken), prompt);
      await row.locator('[data-method-pick=' + role + ']').press('Enter');
      const answer = row.locator('[data-method-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (done % 2) {
        await page.locator('[data-method-next]').press('Enter');
        assert.ok(await panel.locator('.method-question:focus').isVisible());
      }
    }
    assert.ok(await panel.locator('[data-method-compare]').isVisible());
    if (done < 6) await page.click('[data-method-next]');
  }
  assert.ok(await page.isVisible('[data-method-tip]'));
  assert.ok(await page.isHidden('[data-method-next]'));
  await page.click('[data-method-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-method-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u2', '4a-u2', '4a-u2'].entries()) {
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
    await open(page, url + '#methods-table');
    assert.ok(await page.isVisible('#methods-table'));
    await page.goto('about:blank');
    await open(page, url + '#pair-table');
    assert.ok(await page.isVisible('#pair-table'));
    await desk(page);
    await page.click('#word-wipe + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await methods(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-away"]');
    assert.equal(await page.locator('#pair-away .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=sweep]');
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
    await quiz(page, ['books', 'shelf', 'hands'], 'pair-table', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-desk-state]', 4], ['[data-desk-did]', 2],
      ['[data-method-answer]', 6], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '书桌三任务四状态、六组问答、词卡与对照、三篇课文、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
