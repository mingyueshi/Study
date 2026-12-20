/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-pour/', base).href;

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

async function lab(page) {
  const root = page.locator('#lab');
  const act = action => root.locator('[data-pour="' + action + '"]').press('Enter');
  const mode = id => root.locator('[data-mode="' + id + '"]');
  const spoken = () => page.evaluate(() => window.spoken);
  const feedback = root.locator('[data-lab-feedback]');
  const script = root.locator('[data-lab-script] b');
  const reset = root.locator('[data-lab-reset]');
  const review = root.locator('[data-report]:visible');
  async function state(jug, glass, tray, sink) {
    const numbers = (await root.locator('[data-ml]').allTextContents()).map(Number);
    assert.deepEqual(numbers, [jug, glass, tray, sink]);
    assert.equal(numbers.reduce((a, b) => a + b), 600);
    // 减少动效时浏览器也可能在下一帧才应用水位变换。
    await page.waitForFunction(levels => levels.every(([key, expected]) => {
      const rect = document.querySelector('#lab [data-level="' + key + '"]');
      const scale = new DOMMatrixReadOnly(getComputedStyle(rect).transform).d;
      return Math.abs(expected - scale) < .001;
    }), [['jug', jug / 600], ['glass', glass / 300], ['tray', tray / 300]]);
  }

  await state(600, 0, 0, 0);
  for (const number of ['one', 'two']) {
    const sample = root.locator('[data-lab-samples] button').filter({hasText: number + ' hundred'});
    await sample.click();
    assert.equal(await spoken(), 'Pour out ' + number + ' hundred milliliters of water.');
  }
  await act('empty');
  assert.match(await feedback.innerText(), /已经空/);
  await act(200);
  await state(400, 200, 0, 0);
  assert.equal(await spoken(), 'I poured out 200 milliliters of water.');
  assert.equal(await review.last().getAttribute('data-report'), 'partial');
  await act(200);
  await state(200, 300, 100, 0);
  assert.equal(await review.last().getAttribute('data-report'), 'over');
  assert.ok(await root.locator('.lab-over').isVisible());
  await act('empty');
  await state(200, 0, 100, 300);
  assert.ok(await root.locator('.lab-over').isHidden());
  await act(100);
  await act(200);
  assert.match(await feedback.innerText(), /只剩 100/);
  await state(100, 100, 100, 300);
  await act(100);
  await act(100);
  assert.match(await feedback.innerText(), /壶里没水/);
  await state(0, 200, 100, 300);

  for (const [id, steps, final] of [
    ['little', [100, 'empty'], [500, 0, 0, 100]],
    ['full', [200, 100], [300, 300, 0, 0]],
    ['over', [100, 200, 100], [200, 300, 100, 0]],
  ]) {
    await mode(id).press('Enter');
    await state(600, 0, 0, 0);
    for (const [index, action] of steps.entries()) {
      if (index) await root.locator('[data-lab-next]').press('Enter');
      assert.ok(await script.isHidden());
      const command = await spoken();
      assert.equal(command, await script.textContent());
      if (id === 'full' && index === 1) {
        assert.equal(command, 'Fill the glass to the brim.');
        await page.evaluate(() => { window.failure = 'not-supported'; });
        await root.locator('[data-lab-listen]').click();
        assert.ok(await script.isVisible());
        assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
        await page.evaluate(() => { window.failure = null; });
      }
      await act(action === 100 ? 200 : 100);
      assert.match(await feedback.innerText(), /水量没有变化/);
      await root.locator('[data-lab-listen]').press('Enter');
      assert.equal(await spoken(), command);
      await act(action);
      assert.ok(await script.isVisible());
      assert.equal(await review.count(), 2);
      assert.equal(await review.first().getAttribute('data-report'), String(action));
      for (const sentence of await review.locator('button').all()) {
        await sentence.press('Enter');
        assert.equal(await spoken(), await sentence.locator('[lang=en]').textContent());
      }
    }
    await state(...final);
    assert.ok(await mode(id).locator('span').isVisible());
  }
  assert.equal(await root.locator('[data-mode] span:visible').count(), 3);
  await reset.click();
  assert.equal(await root.locator('[data-mode] span:visible').count(), 0);
  await state(600, 0, 0, 0);
}

async function patterns(page) {
  for (const id of ['glass', 'bottle', 'cup', 'bucket']) {
    await page.locator('[data-pattern-scene="' + id + '"]').press('Enter');
    const panel = page.locator('#patterns-' + id);
    assert.ok(await panel.isVisible());
    const count = panel.locator('[data-pattern-count]');
    let done = 0;
    for (const [verb, first, prep] of [['pour', 'liquid', 'into'], ['fill', 'vessel', 'with'], ['empty', 'vessel', 'into']]) {
      const q = panel.locator('[data-pattern-question="' + verb + '"]');
      const hint = q.locator('[data-pattern-feedback][data-wrong]');
      await q.locator('[data-pattern-first]:not([data-pattern-first="' + first + '"])').press('Enter');
      await q.locator('[data-pattern-prep]:not([data-pattern-prep="' + prep + '"])').press('Enter');
      assert.ok(await hint.isVisible());
      const firstHint = await hint.innerText();
      await q.locator('[data-pattern-first="' + first + '"]').press('Enter');
      assert.notEqual(await hint.innerText(), firstHint);
      await q.locator('[data-pattern-prep="' + prep + '"]').press('Enter');
      assert.equal(await count.innerText(), String(++done));
      const answer = q.locator('[data-pattern-answer] button');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.locator('[lang=en]').textContent());
    }
  }
  assert.equal(await page.locator('[data-pattern-scene] span:visible').count(), 4);
  await page.locator('[data-pattern-panel]:visible [data-pattern-reset]').click();
  assert.equal(await page.locator('[data-pattern-count]:visible').innerText(), '0');
  assert.equal(await page.locator('[data-pattern-scene] span:visible').count(), 3);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u2', '4a-u3', '4b-u5'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]').first();
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('summary').click();
    const extra = article.locator('details [data-sp-say]');
    await extra.press('Enter');
    assert.equal(await page.evaluate(() => window.spoken), await extra.getAttribute('data-sp-say'));
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const target = page.locator(new URL(page.url()).hash);
    const original = target.locator('button.phrase[data-say="' + en + '"]');
    assert.ok(await original.isVisible());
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
    await open(page, url + '#patterns-bottle');
    assert.ok(await page.isVisible('#patterns-bottle'));
    await page.goto('about:blank');
    await open(page, url + '#pair-vessel');
    assert.ok(await page.isVisible('#pair-vessel'));
    await lab(page);
    await page.click('#word-spill + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await patterns(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-edge"]');
    assert.equal(await page.locator('#pair-edge .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=flow]');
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
    await quiz(page, ['a-little', 'halfway', 'downstream'], 'pair-amount', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-report] button', 7],
      ['[data-pattern-answer]', 12], ['[data-pattern-panel]', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '水量变化、三组听指令、四组实景补句、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
