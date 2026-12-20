/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-open/', base).href;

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

async function room(page) {
  const root = page.locator('#room');
  const view = root.locator('[data-room-view]');
  const mode = id => root.locator('[data-mode="' + id + '"]');
  const act = id => root.locator('[data-room-action="' + id + '"]').press('Enter');
  const spoken = () => page.evaluate(() => window.spoken);
  const last = root.locator('[data-room-review] button');
  const feedback = root.locator('[data-room-feedback]');
  const transcript = root.locator('[data-room-script] b');
  const reset = root.locator('[data-room-reset]');
  const state = async (door, lamp, tv) => {
    const snapshot = await view.evaluate(el => {
      const shown = name => getComputedStyle(el.querySelector('.room-' + name)).display !== 'none';
      return [el.dataset.door, el.dataset.lamp, el.dataset.tv, shown('ajar'), shown('shut'), shown('lit'), shown('show')];
    });
    assert.deepEqual(snapshot, [door, lamp, tv, door === 'open', door !== 'open', lamp === 'on', tv === 'on']);
    if (door !== 'open') assert.equal(await view.locator('.room-locked').isVisible(), door === 'locked');
  };
  for (const lamp of ['off', 'on']) {
    for (const tv of ['on', 'off']) {
      await reset.click();
      if (lamp === 'on') await act('lamp-on');
      if (tv === 'off') await act('tv-off');
      await state('closed', lamp, tv);
      await act('open');
      assert.equal(await spoken(), 'Open the door.');
      await act('lock');
      assert.match(await feedback.innerText(), /先关上/);
      await state('open', lamp, tv);
      await act('close');
      assert.equal(await spoken(), 'Close the door.');
      await act('lock');
      await act('open');
      assert.match(await feedback.innerText(), /先解锁/);
      await state('locked', lamp, tv);
      await act('unlock');
      await state('closed', lamp, tv);
      assert.deepEqual(await last.locator('[lang=en]').allTextContents(),
        ['Unlock the door.', 'I unlocked the door.', 'The door is closed.']);
    }
  }
  const missions = [
    ['read', ['tv-off', 'close', 'lamp-on'], ['closed', 'on', 'off']],
    ['leave', ['lamp-off', 'tv-off', 'close', 'lock'], ['locked', 'off', 'off']],
    ['return', ['unlock', 'open', 'tv-on'], ['open', 'off', 'on']],
  ];
  for (const [name, steps, end] of missions) {
    await mode(name).press('Enter');
    for (const [index, step] of steps.entries()) {
      if (index) await root.locator('[data-room-next]').press('Enter');
      assert.ok(await transcript.isHidden());
      const command = await spoken();
      assert.equal(command, await transcript.textContent());
      if (step === 'unlock') {
        await page.evaluate(() => { window.failure = 'not-supported'; });
        await root.locator('[data-room-listen]').press('Enter');
        assert.ok(await transcript.isVisible());
        assert.match(await root.locator('[data-sp-audio]').innerText(), /暂时无法点读/);
        await page.evaluate(() => { window.failure = null; });
      }
      if (index === 0) {
        await act('open');
        assert.match(await feedback.innerText(), /听清|找对/);
        await root.locator('[data-room-listen]').click();
        assert.equal(await spoken(), command);
      }
      await act(step);
      assert.ok(await transcript.isVisible());
      assert.equal(await last.first().getAttribute('data-sp-say'), command);
      for (const button of await last.all()) {
        await button.press('Enter');
        assert.equal(await spoken(), await button.locator('[lang=en]').textContent());
      }
    }
    await state(...end);
    assert.ok(await mode(name).locator('span').isVisible());
  }
  assert.equal(await root.locator('[data-mode] span:visible').count(), 3);
  await reset.click();
  assert.equal(await root.locator('[data-mode] span:visible').count(), 0);
  await state('closed', 'off', 'on');
}

async function order(page) {
  const panel = page.locator('[data-order-panel]:visible');
  const pick = key => panel.locator('[data-order-pick="' + key + '"]').press('Enter');
  const count = panel.locator('[data-order-count]');
  for (const [id, verb, pronoun] of [['lamp', 'on', 'it'], ['lights', 'off', 'them'], ['fan', 'off', 'it'], ['radio', 'on', 'it']]) {
    await page.locator('[data-order-scene="' + id + '"]').press('Enter');
    assert.equal(await panel.getAttribute('data-order-panel'), id);
    await pick('noun');
    await panel.locator('[data-order-undo]').press('Enter');
    await pick(verb);
    await pick(pronoun);
    assert.match(await panel.locator('[data-order-feedback]').innerText(), /中间/);
    assert.equal(await count.innerText(), '0');
    let done = 0;
    for (const [type, a, b] of [['end', verb, 'noun'], ['middle', 'noun', verb], ['pronoun', pronoun, verb]]) {
      await pick(a);
      await pick(b);
      const line = panel.locator('[data-order-answer="' + type + '"] [lang=en]');
      assert.ok(await line.isVisible());
      assert.equal(await page.evaluate(() => window.spoken), await line.textContent());
      assert.equal(await count.innerText(), String(++done));
    }
    await pick(pronoun);
    await pick(verb);
    assert.equal(await count.innerText(), '3');
  }
  assert.equal(await page.locator('[data-order-scene] span:visible').count(), 4);
  await panel.locator('[data-order-reset]').click();
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-order-scene] span:visible').count(), 3);
}

async function readings(page) {
  for (const [i, unit] of ['4a-u3', '4b-u2', '4b-u5'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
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
    await open(page, url + '#order-lights');
    assert.ok(await page.isVisible('#order-lights'));
    await page.goto('about:blank');
    await open(page, url + '#pair-laptop');
    assert.ok(await page.isVisible('#pair-laptop'));
    await room(page);
    await page.click('#word-lock + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await order(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-power"]');
    assert.equal(await page.locator('#pair-power .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=turn-off]');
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
    await quiz(page, ['front-door', 'desk-lamp', 'last-light'], 'pair-key', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['.room-review button', 3],
      ['[data-order-answer]', 12], ['[data-order-panel]', 4], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '12 种房间状态、三组听指令、四组排词、词卡与对照、教材定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
