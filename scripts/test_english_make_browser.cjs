/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-make/', base).href;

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

async function garden(page) {
  const step = page.locator('[data-garden-step]:visible');
  const spoken = () => page.evaluate(() => window.spoken);
  const next = page.locator('[data-garden-next]');
  const plots = page.locator('[data-plot]');
  const feedback = step.locator('[data-garden-feedback]');
  await step.locator('[data-garden-start] [data-sp-say]').press('Enter');
  assert.equal(await spoken(), "Let's do the math.");
  await page.click('[data-garden-guess="7"]');
  assert.match(await feedback.innerText(), /3 个 4/);
  assert.ok(await next.isHidden());
  await page.locator('[data-garden-guess="12"]').press('Enter');
  assert.equal(await spoken(), 'We did the math.');
  await next.press('Enter');
  const pattern = () => plots.evaluateAll(items => items.map(p => p.querySelector('use').getAttribute('href')).join());
  const layouts = new Set();
  for (const id of ['rows', 'columns', 'alternate']) {
    await page.click('[data-garden-plan=' + id + ']');
    assert.equal(await plots.count(), 12);
    layouts.add(await pattern());
  }
  assert.equal(layouts.size, 3);
  const plan = await pattern();
  await page.click('[data-garden-choose]');
  assert.equal(await spoken(), 'We made a plan for our garden.');
  await next.press('Enter');
  for (const remaining of [2, 1, 0]) {
    assert.ok(await page.isVisible('[data-fence]:focus'));
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('[data-fence]:enabled').count(), remaining);
  }
  assert.equal(await spoken(), 'We built a wooden fence.');
  const palette = theme => page.evaluate(theme => {
    window.StudyReading.setPreferences({theme, size: 'medium'});
    return ['.garden-bed', '.garden-plots', '#garden-rail rect', '#garden-flower-0 path'].map(selector => {
      const style = getComputedStyle(document.querySelector(selector));
      return [style.backgroundImage, style.backgroundColor, style.fill];
    });
  }, theme);
  const normal = await palette('light');
  for (const theme of ['dark', 'warm', 'light']) assert.deepEqual(await palette(theme), normal, theme);
  await next.click();
  await page.click('[data-garden-save]');
  assert.match(await feedback.innerText(), /原方案/);
  await plots.first().press('Enter');
  assert.notEqual(await pattern(), plan);
  await page.click('[data-garden-undo]');
  assert.equal(await pattern(), plan);
  await plots.last().click();
  await page.click('[data-garden-save]');
  assert.equal(await spoken(), 'We created our own pattern.');
  assert.equal(await page.locator('[data-garden-answer]:visible').count(), 4);
  assert.equal(await page.locator('[data-garden-mark][data-done]').count(), 4);
  assert.equal(await page.locator('[data-plot]:enabled').count(), 0);
  await page.click('[data-garden-edit]');
  await page.click('[data-garden-undo]');
  assert.equal(await pattern(), plan);
  await page.click('[data-garden-reset]');
  assert.ok(await page.isVisible('[data-garden-photo]'));
  assert.equal(await page.locator('[data-fence][aria-pressed="true"], [data-garden-mark][data-done]').count(), 0);
}

async function tasks(page) {
  const panel = page.locator('[data-task-panel]:visible');
  const count = page.locator('[data-task-count]');
  const scenes = {homework: ['do'], bed: ['make'], dishes: ['do'], cake: ['make'], puzzle: ['do', 'make'], ship: ['make']};
  let done = 0;
  for (const [scene, words] of Object.entries(scenes)) {
    assert.equal(await panel.getAttribute('data-task-panel'), scene);
    for (const [index, word] of words.entries()) {
      const row = panel.locator('[data-task-row]').nth(index);
      await page.evaluate(() => { window.spoken = null; });
      await row.locator('[data-task-pick=' + (word === 'do' ? 'make' : 'do') + ']').click();
      assert.ok(await row.locator('[data-task-hint][data-wrong]').isVisible());
      assert.equal(await page.evaluate(() => window.spoken), null);
      await row.locator('[data-task-pick=' + word + ']').press('Enter');
      const answer = row.locator('[data-task-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal(await count.innerText(), String(++done));
    }
    if (done < 7) await page.click('[data-task-next]');
  }
  await page.click('[data-task-scene=puzzle]');
  assert.equal(await panel.locator('[data-task-answer]:visible').count(), 2);
  assert.ok(await page.isHidden('[data-task-next]'));
  await page.click('[data-task-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-task-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4b-u4', '4a-u2', '4b-u2', '4b-u1'].entries()) {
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
    await open(page, url + '#tasks-puzzle');
    assert.ok(await page.isVisible('#tasks-puzzle'));
    await page.goto('about:blank');
    await open(page, url + '#pair-model');
    assert.ok(await page.isVisible('#pair-model'));
    await garden(page);
    await page.click('#garden .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await tasks(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-puzzle"]');
    assert.equal(await page.locator('#pair-puzzle .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=create]');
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
    await quiz(page, ['laundry', 'blocks', 'puzzle'], 'pair-model');
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-garden-answer]', 4],
      ['[data-task-answer]', 7], ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '设计花园、六张图七句搭配、词卡与对照、四篇课文、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
