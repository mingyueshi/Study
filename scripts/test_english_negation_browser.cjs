/* 否定句专题只读回归。没有扬声器时也可以验证送去朗读的英文和失败处理。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-negation/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function open(page, hash = '#cups') {
  assert.equal((await page.goto(url + hash)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function cups(page) {
  for (const answer of ['no', 'not']) {
    const cup = page.locator('[data-neg-cup=' + answer + ']');
    await cup.locator('.neg-ask').tap();
    assert.equal(await page.evaluate(() => window.spoken), await cup.locator('.neg-ask [lang=en]').textContent());
    await cup.locator('[data-neg-pick]:not([data-neg-pick=' + answer + '])').tap();
    assert.ok(await cup.locator('[data-neg-cup-hint]').isVisible());
    await cup.locator('[data-neg-pick=' + answer + ']').press('Enter');
    assert.ok(await cup.locator('.neg-solution').isVisible());
    await cup.locator('.neg-solution button[data-neg-say]').first().tap();
    assert.equal(await page.evaluate(() => window.spoken), await cup.locator('.neg-solution .neg-sentence [lang=en]').textContent());
    await cup.locator('[data-neg-again]').click();
    assert.equal(await cup.locator('[data-neg-pick][aria-disabled]').count(), 0);
  }
}

async function lessons(page) {
  const pair = page.locator('.neg-pair:visible');
  assert.equal(await pair.getAttribute('id'), 'pair-person');
  assert.equal(await pair.locator('img').count(), 1);
  await pair.locator('[data-neg-expand]').click();
  assert.ok(await page.isVisible('dialog[open] img'));
  await page.keyboard.press('Escape');
  assert.ok(await page.isHidden('dialog'));
  await page.click('[data-neg-all-pairs]');
  assert.equal(await pair.count(), 7);
  await page.click('[data-neg-pairs] a[href="#pair-no-not"]');
  assert.equal(await pair.locator('img').count(), 2);
  await pair.locator('summary').click();
  await pair.locator('.neg-credit').first().click();
  assert.ok(await page.isVisible('#credit-empty'));
  for (const key of ['not', 'dont', 'didnt', 'no']) {
    const spot = page.locator('[data-neg-spot=' + key + ']');
    await spot.click();
    assert.equal(await page.evaluate(() => window.spoken), await spot.getAttribute('data-neg-say'));
    assert.equal(await page.textContent('[data-neg-scene] title'), await spot.getAttribute('data-neg-caption'));
    assert.equal(await page.getAttribute('[data-neg-view].is-on', 'data-neg-view'), key);
  }
  await page.click('[data-neg-hide-full]');
  assert.equal(await page.locator('[data-neg-full][lang=zh]').count(), 8);
  await page.locator('.neg-form button').last().click();
  assert.equal(await page.evaluate(() => window.spoken), 'cannot');
  assert.equal(await page.locator('[data-neg-full][lang=en]').count(), 1);
  await page.click('[data-neg-hide-full]');
  await page.click('[data-neg-filter=didnt]');
  await page.click('[data-neg-cover]');
  assert.equal(await page.locator('.neg-chips i:visible').count(), 0);
  await page.locator('[data-neg-chip=didnt] button').first().click();
  assert.equal(await page.locator('.neg-chips i:visible').count(), 1);
  await page.click('[data-neg-filter=all]');
  await page.click('[data-neg-cover]');
  assert.equal(await page.locator('.neg-chips i:visible').count(), 16);
  for (const [role, count] of [['小鸡', 2], ['公鸡', 1]]) {
    await page.click('[data-neg-role="' + role + '"]');
    const masked = page.locator('[data-neg-guess]:visible');
    assert.equal(await masked.count(), count);
    await masked.first().press('Enter');
    assert.equal(await masked.count(), count - 1);
    assert.equal(await page.evaluate(() => window.spoken), await page.getAttribute('.neg-turn button:focus', 'data-neg-say'));
  }
  await page.click('[data-neg-role=all]');
  assert.equal(await page.evaluate(async () => {
    const images = [...document.querySelectorAll('.neg img')];
    await Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }));
    return new Set(images.map(img => img.src)).size;
  }), 14);
  const ids = await page.locator('[id]').evaluateAll(els => els.map(e => e.id));
  assert.equal(new Set(ids).size, ids.length);
  for (const hash of await page.locator('.neg a[href^="#"]').evaluateAll(els => els.map(e => e.hash))) {
    assert.ok(ids.includes(hash.slice(1)), hash);
  }
}

async function build(page) {
  const select = (name, value) => page.check('#builder input[name="neg-' + name + '"][value="' + value + '"]');
  const pick = word => page.click('[data-build-choice="' + word + '"]');
  await pick("doesn't plays");
  assert.ok(await page.innerText('[data-build-feedback]'));
  await pick("doesn't play");
  assert.equal(await page.getAttribute('[data-build-no] button', 'data-neg-say'), "She doesn't play basketball on Sundays.");
  await page.click('[data-build-retry]');
  await select('time', 'past');
  await pick("didn't play");
  await select('mode', 'be');
  await select('person', 'They');
  await pick("weren't");
  assert.equal(await page.getAttribute('[data-build-no] button', 'data-neg-say'), "They weren't at the basketball court yesterday.");
  await select('mode', 'can');
  assert.ok(await page.isHidden('[data-build-time]'));
  await pick("can't play");
  await select('mode', 'play');
  assert.ok(await page.isChecked('input[name="neg-time"][value="past"]'));
}

async function quiz(page) {
  const card = page.locator('[data-neg-question]:visible');
  const choose = () => card.locator('[data-neg-option][data-hint=""]').click();
  await page.click('[data-neg-kind=listen]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await card.locator('[data-neg-listen]').click();
    assert.equal(await card.locator('[data-neg-transcript]').evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-neg-kind=fill]');
  const seen = new Set();
  for (let i = 0; i < 24; i++) {
    const id = await card.getAttribute('data-neg-question');
    seen.add(id);
    if (['fish', 'apples', 'school-now'].includes(id)) {
      const wrong = card.locator('[data-neg-option]:not([data-hint=""])');
      await wrong.first().click();
      assert.equal(await card.locator('[data-wrong]').count(), 1, id);
      const hint = await card.locator('[data-neg-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await card.locator('[data-neg-feedback]').innerText(), hint);
      const link = card.locator('[data-neg-review]');
      const target = await link.getAttribute('href');
      await link.click();
      assert.ok(await page.isVisible(target));
      if (id === 'fish') {
        await page.click('[data-neg-pairs] a[href="#pair-person"]');
        assert.ok(await page.isVisible('#pair-person [data-neg-return]'));
      }
      await page.locator('[data-neg-return]').press('Enter');
      await page.waitForSelector('[data-neg-question] h3:focus');
      assert.equal(await card.locator('[data-wrong]').count(), 2);
      assert.equal(await card.getAttribute('data-neg-question'), id);
    }
    if (await card.getAttribute('data-kind') === 'listen') {
      await card.locator('[data-neg-listen]').click();
      assert.equal(await page.evaluate(() => window.spoken), await card.locator('[data-neg-transcript] p').textContent());
    }
    await choose();
    assert.ok(await card.locator('[data-neg-answer]').isVisible());
    if (i < 23) await page.click('[data-neg-next]');
  }
  assert.equal(seen.size, 24);
  assert.match(await page.innerText('[data-neg-complete]'), /24 道全部完成/);
  assert.match(await page.innerText('[data-neg-stats]'), /首次答对 21 · 已订正 3/);
  await page.click('[data-neg-missed]');
  assert.match(await page.innerText('[data-neg-progress]'), /0 \/ 3/);
  await choose();
  await page.click('[data-neg-all]');
  assert.match(await page.innerText('[data-neg-progress]'), /24 \/ 24/);
  await card.locator('[data-neg-retry]').click();
  assert.match(await page.innerText('[data-neg-stats]'), /首次答对 20 · 已订正 3/);
  await page.click('[data-neg-reset]');
  assert.match(await page.innerText('[data-neg-progress]'), /0 \/ 24/);
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({hasTouch: true, reducedMotion: 'reduce', viewport: {width: 1366, height: 950}});
    const errors = [];
    page.setDefaultTimeout(10000);
    page.setDefaultNavigationTimeout(30000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
    await open(page, '#pair-person');
    await lessons(page);
    await cups(page);
    await page.setViewportSize({width: 320, height: 646});
    await page.goto('about:blank');
    await open(page, '#quiz');
    await page.waitForFunction(() => {
      const img = document.querySelector('.neg-dialogue img');
      return img.complete && img.naturalWidth > 0;
    });
    const top = (await page.locator('#quiz').boundingBox()).y;
    assert.ok(top >= 0 && top < 100, '课文图片加载后，练习标题位置为 ' + top);
    await page.goto('about:blank');
    await open(page, '#observe');
    await page.locator('[data-neg-spot=no]').tap();
    await page.waitForSelector('[data-neg-spot=no][aria-pressed=true]');
    assert.equal(await page.evaluate(() => window.spoken), 'No!');
    const drawing = await page.locator('.neg-scene').boundingBox();
    assert.ok(drawing.y >= 0 && drawing.y + drawing.height <= 646, '点最后一句仍能看到小安');
    await page.setViewportSize({width: 390, height: 844});
    await page.goto('about:blank');
    await open(page);
    await cups(page);
    await build(page);
    await quiz(page);
    for (const width of [320, 390, 768, 900, 1080, 1440]) {
      await page.setViewportSize({width, height: 900});
      for (const theme of ['light', 'dark', 'warm']) {
        await page.evaluate(theme => window.StudyReading.setPreferences({theme, size: theme === 'dark' ? 'large' : 'medium'}), theme);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + ' ' + theme);
      }
    }
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 320, height: 740}});
    await plain.goto(url);
    await plain.locator('#builder noscript summary').click();
    for (const [selector, count] of [['.neg-solution', 2], ['[data-neg-spot]', 4], ['.nb-examples li', 15],
      ['.neg-pair', 7], ['#quiz noscript li', 24], ['[data-neg-line]', 3]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.ok(await plain.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const lines = await page.locator('[data-neg-line] [lang="en"]').allTextContents();
    await page.locator('#reading .neg-more').click();
    const story = page.locator('#english-dialogues .dialogue-card').filter({hasText: '小鸡学本领'});
    const text = await story.innerText();
    assert.equal(lines.length, 3);
    for (const line of lines) assert.ok(text.includes(line), line);
    assert.deepEqual(errors, []);
    console.log(engine + ' 两杯问答、四种表情、缩写、搭配、对照、变句、课文、24 题和错题、窄屏及无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
