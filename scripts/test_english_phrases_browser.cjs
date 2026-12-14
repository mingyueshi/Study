/* 浏览器只向服务发访客 GET。选择题在浏览器内拦截上报，真实写入由 Django 隔离测试覆盖。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = new URL('/phrases/', process.argv[2] || 'http://127.0.0.1:8012').href;
const engine = process.argv[3] || 'chromium';
const round = '[data-phrases-round]';
const search = '[data-phrases-search]';

async function checkLayout(page) {
  const overflow = await page.evaluate(() => [
    document.documentElement, ...document.querySelectorAll('.phrase-main, .phrase-card, .phrase-option, #phrase-turn'),
  ].filter(node => node.scrollWidth > node.clientWidth + 1).map(node => node.className));
  assert.deepEqual(overflow, [], page.url());
}

async function chooseTopic(page) {
  await page.goto(base);
  await page.waitForSelector('[data-count="171"]');
  await page.click('[data-chip="u-shopping"]');
  await page.waitForSelector('[data-count="10"]');
  await page.waitForURL(url => url.searchParams.get('scenario') === 'u-shopping');
  const ids = new Set(await page.locator('[data-item]').evaluateAll(rows => rows.map(row => row.dataset.item)));
  assert.equal(ids.size, 10);
  for (let i = 0; i < 10; i++) {
    const id = await page.getAttribute(round, 'data-id');
    assert.ok(ids.delete(id), '购物练习本轮必须覆盖每句且不重复');
    if (i === 9) break;
    await page.click('.phrase-actions a');
    await page.waitForURL(url => url.searchParams.get('step') === String(i + 1));
  }
  await page.fill(search, 'notebook');
  await page.waitForSelector('[data-count="2"]');
  const previous = await page.getAttribute(round, 'data-id');
  await page.click('.phrase-actions a');
  await page.waitForURL(url => url.searchParams.get('step') === '1');
  const next = await page.getAttribute(round, 'data-id');
  assert.notEqual(previous, next);
  await page.reload();
  assert.equal(await page.getAttribute(round, 'data-id'), next);
  assert.equal(await page.inputValue(search), 'notebook');
  assert.equal(await page.getAttribute('[data-chip="u-shopping"]', 'aria-pressed'), 'true');
  await page.fill(search, '小票');
  await page.waitForSelector('[data-count="1"]');
  assert.match(await page.innerText('.phrase-actions'), /再练这句/);
  await page.fill(search, '找不到的词');
  await page.waitForSelector('[data-count="0"]');
  assert.ok(await page.isHidden(round));
  await page.fill(search, 'play sports');
  await page.click('[data-chip="u-sports"]');
  await page.waitForSelector('.phrase-card.collocation');
  assert.ok(await page.isHidden(round));
  assert.match(await page.innerText('#practice'), /搭配/);
  await page.click('[data-clear-search]');
  await page.waitForLoadState('domcontentloaded');
  await page.click('[data-chip="can"]');
  await page.waitForURL(url => url.searchParams.get('pattern') === 'can');
  const id = await page.getAttribute(round, 'data-id');
  assert.ok(await page.isVisible('[data-item="' + id + '"]'));
}

async function oral(page) {
  await page.click('[data-topic="u-shopping"]');
  await page.waitForSelector('[data-count="10"]');
  // 标签是普通链接。服务端的题目可能先于 defer 脚本出现。
  await page.waitForFunction(() => typeof window.TTS?.speak === 'function');
  await page.evaluate(() => {
    window.lines = [];
    window.TTS.speak = text => window.lines.push(text);
  });
  await page.click('[data-turn-toggle]');
  assert.ok(await page.isHidden('#phrase-groups'));
  assert.ok(await page.isHidden('#practice'));
  assert.ok(await page.isHidden('[data-turn-en]'));
  assert.match(await page.innerText('[data-turn-zh]'), /帮你找/);
  await page.click('[data-turn-listen]');
  assert.deepEqual(await page.evaluate(() => window.lines), ['Can I help you find anything?']);
  assert.ok(await page.isHidden('[data-turn-en]'));
  await page.click('[data-turn-reveal]');
  assert.equal(await page.innerText('[data-turn-en]'), 'Can I help you find anything?');
  await checkLayout(page);
  await page.click('[data-turn-swap]');
  assert.ok(await page.isHidden('[data-turn-en]'));
  assert.match(await page.innerText('[data-turn-who]'), /家长说/);
  await page.click('[data-turn-next]');
  assert.match(await page.innerText('[data-turn-who]'), /孩子说.*2 \/ 10/);
  assert.match(await page.innerText('[data-turn-zh]'), /笔记本/);
  await page.evaluate(() => { window.TTS.speak = () => null; });
  await page.click('[data-turn-listen]');
  assert.match(await page.innerText('[data-turn-hint]'), /不能朗读/);
  await page.evaluate(() => document.activeElement.blur());
  await page.keyboard.press('1');
  await page.keyboard.press('Escape');
  assert.ok(await page.isVisible('#practice'));
  assert.equal(await page.locator('.phrase-option:disabled').count(), 0);
  await page.click('#practice summary');
  await page.evaluate(() => document.activeElement.blur());
  await page.keyboard.press('1');
  assert.equal(await page.locator('.phrase-option:disabled').count(), 0);
}

async function run(browser) {
  const page = await browser.newPage({viewport: {width: 1080, height: 1920}, reducedMotion: 'reduce'});
  page.setDefaultTimeout(6000);
  const failures = [];
  page.on('pageerror', error => failures.push(error.message));
  await page.route('**/*', route => {
    if (route.request().method() === 'GET') return route.continue();
    failures.push(route.request().method() + ' ' + route.request().url());
    return route.abort();
  });
  await chooseTopic(page);
  await checkLayout(page);
  for (const [width, height, theme] of [[1080, 1920, 'light'], [1440, 2560, 'warm'], [390, 844, 'dark']]) {
    await page.setViewportSize({width, height});
    await page.evaluate(theme => window.StudyReading.setPreferences({size: 'large', theme}), theme);
    await oral(page);
    await checkLayout(page);
  }
  await page.setViewportSize({width: 1080, height: 1920});
  await page.evaluate(() => localStorage.setItem('phrases_stats_v1', JSON.stringify({streak: 3, correct: 5, asked: 6})));
  await page.goto(base + '?scenario=u-classroom');
  assert.equal(await page.innerText('[data-phrases-streak]'), '3');
  assert.equal(await page.innerText('[data-phrases-asked]'), '6');
  await page.evaluate(() => {
    window.answers = [];
    window.reportTopicAttempt = (node, data) => window.answers.push([node.dataset.attemptId, data.id]);
  });
  const answer = await page.locator(round).evaluate(node => [node.dataset.attemptId, node.dataset.id]);
  await page.keyboard.press('1');
  await page.keyboard.press('2');
  assert.deepEqual(await page.evaluate(() => window.answers), [answer]);
  await page.keyboard.press('Enter');
  await page.waitForURL(url => url.searchParams.get('step') === '1');
  assert.notEqual(await page.getAttribute(round, 'data-attempt-id'), answer[0]);
  assert.equal(await page.innerText('[data-phrases-asked]'), '7');
  assert.deepEqual(failures, []);
  console.log('日常用语筛选、换题、轮流说和键盘回归通过', engine);
}

(async () => {
  const browser = await playwright[engine].launch();
  try { await run(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
