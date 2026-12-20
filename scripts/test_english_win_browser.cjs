/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-win/', base).href;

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

async function score(page) {
  const panel = page.locator('[data-result]:visible');
  const say = async (state, expected) => {
    assert.equal(await panel.getAttribute('data-result'), state);
    const line = panel.locator('[data-sp-say]').filter({hasText: expected});
    await line.press('Enter');
    assert.equal(await page.evaluate(() => window.spoken), expected);
    assert.equal(await line.locator('[lang=en]').innerText(), expected);
    assert.doesNotMatch(await panel.innerText(), /[{]|undefined/);
  };
  const change = (team, n) => page.locator('[data-team=' + team + '] [data-score-delta="' + n + '"]');
  await say('live-ahead', "We're winning by one goal.");
  await page.click('[data-side=blue]');
  await say('live-behind', "We're losing to the Reds.");
  await change('blue', 1).press('Enter');
  await say('live-even', "We're tied at two.");
  await page.click('[data-phase=final]');
  await say('final-even', 'We tied with the Reds.');
  await change('blue', 1).click();
  await say('final-ahead', 'We beat the Reds three to two.');
  await page.click('[data-side=red]');
  await say('final-behind', 'We lost to the Blues.');
  await change('red', -1).press('Enter');
  await say('final-behind', 'We lost by two goals.');
  await change('red', -1).press('Enter');
  assert.ok(await change('red', -1).isDisabled());
  await page.click('[data-side=blue]');
  for (let i = 3; i < 9; i++) await change('blue', 1).press('Enter');
  assert.ok(await change('blue', 1).isDisabled());
  await say('final-ahead', 'We beat the Reds nine to zero.');
  await say('final-ahead', 'We won by nine goals.');
  const palette = theme => page.evaluate(theme => {
    window.StudyReading.setPreferences({theme, size: 'large'});
    return [...document.querySelectorAll('.match-board, .match-name svg path:first-child')].map(node => {
      const style = getComputedStyle(node);
      return [style.backgroundColor, style.fill];
    });
  }, theme);
  const normal = await palette('light');
  assert.notDeepEqual(normal[1], normal[2]);
  for (const theme of ['dark', 'warm', 'light']) assert.deepEqual(await palette(theme), normal, theme);
  await page.evaluate(() => window.StudyReading.setPreferences({theme: 'light', size: 'medium'}));
  await page.click('[data-score-reset]');
  await say('live-ahead', "We're beating the Blues two to one.");
}

async function reports(page) {
  const panel = page.locator('[data-report-panel]:visible');
  const games = {soccer: '2-2', pingpong: '8-11', tennis: '6-4', hockey: '1-3', volleyball: '25-21', basketball: '45-40'};
  const transcript = panel.locator('[data-report-script]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await panel.locator('[data-report-listen]').press('Enter');
    assert.equal(await transcript.evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-report-reset]');
  let done = 0;
  for (const [id, answer] of Object.entries(games)) {
    assert.equal(await panel.getAttribute('data-report-panel'), id);
    assert.ok(!await transcript.evaluate(el => el.open));
    await panel.locator('[data-report-listen]').press('Enter');
    const sentence = await transcript.locator('p').textContent();
    assert.equal(await page.evaluate(() => window.spoken), sentence);
    const wrong = panel.locator('[data-report-pick]:not([data-hint=""])');
    await wrong.first().click();
    const hint = await panel.locator('[data-report-feedback]').innerText();
    await wrong.last().click();
    assert.notEqual(await panel.locator('[data-report-feedback]').innerText(), hint);
    assert.equal(await panel.locator('[data-wrong]').count(), 2);
    await panel.locator('[data-report-pick="' + answer + '"]').press('Enter');
    assert.ok(await panel.locator('[data-report-answer]').isVisible());
    assert.equal(await page.evaluate(() => window.spoken), sentence);
    assert.equal(await page.innerText('[data-report-count]'), String(++done));
    if (done < 6) await page.click('[data-report-next]');
  }
  assert.ok(await page.isHidden('[data-report-next]'));
  await page.click('[data-report-scene=pingpong]');
  assert.ok(await panel.locator('[data-report-answer]').isVisible());
  await page.click('[data-report-reset]');
  assert.equal(await page.innerText('[data-report-count]'), '0');
  assert.equal(await page.locator('[data-report-pick][data-wrong]').count(), 0);
}

async function readings(page) {
  const reading = page.locator('#reading');
  await reading.locator('summary').click();
  const original = [];
  for (const line of await reading.locator('[data-sp-say]').all()) {
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    original.push(en);
  }
  assert.equal(original.length, 5);
  await reading.locator('header a').click();
  await page.waitForURL(target => target.searchParams.get('unit') === '4b-u3');
  for (const en of original.slice(0, 2)) {
    const text = page.locator(new URL(page.url()).hash + ' .bubble-en').filter({hasText: en});
    assert.equal(await text.textContent(), en);
  }
  for (const [i, unit] of ['4b-u3', '4a-u1'].entries()) {
    await open(page, url + '#reading');
    await reading.locator('.match-words a').nth(i).click();
    await page.waitForURL(target => target.searchParams.get('unit') === unit && target.hash.startsWith('#w-'));
    const card = page.locator(new URL(page.url()).hash);
    assert.equal(await card.locator('.word-select').textContent(), i ? 'lose' : 'win');
    assert.ok(await card.locator('[data-say="' + original[i + 3] + '"]').count());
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
    await open(page, url + '#reports-hockey');
    assert.ok(await page.isVisible('#reports-hockey'));
    await page.goto('about:blank');
    await open(page, url + '#pair-object');
    assert.ok(await page.isVisible('#pair-object'));
    await score(page);
    await page.click('#score .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await reports(page);
    assert.equal(await page.locator('.sp-card').count(), 4);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 16);
    await page.click('[data-sp-pairs] a[href="#pair-time"]');
    assert.equal(await page.locator('#pair-time .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=tie]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 13);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['cup', 'pingpong', 'soccer'], 'pair-sides');
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 4], ['[data-result]', 6],
      ['[data-report-answer]', 6], ['.sp-pair', 6], ['#quiz noscript li', 24], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '模拟比分、六场战报、词卡与对照、教材对话及两张词卡、24 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
