/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-learn/', base).href;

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

async function keys(page) {
  const panel = page.locator('[data-key-step]:visible');
  const spoken = () => page.evaluate(() => window.spoken);
  const line = panel.locator('[data-key-line]');
  const next = panel.locator('[data-key-next]');
  const feedback = panel.locator('[data-key-feedback]');
  assert.ok(await line.isHidden());
  await panel.locator('.key-now button').press('Enter');
  assert.equal(await spoken(), "I'm studying the pattern of the black keys.");
  await page.click('[data-group=one]');
  assert.match(await feedback.innerText(), /空隙/);
  assert.ok(await line.isHidden());
  await page.click('[data-group=two]');
  assert.equal(await spoken(), 'I studied the pattern of the black keys.');
  await next.press('Enter');
  assert.equal(await spoken(), 'My teacher taught me how to find C.');
  assert.equal(await panel.locator('.piano-white').allTextContents().then(names => names.join('')), 'CDEFGAB');
  assert.equal(await panel.locator('.piano-black').count(), 5);
  const keyColors = theme => panel.evaluate((demo, theme) => {
    window.StudyReading.setPreferences({theme, size: 'medium'});
    return ['.piano-white:not([data-hit])', '.piano-black'].map(selector => {
      const style = getComputedStyle(demo.querySelector(selector));
      return [style.backgroundImage, style.backgroundColor];
    });
  }, theme);
  const normal = await keyColors('light');
  assert.notDeepEqual(normal[0], normal[1]);
  for (const theme of ['dark', 'warm', 'light']) assert.deepEqual(await keyColors(theme), normal, theme);

  await next.click();
  await panel.locator('.piano-black').first().click();
  assert.match(await feedback.innerText(), /白键/);
  const notes = panel.locator('[data-note]');
  await notes.first().click();
  assert.match(await feedback.innerText(), /这是 F/);
  await notes.nth(4).press('Enter');
  assert.equal(await spoken(), 'I practiced finding C.');
  await next.click();
  assert.equal(await notes.count(), 11);
  assert.ok(await line.isHidden());
  await notes.nth(8).click();
  await notes.nth(8).click();
  assert.ok(await line.isHidden());
  assert.match(await feedback.innerText(), /另一组/);
  await page.click('[data-key-tab=teach]');
  await page.click('[data-key-tab=learn]');
  assert.equal(await panel.locator('[data-hit]').count(), 1);
  await notes.nth(1).press('Enter');
  assert.equal(await spoken(), 'I learned how to find C.');
  assert.equal(await panel.locator('[data-hit]').count(), 2);
  assert.equal(await page.locator('[data-key-tab][data-done]').count(), 4);
  await panel.locator('[data-key-reset]').click();
  assert.ok(await page.isVisible('#keys-study [data-group=one]'));
  assert.equal(await page.locator('[data-key-tab][data-done], [data-note][data-hit], [data-miss]').count(), 0);
}

async function skills(page) {
  const panel = page.locator('[data-skill-panel]:visible');
  for (const id of ['swim', 'bike', 'guitar']) {
    await page.click('[data-skill-scene=' + id + ']');
    assert.equal(await panel.getAttribute('data-skill-panel'), id);
    assert.ok(await panel.locator('[data-skill-spelling]').isHidden());
    for (const [role, correct, wrong] of [['learn', 'to', 'me'], ['teach', 'me', 'ing'], ['practice', 'ing', 'me']]) {
      const row = panel.locator('[data-skill-row=' + role + ']');
      await page.evaluate(() => { window.spoken = null; });
      await row.locator('[data-skill-pick=' + wrong + ']').click();
      assert.ok(await row.locator('[data-skill-hint][data-wrong]').isVisible());
      assert.equal(await page.evaluate(() => window.spoken), null);
      await row.locator('[data-skill-pick=' + correct + ']').press('Enter');
      const answer = row.locator('[data-skill-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
    }
    assert.ok(await panel.locator('[data-skill-spelling]').isVisible());
    assert.equal(await panel.locator('[data-skill-count]').innerText(), '3');
  }
  await page.click('[data-skill-scene=swim]');
  assert.equal(await panel.locator('[data-skill-answer]:visible').count(), 3);
  await panel.locator('[data-skill-reset]').click();
  assert.equal(await panel.locator('[data-skill-count]').innerText(), '0');
  assert.equal(await panel.locator('[data-skill-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u1', '4b-u3', '4b-u5'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const original = page.locator(new URL(page.url()).hash + ' .bubble-en').filter({hasText: en});
    assert.equal(await original.textContent(), en);
  }
  await open(page, url + '#reading');
  await page.click('.learn-spelling .sp-more');
  await page.waitForURL(target => target.searchParams.get('unit') === '4b-u2' && target.hash.startsWith('#w-'));
  assert.equal(await page.locator(new URL(page.url()).hash + ' .word-select').textContent(), 'practise');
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
    await open(page, url + '#skills-bike');
    assert.ok(await page.isVisible('#skills-bike'));
    await page.goto('about:blank');
    await open(page, url + '#keys-practice');
    assert.ok(await page.isVisible('#keys-practice'));
    await page.click('[data-key-tab=study]');
    await keys(page);
    await page.click('#keys .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await skills(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-result"]');
    assert.equal(await page.locator('#pair-result .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=practice]');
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
    await quiz(page, ['juggle', 'map', 'piano'], 'pair-subject');
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['#keys .sp-sentence', 5], ['#keys [data-note] noscript', 3],
      ['[data-skill-answer]', 9], ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '认琴键、三种本领、词卡与对照、三篇课文与英式词卡、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
