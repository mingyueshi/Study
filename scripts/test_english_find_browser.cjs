/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-find/', base).href;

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

async function trail(page) {
  const scene = page.locator('[data-trail-scene]:visible');
  const aim = scene.locator('[data-trail-aim]');
  const feedback = scene.locator('[data-trail-feedback]');
  const reset = scene.locator('[data-trail-reset]');
  for (const [id, x, y] of [['cat', .5, .44], ['frog', .32, .655], ['bird', .5, .54]]) {
    assert.equal(await scene.getAttribute('data-trail-scene'), id);
    assert.ok(await scene.locator('[data-trail-preview]').isVisible());
    await page.evaluate(() => { window.spoken = null; });
    await aim.click({position: {x: 8, y: 8}});
    assert.match(await feedback.innerText(), /再找/);
    assert.equal(await page.evaluate(() => window.spoken), null);
    const help = scene.locator('[data-trail-help]');
    await help.click();
    assert.equal(await feedback.innerText(), await help.getAttribute('data-trail-help'));
    const {width, height} = await aim.boundingBox();
    await aim.click({position: {x: width * x, y: height * y}});
    assert.equal(await page.evaluate(() => window.spoken), 'I found the ' + id + '!');
    assert.ok(await scene.locator('[data-trail-preview]').isHidden());
    assert.ok(await scene.locator('[data-trail-ring]').isVisible());
    assert.ok(await scene.locator('[data-trail-fact]').isHidden());
    await scene.locator('[data-trail-open] button').click();
    await scene.locator('[data-trail-choice=no]').click();
    assert.ok(await scene.locator('[data-trail-line]').isHidden());
    await scene.locator('[data-trail-choice=yes]').press('Enter');
    const line = scene.locator('[data-trail-line] [data-sp-say]');
    assert.ok(await line.isVisible());
    assert.match(await line.textContent(), /found out/);
    assert.equal(await page.evaluate(() => window.spoken), await line.getAttribute('data-sp-say'));
    await scene.locator('[data-trail-next]').click();
  }
  assert.equal(await page.locator('[data-trail-item][data-done]').count(), 3);
  await reset.click();
  assert.equal(await page.locator('[data-trail-item][data-done]').count(), 2);
  await aim.press('Enter');
  const grid = scene.locator('[data-trail-grid] button');
  assert.equal(await grid.count(), 9);
  await grid.first().press('Enter');
  assert.ok(await scene.locator('[data-missed]').isVisible());
  await grid.nth(4).press('Enter');
  assert.ok(await scene.locator('[data-trail-found]').isVisible());
  await reset.click();
  await scene.locator('[data-trail-help]').click();
  await scene.locator('[data-trail-solve]').click();
  assert.ok(await scene.locator('[data-trail-ring]').isVisible());
  await reset.click();
}

async function search(page) {
  const panel = page.locator('[data-search-panel]:visible');
  const pick = name => panel.locator('[data-search-pick=' + name + ']').click();
  const check = panel.locator('[data-search-check]');
  for (const id of ['bag', 'drawer', 'field']) {
    await page.click('[data-search-scene=' + id + ']');
    assert.equal(await panel.getAttribute('data-search-panel'), id);
    await pick('for');
    await pick('target');
    await check.click();
    assert.match(await panel.locator('[data-search-hint][data-wrong]').innerText(), /也说得通/);
    await panel.locator('[data-search-undo]').click();
    assert.equal(await panel.locator('[data-search-words]').innerText(), 'for');
    await panel.locator('[data-search-clear]').click();
    for (const [task, parts] of [['place', ['place']], ['target', ['for', 'target']], ['both', ['place', 'for', 'target']]]) {
      await panel.locator('[data-search-task=' + task + ']').click();
      for (const name of parts) await pick(name);
      await check.press('Enter');
      const answer = panel.locator('[data-search-answer=' + task + '] [data-sp-say]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.getAttribute('data-sp-say'));
    }
    assert.equal(await panel.locator('[data-search-count]').innerText(), '3');
  }
  await page.click('[data-search-scene=bag]');
  assert.equal(await panel.locator('[data-search-answer]:visible').count(), 3);
  await panel.locator('[data-search-reset]').click();
  assert.equal(await panel.locator('[data-search-count]').innerText(), '0');
  assert.equal(await panel.locator('[data-search-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4b-u6', '4b-u5', '4a-u6'].entries()) {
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
    await open(page, url + '#trail-bird');
    assert.ok(await page.isVisible('#trail-bird'));
    await page.goto('about:blank');
    await open(page, url + '#search-drawer');
    assert.ok(await page.isVisible('#search-drawer'));
    await trail(page);
    await page.click('#trail .sp-photo:visible svg');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await search(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-answer"]');
    assert.equal(await page.locator('#pair-answer .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=find-out]');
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
    await quiz(page, ['wallet', 'drawer', 'timetable'], 'pair-place');
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-trail-found]', 3], ['[data-trail-fact]', 3],
      ['[data-search-answer]', 9], ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '实景寻踪、九宫格、搜索拼句、词卡与对照、三篇课文、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
