/* 本地访客回归。模拟成功、被取消和缺少语音的设备，核对传给点读的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/english-go/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';

async function checkLessons(page) {
  await page.goto(url + '?demo=visit&route=ing&ref=study#routes');
  assert.equal(new URL(page.url()).hash, '#routes');
  assert.ok(await page.isVisible('#route-ing'));
  assert.ok(await page.isVisible('#demo-visit'));
  await page.locator('#tab-ing').press('End');
  assert.ok(await page.isVisible('#route-by'));
  await page.locator('#tab-by').press('ArrowRight');
  assert.ok(await page.isVisible('#route-adverb'));
  await page.locator('#tab-adverb').press('ArrowLeft');
  await page.locator('#tab-by').press('Home');
  await page.click('#tab-purpose');
  await page.reload();
  assert.equal(new URL(page.url()).hash, '#routes');
  assert.equal(new URL(page.url()).searchParams.get('ref'), 'study');
  assert.ok(await page.isVisible('#route-purpose'));
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, options) => {
      window.spoken = text;
      if (window.failure) options.onerror({error: window.failure});
      else options.onend();
    };
  });
  const scenes = page.locator('.go-scene');
  await page.click('[data-go-cover]');
  assert.equal(await page.locator('.go-english:visible').count(), 0);
  for (let i = 0; i < 3; i++) {
    const scene = scenes.nth(i);
    await scene.click();
    assert.equal(await page.locator('.go-english:visible').count(), i + 1);
    assert.equal(await page.evaluate(() => window.spoken), await scene.locator('.go-english').textContent());
  }
  assert.equal(await page.getAttribute('[data-go-cover]', 'aria-pressed'), 'false');
  for (const id of ['study', 'visit']) {
    await page.click('[data-go-demo=' + id + ']');
    await page.click('#demo-' + id + ' .go-sentence');
    assert.equal(await page.evaluate(() => window.spoken), 'I go to ' + (id === 'visit' ? 'the ' : '') + 'school at seven.');
  }
  assert.equal(await page.innerText('#demo-visit mark'), 'the');
  await page.click('#demo summary');
  await page.click('#demo .go-table [data-go-say="go to hospital"]');
  assert.equal(await page.evaluate(() => window.spoken), 'go to hospital');
  for (const key of ['adverb', 'purpose', 'place', 'ing', 'for-on', 'by']) {
    await page.click('#tab-' + key);
    const panel = page.locator('[data-go-panel]:visible');
    assert.equal(await panel.getAttribute('id'), 'route-' + key);
    const spoken = await panel.evaluate(el => [...el.querySelectorAll('[data-go-say]')].map(button => {
      button.click();
      return [window.spoken, button.querySelector('[lang=en]').textContent];
    }));
    assert.equal(spoken.length, 5);
    for (const [read, seen] of spoken) assert.equal(read, seen);
  }
  const images = await page.evaluate(async () => {
    const list = [...document.querySelectorAll('.go img')];
    await Promise.all(list.map(el => { el.loading = 'eager'; return el.decode(); }));
    return [...new Set(list.map(el => el.src))];
  });
  assert.equal(images.length, 10);
  assert.ok(images.every(src => src.startsWith(new URL('/static/english_go/photos/', url).href)));
  await page.click('#route-by [href="#credit-bus"]');
  assert.ok(await page.isVisible('#credit-bus'));
  await page.click('#reading summary');
  assert.ok(await page.isVisible('#reading details p'));
}

async function builder(page) {
  const select = (group, value) => page.locator('#builder input[name="go-' + group + '"][value="' + value + '"]').check();
  const result = page.locator('#builder [data-go-say]');
  async function verify(expected) {
    await result.click();
    assert.equal(await page.evaluate(() => window.spoken), expected);
    assert.equal(await result.locator('[lang=en]').textContent(), expected);
  }
  await verify('I often go to school by bus.');
  await select('subject', 'She');
  await verify('She often goes to school by bus.');
  await select('time', 'yesterday');
  await select('via', 'bike');
  await verify('She went to school by bike yesterday.');
  await select('place', 'walk');
  assert.ok(await page.isHidden('[data-builder-via]'));
  await select('time', 'tomorrow');
  await verify('She will go for a walk tomorrow.');
  await select('place', 'home');
  await verify('She will go home by bike tomorrow.');
  assert.ok(await page.isVisible('[data-builder-mode=bike]'));
}

async function practice(page) {
  const card = page.locator('[data-go-question]:visible');
  const choose = () => card.evaluate(el => [...el.querySelectorAll('[data-go-choice]')]
    .find(button => button.dataset.goChoice === el.dataset.answer).click());
  await page.click('[data-go-kind=listen]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await card.locator('[data-go-listen]').click();
    assert.equal(await card.locator('[data-go-transcript]').evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-go-kind=look]');
  const wrong = card.locator('[data-go-choice]:not([data-hint=""])');
  await wrong.first().click();
  const firstHint = await card.locator('[data-go-feedback]').textContent();
  await wrong.last().click();
  assert.notEqual(await card.locator('[data-go-feedback]').textContent(), firstHint);
  await card.locator('.gp-review summary').click();
  await card.locator('[data-go-review]').click();
  assert.ok(await page.isVisible('#route-adverb'));
  await page.click('[data-go-return]');
  assert.equal(await card.locator('[data-mistake]').count(), 2);
  assert.equal(new URL(page.url()).hash, '#practice');
  const used = new Set();
  for (let i = 0; i < 18; i++) {
    used.add(await card.getAttribute('data-go-question'));
    if (await card.getAttribute('data-kind') === 'listen') {
      await card.locator('[data-go-listen]').click();
      assert.equal(await page.evaluate(() => window.spoken), await card.locator('[data-go-transcript] p').textContent());
    }
    await choose();
    assert.ok(await card.locator('.gp-answer').isVisible());
    if (i < 17) await page.click('[data-go-next]');
  }
  assert.equal(used.size, 18);
  assert.match(await page.innerText('[data-go-stats]'), /首次答对 17 · 已订正 1/);
  assert.match(await page.innerText('[data-go-complete]'), /18 道全部完成/);
  await page.click('[data-go-missed]');
  assert.match(await page.innerText('[data-go-score]'), /0 \/ 1/);
  await choose();
  assert.match(await page.innerText('[data-go-complete]'), /错题练完/);
  await page.click('[data-go-all]');
  assert.match(await page.innerText('[data-go-score]'), /18 \/ 18/);
  await card.locator('[data-go-retry]').click();
  assert.match(await page.innerText('[data-go-score]'), /17 \/ 18/);
  assert.match(await page.innerText('[data-go-stats]'), /首次答对 16 · 已订正 1/);
  await choose();
  assert.match(await page.innerText('[data-go-stats]'), /首次答对 17 · 已订正 1/);
  await page.click('[data-go-reset]');
  assert.match(await page.innerText('[data-go-score]'), /0 \/ 18/);
  assert.ok(await page.isHidden('[data-go-missed]'));
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 960}});
    const errors = [];
    page.setDefaultTimeout(5000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
    await checkLessons(page);
    await page.setViewportSize({width: 390, height: 844});
    await builder(page);
    await practice(page);
    for (const width of [320, 390, 768, 900, 1080, 1440]) {
      await page.setViewportSize({width, height: 900});
      for (const theme of ['light', 'dark', 'warm']) {
        await page.evaluate(theme => window.StudyReading.setPreferences({theme, size: theme === 'dark' ? 'large' : 'medium'}), theme);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + ' ' + theme);
      }
    }
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 320, height: 740}});
    await plain.goto(url);
    assert.equal(await plain.locator('[data-go-demo-panel]:visible').count(), 2);
    assert.equal(await plain.locator('[data-go-panel]:visible').count(), 6);
    assert.equal(await plain.locator('#builder .go-sentence:visible').count(), 4);
    assert.equal(await plain.locator('#practice noscript li').count(), 18);
    assert.ok(await plain.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
    console.log(engine + ' go 出门指南深链接、实景、点读、拼句、18 题、错题回看、主题和无脚本检查通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
