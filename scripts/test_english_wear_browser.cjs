/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-wear/', base).href;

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

async function stages(page) {
  const panel = page.locator('[data-wear-scene]:visible');
  for (const item of ['hat', 'glasses', 'scarf']) {
    assert.equal(await panel.getAttribute('data-wear-scene'), item);
    for (const word of ['put-on', 'wear', 'take-off']) {
      const step = panel.locator('[data-wear-step]:visible');
      assert.equal(await step.getAttribute('data-wear-step'), word);
      await step.locator('[data-wear-pick]:not([data-wear-pick=' + word + '])').first().click();
      assert.ok(await step.locator('[data-wear-hint]').innerText());
      await step.locator('[data-wear-pick=' + word + ']').press('Enter');
      assert.ok(await step.locator('[data-wear-answer]').isVisible());
      const en = await step.locator('[data-sp-say] [lang=en]').textContent();
      assert.equal(await page.evaluate(() => window.spoken), en);
      await step.locator('[data-wear-next]').click();
    }
  }
  assert.equal(await page.locator('[data-wear-moment][data-done]').count(), 9);
  await page.click('[data-wear-item=glasses]');
  await panel.locator('[data-wear-moment=wear]').click();
  await panel.locator('[data-wear-again]:visible').click();
  assert.equal(await panel.locator('[data-wear-pick]:visible').count(), 3);
  assert.equal(await panel.locator('[data-wrong]:visible').count(), 0);
  await page.click('[data-wear-item=hat]');
  await page.click('[data-wear-item=glasses]');
  assert.ok(await page.isVisible('#moment-glasses-2 [data-wear-try]'));
  assert.equal(await page.locator('[data-wear-moment][data-done]').count(), 8);
}

async function order(page) {
  for (const [id, verb, object, pronoun, particle] of [
    ['coat', 'Put', 'your coat', 'it', 'on'], ['gloves', 'Take', 'your gloves', 'them', 'off'],
    ['boots', 'Put', 'your boots', 'them', 'on'], ['hat', 'Take', 'your hat', 'it', 'off'],
  ]) {
    await page.click('[data-order-scene=' + id + ']');
    const panel = page.locator('[data-order-panel]:visible');
    const counter = panel.locator('[data-order-count]');
    const place = async (slot, expected) => {
      await panel.locator('[data-order-slot=' + slot + ']').press('Enter');
      assert.equal(await page.evaluate(() => window.spoken), expected);
    };
    assert.equal(await panel.getAttribute('data-order-panel'), id);
    await place('middle', [verb, object, particle].join(' ') + '.');
    await place('end', [verb, particle, object].join(' ') + '.');
    await panel.locator('[data-order-form=pronoun]').click();
    await page.evaluate(() => { window.spoken = null; });
    await place('end', null);
    assert.ok(await panel.locator('[data-order-feedback][data-wrong]').isVisible());
    assert.equal(await counter.innerText(), '2');
    await place('middle', [verb, pronoun, particle].join(' ') + '.');
    assert.equal(await counter.innerText(), '3');
    assert.equal(await panel.locator('[data-order-answer]:visible').count(), 3);
    await panel.locator('[data-order-reset]').click();
    assert.equal(await counter.innerText(), '0');
    assert.equal(await panel.locator('[data-order-answer]:visible').count(), 0);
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
    await open(page, url + '#stage-scarf');
    assert.ok(await page.isVisible('#stage-scarf'));
    await page.goto('about:blank');
    await open(page, url + '#order-boots');
    assert.ok(await page.isVisible('#order-boots'));
    await stages(page);
    await page.click('#stages .sp-photo:visible');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await order(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-past"]');
    assert.equal(await page.locator('#pair-past .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=take-off]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 10);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['coat', 'gloves', 'glasses'], 'pair-person');
    const lines = [];
    for (const line of await page.locator('#reading [data-sp-say]').all()) {
      await line.click();
      lines.push(await line.getAttribute('data-sp-say'));
      assert.equal(await page.evaluate(() => window.spoken), lines.at(-1));
    }
    assert.equal(lines.length, 4);
    await page.click('#reading .sp-more');
    await page.waitForURL(new URL('/books/primary-english-second/?unit=4b-u6&tab=texts', base).href);
    const story = page.locator('#english-dialogues .dialogue-card').filter({hasText: "I'm wearing it!"});
    const original = await story.locator('.bubble-en').allTextContents();
    assert.deepEqual([...original.slice(0, 2), ...original.slice(-2)], lines);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-wear-answer]', 9], ['[data-order-answer]', 12],
      ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '三个时刻、穿戴语序、词卡与对照、课文、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
