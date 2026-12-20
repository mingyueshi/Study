/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-cook/', base).href;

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

async function kitchen(page) {
  const root = page.locator('#kitchen');
  const pick = word => root.locator('[data-kitchen-pick=' + word + ']');
  const shown = root.locator('[data-kitchen-answer]:visible');
  const start = root.locator('[data-kitchen-start]');
  const next = root.locator('[data-kitchen-next]');
  const spoken = () => page.evaluate(() => window.spoken);
  const words = ['boil', 'steam', 'fry', 'bake', 'cook'];
  await root.locator('[data-kitchen-tip] button').press('Enter');
  assert.equal(await spoken(), 'How do you cook them?');
  for (const word of words) {
    await pick(word).press('Enter');
    assert.equal(await spoken(), 'I ' + word + ' potatoes.');
    assert.equal(await shown.getAttribute('data-kitchen-answer'), word);
    assert.equal(await pick(word).getAttribute('aria-pressed'), 'true');
  }
  await start.press('Enter');
  const seen = new Set();
  for (let i = 0; i < words.length; i++) {
    const prompt = await spoken();
    const word = prompt.split(' ')[1];
    seen.add(word);
    assert.equal(await shown.count(), 0);
    assert.equal(await root.locator('[data-kitchen-pick] b:visible').count(), 0);
    await root.locator('[data-kitchen-replay]').press('Enter');
    assert.equal(await spoken(), prompt);
    if (i === 1) await root.locator('[data-kitchen-text]').press('Enter');
    if (i === 2) {
      await page.evaluate(() => { window.failure = 'not-supported'; });
      await root.locator('[data-kitchen-replay]').click();
      assert.match(await root.locator('[data-sp-audio]').innerText(), /已显示英文/);
      await page.evaluate(() => { window.failure = null; });
    }
    if (i === 1 || i === 2) {
      assert.equal(await shown.locator('[lang=en]').textContent(), prompt);
      assert.ok(await shown.locator('.sp-zh').isHidden());
      assert.ok(await shown.locator('[data-kitchen-clue]').isHidden());
    }
    const wrong = pick(word === 'boil' ? 'steam' : 'boil');
    await wrong.press('Enter');
    assert.ok(await root.locator('[data-kitchen-feedback]').innerText());
    assert.ok(await next.isHidden());
    assert.equal(await root.locator('[data-retry]').count(), 1);
    await pick(word).press('Enter');
    assert.ok(await shown.locator('.sp-zh').isVisible());
    assert.equal(await shown.locator('[lang=en]').textContent(), prompt);
    assert.equal(await root.locator('button[data-match]').getAttribute('data-kitchen-pick'), word);
    assert.ok(await root.locator('[data-kitchen-next]:focus').isVisible());
    if (i === 4) assert.ok(await root.locator('[data-kitchen-tip]').isVisible());
    await next.press('Enter');
  }
  assert.deepEqual(seen, new Set(words));
  assert.match(await root.locator('[data-kitchen-progress]').innerText(), /1 \/ 5/);
  await root.locator('[data-kitchen-exit]').press('Enter');
  assert.equal(await shown.getAttribute('data-kitchen-answer'), 'cook');
  assert.ok(await start.isVisible());
}

async function menu(page) {
  const panel = page.locator('[data-menu-panel]:visible');
  const count = page.locator('[data-menu-count]');
  const scenes = {eggs: ['boil', 'boiled'], fried: ['fry', 'fried'], buns: ['steam', 'steamed'], baked: ['bake', 'baked']};
  let done = 0;
  for (const [scene, words] of Object.entries(scenes)) {
    assert.equal(await panel.getAttribute('data-menu-panel'), scene);
    for (const [index, word] of words.entries()) {
      const row = panel.locator('[data-menu-row]').nth(index);
      const wrong = row.locator('[data-menu-pick]:not([data-hint=""])');
      await wrong.first().click();
      const hint = await row.locator('[data-menu-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await row.locator('[data-menu-feedback]').innerText(), hint);
      assert.equal(await row.locator('[data-retry]').count(), 2);
      await row.locator('[data-menu-pick=' + word + ']').press('Enter');
      const answer = row.locator('[data-menu-answer] [lang=en]');
      assert.ok(await answer.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await answer.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (!index) {
        await page.locator('[data-menu-next]').press('Enter');
        assert.ok(await panel.locator('[data-menu-row=order] button:focus').isVisible());
      }
    }
    assert.ok(await panel.locator('[data-menu-compare]').isVisible());
    if (done < 8) await page.click('[data-menu-next]');
  }
  assert.ok(await page.isHidden('[data-menu-next]'));
  const dishes = page.locator('[data-menu-list] [data-sp-say]');
  const order = page.locator('[data-menu-order]');
  await dishes.nth(1).press('Enter');
  assert.ok(await order.isHidden());
  await dishes.nth(2).press('Enter');
  await order.press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), "I'd like a fried egg and some steamed buns, please.");
  await dishes.nth(3).press('Enter');
  await order.press('Enter');
  assert.equal(await page.evaluate(() => window.spoken), "I'd like some steamed buns and a baked potato, please.");
  await dishes.nth(2).press('Enter');
  assert.ok(await order.isHidden());
  await page.click('[data-menu-clear]');
  assert.equal(await count.innerText(), '8');
  assert.equal(await page.locator('[data-menu-list] [aria-pressed=true]').count(), 0);
  await page.click('[data-menu-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-menu-answer]:visible').count(), 0);
  assert.ok(await page.isHidden('[data-menu-list]'));
}

async function readings(page) {
  for (const [i, unit] of ['4b-u1', '4b-u3', '4b-u1'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const selector = i === 2 ? ' .word-expressions button' : ' .bubble-en';
    const original = page.locator(new URL(page.url()).hash + selector).filter({hasText: en});
    assert.ok(await original.isVisible());
    if (i === 2) assert.equal(await original.getAttribute('data-say'), en);
    else assert.equal(await original.textContent(), en);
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
    await open(page, url + '#menu-buns');
    assert.ok(await page.isVisible('#menu-buns'));
    await page.goto('about:blank');
    await open(page, url + '#pair-water');
    assert.ok(await page.isVisible('#pair-water'));
    await kitchen(page);
    await page.click('#word-boil + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await menu(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-job"]');
    assert.equal(await page.locator('#pair-job .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=fry]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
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
    await quiz(page, ['waterline', 'potatoes', 'chef'], 'pair-eggs', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-kitchen-answer]', 5], ['.cook-figure', 4],
      ['[data-menu-answer]', 8], ['[data-menu-list] button', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '四种做法、五句听辨、八句菜单和点餐、词卡与对照、两首歌谣与词卡、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
