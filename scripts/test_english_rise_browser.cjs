/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-rise/', base).href;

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

async function field(page) {
  const root = page.locator('#field');
  const act = id => root.locator('[data-action="' + id + '"]').press('Enter');
  const mode = id => root.locator('[data-mode="' + id + '"]');
  const spoken = () => page.evaluate(() => window.spoken);
  const feedback = root.locator('[data-field-feedback]');
  const script = root.locator('[data-field-script] b');
  const reset = root.locator('[data-field-reset]');
  const report = root.locator('[data-report]:visible');
  async function state(flag, ball) {
    const y = {top: 0, middle: 107, bottom: 214, high: 0, low: 93, mat: 165};
    const data = await root.locator('figure').evaluate(el => [el.dataset.flag, el.dataset.ball]);
    assert.deepEqual(data, [flag, ball]);
    // 在实际显示的图上核对旗子、球和夹爪的位置。
    await page.waitForFunction(([fy, by, open]) => {
      const transform = name => new DOMMatrixReadOnly(getComputedStyle(document.querySelector('.field-' + name)).transform);
      return Math.abs(transform('flag').f - fy) < .1 && Math.abs(transform('ball').f - by) < .1 &&
        Math.abs(transform('grip').f - Math.min(93, by)) < .1 && (transform('jaw.left').b > .3) === open;
    }, [y[flag], y[ball], ball === 'mat']);
  }

  await state('middle', 'high');
  await act('raise-flag');
  await state('top', 'high');
  assert.deepEqual(await report.locator('button [lang=en]').allTextContents(), ['I raised the flag.', 'The flag rose.']);
  assert.equal(await spoken(), 'I raised the flag.');
  await act('raise-flag');
  assert.match(await feedback.innerText(), /已到顶/);
  await act('lower-ball');
  await state('top', 'low');
  await act('drop');
  await state('top', 'mat');
  assert.deepEqual(await report.locator('button [lang=en]').allTextContents(), ['I dropped the ball.', 'The ball fell onto the mat.']);
  await act('raise-ball');
  assert.match(await feedback.innerText(), /抓起球/);
  await state('top', 'mat');

  for (const [id, steps, begin, end] of [
    ['start', ['raise-flag', 'pick', 'raise-flag'], ['bottom', 'mat'], ['top', 'low']],
    ['control', ['raise-ball', 'lower-ball', 'drop'], ['top', 'low'], ['top', 'mat']],
    ['finish', ['lower-flag', 'drop', 'lower-flag'], ['top', 'high'], ['bottom', 'mat']],
  ]) {
    await mode(id).press('Enter');
    await state(...begin);
    for (const [index, action] of steps.entries()) {
      if (index) await root.locator('[data-field-next]').press('Enter');
      assert.ok(await script.isHidden());
      const command = await spoken();
      assert.equal(command, await script.textContent());
      assert.equal(await report.count(), 0);
      if (action === 'pick') {
        await page.evaluate(() => { window.failure = 'not-supported'; });
        await root.locator('[data-field-listen]').click();
        assert.ok(await script.isVisible());
        assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
        await page.evaluate(() => { window.failure = null; });
      }
      await act(action === 'drop' ? 'pick' : 'drop');
      assert.match(await feedback.innerText(), /物品找对|flag 还是 ball/);
      await root.locator('[data-field-listen]').press('Enter');
      assert.equal(await spoken(), command);
      await act(action);
      assert.ok(await script.isVisible());
      assert.equal(await report.getAttribute('data-report'), action);
      assert.equal(await report.locator('h3 [lang=en]').textContent(), command);
      assert.equal(await root.locator('[data-action]:disabled').count(), 6);
      for (const sentence of await report.locator('button').all()) {
        await sentence.press('Enter');
        assert.equal(await spoken(), await sentence.locator('[lang=en]').textContent());
      }
    }
    await state(...end);
    assert.ok(await mode(id).locator('span').isVisible());
  }
  assert.equal(await root.locator('[data-mode] span:visible').count(), 3);
  await reset.click();
  assert.equal(await root.locator('[data-mode] span:visible').count(), 0);
  await state('middle', 'high');
}

async function changes(page) {
  for (const [id, from, to] of [['thermometer', 12, 20], ['river', 8, 5], ['price', 15, 10], ['balloon', 30, 50]]) {
    await page.locator('[data-change-scene="' + id + '"]').press('Enter');
    const panel = page.locator('#changes-' + id);
    assert.ok(await panel.isVisible());
    const count = panel.locator('[data-change-count]');
    let done = 0;
    for (const [prep, value] of [['from', from], ['to', to], ['by', Math.abs(to - from)]]) {
      const q = panel.locator('[data-change-question="' + prep + '"]');
      const hint = q.locator('[data-change-feedback][data-wrong]');
      await q.locator('[data-change-value]:not([data-change-value="' + value + '"])').first().press('Enter');
      await q.locator('[data-change-prep]:not([data-change-prep="' + prep + '"])').first().press('Enter');
      assert.ok(await hint.isVisible());
      const firstHint = await hint.innerText();
      await q.locator('[data-change-prep="' + prep + '"]').press('Enter');
      assert.notEqual(await hint.innerText(), firstHint);
      await q.locator('[data-change-value="' + value + '"]').press('Enter');
      assert.equal(await count.innerText(), String(++done));
      const answer = q.locator('[data-change-answer] button');
      assert.ok(await answer.isVisible());
      const en = await answer.locator('[lang=en]').textContent();
      assert.ok(en.includes(prep + ' ' + value));
      assert.equal(await page.evaluate(() => window.spoken), en);
      if (prep === 'by') assert.ok((await q.innerText()).includes(Math.max(from, to) + ' − ' + Math.min(from, to) + ' = ' + value));
    }
  }
  assert.equal(await page.locator('[data-change-scene] span:visible').count(), 4);
  await page.locator('[data-change-panel]:visible [data-change-reset]').click();
  assert.equal(await page.locator('[data-change-count]:visible').innerText(), '0');
  assert.equal(await page.locator('[data-change-scene] span:visible').count(), 3);
}

async function readings(page) {
  for (const [i, unit] of ['4b-u3', '4b-u4', '4b-u5'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]').first();
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('summary').click();
    const extra = article.locator('details [data-sp-say]');
    await extra.press('Enter');
    assert.equal(await page.evaluate(() => window.spoken), await extra.getAttribute('data-sp-say'));
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit);
    const target = page.locator(new URL(page.url()).hash);
    const original = target.locator('button.phrase[data-say="' + en + '"]');
    assert.ok(await original.isVisible());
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
    await open(page, url + '#changes-price');
    assert.ok(await page.isVisible('#changes-price'));
    await page.goto('about:blank');
    await open(page, url + '#pair-hand');
    assert.ok(await page.isVisible('#pair-hand'));
    await field(page);
    await page.click('#word-raise + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await changes(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-ball"]');
    assert.equal(await page.locator('#pair-ball .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=rise]');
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
    await quiz(page, ['watch-flag', 'hands-up', 'at-dawn'], 'pair-weather', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['[data-report] button', 12],
      ['[data-change-answer]', 12], ['[data-change-panel]', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '升降和放球、三组听指令、四组数值变化、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
