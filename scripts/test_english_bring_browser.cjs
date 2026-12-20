/* 带来带去专题只读回归。没有扬声器时也可以验证送去朗读的英文和失败处理。 */
'use strict';

const assert = require('node:assert/strict');
const {quiz} = require('./verb_quiz_browser.cjs');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-bring/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function open(page, hash = '#trips') {
  assert.equal((await page.goto(url + hash)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      window.spokenLang = opts.lang;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function overview(page) {
  const table = page.locator('#overview table');
  assert.equal(await table.locator('tbody tr').count(), 4);
  const buttons = table.locator('[data-sp-say]');
  assert.equal(await buttons.count(), 12);
  for (const button of await buttons.all()) {
    await button.press('Enter');
    assert.deepEqual(await page.evaluate(() => [window.spoken, window.spokenLang]),
      [await button.getAttribute('data-sp-say'), 'en-US']);
  }
  await page.evaluate(() => { window.failure = 'not-supported'; });
  await buttons.first().tap();
  assert.match(await page.innerText('#overview [data-sp-audio]'), /暂时无法点读/);
  await page.evaluate(() => { window.failure = null; });
  await buttons.first().tap();
  assert.equal(await page.innerText('#overview [data-sp-audio]'), '');
}

async function trips(page) {
  for (const [trip, from, to] of [['book', 'classroom', 'library'], ['cake', 'kitchen', 'party']]) {
    await page.locator('[data-trip-select=' + trip + ']').tap();
    const panel = page.locator('[data-trip=' + trip + ']');
    const task = panel.locator('[data-trip-task]:visible');
    for (const [place, right, wrong] of [[from, 'take', 'bring'], [to, 'bring', 'take']]) {
      assert.equal(await task.getAttribute('data-trip-task'), place);
      assert.equal(await panel.locator('[data-trip-side][aria-pressed=true]').getAttribute('data-trip-side'), place);
      assert.deepEqual(await panel.locator('[data-photo]').evaluateAll(photos => photos.map(f => f.dataset.photo)), [from, to]);
      await task.locator('[data-trip-pick=' + wrong + ']').tap();
      assert.ok(await task.locator('[data-trip-hint]').isVisible());
      await task.locator('[data-trip-pick=' + right + ']').press('Enter');
      const sentence = task.locator('[data-trip-answer] .sp-sentence');
      assert.equal(await page.evaluate(() => window.spoken), await sentence.getAttribute('data-sp-say'));
      assert.equal(await sentence.locator('strong').textContent(), right);
      await task.locator('[data-trip-change]').click();
    }
    await task.locator('[data-trip-again]').click();
    assert.ok(await task.locator('[data-trip-hint]').isHidden());
    await panel.locator('[data-trip-side=' + to + ']').tap();
    assert.equal(await task.getAttribute('data-trip-task'), to);
    assert.ok(await task.locator('[data-trip-answer]').isVisible());
  }
}

async function route(page) {
  for (const scene of ['dog', 'water', 'books']) {
    await page.locator('[data-route-scene=' + scene + ']').tap();
    const panel = page.locator('[data-route-panel=' + scene + ']');
    for (const [step, right, wrong] of [['0', 'fetch', 'carry'], ['1', 'carry', 'fetch']]) {
      assert.equal(await panel.getAttribute('data-step'), step);
      await panel.locator('[data-route-pick=' + wrong + ']').tap();
      assert.ok(await panel.locator('[data-route-feedback]').innerText());
      await panel.locator('[data-route-pick=' + right + ']').press('Enter');
    }
    assert.equal(await panel.getAttribute('data-step'), '2');
    const examples = panel.locator('[data-route-summary] .sp-sentence');
    assert.equal(await examples.count(), 2);
    for (const button of await examples.all()) {
      await button.click();
      assert.equal(await page.evaluate(() => window.spoken), await button.getAttribute('data-sp-say'));
    }
    await panel.locator('[data-route-replay]').click();
    assert.equal(await panel.getAttribute('data-step'), '0');
  }
}

async function lessons(page) {
  const pair = page.locator('.sp-pair:visible');
  assert.equal(await pair.getAttribute('id'), 'pair-past');
  assert.equal(await pair.locator('img').count(), 1);
  await pair.locator('[data-sp-expand]').click();
  assert.ok(await page.isVisible('dialog[open] img'));
  await page.keyboard.press('Escape');
  assert.ok(await page.isHidden('dialog'));
  await page.click('[data-sp-all-pairs]');
  assert.equal(await pair.count(), 6);
  await page.click('[data-sp-pairs] a[href="#pair-meeting"]');
  assert.equal(await pair.locator('img').count(), 2);
  await pair.locator('summary').click();
  await pair.locator('.sp-credit').first().click();
  assert.ok(await page.isVisible('#credit-party'));
  for (const card of await page.locator('.sp-card').all()) {
    await card.locator('summary').click();
    const forms = card.locator('.sp-forms button');
    assert.equal(await forms.count(), 4);
    for (const button of await forms.all()) {
      await button.click();
      assert.equal(await page.evaluate(() => window.spoken), await button.locator('b').textContent());
    }
    await card.locator('summary').click();
  }
  await page.click('[data-sp-filter=carry]');
  await page.click('[data-sp-cover]');
  assert.equal(await page.locator('.sp-chips i:visible').count(), 0);
  await page.locator('[data-sp-chip=carry] button').first().click();
  assert.equal(await page.locator('.sp-chips i:visible').count(), 1);
  await page.click('[data-sp-filter=all]');
  await page.click('[data-sp-cover]');
  assert.equal(await page.locator('.sp-chips i:visible').count(), 16);
  await page.locator('[data-snow-pick=takes]').tap();
  assert.ok(await page.isVisible('[data-snow-hint]'));
  await page.locator('[data-snow-pick=brings]').press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), 'Liu Fei brings the snow to us!');
  await page.click('[data-snow-retry]');
  assert.ok(await page.isHidden('[data-snow-answer]'));
  assert.equal(await page.evaluate(async () => {
    const images = [...document.querySelectorAll('.sp img')];
    await Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }));
    return new Set(images.map(img => img.src)).size;
  }), 12);
  const ids = await page.locator('[id]').evaluateAll(els => els.map(e => e.id));
  assert.equal(new Set(ids).size, ids.length);
  for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(e => e.hash))) {
    assert.ok(ids.includes(hash.slice(1)), hash);
  }
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({hasTouch: true, reducedMotion: 'reduce', viewport: {width: 1366, height: 950}});
    const errors = [];
    page.setDefaultTimeout(10000);
    page.setDefaultNavigationTimeout(30000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
    await open(page, '#route-water');
    assert.ok(await page.isVisible('#route-water'));
    await page.goto(url + '#route-books');
    await page.waitForSelector('#route-books:visible');
    await page.goto('about:blank');
    await open(page, '#pair-past');
    await lessons(page);
    await trips(page);
    await page.setViewportSize({width: 320, height: 646});
    await page.goto('about:blank');
    await open(page, '#quiz');
    await page.waitForFunction(() => {
      const img = document.querySelector('.snow-lines li:last-child img');
      return img.complete && img.naturalWidth > 0;
    });
    const top = (await page.locator('#quiz').boundingBox()).y;
    assert.ok(top >= 0 && top < 100, '课文图片加载后，练习标题位置为 ' + top);
    await page.goto('about:blank');
    await page.setViewportSize({width: 390, height: 844});
    await open(page, '#overview');
    await overview(page);
    await trips(page);
    await route(page);
    await quiz(page, ['here', 'schoolbag', 'party'], 'pair-past');
    for (const width of [320, 390, 768, 900, 1080, 1440]) {
      await page.setViewportSize({width, height: 900});
      for (const theme of ['light', 'dark', 'warm']) {
        await page.evaluate(theme => window.StudyReading.setPreferences({theme, size: theme === 'dark' ? 'large' : 'medium'}), theme);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + ' ' + theme);
        assert.ok(await page.locator('#overview, #overview tbody *').evaluateAll(elements =>
          elements.every(el => !el.clientWidth || el.scrollWidth <= el.clientWidth + 1)),
        '四词速查超出宽度 ' + width + ' ' + theme);
      }
    }
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 320, height: 740}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-trip-answer]', 4], ['[data-route-summary]', 3],
      ['.sp-pair', 6], ['#quiz noscript li', 24], ['[data-snow-answer]', 1]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.ok(await plain.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const lines = await page.locator('.snow-lines .sp-sentence [lang=en]').allTextContents();
    await page.locator('#reading .sp-more').click();
    const story = page.locator('#english-dialogues .dialogue-card').filter({hasText: '三亚的「雪天」'});
    const text = await story.innerText();
    assert.equal(lines.length, 3);
    for (const line of lines) assert.ok(text.includes(line), line);
    assert.deepEqual(errors, []);
    console.log(engine + ' 四词速查、两条送物路线、词形、搭配、对照、三组取物任务、课文、24 题和错题、窄屏及无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
