/* 说话动词专题只读回归。没有扬声器时也可以验证送去朗读的英文和失败处理。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-speaking/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function open(page, hash = '#sports') {
  assert.equal((await page.goto(url + hash)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function scenes(page) {
  for (const word of ['say', 'tell', 'speak', 'talk']) {
    const scene = page.locator('[data-sp-scene]:visible');
    assert.equal(await scene.getAttribute('data-sp-scene'), word);
    await scene.locator('[data-sp-pick]:not([data-sp-pick=' + word + '])').tap();
    assert.ok(await scene.locator('[data-sp-hint]').isVisible());
    await scene.locator('[data-sp-pick=' + word + ']').press('Enter');
    const answer = scene.locator('[data-sp-solution] .sp-sentence');
    assert.ok(await answer.isVisible());
    assert.equal(await page.evaluate(() => window.spoken), await answer.getAttribute('data-sp-say'));
    await scene.locator('[data-sp-next-scene]').click();
  }
  assert.equal(await page.locator('[data-sp-stop][data-done]').count(), 4);
  await page.locator('[data-sp-again]:visible').click();
  assert.equal(await page.locator('[data-sp-pick]:visible').count(), 2);
  assert.equal(await page.locator('[data-sp-stop][data-done]').count(), 3);
  assert.equal(await page.getAttribute('[data-sp-stop=race]', 'aria-label'), null);
  await page.locator('[data-sp-stop=coach]').tap();
  assert.ok(await page.isVisible('#scene-coach [data-sp-solution]'));
}

async function lessons(page) {
  const pair = page.locator('.sp-pair:visible');
  assert.equal(await pair.getAttribute('id'), 'pair-order');
  assert.equal(await pair.locator('img').count(), 1);
  await pair.locator('[data-sp-expand]').click();
  assert.ok(await page.isVisible('dialog[open] img'));
  await page.keyboard.press('Escape');
  assert.ok(await page.isHidden('dialog'));
  await page.click('[data-sp-all-pairs]');
  assert.equal(await pair.count(), 6);
  await page.click('[data-sp-pairs] a[href="#pair-story"]');
  assert.equal(await pair.locator('img').count(), 2);
  await pair.locator('summary').click();
  await pair.locator('.sp-credit').first().click();
  assert.ok(await page.isVisible('#credit-story'));
  for (const card of await page.locator('.sp-card').all()) {
    await card.locator('summary').click();
    const forms = card.locator('.sp-forms button');
    assert.equal(await forms.count(), 4);
    for (const button of await forms.all()) {
      await button.click();
      assert.equal(await page.evaluate(() => window.spoken), await button.locator('b').textContent());
    }
    await card.locator('summary').click();
  }
  await page.click('[data-sp-filter=tell]');
  await page.click('[data-sp-cover]');
  assert.equal(await page.locator('.sp-chips i:visible').count(), 0);
  await page.locator('[data-sp-chip=tell] button').first().click();
  assert.equal(await page.locator('.sp-chips i:visible').count(), 1);
  await page.click('[data-sp-filter=all]');
  await page.click('[data-sp-cover]');
  assert.equal(await page.locator('.sp-chips i:visible').count(), 16);
  for (const verse of await page.locator('.sp-verse').all()) {
    await verse.locator('[data-sp-guess]').press('Enter');
    const second = verse.locator('[data-sp-line] .sp-sentence');
    assert.equal(await page.evaluate(() => window.spoken), await second.getAttribute('data-sp-say'));
    await verse.locator('[data-sp-recite]').click();
    assert.ok(await second.isHidden());
  }
  assert.equal(await page.evaluate(async () => {
    const images = [...document.querySelectorAll('.sp img')];
    await Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }));
    return new Set(images.map(img => img.src)).size;
  }), 12);
  const ids = await page.locator('[id]').evaluateAll(els => els.map(e => e.id));
  assert.equal(new Set(ids).size, ids.length);
  for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(e => e.hash))) {
    assert.ok(ids.includes(hash.slice(1)), hash);
  }
}

async function relay(page) {
  const select = (name, value) => page.check('#relay input[name="relay-' + name + '"][value="' + value + '"]');
  const pick = word => page.click('[data-relay-tile="' + word + '"]');
  await pick('said');
  assert.match(await page.innerText('[data-relay-feedback]'), /过去式/);
  await page.click('[data-relay-hint]');
  assert.match(await page.innerText('[data-relay-feedback]'), /told/);
  await pick('told');
  await page.click('[data-relay-undo]');
  assert.ok(await page.isEnabled('[data-relay-tile=told]'));
  for (const [scene, action] of [['gate', 'meet at the gate'], ['coach', 'warm up first'], ['library', 'run in the library']]) {
    const link = scene === 'library' ? 'not to' : 'to';
    const command = scene === 'library' ? "Don't " + action : action[0].toUpperCase() + action.slice(1);
    await select('scene', scene);
    for (const who of ['us', 'me', 'the team']) {
      await select('person', who);
      await page.click('[data-relay-direct] button');
      assert.equal(await page.evaluate(() => window.spoken), 'Mr Li said to ' + who + ', "' + command + '."');
      for (const tile of ['told', who, link, action]) await pick(tile);
      await page.click('[data-relay-report] button');
      assert.equal(await page.evaluate(() => window.spoken), ['Mr Li told', who, link, action + '.'].join(' '));
      await page.click('[data-relay-retry]');
    }
  }
}

async function quiz(page) {
  const card = page.locator('[data-sp-question]:visible');
  const choose = () => card.locator('[data-sp-option][data-hint=""]').click();
  await page.click('[data-sp-kind=listen]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await card.locator('[data-sp-listen]').click();
    assert.equal(await card.locator('[data-sp-transcript]').evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-sp-kind=fill]');
  const seen = new Set();
  for (let i = 0; i < 24; i++) {
    const id = await card.getAttribute('data-sp-question');
    seen.add(id);
    if (['hello', 'wave', 'race'].includes(id)) {
      const wrong = card.locator('[data-sp-option]:not([data-hint=""])');
      await wrong.first().click();
      assert.equal(await card.locator('[data-wrong]').count(), 1, id);
      const hint = await card.locator('[data-sp-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await card.locator('[data-sp-feedback]').innerText(), hint);
      const link = card.locator('[data-sp-review]');
      const target = await link.getAttribute('href');
      await link.click();
      assert.ok(await page.isVisible(target));
      if (id === 'hello') {
        await page.click('[data-sp-pairs] a[href="#pair-order"]');
        assert.ok(await page.isVisible('#pair-order [data-sp-return]'));
      }
      await page.locator('[data-sp-return]').press('Enter');
      await page.waitForSelector('[data-sp-question] h3:focus');
      assert.equal(await card.locator('[data-wrong]').count(), 2);
      assert.equal(await card.getAttribute('data-sp-question'), id);
    }
    if (await card.getAttribute('data-kind') === 'listen') {
      await card.locator('[data-sp-listen]').click();
      assert.equal(await page.evaluate(() => window.spoken), await card.locator('[data-sp-transcript] p').textContent());
    }
    await choose();
    assert.ok(await card.locator('[data-sp-answer]').isVisible());
    if (i < 23) await page.click('[data-sp-next]');
  }
  assert.equal(seen.size, 24);
  assert.match(await page.innerText('[data-sp-complete]'), /24 道全部完成/);
  assert.match(await page.innerText('[data-sp-stats]'), /首次答对 21 · 已订正 3/);
  await page.click('[data-sp-missed]');
  assert.match(await page.innerText('[data-sp-progress]'), /0 \/ 3/);
  await choose();
  await page.click('[data-sp-all]');
  assert.match(await page.innerText('[data-sp-progress]'), /24 \/ 24/);
  await card.locator('[data-sp-retry]').click();
  assert.match(await page.innerText('[data-sp-stats]'), /首次答对 20 · 已订正 3/);
  await page.click('[data-sp-reset]');
  assert.match(await page.innerText('[data-sp-progress]'), /0 \/ 24/);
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
    await open(page, '#pair-order');
    await lessons(page);
    await scenes(page);
    await page.setViewportSize({width: 320, height: 646});
    await page.goto('about:blank');
    await open(page, '#quiz');
    await page.waitForFunction(() => {
      const img = document.querySelector('.sp-verse:last-child img');
      return img.complete && img.naturalWidth > 0;
    });
    const top = (await page.locator('#quiz').boundingBox()).y;
    assert.ok(top >= 0 && top < 100, '课文图片加载后，练习标题位置为 ' + top);
    await page.goto('about:blank');
    await page.setViewportSize({width: 390, height: 844});
    await page.goto('about:blank');
    await open(page);
    await scenes(page);
    await relay(page);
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
    await plain.locator('#relay noscript summary').click();
    for (const [selector, count] of [['[data-sp-solution]', 4], ['.relay-examples li', 9],
      ['.sp-pair', 6], ['#quiz noscript li', 24], ['[data-sp-line]', 2]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.ok(await plain.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const lines = await page.locator('.sp-verse .sp-sentence [lang=en]').allTextContents();
    await page.locator('#reading .sp-more').click();
    const story = page.locator('#english-dialogues .dialogue-card').filter({hasText: '心情歌谣'});
    const text = await story.innerText();
    assert.equal(lines.length, 4);
    for (const line of lines) assert.ok(text.includes(line), line);
    assert.deepEqual(errors, []);
    console.log(engine + ' 校运会、词形、搭配、对照、传话接力、课文、24 题和错题、窄屏及无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
