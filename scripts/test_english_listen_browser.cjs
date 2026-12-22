/* 访客只读回归。用可控的浏览器音频回调检查重听、中断和失败，不依赖本机发音人。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const baseURL = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';

async function checkLayout(page, selector) {
  for (const width of [320, 390, 820, 1440, 1080]) {
    await page.setViewportSize({width, height: Math.round(width * 16 / 9)});
    const overflow = await page.evaluate(async selector => {
      StudyReading.setPreferences(innerWidth === 1080 ? {theme: 'light', size: 'medium'} : {theme: 'dark', size: 'large'}, false);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return [document.documentElement, ...document.querySelectorAll(selector)]
        .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName);
    }, selector);
    assert.deepEqual(overflow, [], page.url() + ' ' + width);
  }
}

async function contrasts(page) {
  await page.goto('/phonetics/#group-contrasts');
  const cards = page.locator('.ph-contrast-card');
  assert.equal(await cards.count(), 8);
  for (const card of await cards.all()) {
    const listen = card.locator('[data-guess-listen]');
    const choices = card.locator('.ph-guess-choice');
    const note = card.locator('.ph-guess [role=status]');
    await listen.press('Enter');
    assert.equal(await choices.first().isDisabled(), true);
    const src = await page.evaluate(() => window.sample.src);
    const answer = (await card.locator('[data-audio]').evaluateAll(nodes => nodes.map(n => n.dataset.audio))).indexOf(src);
    assert.notEqual(answer, -1);
    await page.evaluate(() => window.sample.onended());
    await listen.click();
    assert.equal(await page.evaluate(() => window.sample.src), src);
    await page.evaluate(() => window.sample.onended());
    await choices.nth(answer).press('Enter');
    assert.match(await note.textContent(), /听对了/);
    assert.equal(await choices.first().isVisible(), false);
  }
  const first = cards.first();
  const listen = first.locator('[data-guess-listen]');
  const note = first.locator('.ph-guess [role=status]');
  await listen.click();
  await page.evaluate(() => window.sample.onerror());
  assert.match(await note.textContent(), /没能播放/);
  assert.equal(await first.locator('.ph-guess-choice').first().isDisabled(), true);
  assert.equal(await page.evaluate(() => window.spoken.length), 0);
  await listen.click();
  await first.locator('[data-say]').first().click();
  assert.match(await note.textContent(), /声音已停止/);
  await checkLayout(page, '.ph-guess, .ph-contrast-card');
}

async function checkListenButton(page, selector) {
  const button = page.locator(selector);
  assert.ok(await button.evaluate(el =>
    el.clientHeight > 0 && el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1
  ), selector + ' 的文字应完整显示在按钮内');
  await button.click();
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), await button.getAttribute('data-say'));
}

async function spelling(page) {
  await page.goto('/words/tree/?branch=spelling-ight');
  await checkListenButton(page, '.family-memory-listen');
  await page.locator('.family-memory-flip').first().click();
  await page.click('[data-family-view=spell]');
  assert.equal(await page.isVisible('#tree-panel'), false);
  assert.equal(await page.isVisible('[data-family-deck]'), false);
  assert.equal(await page.isDisabled('[data-family-next]'), true);
  const starts = page.locator('[data-spell-options] button');
  assert.deepEqual((await starts.allTextContents()).sort(), ['br', 'fl', 'l', 'n', 'r']);
  await checkLayout(page, '.tree-board, .family-spell, [data-spell-options]');
  const seen = new Set();
  for (let i = 0; i < 5; i++) {
    assert.equal(await starts.first().isDisabled(), true);
    assert.ok((await page.textContent('[data-spell-turn]')).includes(i % 2 ? '家长' : '孩子'));
    await page.press('[data-spell-listen]', 'Enter');
    const word = await page.evaluate(() => window.spoken.at(-1).text);
    assert.ok(!seen.has(word));
    seen.add(word);
    const index = (await starts.allTextContents()).findIndex(start => start + 'ight' === word);
    assert.notEqual(index, -1);
    await starts.nth((index + 1) % 5).click();
    assert.match(await page.textContent('[data-spell-feedback]'), /再听/);
    await page.click('[data-spell-listen]');
    assert.equal(await page.evaluate(() => window.spoken.at(-1).text), word);
    await starts.nth(index).press('Enter');
    assert.equal(await page.textContent('[data-spell-word]'), word);
    await page.press('[data-spell-next]', 'Enter');
  }
  await page.click('[data-spell-listen]');
  await page.evaluate(() => window.spoken.at(-1).onerror());
  assert.match(await page.textContent('[data-spell-feedback]'), /中文拼词/);
  await page.click('[data-family-view=memory]');
  assert.equal(await page.isVisible('#tree-panel'), true);
  assert.match(await page.textContent('[data-family-progress]'), /1／5/);
  await page.click('[data-family-view=spell]');
  await page.click('[data-spell-listen]');
  await page.click('[data-family-prev]');
  await page.evaluate(() => window.spoken.at(-1).onerror());
  assert.match(await page.textContent('[data-spell-feedback]'), /听一听/);
  await page.click('[data-spell-hint]');
  assert.match(await page.textContent('[data-spell-feedback]'), /中文提示/);
  assert.equal(await starts.first().isEnabled(), true);
  await page.click('[data-family-view=outline]');
  assert.equal(await page.isVisible('[data-tree-outline]'), true);
  await page.goto('/words/tree/?root=spelling&word=cat');
  assert.equal(await page.isVisible('#tree-panel .tree-word-card'), true);
  await page.goto('/words/tree/?root=morphology&entry=prefix-un-unhappy');
  await checkListenButton(page, '.morph-example .say-chip');
}

async function relay(page) {
  await page.goto('/plurals/#transform');
  const part = name => page.locator('[data-transform-' + name + ']');
  await part('flip').click();
  const original = await part('word').textContent();
  await part('relay').click();
  const list = page.locator('[data-plural-relay-list]');
  assert.equal(await list.locator('li').count(), 5);
  assert.equal(await list.locator('b').count(), 0);
  assert.equal(await page.isVisible('[data-plural-round]'), false);
  assert.equal(await page.locator('[data-plural-card]:visible').count(), 0);
  await page.evaluate(() => document.body.dispatchEvent(new KeyboardEvent('keydown', {key: '1', bubbles: true})));
  const seen = new Set();
  let review;
  for (let i = 0; i < 5; i++) {
    const singular = await part('word').textContent();
    assert.ok(!seen.has(singular));
    seen.add(singular);
    assert.ok((await part('turn').textContent()).includes(i % 2 ? '家长' : '孩子'));
    assert.equal(await part('next').isDisabled(), true);
    await part('flip').press('Enter');
    assert.ok((await list.locator('[aria-current]').textContent()).includes(singular));
    if (i === 0) {
      review = singular;
      await part('again').click();
      assert.match(await list.locator('[aria-current]').textContent(), /再练/);
      await checkLayout(page, '.plural-transform, .plural-transform-card, .plural-transform-actions');
    }
    if (i < 4) await part('next').click();
  }
  assert.match(await part('progress').textContent(), /已变身 5／5/);
  await part('review').click();
  assert.equal(await list.locator('li').count(), 1);
  assert.equal(await part('word').textContent(), review);
  assert.match(await part('progress').textContent(), /已变身 0／1/);
  await part('flip').click();
  await part('restart').click();
  assert.match(await part('progress').textContent(), /已变身 0／5/);
  await part('relay').click();
  assert.equal(await part('word').textContent(), original);
  assert.match(await part('progress').textContent(), /已变身 1／27/);
  assert.equal(await page.isVisible('[data-plural-round]'), true);
  assert.equal(await page.textContent('[data-plural-asked]'), '0');
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({baseURL, viewport: {width: 1080, height: 1920}, reducedMotion: 'reduce'});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => {
      const request = route.request();
      if (request.method() !== 'GET') errors.push(request.method() + ' ' + request.url());
      if (request.method() !== 'GET' || new URL(request.url()).origin !== new URL(baseURL).origin) return route.abort();
      return route.continue();
    });
    await page.addInitScript(() => {
      window.spoken = [];
      window.Audio = class {
        constructor(src) { this.src = src; }
        async play() { window.sample = this; }
        pause() {}
      };
      window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
      Object.defineProperty(window, 'speechSynthesis', {value: {
        speak: utterance => window.spoken.push(utterance), cancel() {}, getVoices() { return []; },
      }});
    });
    for (const run of [contrasts, spelling, relay]) {
      await run(page);
      assert.deepEqual(errors, []);
      console.log(engine, run.name, 'OK');
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
