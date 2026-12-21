/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-melt/', base).href;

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
  const button = key => root.locator('[data-action="' + key + '"]');
  const act = key => button(key).press('Enter');
  const mode = id => root.locator('[data-mode="' + id + '"]');
  const spoken = () => page.evaluate(() => window.spoken);
  const feedback = root.locator('[data-lab-feedback]');
  const script = root.locator('[data-lab-script] b');
  const review = root.locator('[data-lab-result]:visible');
  const zoom = root.locator('[data-lab-zoom]');
  const guesses = root.locator('[data-prediction]');
  async function state(dish, wet = false) {
    assert.equal(await root.locator('figure').getAttribute('data-dish'), dish);
    assert.equal(await root.locator('.melt-dew').isVisible(), wet);
    assert.equal(await root.locator('.melt-ice').isVisible(), dish === 'ice');
    assert.equal(await root.locator('.melt-liquid').isVisible(), ['water', 'brine'].includes(dish));
    assert.equal(await root.locator('.melt-crystals').isVisible(), dish === 'crystals');
    assert.equal(await zoom.isVisible(), dish === 'brine');
  }
  await state('ice');
  await act('dissolve');
  assert.match(await feedback.innerText(), /清水/);
  await state('ice');
  for (const [index, hint] of [[0, /猜对了/], [1, /再看一眼/]]) {
    await mode('free').press('Enter');
    await act('melt');
    await state('water');
    await act('dissolve');
    await state('brine');
    assert.equal(await root.locator('[data-prediction][aria-pressed="true"]').count(), 0);
    await zoom.locator('summary').press('Enter');
    assert.ok(await root.locator('.melt-ions').isVisible());
    await guesses.nth(index).press('Enter');
    await act('freeze');
    assert.match(await feedback.innerText(), /盐水也能结冰/);
    await state('brine');
    await act('evaporate');
    assert.match(await feedback.innerText(), hint);
    assert.ok(await root.locator('.melt-ions').isHidden());
    await state('crystals');
    await act('condense');
    await state('crystals', true);
    assert.equal(await review.getAttribute('data-lab-result'), 'salt-dew');
    assert.equal(await spoken(), 'Water vapor condensed into drops above the salt.');
  }
  for (const [id, steps, final] of [
    ['again', ['melt', 'freeze'], ['ice']],
    ['salt', ['melt', 'dissolve', 'evaporate', 'condense'], ['crystals', true]],
    ['drops', ['evaporate', 'condense'], ['dry', true]],
  ]) {
    await mode(id).press('Enter');
    await state(id === 'drops' ? 'water' : 'ice');
    for (const [index, action] of steps.entries()) {
      if (index) await root.locator('[data-lab-next]').press('Enter');
      assert.ok(await script.isHidden());
      const command = await spoken();
      assert.equal(command, await script.textContent());
      assert.equal(command, await button(action).getAttribute('data-command'));
      if (action === 'freeze') {
        await page.evaluate(() => { window.failure = 'not-supported'; });
        await root.locator('[data-lab-listen]').click();
        assert.ok(await script.isVisible());
        assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
        await page.evaluate(() => { window.failure = null; });
      }
      const before = await root.locator('[data-lab-label]').innerText();
      await act(action === 'freeze' ? 'dissolve' : 'freeze');
      assert.match(await feedback.innerText(), /再听一遍/);
      assert.equal(await root.locator('[data-lab-label]').innerText(), before);
      await root.locator('[data-lab-listen]').press('Enter');
      assert.equal(await spoken(), command);
      await act(action);
      assert.ok(await script.isVisible());
      assert.equal(await review.count(), 1);
      assert.equal(await review.locator('[lang=en]').first().textContent(), command);
      assert.equal(await spoken(), await review.locator('[lang=en]').last().textContent());
      for (const sentence of await review.locator('button').all()) {
        await sentence.press('Enter');
        assert.equal(await spoken(), await sentence.locator('[lang=en]').textContent());
      }
    }
    await state(...final);
    assert.ok(await mode(id).locator('span').isVisible());
  }
  assert.equal(await root.locator('[data-mode] span:visible').count(), 3);
  await root.locator('[data-lab-reset]').click();
  assert.equal(await root.locator('[data-mode] span:visible').count(), 0);
  await state('ice');
}

async function reports(page) {
  for (const id of ['icecream', 'lake', 'sugar', 'glass']) {
    await page.locator('[data-report-scene="' + id + '"]').press('Enter');
    const panel = page.locator('#reports-' + id);
    assert.ok(await panel.isVisible());
    const count = panel.locator('[data-report-count]');
    let done = 0;
    for (const tense of ['usual', 'now', 'past']) {
      const q = panel.locator('[data-report-question="' + tense + '"]');
      const hint = q.locator('[data-report-feedback][data-wrong]');
      const other = q.locator('[data-report-pick]:not([data-report-pick="' + tense + '"])');
      await other.first().press('Enter');
      assert.ok(await hint.isVisible());
      const firstHint = await hint.innerText();
      await other.last().press('Enter');
      assert.notEqual(await hint.innerText(), firstHint);
      await q.locator('[data-report-pick="' + tense + '"]').press('Enter');
      assert.equal(await count.innerText(), String(++done));
      const answer = q.locator('[data-report-answer] button');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.locator('[lang=en]').textContent());
    }
  }
  assert.equal(await page.locator('[data-report-scene] span:visible').count(), 4);
  await page.locator('[data-report-panel]:visible [data-report-reset]').click();
  assert.equal(await page.locator('[data-report-count]:visible').innerText(), '0');
  assert.equal(await page.locator('[data-report-scene] span:visible').count(), 3);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u3', '4a-u3', '4b-u5'].entries()) {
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
    await open(page, url + '#reports-lake');
    assert.ok(await page.isVisible('#reports-lake'));
    await page.goto('about:blank');
    await open(page, url + '#pair-salt');
    assert.ok(await page.isVisible('#pair-salt'));
    await lab(page);
    await page.click('#word-dissolve + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await reports(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-air"]');
    assert.equal(await page.locator('#pair-air .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=freeze]');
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
    await quiz(page, ['ice-cube', 'sweet-tea', 'cold-glass'], 'pair-air', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-lab-result] button', 14],
      ['[data-report-answer]', 12], ['[data-report-panel]', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '冰水互变、溶盐预测、蒸发与凝结、三组听指令、四组实景补句、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
