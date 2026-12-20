/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-catch/', base).href;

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

async function bus(page) {
  const root = page.locator('#bus');
  const slider = root.locator('#bus-start');
  const lines = root.locator('[data-bus-lines] button');
  const spoken = () => page.evaluate(() => window.spoken);
  const reset = root.locator('[data-bus-reset]');
  const time = () => root.locator('[data-bus-time]').innerText();
  const read = async button => {
    await button.press('Enter');
    assert.equal(await spoken(), await button.locator('[lang=en]').textContent());
  };
  assert.equal(await time(), '08:01');
  await root.locator('[data-bus-shift="1"]').press('Enter');
  assert.equal(await time(), '08:02');
  await read(lines.nth(2));
  assert.equal(await spoken(), 'I missed the first bus.');
  await root.locator('[data-bus-shift="-1"]').press('Enter');
  await read(lines.last());
  assert.equal(await spoken(), 'I caught the first bus.');
  for (const walk of [5, 8, 12]) {
    await root.locator('[data-bus-walk="' + walk + '"]').click();
    await slider.press('Home');
    assert.ok(await root.locator('[data-bus-shift="-1"]').isDisabled());
    for (let t = 468; t <= 480; t++) {
      if (t > 468) await slider.press('ArrowRight');
      const arrival = t + walk;
      const clock = '0' + Math.floor(arrival / 60) + ':' + String(arrival % 60).padStart(2, '0');
      assert.equal(await time(), clock);
      const state = arrival < 480 ? 'early' : arrival < 482 ? 'boarding' : 'late';
      assert.equal(await root.locator('figure').getAttribute('data-bus-state'), state);
      assert.equal(await root.locator('.bus-door').isHidden(), state === 'boarding');
      const text = await lines.evaluateAll(buttons => buttons.map(button => button.dataset.spSay));
      assert.equal(text[1], 'I arrived at the bus stop at ' + clock + '.');
      assert.equal(text.includes('I caught the first bus.'), arrival < 482);
      assert.equal(text.includes('I missed the first bus.'), arrival >= 482);
      if (arrival === 479) assert.ok(text.includes('I waited 1 minute for the bus.'));
      if (arrival === 482) assert.ok(text.includes('I waited 13 minutes for the next bus.'));
    }
    assert.ok(await root.locator('[data-bus-shift="1"]').isDisabled());
    for (const button of await lines.all()) await read(button);
  }
  await reset.click();
  for (const [at, walk, steps] of [[477, 8, 1], [481, 8, 5], [490, 12, 10]]) {
    await slider.press('Home');
    await root.locator('[data-bus-walk="' + walk + '"]').press('Enter');
    const goal = root.locator('[data-bus-goal="' + at + '"]');
    await goal.press('Enter');
    const task = root.locator('[data-bus-task]:visible');
    assert.equal(await spoken(), await task.locator('[lang=en]').textContent());
    assert.ok(await task.locator('[data-bus-hint]').isVisible());
    for (let i = 0; i < steps; i++) await slider.press('ArrowRight');
    assert.ok(await goal.locator('span').isVisible());
    assert.ok(await task.locator('[data-bus-hint]').isHidden());
    assert.match(await task.innerText(), /时间对了/);
  }
  assert.equal(await root.locator('[data-bus-goal] span:visible').count(), 3);
  await reset.click();
  assert.equal(await time(), '08:01');
  assert.equal(await root.locator('[data-bus-goal] span:visible').count(), 0);
  await page.evaluate(() => { window.failure = 'not-supported'; });
  await lines.first().click();
  assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
  await page.evaluate(() => { window.failure = null; });
}

async function tickets(page) {
  const panel = page.locator('[data-ticket-panel]:visible');
  const count = page.locator('[data-ticket-count]');
  const next = page.locator('[data-ticket-next]');
  let done = 0;
  for (const [leg, from, to] of [['out', 'Beijing', 'Shanghai'], ['back', 'Shanghai', 'Beijing']]) {
    assert.equal(await panel.getAttribute('data-ticket-panel'), leg);
    for (const [role, answer] of Object.entries({from, for: to, city: 'in', station: 'at'})) {
      const row = panel.locator('[data-ticket-row=' + role + ']');
      const hints = new Set();
      for (const wrong of await row.locator('[data-ticket-pick]:not([data-hint=""])').all()) {
        await wrong.press('Enter');
        hints.add(await row.locator('[data-ticket-feedback]').innerText());
      }
      assert.equal(hints.size, ['in', 'at'].includes(answer) ? 2 : 1);
      await row.locator('[data-ticket-pick=' + answer + ']').press('Enter');
      const line = row.locator('[data-ticket-answer] [lang=en]');
      assert.ok(await line.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await line.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (done === 1) {
        await page.click('[data-ticket-tab=back]');
        await page.click('[data-ticket-tab=out]');
        assert.ok(await line.isVisible());
      }
      if (done < 8) {
        await next.press('Enter');
        assert.ok(await panel.locator('[data-ticket-pick]:focus').isVisible());
      }
    }
  }
  assert.ok(await next.isHidden());
  const summary = page.locator('[data-ticket-tip] [data-sp-say]');
  assert.equal(await summary.count(), 2);
  await summary.last().click();
  assert.equal(await page.evaluate(() => window.spoken), 'We leave Shanghai for Beijing.');
  await page.click('[data-ticket-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-ticket-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u4', '4b-u4', '4b-u4'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const selector = i === 2 ? ' .word-expressions button.phrase' : ' .bubble-en';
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
    await open(page, url + '#ticket-back');
    assert.ok(await page.isVisible('#ticket-back'));
    await page.goto('about:blank');
    await open(page, url + '#pair-place');
    assert.ok(await page.isVisible('#pair-place'));
    await bus(page);
    await page.click('#word-wait + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await tickets(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-meaning"]');
    assert.equal(await page.locator('#pair-meaning .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=catch]');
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
    await quiz(page, ['first-bus', 'front-door', 'dad'], 'pair-trip', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['.bus-lines button', 12],
      ['[data-ticket-answer]', 8], ['[data-ticket-panel]', 2], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '39 种公交时间组合、三项挑战、往返车票、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
