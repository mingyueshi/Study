/* 英语专题共用的桌面回归。只读访问，模拟设备朗读成功和失败。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const topics = [
  ['prepositions', 'prep', 'observe', ['in', 'on', 'at']],
  ['go', 'go', 'observe', ['go', 'goes', 'went', 'gone', 'going']],
  ['looking', 'lk', 'find', ['look', 'see', 'watch', 'read', 'visit', 'stare']],
  ['negation', 'neg', 'cups', ["don't", "didn't", 'not', 'no']],
  ['speaking', 'sp', 'sports', ['say', 'tell', 'speak', 'talk']],
  ['good', 'sp', 'studio', ['good', 'nice', 'well', 'fine', 'great']],
  ['cut', 'sp', 'board', ['cut', 'slice', 'chop', 'dice', 'peel']],
  ['melt', 'sp', 'lab', ['melt', 'freeze', 'dissolve', 'evaporate', 'condense']],
  ['rise', 'sp', 'field', ['rise', 'raise', 'fall', 'lower', 'drop']],
  ['pour', 'sp', 'lab', ['pour', 'fill', 'spill', 'empty', 'flow']],
  ['open', 'sp', 'room', ['open', 'close', 'lock', 'turn on', 'turn off']],
  ['buy', 'sp', 'trade', ['buy', 'sell', 'pay', 'cost', 'spend']],
  ['catch', 'sp', 'bus', ['leave', 'arrive', 'wait', 'catch', 'miss']],
  ['cook', 'sp', 'kitchen', ['cook', 'boil', 'steam', 'fry', 'bake']],
  ['directions', 'sp', 'route', ['walk', 'turn', 'cross', 'pass', 'stop']],
  ['clean', 'sp', 'desk', ['tidy', 'clean', 'wash', 'wipe', 'sweep']],
  ['grow', 'sp', 'crop', ['plant', 'grow', 'pick', 'harvest']],
  ['win', 'sp', 'score', ['win', 'beat', 'lose', 'tie']],
  ['make', 'sp', 'garden', ['do', 'make', 'build', 'create']],
  ['learn', 'sp', 'keys', ['learn', 'study', 'teach', 'practice']],
  ['find', 'sp', 'trail', ['look for', 'find', 'find out', 'search']],
  ['senses', 'sp', 'observe', ['look', 'sound', 'smell', 'taste', 'feel']],
  ['wear', 'sp', 'stages', ['put on', 'wear', 'take off', 'dress']],
  ['borrow', 'sp', 'exchange', ['borrow', 'lend', 'keep', 'return']],
  ['bring', 'sp', 'trips', ['bring', 'take', 'carry', 'fetch']],
];

async function layout(page, topic) {
  for (const [width, height] of [[1080, 1920], [1920, 1080]]) {
    await page.setViewportSize({width, height});
    for (const [theme, size] of [['dark', 'large'], ['warm', 'medium'], ['light', 'medium']]) {
      const overflow = await page.evaluate(async ({theme, size}) => {
        window.StudyReading.setPreferences({theme, size});
        await document.fonts.ready;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const elements = [document.documentElement, ...document.querySelectorAll(
          '#overview, #overview *, #extensions, #extensions *')];
        return elements.filter(el => el.clientWidth > 1 && el.scrollWidth > el.clientWidth + 1)
          .map(el => [el.tagName, el.className, el.clientWidth, el.scrollWidth]);
      }, {theme, size});
      assert.deepEqual(overflow, [], [topic, width, theme, JSON.stringify(overflow)].join(' '));
      assert.ok(await page.locator('#overview thead').evaluate(header => header.offsetHeight > 1));
    }
  }
}

async function speech(page, prefix) {
  const say = 'data-' + prefix + '-say';
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, options) => {
      window.spoken = [text, options.lang];
      if (window.failure) options.onerror({error: 'not-supported'});
      else options.onend();
    };
  });
  for (const button of await page.locator('#overview button, #extensions button').all()) {
    const text = await button.getAttribute(say);
    assert.ok(text);
    await button.press('Enter');
    assert.deepEqual(await page.evaluate(() => window.spoken), [text, 'en-US']);
  }
  const word = page.locator('.overview-word').first();
  const feedback = page.locator('#overview [data-' + prefix + '-audio]');
  await page.evaluate(() => { window.failure = true; });
  await word.click();
  assert.match(await feedback.innerText(), /暂时无法点读/);
  await page.evaluate(() => { window.failure = false; });
  await word.click();
  assert.equal(await feedback.innerText(), '');
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1080, height: 1920}, reducedMotion: 'reduce'});
    const errors = [];
    page.setDefaultTimeout(10000);
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.method() + ' ' + req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.status() + ' ' + res.url()); });
    for (const [name, prefix, first, words] of topics) {
      const url = new URL('/english-' + name + '/', base).href;
      assert.equal((await page.goto(url)).status(), 200);
      assert.equal(await page.locator('#overview + section').getAttribute('id'), first);
      assert.deepEqual(await page.locator('#overview tbody th b').allTextContents(), words);
      assert.equal(await page.locator('#overview .overview-ipa').count(), words.length + (name === 'looking' ? 1 : 0));
      assert.equal(await page.locator('#extensions article').count(), 2);
      assert.equal(await page.locator('#extensions button').count(), 4);
      await layout(page, name);
      await speech(page, prefix);
      const nav = page.locator('nav[aria-label="本页目录"]');
      assert.equal(await nav.locator('a').first().getAttribute('href'), '#overview');
      for (const id of ['extensions', first, 'overview']) {
        await nav.locator('a[href="#' + id + '"]').click();
        await page.waitForURL(url + '#' + id);
        await page.waitForFunction(id => {
          const bounds = document.getElementById(id).getBoundingClientRect();
          return bounds.top >= 0 && bounds.top < innerHeight;
        }, id);
      }
      console.log(engine, name, '桌面竖屏和宽屏、三种主题、点读和目录均通过');
    }
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
