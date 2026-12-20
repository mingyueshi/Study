/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-grow/', base).href;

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

async function crop(page) {
  const next = page.locator('[data-crop-next]');
  const spoken = () => page.evaluate(() => window.spoken);
  const feedback = page.locator('[data-crop-feedback]');
  const tray = page.locator('.vine-tray [data-filled]');
  const counts = page.locator('[data-crop-count]:visible');
  const choose = word => page.locator('[data-crop-choice="' + word + '"]:visible').press('Enter');
  const fruit = n => page.locator('[data-tomato="' + n + '"]');
  assert.ok(await page.isHidden('[data-crop-tip]'));
  await choose('harvested');
  assert.match(await feedback.innerText(), /刚入土/);
  assert.ok(await next.isHidden());
  await choose('planted');
  assert.equal(await spoken(), 'We planted a tomato seedling.');
  await next.press('Enter');
  await choose('planted');
  assert.match(await feedback.innerText(), /过去式/);
  await choose('grew');
  assert.equal(await spoken(), 'The seedling grew taller.');
  await next.press('Enter');
  assert.ok(await page.isVisible('[data-tomato="1"]:focus'));
  assert.equal(await page.locator('[data-tomato] [href="#crop-ripe"]').count(), 3);
  await fruit(2).click();
  assert.match(await feedback.innerText(), /先留在枝上/);
  assert.equal(await tray.count(), 0);
  await fruit(1).press('Enter');
  assert.equal(await tray.count(), 1);
  for (const n of [3, 4]) {
    assert.ok(await page.isVisible('[data-tomato="' + n + '"]:focus'));
    await page.keyboard.press('Enter');
  }
  assert.deepEqual(await counts.allTextContents(), ['3']);
  assert.equal(await spoken(), 'We picked three tomatoes today.');
  await next.press('Enter');
  assert.equal(await page.locator('[data-tomato]:enabled [href="#crop-ripe"]').count(), 2);
  await fruit(5).click();
  assert.deepEqual(await counts.allTextContents(), ['3', '1']);
  await page.click('[data-crop-tab=first]');
  assert.equal(await tray.count(), 3);
  assert.equal(await page.locator('[data-tomato]:enabled').count(), 0);
  await page.click('[data-crop-tab=second]');
  assert.equal(await tray.count(), 4);
  assert.ok(await fruit(5).isDisabled());
  await fruit(2).press('Enter');
  assert.equal(await spoken(), 'We picked two more tomatoes.');
  assert.equal(await tray.count(), 5);
  await next.press('Enter');
  assert.deepEqual(await counts.allTextContents(), ['3', '2']);
  await choose('three');
  assert.ok(await page.isHidden('[data-crop-tip]'));
  assert.match(await feedback.innerText(), /in all/);
  await choose('five');
  assert.equal(await spoken(), 'We harvested five tomatoes in all.');
  assert.ok(await page.isVisible('[data-crop-tip]'));
  assert.equal(await page.locator('[data-crop-answer]:visible').count(), 5);
  await page.click('[data-crop-reset]');
  assert.ok(await page.isVisible('[data-crop-photo=plant]'));
  assert.equal(await page.locator('[data-crop-tab][data-done], [data-picked], [data-filled]').count(), 0);
  assert.ok(await page.isHidden('[data-crop-tip]'));
}

async function subjects(page) {
  const panel = page.locator('[data-subject-panel]:visible');
  const count = page.locator('[data-subject-count]');
  const scenes = {rice: ['grow', 'grows'], strawberries: ['pick', 'are picked'], potatoes: ['harvested', 'were harvested']};
  let done = 0;
  for (const [scene, words] of Object.entries(scenes)) {
    assert.equal(await panel.getAttribute('data-subject-panel'), scene);
    for (const [index, word] of words.entries()) {
      const row = panel.locator('[data-subject-row]').nth(index);
      await page.evaluate(() => { window.spoken = null; });
      await row.locator('[data-subject-pick]:not([data-hint=""])').click();
      assert.ok(await row.locator('[data-wrong]').isVisible());
      assert.ok(await row.locator('[data-subject-feedback]').innerText());
      assert.equal(await page.evaluate(() => window.spoken), null);
      await row.locator('[data-subject-pick="' + word + '"]').press('Enter');
      const answer = row.locator('[data-subject-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (!index) {
        await page.locator('[data-subject-next]').press('Enter');
        assert.ok(await panel.locator('[data-subject-row=crop] button:focus').isVisible());
      }
    }
    assert.ok(await panel.locator('[data-subject-compare]').isVisible());
    if (done < 6) await page.click('[data-subject-next]');
  }
  assert.ok(await page.isVisible('[data-subject-tip]'));
  assert.ok(await page.isHidden('[data-subject-next]'));
  await page.click('[data-subject-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-subject-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4b-u4', '4b-u4', '4b-u4', '4b-u6'].entries()) {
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
    await open(page, url + '#subjects-strawberries');
    assert.ok(await page.isVisible('#subjects-strawberries'));
    await page.goto('about:blank');
    await open(page, url + '#pair-fruit');
    assert.ok(await page.isVisible('#pair-fruit'));
    await crop(page);
    await page.click('#crop .sp-photo:visible');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await subjects(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-change"]');
    assert.equal(await page.locator('#pair-change .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=harvest]');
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
    await quiz(page, ['seeds', 'seedling', 'basket'], 'pair-subject');
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-crop-answer]', 5],
      ['[data-subject-answer]', 6], ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '两轮采摘和收成、三张图六句换主语、词卡与对照、四篇课文、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
