/* 访客只读回归。用语音替身核实英文内容，并模拟设备没有可用发音人的情况。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-prepositions/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function interactions(page) {
  const click = selector => page.locator(selector).click();
  await page.goto(url + '#pair-wall');
  await page.evaluate(() => {
    window.spoken = [];
    window.SpeechKit.speak = (text, options) => {
      window.spoken.push(text);
      if (window.noSound) options.onerror({error: 'not-supported'});
      else options.onend();
    };
  });
  const spoken = () => page.evaluate(() => window.spoken.at(-1));
  assert.equal(await page.locator('.prep-pair:visible').getAttribute('id'), 'pair-wall');
  await click('#pair-wall summary >> nth=0');
  assert.equal(await page.locator('#pair-wall .prep-photo span').first().evaluate(el => getComputedStyle(el).position), 'absolute');
  await click('[data-pairs-all]');
  assert.equal(await page.locator('.prep-pair:visible').count(), 10);
  await click('.prep-pair-menu [href="#pair-tree"]');
  assert.equal(await page.locator('.prep-pair:visible').getAttribute('id'), 'pair-tree');
  await click('[href="#credit-bird"]');
  assert.ok(await page.isVisible('#credit-bird'));
  await page.locator('[data-prep-spot=lid]').press('Enter');
  assert.equal(await spoken(), 'The cat is on the box.');
  assert.ok(await page.isVisible('.ps-lid'));
  for (const mode of ['look', 'listen']) {
    await click('[data-cat-mode=' + mode + ']');
    const seen = new Set();
    for (let i = 0; i < 4; i++) {
      if (mode === 'listen') assert.equal(await spoken(), await page.textContent('[data-cat-script]'));
      const spot = await page.evaluate(listen => {
        const key = listen ? document.querySelector('[data-cat-script]').textContent : document.querySelector('.prep-scene title').textContent;
        return [...document.querySelectorAll('[data-prep-spot]')].find(button =>
          (listen ? button.dataset.instruction : button.querySelector('.prep-zh').textContent) === key).dataset;
      }, mode === 'listen');
      seen.add(spot.prepSpot);
      await click(mode === 'look' ? '[data-cat-word=' + spot.word + ']' : '[data-cat-target=' + spot.prepSpot + ']');
      assert.ok(await page.isVisible('[data-cat-solved]'));
      await click('[data-cat-read]');
      assert.equal(await spoken(), spot.prepSay);
      await click('[data-cat-next]');
    }
    assert.equal(seen.size, 4);
  }
  await click('[data-cat-mode=learn]');
  for (const id of ['month', 'day', 'clock', 'year']) {
    await click('[data-prep-level=' + id + ']');
    const marked = await page.locator('.prep-frame-head b').evaluateAll(labels =>
      labels.filter(el => getComputedStyle(el).textDecorationLine === 'underline').map(el => el.parentNode.dataset.prepFrameLabel));
    assert.deepEqual(marked, [id]);
  }
  for (const scene of ['museum','facade','bus','taxi','train','plane','bike','car']) {
    await click('[data-lab-choice=' + scene + ']');
    assert.ok(await page.isVisible('[data-lab-view=' + scene + ']'));
  }
  await page.selectOption('#lab-day', '31');
  await page.selectOption('#lab-month', '2');
  assert.equal(await page.inputValue('#lab-day'), '28');
  await click('[data-lab-meet]');
  assert.match(await spoken(), /Saturday, February 28th/);
  await page.locator('#lab-arrival').press('End');
  assert.ok(await page.isVisible('[data-lab-result=missed]'));
  await page.locator('#lab-departure').press('End');
  assert.ok(await page.isVisible('[data-lab-result=late]'));
  await page.locator('#lab-arrival').press('ArrowLeft');
  assert.ok(await page.isVisible('[data-lab-result=caught]'));
  await page.evaluate(() => { window.noSound = true; });
  await click('#no-prep [data-prep-say="next Monday"]');
  assert.match(await page.innerText('#no-prep [data-prep-audio]'), /暂时无法点读/);
  await page.evaluate(() => { window.noSound = false; });
  await click('#no-prep [data-prep-say="next Monday"]');
  assert.equal(await page.innerText('#no-prep [data-prep-audio]'), '');
  const photoCount = await page.evaluate(async () => {
    const images = [...document.querySelectorAll('.prep img')];
    await Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }));
    return new Set(images.map(img => img.src)).size;
  });
  assert.equal(photoCount, 12);
}

async function practice(page) {
  const card = page.locator('[data-prep-question]:visible');
  const wrong = card.locator('[data-prep-option][data-hint]:not([data-hint=""])');
  await wrong.first().click();
  const clue = await card.locator('[data-prep-feedback]').innerText();
  await wrong.last().click();
  assert.notEqual(clue, await card.locator('[data-prep-feedback]').innerText());
  await card.locator('.pq-review summary').click();
  await card.locator('[data-pq-link]').click();
  await page.locator('.pq-return').click();
  assert.equal(await card.locator('[data-wrong]').count(), 2);
  for (let i = 0; i < 24; i++) {
    if (await card.getAttribute('data-kind') === 'fix') await card.locator('[data-pq-error]').click();
    const key = await card.getAttribute('data-answer');
    await card.locator('[data-prep-option="' + key + '"]').click();
    assert.ok(await card.locator('[data-prep-answer]').isVisible());
    if (i < 23) await page.click('[data-prep-next]');
  }
  assert.match(await page.innerText('[data-pq-complete]'), /24 道全部完成/);
  assert.match(await page.innerText('[data-pq-score]'), /首次答对 23 .*已订正 1/);
  await page.click('[data-prep-missed]');
  assert.match(await page.innerText('[data-prep-progress]'), /0 \/ 1$/);
  await card.locator('[data-prep-option=in]').click();
  await page.click('[data-pq-back]');
  await page.click('[data-pq-group=look]');
  await card.locator('[data-prep-retry]').click();
  assert.match(await page.innerText('[data-prep-progress]'), /23 \/ 24/);
  assert.doesNotMatch(await page.innerText('#quiz'), /全部完成/);
  await page.click('[data-prep-reset]');
  assert.match(await page.innerText('[data-prep-progress]'), /0 \/ 24/);
  for (const answer of ['in', '', 'at', 'in', 'on']) {
    const stop = page.locator('[data-stop]:visible');
    await stop.locator('[data-trip-pick="' + answer + '"]').click();
    await stop.locator('[data-trip-next]').click();
  }
  assert.ok(await page.isVisible('[data-trip-retell]'));
  await page.click('[data-trip-reset]');
  assert.ok(await page.isVisible('[data-stop=morning] [data-trip-choices]'));
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 960}});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    await interactions(page);
    await page.setViewportSize({width: 390, height: 844});
    await practice(page);
    for (const [width, height] of [[320, 740], [390, 844], [820, 1100], [900, 1024], [1080, 1920], [1440, 900]]) {
      await page.setViewportSize({width, height});
      for (const theme of ['light', 'dark', 'warm']) {
        await page.evaluate(theme => window.StudyReading.setPreferences({theme, size: theme === 'dark' ? 'large' : 'medium'}), theme);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + ' ' + theme);
      }
    }
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 390, height: 844}});
    await plain.goto(url);
    assert.equal(await plain.locator('.prep-pair:visible').count(), 10);
    assert.equal(await plain.locator('#quiz noscript li').count(), 24);
    assert.equal(await plain.locator('[data-stop]:visible').count(), 5);
    assert.deepEqual(errors, []);
    console.log(engine + ' 时空指南交互、专题照片、练习、行程、主题和无脚本回归通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
