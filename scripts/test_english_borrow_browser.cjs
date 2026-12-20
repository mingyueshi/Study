/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-borrow/', base).href;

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

async function exchange(page) {
  for (const id of ['ruler', 'umbrella', 'pencil']) {
    await page.click('[data-loan-item=' + id + ']');
    const panel = page.locator('[data-exchange]:visible');
    assert.equal(await panel.getAttribute('data-exchange'), id);
    for (const mode of ['requests', 'reports']) {
      const step = panel.locator('[data-loan-step]:visible');
      assert.equal(await step.getAttribute('data-loan-step'), mode);
      for (const line of await step.locator('[data-loan-line]').all()) {
        const word = await line.getAttribute('data-loan-line');
        await line.locator('[data-loan-pick]:not([data-loan-pick=' + word + '])').click();
        assert.ok(await line.locator('[data-loan-hint]').isVisible());
        await line.locator('[data-loan-pick=' + word + ']').press('Enter');
        assert.ok(await line.locator('[data-loan-try]').isHidden());
        assert.equal(await page.evaluate(() => window.spoken), await line.locator('[lang=en]').last().textContent());
      }
      assert.ok(await step.locator('[data-loan-tip]').isVisible());
      if (mode === 'requests') await panel.locator('[data-loan-next]').click();
    }
    await panel.locator('[data-loan-reset]').click();
    assert.equal(await panel.locator('[data-loan-try]:visible').count(), 2);
    await panel.locator('[data-loan-mode=requests]').click();
    assert.equal(await panel.locator('[data-loan-answer]:visible').count(), 2);
  }
}

async function timeline(page) {
  for (const [scene, n, answer] of [['book', 3, 'early'], ['camera', 2, 'due'], ['bike', 4, 'late']]) {
    await page.click('[data-time-scene=' + scene + ']');
    const panel = page.locator('[data-time-panel]:visible');
    assert.equal(await panel.getAttribute('data-time-panel'), scene);
    await panel.locator('[data-time-day="1"]').click();
    assert.ok(await panel.locator('[data-time-feedback]').innerText());
    await panel.locator('[data-time-day="' + n + '"]').click();
    await panel.locator('[data-time-judge]:not([data-time-judge=' + answer + '])').first().click();
    assert.match(await panel.locator('[data-time-feedback]').innerText(), /最晚/);
    await panel.locator('[data-time-judge=' + answer + ']').click();
    assert.ok(await panel.locator('[data-time-result]').isVisible());
    await panel.locator('[data-time-next]').click();
    await panel.locator('[data-time-day="' + (n + 1) + '"]').click();
    assert.ok(await panel.locator('[data-time-check]').isVisible());
    await panel.locator('[data-time-reset]').click();
    assert.ok(await panel.locator('[data-time-check]').isHidden());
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
    await open(page, url + '#report-umbrella');
    assert.ok(await page.isVisible('#report-umbrella'));
    await page.goto('about:blank');
    await open(page, url + '#timeline-camera');
    assert.ok(await page.isVisible('#timeline-camera'));
    await exchange(page);
    await page.click('#exchange .sp-photo:visible');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await timeline(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-back"]');
    assert.equal(await page.locator('#pair-back .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=return]');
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
    await quiz(page, ['ruler', 'camera', 'race'], 'pair-past');
    await page.click('#reading .sp-more');
    assert.match(await page.innerText('#english-dialogues'), /I keep running for five months/);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-loan-answer]', 12], ['[data-time-panel]', 3],
      ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '借用换位、借期、词卡与对照、课文、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
