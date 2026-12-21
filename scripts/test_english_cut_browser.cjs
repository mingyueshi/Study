/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-cut/', base).href;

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

async function board(page) {
  const root = page.locator('#board');
  const button = key => root.locator('[data-action="' + key + '"]');
  const act = key => button(key).press('Enter');
  const mode = id => root.locator('[data-mode="' + id + '"]');
  const spoken = () => page.evaluate(() => window.spoken);
  const feedback = root.locator('[data-board-feedback]');
  const script = root.locator('[data-board-script] b');
  const review = root.locator('[data-board-result]:visible');
  const skin = root.locator('[data-board-skin]');
  const shape = {cut: 'halves', slice: 'rounds', chop: 'chunks', dice: 'cubes', peel: 'whole'};

  async function state(view, peeled) {
    assert.equal(await root.locator('figure').getAttribute('data-shape'), view);
    assert.equal(await root.locator('figure').evaluate(el => el.hasAttribute('data-peeled')), peeled);
    assert.equal(await root.locator('[data-view]:visible').getAttribute('data-view'), view);
    assert.equal(await root.locator('.cut-peelings').isVisible(), view === 'whole' && peeled);
    assert.ok((await root.locator('[data-board-label]').innerText()).startsWith(peeled ? '去皮' : '带皮'));
  }
  await state('whole', false);
  for (const [key, view] of Object.entries(shape)) {
    await act(key);
    await state(view, key === 'peel');
    assert.equal(await review.getAttribute('data-board-result'), key);
    assert.equal(await spoken(), await review.locator('[lang=en]').last().textContent());
    if (key !== 'peel') {
      await skin.press('Enter');
      await state(view, true);
      await skin.press('Enter');
      await state(view, false);
    }
  }
  await act('slice');
  await state('rounds', true);
  for (const [id, steps] of [
    ['predict', ['dice', 'slice', 'peel', 'cut', 'chop']],
    ['sandwich', ['peel', 'slice']],
    ['salad', ['cut', 'dice']],
    ['soup', ['peel', 'cut', 'chop']],
  ]) {
    await mode(id).press('Enter');
    await state('whole', false);
    const predict = id === 'predict';
    let peeled = false;
    for (const [index, action] of steps.entries()) {
      if (index) await root.locator('[data-board-next]').press('Enter');
      if (predict) {
        peeled = false;
        await state('whole', false);
      }
      assert.ok(await script.isHidden());
      assert.equal(await root.locator('[data-board-english]').isVisible(), predict);
      assert.equal(await root.locator('.board-guide [lang=en]:visible').count(), predict ? 1 : 0);
      const command = await button(action).getAttribute('data-command');
      if (predict) assert.equal(await root.locator('[data-board-english]').innerText(), command);
      else assert.equal(await spoken(), command);
      if (id === 'salad' && !index) {
        await page.evaluate(() => { window.failure = 'not-supported'; });
        await root.locator('[data-board-listen]').click();
        assert.ok(await script.isVisible());
        assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
        await page.evaluate(() => { window.failure = null; });
      }
      const before = await root.locator('[data-board-label]').innerText();
      await act(action === 'cut' ? 'dice' : 'cut');
      assert.equal(await feedback.innerText(), await button(action).getAttribute('data-clue'));
      assert.equal(await root.locator('[data-board-label]').innerText(), before);
      assert.equal(await review.count(), 0);
      await root.locator('[data-board-listen]').press('Enter');
      assert.equal(await spoken(), command);
      await act(action);
      if (action === 'peel') peeled = true;
      await state(shape[action], peeled);
      assert.ok(await skin.isHidden());
      if (!predict) assert.ok(await script.isVisible());
      assert.equal(await root.locator('.board-guide [lang=en]:visible').count(), 1);
      assert.equal(await review.getAttribute('data-board-result'), action);
      assert.equal(await review.locator('[lang=en]').first().textContent(), command);
      assert.equal(await spoken(), await review.locator('[lang=en]').last().textContent());
      for (const sentence of await review.locator('button').all()) {
        await sentence.press('Enter');
        assert.equal(await spoken(), await sentence.locator('[lang=en]').textContent());
      }
    }
    assert.ok(await mode(id).locator('span').isVisible());
  }
  assert.equal(await root.locator('[data-mode] span:visible').count(), 4);
  await root.locator('[data-board-reset]').click();
  assert.equal(await root.locator('[data-mode] span:visible').count(), 0);
  await state('whole', false);
}

async function portions(page) {
  for (const id of ['bread', 'cake', 'pizza', 'half']) {
    await page.locator('[data-portion-scene="' + id + '"]').press('Enter');
    const panel = page.locator('#portions-' + id);
    assert.ok(await panel.isVisible());
    const count = panel.locator('[data-portion-count]');
    let done = 0;
    for (const role of ['action', 'one', 'two']) {
      const q = panel.locator('[data-portion-question="' + role + '"]');
      const hint = q.locator('[data-portion-feedback][data-wrong]');
      const other = q.locator('[data-portion-pick]:not([data-portion-pick="' + role + '"])');
      await other.first().press('Enter');
      assert.ok(await hint.isVisible());
      const firstHint = await hint.innerText();
      await other.last().press('Enter');
      assert.notEqual(await hint.innerText(), firstHint);
      await q.locator('[data-portion-pick="' + role + '"]').press('Enter');
      assert.equal(await count.innerText(), String(++done));
      const answer = q.locator('[data-portion-answer] button');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.locator('[lang=en]').textContent());
    }
  }
  assert.equal(await page.locator('[data-portion-scene] span:visible').count(), 4);
  await page.locator('[data-portion-panel]:visible [data-portion-reset]').click();
  assert.equal(await page.locator('[data-portion-count]:visible').innerText(), '0');
  assert.equal(await page.locator('[data-portion-scene] span:visible').count(), 3);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u2', '4a-u2', '4b-u1'].entries()) {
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
    await open(page, url + '#portions-cake');
    assert.ok(await page.isVisible('#portions-cake'));
    await page.goto('about:blank');
    await open(page, url + '#pair-prep');
    assert.ok(await page.isVisible('#pair-prep'));
    await board(page);
    await page.click('#word-chop + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await portions(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-shape"]');
    assert.equal(await page.locator('#pair-shape .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=peel]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 15);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    const references = await page.locator('.sp [aria-labelledby], .sp [aria-controls]').evaluateAll(els =>
      els.flatMap(el => (el.getAttribute('aria-labelledby') || el.getAttribute('aria-controls')).split(' ')));
    for (const ref of references) assert.ok(ids.includes(ref), ref);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['lunch', 'cool-rounds', 'two-halves'], 'pair-shape', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    assert.ok(await plain.locator('#board .board-modes').isHidden());
    assert.ok(await plain.locator('#board .board-controls').isHidden());
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-board-result] button', 10],
      ['[data-portion-answer]', 12], ['[data-portion-panel]', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '虚拟砧板、切法与外皮、看英文猜结果、三组听指令、四组实景分食物、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
