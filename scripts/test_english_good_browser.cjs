/* 只读桌面回归。按页面实际词块拼句，用受控回调检查传给点读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-good/', base).href;

async function open(page, hash = '') {
  assert.equal((await page.goto(url + hash)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function speak(page, button) {
  await page.evaluate(() => { window.spoken = null; });
  const line = await button.getAttribute('data-sp-say');
  await button.press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), line);
  return line;
}

async function layout(page) {
  const overflow = await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    return [document.documentElement, ...document.querySelectorAll('.sp-section, .sp-section button, .sp-photo')]
      .filter(el => el.clientWidth > 1 && (el.scrollWidth > el.clientWidth + 1 ||
        (el.matches('button') && el.scrollHeight > el.clientHeight + 1)))
      .map(el => [el.className, el.textContent.trim().slice(0, 30)]);
  });
  assert.deepEqual(overflow, []);
}

async function studio(page) {
  await open(page, '#studio-guitar');
  assert.ok(await page.isVisible('#studio-guitar'));
  for (const name of ['swim', 'guitar', 'art']) {
    await page.click('[data-studio-tab=' + name + ']');
    const scene = page.locator('#studio-' + name);
    const lines = scene.locator('[data-studio-reading] .sp-sentence');
    for (const button of await lines.all()) await speak(page, button);
    const build = scene.locator('[data-studio-mode=build]');
    await build.click();
    assert.equal(await scene.locator('.sp-sentence:visible').count(), 0);
    const step = scene.locator('[data-studio-step]:visible');
    for (let i = 0; i < 3; i++) {
      const sentence = await lines.nth(i).getAttribute('data-sp-say');
      const tiles = step.locator('[data-studio-tiles] button');
      const parts = await tiles.allTextContents();
      assert.notEqual(parts.join(' '), sentence.slice(0, -1));
      const wrong = parts.find(part => !sentence.startsWith(part + ' '));
      await step.getByRole('button', {name: wrong, exact: true}).press('Enter');
      assert.match(await step.locator('[data-studio-feedback]').innerText(), /再想想/);
      assert.equal(await step.locator('[data-studio-answer]').innerText(), '');
      let rest = sentence.slice(0, -1);
      while (rest) {
        const part = parts.find(p => rest === p || rest.startsWith(p + ' '));
        assert.ok(part, rest);
        await step.getByRole('button', {name: part, exact: true}).press('Enter');
        if (rest.startsWith('Mia is')) {
          await scene.locator('[data-studio-mode=read]').click();
          await build.click();
          assert.equal(await step.locator('[data-studio-answer]').innerText(), 'Mia');
          await step.locator('[data-studio-reset]').click();
          assert.equal(await step.locator('[data-studio-tiles] button:disabled').count(), 0);
          await step.getByRole('button', {name: part, exact: true}).press('Enter');
        }
        rest = rest.slice(part.length).trimStart();
      }
      assert.equal(await speak(page, step.locator('.sp-sentence')), sentence);
      assert.equal(await scene.locator('[data-studio-progress]').innerText(), '拼对 ' + (i + 1) + ' / 3');
      await layout(page);
      await step.locator('[data-studio-next]').click();
    }
    assert.equal(await scene.locator('[data-studio-progress]').innerText(), '拼对 0 / 3');
    await scene.locator('[data-studio-mode=read]').click();
  }
}

async function replies(page) {
  await page.click('[data-reply-tab=greeting]');
  for (const name of ['greeting', 'plan', 'soup', 'meeting']) {
    await page.click('[data-reply-tab=' + name + ']');
    const scene = page.locator('#reply-' + name);
    const summary = scene.locator('summary').first();
    await summary.press('Enter');
    await scene.locator('[data-reply-count]').filter({hasText: '1'}).waitFor();
    await scene.locator('[data-reply-check]').click();
    assert.equal(await scene.locator('details[open]').count(), 3);
    assert.ok(await scene.locator('[data-reply-tip]').isVisible());
    if (name === 'greeting' || name === 'soup') {
      const good = scene.locator('[data-reply-option=good]');
      assert.equal(await good.locator('summary').innerText(), "I'm good, thanks.");
      assert.match(await good.locator('.reply-zh').innerText(), name === 'greeting' ? /挺好/ : /不用/);
    }
    const voices = scene.locator('[data-sp-say]');
    assert.equal(await voices.count(), 7);
    for (const button of await voices.all()) await speak(page, button);
    await layout(page);
    await scene.locator('[data-reply-reset]').click();
    assert.equal(await scene.locator('details[open]').count(), 0);
    assert.ok(await summary.evaluate(el => el === document.activeElement));
  }
}

async function reading(page) {
  for (const [index, unit] of ['4b-u3', '4b-u3', '4b-u2', '4b-u6'].entries()) {
    if (index) await open(page, '#reading');
    const article = page.locator('#reading article').nth(index);
    const en = await speak(page, article.locator('[data-sp-say]').first());
    await article.locator('summary').click();
    await speak(page, article.locator('details [data-sp-say]'));
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const target = page.locator(new URL(page.url()).hash);
    await target.locator('button.bubble[data-say="' + en + '"]').waitFor();
  }
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1920, height: 1080}, reducedMotion: 'reduce'});
    page.setDefaultTimeout(8500);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.url()); });
    await open(page, '#reply-soup');
    assert.ok(await page.isVisible('#reply-soup'));
    await page.goto('about:blank');
    await studio(page);
    await page.click('#word-good + .sp-photo');
    await page.waitForSelector('dialog[open] img');
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await page.evaluate(() => window.StudyReading.setPreferences({theme:'dark', size:'large'}, false));
    await replies(page);
    for (const card of await page.locator('.sp-card').all()) {
      await card.locator('summary').click();
      assert.deepEqual(await card.locator('.sp-forms span').allTextContents(), ['原级','比较级','最高级']);
      await layout(page);
      await card.locator('summary').click();
    }
    await page.click('[data-sp-pairs] a[href="#pair-feeling"]');
    assert.equal(await page.locator('#pair-feeling .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=well]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 5);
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
    // 共用回归在结束时重做最后一题，需将它留作首次答对的样本。
    await quiz(page, ['puzzles', 'thin-lines', 'concert', 'park'], 'pair-kind', 30);
    await reading(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr',5], ['[data-studio-reading] button',9],
      ['.gd-toolbar',0], ['[data-reply-option]',12], ['.sp-pair',6], ['#quiz noscript li',30],
      ['#reading article',4], ['#extensions button',4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    await plain.locator('#reply-soup [data-reply-option=good] summary').click();
    assert.ok(await plain.isVisible('#reply-soup [data-reply-option=good] [data-reply-feedback]'));
    assert.deepEqual(errors, []);
    console.log(engine, '三组九句、四场对话、分级词形、实景和课文、30 题订正与错题重练、无脚本阅读通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
