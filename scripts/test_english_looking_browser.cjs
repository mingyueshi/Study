/* “看”专题只读回归。没有扬声器时也可以验证送去朗读的英文和失败处理。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-looking/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function open(page, hash = '') {
  await page.goto(url + hash);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function findAnimals(page) {
  const scene = page.locator('[data-lk-find]:visible');
  const photo = scene.locator('button[data-lk-landscape]');
  const ring = scene.locator('[data-lk-ring]');
  for (const [id, x, y] of [['bird', .34, .38], ['butterfly', .55, .55], ['frog', .5, .5]]) {
    await page.click('[data-lk-animal=' + id + ']');
    await page.waitForFunction(() => {
      const img = document.querySelector('[data-lk-find]:not([hidden]) [data-lk-landscape] img');
      return img.complete && img.naturalWidth > 0;
    });
    const size = await photo.boundingBox();
    await photo.tap({position: {x: 10, y: 10}});
    assert.match(await scene.locator('[data-lk-find-status]').innerText(), /再找找/);
    await scene.locator('[data-lk-hint]').click();
    assert.ok(await scene.locator('[data-lk-clue]').isVisible());
    await photo.tap({position: {x: x * size.width, y: y * size.height}});
    assert.ok(await ring.isVisible(), id);
    await scene.locator('[data-lk-found] button').click();
    assert.ok((await page.evaluate(() => window.spoken)).includes(id));
    await scene.locator('[data-lk-restart]').click();
    assert.ok(await ring.isHidden());
  }
  await page.click('[data-lk-animal=bird]');
  await photo.press('ArrowLeft');
  await photo.press('Enter');
  assert.ok(await ring.isVisible());
  await scene.locator('[data-lk-next-animal]').click();
  assert.equal(await scene.getAttribute('data-lk-find'), 'butterfly');
  await scene.locator('[data-lk-show]').click();
  assert.ok(await ring.isVisible());
  await page.waitForFunction(() => {
    const rect = document.querySelector('[data-lk-find]:not([hidden]) [data-lk-ring]').getBoundingClientRect();
    return rect.top >= 0 && rect.bottom <= innerHeight;
  });
}

async function lessons(page) {
  await open(page, '#pair-read-look');
  const pair = page.locator('.lk-pair:visible');
  assert.equal(await pair.getAttribute('id'), 'pair-read-look');
  assert.equal(await pair.locator('img').count(), 1);
  await pair.locator('[data-lk-expand]').click();
  assert.ok(await page.isVisible('dialog[open] img'));
  await page.keyboard.press('Escape');
  assert.ok(await page.isHidden('dialog'));
  await page.click('[data-lk-all-pairs]');
  assert.equal(await pair.count(), 6);
  await page.click('[data-lk-pairs] a[href="#pair-tv-film"]');
  assert.equal(await pair.getAttribute('id'), 'pair-tv-film');
  assert.equal(await pair.locator('img').count(), 2);
  await pair.locator('summary').click();
  await pair.locator('.lk-credit').first().click();
  assert.ok(await page.isVisible('#credit-tv'));
  for (const key of ['look', 'see', 'watch', 'stare']) {
    const spot = page.locator('[data-lk-spot=' + key + ']');
    await spot.click();
    assert.equal(await page.evaluate(() => window.spoken), await spot.getAttribute('data-lk-say'));
    assert.equal(await page.textContent('[data-lk-scene] title'), await spot.getAttribute('data-lk-caption'));
    assert.equal(await page.getAttribute('[data-lk-view].is-on', 'data-lk-view'), key);
  }
  await page.click('[data-lk-filter=look]');
  await page.click('[data-lk-cover]');
  assert.equal(await page.locator('.lk-chips i:visible').count(), 0);
  await page.locator('[data-lk-chip=look] button').first().click();
  assert.equal(await page.locator('.lk-chips i:visible').count(), 1);
  await page.click('[data-lk-filter=all]');
  await page.click('[data-lk-cover]');
  assert.equal(await page.locator('.lk-chips i:visible').count(), 18);
  assert.equal(await page.evaluate(async () => {
    const images = [...document.querySelectorAll('.lk img')];
    await Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }));
    return new Set(images.map(img => img.src)).size;
  }), 15);
}

async function growth(page) {
  await page.locator('[data-growth-predict=flower]').press('Enter');
  assert.equal(await page.getAttribute('#growth', 'data-phase'), 'find');
  await page.click('[data-growth-find=root]');
  assert.ok(await page.innerText('[data-growth-feedback]'));
  await page.click('[data-growth-find=sprout]');
  await page.click('[data-growth-compare=one]');
  assert.equal(await page.locator('[data-growth-photo]:visible').count(), 1);
  await page.click('[data-growth-zoom]:visible');
  assert.equal(await page.locator('[data-growth-photo]:visible').count(), 3);
  await page.click('[data-growth-compare=all]');
  assert.equal(await page.getAttribute('#growth', 'data-phase'), 'speak');
  await page.click('[data-growth-cover]');
  assert.equal(await page.locator('#growth [data-lk-say]:visible').count(), 0);
  await page.click('[data-growth-cover]');
  await page.click('[data-growth-line=watch] button');
  assert.equal(await page.evaluate(() => window.spoken), 'And watch me grow.');
  await page.click('[data-growth-reset]');
  assert.equal(await page.getAttribute('#growth', 'data-phase'), 'predict');
}

async function quiz(page) {
  const card = page.locator('[data-lk-question]:visible');
  const choose = () => card.locator('[data-lk-option][data-hint=""]').click();
  await page.click('[data-lk-kind=listen]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await card.locator('[data-lk-listen]').click();
    assert.equal(await card.locator('[data-lk-transcript]').evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-lk-kind=fill]');
  const seen = new Set();
  for (let i = 0; i < 24; i++) {
    const id = await card.getAttribute('data-lk-question');
    seen.add(id);
    if (['board', 'way', 'aunt'].includes(id)) {
      const wrong = card.locator('[data-lk-option]:not([data-hint=""])');
      await wrong.first().click();
      assert.equal(await card.locator('[data-wrong]').count(), 1, id);
      const hint = await card.locator('[data-lk-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await card.locator('[data-lk-feedback]').innerText(), hint);
      const link = card.locator('[data-lk-review]');
      const target = await link.getAttribute('href');
      await link.click();
      assert.ok(await page.isVisible(target));
      if (id === 'board') {
        await page.click('[data-lk-pairs] a[href="#pair-map"]');
        assert.ok(await page.isVisible('#pair-map [data-lk-return]'));
      }
      await page.locator('[data-lk-return]').press('Enter');
      await page.waitForSelector('[data-lk-question] h3:focus');
      assert.equal(await card.locator('[data-wrong]').count(), 2);
      assert.equal(await card.getAttribute('data-lk-question'), id);
    }
    if (await card.getAttribute('data-kind') === 'listen') {
      await card.locator('[data-lk-listen]').click();
      assert.equal(await page.evaluate(() => window.spoken), await card.locator('[data-lk-transcript] p').textContent());
    }
    await choose();
    assert.ok(await card.locator('[data-lk-answer]').isVisible());
    if (i < 23) await page.click('[data-lk-next]');
  }
  assert.equal(seen.size, 24);
  assert.match(await page.innerText('[data-lk-complete]'), /24 道全部完成/);
  assert.match(await page.innerText('[data-lk-stats]'), /首次答对 21 · 已订正 3/);
  await page.click('[data-lk-missed]');
  assert.match(await page.innerText('[data-lk-progress]'), /0 \/ 3/);
  await choose();
  await page.click('[data-lk-all]');
  assert.match(await page.innerText('[data-lk-progress]'), /24 \/ 24/);
  await card.locator('[data-lk-retry]').click();
  assert.match(await page.innerText('[data-lk-stats]'), /首次答对 20 · 已订正 3/);
  await page.click('[data-lk-reset]');
  assert.match(await page.innerText('[data-lk-progress]'), /0 \/ 24/);
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({hasTouch: true, reducedMotion: 'reduce', viewport: {width: 1366, height: 950}});
    const errors = [];
    page.setDefaultTimeout(6000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
    await lessons(page);
    await findAnimals(page);
    await page.setViewportSize({width: 390, height: 844});
    await page.goto('about:blank');
    await open(page, '#find');
    await findAnimals(page);
    await growth(page);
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
    for (const [selector, count] of [['[data-lk-find]', 3], ['[data-lk-spot]', 4], ['[data-growth-photo]', 3],
      ['.lk-pair', 6], ['#quiz noscript li', 24]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.ok(await plain.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.locator('#growth .lk-growth-book').click();
    const song = page.locator('#english-dialogues .dialogue-card').filter({hasText: '小种子之歌'});
    assert.match(await song.innerText(), /Look at my roots\./);
    assert.match(await song.innerText(), /And watch me grow\./);
    assert.deepEqual(errors, []);
    console.log(engine + ' 找动物、四道目光、小种子、点读、对照、24 题与错题、窄屏和无脚本验收通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
