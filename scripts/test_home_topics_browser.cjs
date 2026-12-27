const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const cards = '#home-topics > .module-card';
const links = page => page.locator(cards).evaluateAll(items => items.map(item => item.href));

async function verifyScroll(browser, viewport) {
  const page = await browser.newPage({viewport, reducedMotion: 'reduce'});
  const requests = new Set();
  page.on('request', request => requests.add(request.url()));
  await page.goto(base);
  const total = Number(await page.locator('.area-chips .on i').innerText());
  assert.equal(await page.locator(cards).count(), 12);
  // 选一张只在第二批出现的图标，确认模板里的图片没有提前请求。
  const icon = await page.locator('#home-topics template').first().evaluate(batch => {
    const visible = new Set([...document.images].map(image => image.src));
    const paths = [...batch.content.querySelectorAll('img')].map(image => new URL(image.getAttribute('src'), location.href).href);
    return paths.find(path => !visible.has(path));
  });
  assert.ok(icon && !requests.has(icon));
  for (let shown = 12; shown < total; shown += 12) {
    await page.evaluate(() => window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'}));
    const expected = Math.min(shown + 12, total);
    await page.locator(cards).nth(expected - 1).waitFor();
    assert.equal(await page.locator(cards).count(), expected);
    assert.ok(requests.has(icon));
  }
  assert.equal(await page.locator('#more-topics').count(), 0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), viewport.width);
  const actual = await links(page);
  assert.equal(new Set(actual).size, total);
  await page.goto(new URL('/?topics=all', base).href);
  assert.deepEqual(actual, await links(page));
  await page.close();
}

async function verifyManualAndBack(browser) {
  const page = await browser.newPage({reducedMotion: 'reduce'});
  await page.addInitScript(() => { delete window.IntersectionObserver; });
  await page.goto(new URL('/?area=english#modules-title', base).href);
  const more = page.locator('#more-topics');
  await more.click();
  assert.equal(await page.locator(cards).count(), 24);
  assert.ok(await page.locator(cards).nth(12).evaluate(card => card === document.activeElement));
  await more.press('Enter');
  const card = page.locator(cards).nth(24);
  assert.ok(await card.evaluate(node => node === document.activeElement));
  const position = await page.evaluate(() => scrollY);
  await card.click();
  await page.goBack();
  await card.waitFor();
  assert.ok(Math.abs(await page.evaluate(() => scrollY) - position) < 5);
  await page.locator('.area-chips a[href="?area=history"]').click();
  assert.equal(await page.locator('#more-topics').count(), 0);
  await page.close();
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      await verifyScroll(browser, viewport);
    }
    await verifyManualAndBack(browser);
    const page = await browser.newPage({javaScriptEnabled: false});
    await page.goto(new URL('/?area=english', base).href);
    const total = Number(await page.locator('.area-chips .on i').innerText());
    await page.locator('#more-topics').click();
    assert.equal(await page.locator(cards).count(), total);
    assert.equal(new URL(page.url()).searchParams.get('area'), 'english');
    console.log(`${engine} 首页专题回归通过`);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
