/* 只用游客 GET，照片断网时也应能完成全部实验。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const directory = new URL('/interdisciplinary/great-works/', base).href;
const routes = {
  'grand-canal': 'left sail left fill fill fill right sail',
  'dujiangyan': 'field high spill',
  'forbidden-city': 'axis outlet rain next outlet next next',
  'great-wall': 'straight lens earth',
  'zhaozhou-bridge': 'high solid',
  hzmb: 'low high tunnel next next next next',
};

async function checkLayout(page) {
  const overflow = await page.evaluate(() => {
    const nodes = [document.documentElement, ...document.querySelectorAll('.works-lab, .works-actions, .works-dialog[open]')];
    return nodes.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.tagName + '.' + e.className);
  });
  assert.deepEqual(overflow, [], page.url() + ' 存在横向溢出');
}

async function visit(page, id, steps) {
  await page.goto(directory + id + '/', {waitUntil: 'domcontentloaded'});
  await page.waitForSelector('.works-actions:visible');
  const initial = await page.innerText('[data-readings]');
  assert.ok(initial.length);
  assert.ok(await page.isHidden('[data-success]'));
  await page.click('[data-freeze]');
  await page.locator('.works-still img').evaluate(image => image.decode());
  const snapshot = await page.innerText('.works-still');
  for (const key of steps.split(' ')) await page.click('[data-action="' + key + '"]');
  assert.ok(await page.isVisible('[data-success]'), id);
  assert.equal(await page.innerText('.works-still'), snapshot);
  await page.click('[data-undo]');
  assert.ok(await page.isHidden('[data-success]'));
  await page.click('[data-reset]');
  assert.equal(await page.innerText('[data-readings]'), initial);
  assert.ok(await page.isHidden('.works-still'));
  assert.ok(await page.isDisabled('[data-undo]'));
  await checkLayout(page);
}

async function family(page) {
  await page.goto(directory + 'grand-canal/');
  await page.locator('[data-guess]').press('Enter');
  await page.click('[data-choice="0"]');
  assert.ok(await page.isHidden('[data-choices]'));
  await page.click('[data-pass]');
  await page.click('[data-choice="1"]');
  assert.ok(await page.isHidden('[data-reason]'));
  await page.click('[data-reveal]');
  assert.match(await page.innerText('[data-turn]'), /孩子猜.*家长猜/);
  assert.ok(await page.isVisible('[data-reason]'));
  await page.click('[data-retry]');
  await page.click('[data-guess]');
  await page.click('[data-action=right]');
  assert.match(await page.innerText('[data-feedback]'), /还差 3 米/);
  await page.click('[data-swap]');
  await page.click('[data-focus]');
  await page.waitForSelector('dialog[open]');
  assert.match(await page.innerText('dialog [data-roles]'), /孩子当船长/);
  await page.click('dialog [data-action=left]');
  await page.click('dialog [data-action=sail]');
  await page.click('dialog .works-scene');
  assert.equal(await page.getAttribute('[data-pointer]', 'visibility'), 'visible');
  await page.click('[data-clear-pointer]');
  assert.equal(await page.getAttribute('[data-pointer]', 'visibility'), 'hidden');
  await page.click('[data-hint]');
  assert.ok(await page.isVisible('[data-tip]'));
  await checkLayout(page);
  await page.keyboard.press('Escape');
  await page.waitForSelector('#experiment .works-lab');
  assert.match(await page.innerText('[data-readings]'), /闸室内/);
  await page.click('[data-mastered]');
  await page.goto(directory);
  assert.ok(await page.isVisible('.works-card [data-mark=grand-canal]'));
  await page.goto(directory + 'grand-canal/');
  await page.click('[data-mastered]');
  assert.equal(await page.getAttribute('[data-mastered]', 'aria-pressed'), 'false');
  await page.locator('a[href="#clue-2"]').click();
  assert.equal(new URL(page.url()).hash, '#clue-2');
}

async function enlargement(page) {
  for (const [width, height] of [[1366, 850], [720, 320]]) {
    await page.setViewportSize({width, height});
    await page.goto(directory + 'grand-canal/#experiment');
    await page.waitForSelector(width < 960 ? '[data-sl-mode=compact]' : '[data-sl-mode=wide]');
    // 同一地址的锚点跳转会保留之前的状态，每种尺寸从空白对照开始。
    await page.click('[data-reset]');
    const picture = page.locator('.works-window svg');
    // SVG 按比例缩放，单量容器宽度无法发现限制高度导致的两侧留白。
    const drawnWidth = () => picture.evaluate(svg => svg.getScreenCTM().a * svg.viewBox.baseVal.width);
    const before = await drawnWidth();
    await page.click('[data-focus]');
    assert.ok(await drawnWidth() > before, '讲解模式应放大原图');
    await page.click('[data-freeze]');
    const image = page.locator('.works-still img');
    await image.waitFor({state: 'visible'});
    await image.evaluate(img => img.decode());
    const still = await image.boundingBox();
    assert.ok(Math.abs(still.width - await drawnWidth()) < 2, '两幅图须同尺度');
    await page.click('dialog [data-focus]');
    await page.waitForSelector('#experiment .works-lab');
  }
}

async function run(browser) {
  const page = await browser.newPage({reducedMotion: 'reduce'});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.route(/^https:/, r => r.abort());
  await page.goto(base);
  await page.locator('a[href="/interdisciplinary/great-works/"]').first().click();
  await page.waitForSelector('#directory');
  assert.equal(await page.locator('.works-cover svg').count(), 6);
  await page.click('[data-photo-toggle]');
  await page.waitForSelector('[data-photo-toggle]:disabled');
  assert.equal(await page.locator('.works-cover svg:visible').count(), 6);
  assert.equal(await page.locator('.works-cover .works-media:visible').count(), 0);
  assert.equal(await page.evaluate(() => window.StudyEffects.motion), 'gentle');
  assert.equal(await page.evaluate(() => {
    const ids = [...document.querySelectorAll('#directory [id]')].map(e => e.id);
    return ids.length - new Set(ids).size;
  }), 0);
  await checkLayout(page);
  for (const [id, steps] of Object.entries(routes)) await visit(page, id, steps);
  await family(page);
  await enlargement(page);
  await page.evaluate(() => window.StudyReading.setPreferences({theme: 'dark', size: 'large'}));
  for (const width of [3440, 1920, 820, 390, 320]) {
    await page.setViewportSize({width, height: 900});
    await page.goto(directory + '?left=grand-canal&right=dujiangyan#compare');
    assert.match(await page.innerText('caption'), /大运河与都江堰/);
    await checkLayout(page);
    await page.goto(directory + 'forbidden-city/#experiment');
    await page.click('[data-focus]');
    await checkLayout(page);
    await page.click('dialog [data-focus]');
    await page.waitForSelector('#experiment .works-lab');
    await checkLayout(page);
  }
  await visit(page, 'grand-canal', routes['grand-canal']);
  assert.deepEqual(errors, []);
  const plain = await browser.newPage({javaScriptEnabled: false});
  await plain.route('https://**/*', r => r.abort());
  await plain.goto(directory + 'grand-canal/');
  assert.ok(await plain.isVisible('[data-fallback]'));
  assert.ok(await plain.isHidden('.works-actions'));
  assert.ok(await plain.isVisible('#clue-1'));
  await plain.click('details.works-paper summary');
  assert.ok(await plain.isVisible('.works-paper p'));
  console.log(engine + ' 六项工程、亲子讲解、窄屏大字、旧链接、无脚本回归通过');
}

(async () => {
  const browser = await playwright[engine].launch();
  try { await run(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
