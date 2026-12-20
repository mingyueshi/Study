/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-senses/', base).href;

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

async function observe(page) {
  const panel = page.locator('[data-sense-record]:visible');
  for (const [id, words] of [
    ['apple', ['look', 'feel', 'smell', 'sound', 'taste']],
    ['bread', ['look', 'smell', 'sound', 'feel', 'taste']],
  ]) {
    assert.equal(await panel.getAttribute('data-sense-record'), id);
    for (const word of words) {
      const clue = panel.locator('[data-sense-clue]:visible');
      assert.equal(await clue.getAttribute('data-sense-clue'), word);
      await page.evaluate(() => { window.spoken = null; });
      await clue.locator('[data-sense-pick]:not([data-sense-pick=' + word + '])').first().click();
      assert.ok(await clue.locator('[data-sense-hint]').innerText());
      assert.equal(await page.evaluate(() => window.spoken), null);
      await clue.locator('[data-sense-pick=' + word + ']').press('Enter');
      assert.ok(await clue.locator('[data-sense-answer]').isVisible());
      const en = await clue.locator('[data-sp-say] [lang=en]').textContent();
      assert.equal(await page.evaluate(() => window.spoken), en);
      await clue.locator('[data-sense-next]').click();
    }
  }
  assert.equal(await page.locator('[data-sense-step][data-done]').count(), 10);
  await panel.locator('[data-sense-step]').nth(1).click();
  await panel.locator('[data-sense-again]:visible').click();
  await page.click('[data-sense-item=bread]');
  await page.click('[data-sense-item=apple]');
  assert.equal(await panel.locator('[data-sense-pick]:visible').count(), 5);
  assert.equal(await panel.locator('[data-wrong]:visible').count(), 0);
  assert.equal(await page.locator('[data-sense-step][data-done]').count(), 9);
}

async function like(page) {
  const panel = page.locator('[data-like-panel]:visible');
  for (const id of ['cloud', 'bell', 'rose', 'soup', 'scarf']) {
    await page.click('[data-like-scene=' + id + ']');
    assert.equal(await panel.getAttribute('data-like-panel'), id);
    for (const [kind, correct, wrong] of [['adj', 'direct', 'like'], ['noun', 'like', 'direct']]) {
      const row = panel.locator('[data-like-row=' + kind + ']');
      await row.locator('[data-like-pick=' + wrong + ']').click();
      assert.ok(await row.locator('[data-like-hint][data-wrong]').isVisible());
      await row.locator('[data-like-pick=' + correct + ']').press('Enter');
      const answer = row.locator('[data-like-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal((await answer.textContent()).includes(' like '), kind === 'noun');
    }
    assert.equal(await panel.locator('[data-like-count]').innerText(), '2');
  }
  await page.click('[data-like-scene=bell]');
  assert.equal(await panel.locator('[data-like-answer]:visible').count(), 2);
  await panel.locator('[data-like-reset]').click();
  assert.equal(await panel.locator('[data-like-count]').innerText(), '0');
  assert.equal(await panel.locator('[data-like-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u3', '4b-u2'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const original = page.locator('#english-dialogues .bubble-en').filter({hasText: en});
    assert.equal(await original.textContent(), en);
  }
  await open(page, url + '#extensions');
  await page.click('.senses-lab');
  await page.waitForURL(new URL('/science/lab/#lesson-su4-5', base).href);
  await page.waitForSelector('#lesson-su4-5 .sci-listen');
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
    await open(page, url + '#observe-bread');
    assert.ok(await page.isVisible('#observe-bread'));
    await page.goto('about:blank');
    await open(page, url + '#like-soup');
    assert.ok(await page.isVisible('#like-soup'));
    await observe(page);
    await page.click('#observe .sp-photo:visible');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await like(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-sample"]');
    assert.equal(await page.locator('#pair-sample .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=smell]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 12);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['window', 'cloud', 'piano'], 'pair-touch', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-sense-answer]', 10], ['[data-like-answer]', 10],
      ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '五感观察、like 句型、词卡与对照、两篇课文、声音实验、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
