const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const cards = '#home-topics > .module-card';
const links = page => page.locator(cards).evaluateAll(items => items.map(item => item.href));
const pageSize = 12;
const isTopicPage = url => url.origin === new URL(base).origin && url.pathname === '/' && url.searchParams.has('page');

async function scrollToBottom(page) {
  await page.evaluate(() => window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'}));
}

async function verifyScroll(browser, viewport) {
  const page = await browser.newPage({viewport, reducedMotion: 'reduce'});
  const requests = [];
  page.on('request', request => {
    const url = new URL(request.url());
    if (isTopicPage(url)) requests.push(Number(url.searchParams.get('page')));
  });
  const initial = await page.goto(base);
  const initialHtml = await initial.text();
  const total = Number(await page.locator('.area-chips .on i').innerText());
  assert.equal((initialHtml.match(/class="module-card\b/g) || []).length, pageSize);
  assert.equal(await page.locator(cards).count(), pageSize);
  // 给观察器一次运行机会，确认它在首次滚动前没有发出分页请求。
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  assert.deepEqual(requests, []);
  const expectedRequests = [];
  for (let shown = pageSize; shown < total; shown += pageSize) {
    const next = shown / pageSize + 1;
    expectedRequests.push(next);
    const [response] = await Promise.all([
      page.waitForResponse(response => {
        const url = new URL(response.url());
        return isTopicPage(url) && url.searchParams.get('page') === String(next);
      }),
      scrollToBottom(page),
    ]);
    assert.equal(response.request().headers().accept, 'application/json');
    const batch = await response.json();
    const expected = Math.min(shown + pageSize, total);
    assert.equal(batch.total, total);
    assert.equal((batch.html.match(/class="module-card\b/g) || []).length, expected - shown);
    await page.locator(cards).nth(expected - 1).waitFor();
    assert.equal(await page.locator(cards).count(), expected);
    const title = await page.locator(cards).nth(shown).locator('h3').textContent();
    assert.ok(!initialHtml.includes(title), `首次响应提前包含第 ${next} 批专题 ${title}`);
    assert.deepEqual(requests, expectedRequests);
  }
  assert.equal(await page.locator('#more-topics').isVisible(), false);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), viewport.width);
  assert.equal(new Set(await links(page)).size, total);
  await page.close();
}

async function verifyRetry(browser) {
  const page = await browser.newPage({reducedMotion: 'reduce'});
  let attempts = 0;
  await page.route(isTopicPage, async route => {
    attempts++;
    if (attempts === 1) return route.fulfill({status: 503, body: 'Temporarily unavailable'});
    return route.continue();
  });
  await page.goto(base);
  await scrollToBottom(page);
  await page.locator('#topic-count').filter({hasText: /失败/}).waitFor();
  assert.equal(await page.locator(cards).count(), pageSize);
  assert.equal(attempts, 1);
  await page.locator('#more-topics').click();
  await page.locator(cards).nth(23).waitFor();
  assert.equal(attempts, 2);
  assert.equal(new Set(await links(page)).size, 24);
  await page.close();
}

async function verifySearch(browser, viewport) {
  const page = await browser.newPage({viewport, reducedMotion: 'reduce'});
  await page.goto(base);
  await page.locator('.area-chips a').filter({hasText: '英语'}).click();
  const groups = page.getByRole('navigation', {name: '英语专题分类'});
  await groups.waitFor();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), viewport.width);
  await groups.getByText('单词与构词').click();
  await page.locator('.topic-groups a[aria-current]').filter({hasText: '单词与构词'}).waitFor();
  const search = page.getByRole('searchbox', {name: '专题关键词'});
  await search.fill('时态');
  await search.press('Enter');
  await page.getByText(/没有找到相关专题/).waitFor();
  await groups.getByText('全部英语').click();
  await page.locator('#home-topics a[href="/english-timeline/"]').waitFor();
  await page.getByText('清除搜索').click();
  await page.locator(cards).nth(11).waitFor();
  assert.equal(await search.inputValue(), '');
  await search.fill('词根');
  await page.getByRole('button', {name: '搜专题'}).click();
  const result = page.locator('#home-topics a[href="/words/tree/"]');
  await result.click();
  await page.goBack();
  await result.waitFor();
  assert.equal(await search.inputValue(), '词根');
  assert.equal(await page.locator(cards).count(), 1);
  await page.close();
}

async function verifyManualAndBack(browser) {
  const page = await browser.newPage({reducedMotion: 'reduce'});
  await page.addInitScript(() => { delete window.IntersectionObserver; });
  await page.goto(new URL('/?area=english#modules-title', base).href);
  const more = page.locator('#more-topics');
  await more.click();
  await page.locator(cards).nth(12).waitFor();
  assert.equal(await page.locator(cards).count(), 24);
  assert.ok(await page.locator(cards).nth(12).evaluate(card => card === document.activeElement));
  await more.press('Enter');
  const card = page.locator(cards).nth(24);
  await card.waitFor();
  assert.ok(await card.evaluate(node => node === document.activeElement));
  const before = await links(page);
  const position = await page.evaluate(() => scrollY);
  await card.click();
  await page.goBack();
  await card.waitFor();
  await page.waitForFunction(y => Math.abs(scrollY - y) < 5, position);
  assert.deepEqual(await links(page), before);
  assert.equal(new URL(page.url()).searchParams.get('area'), 'english');
  await page.locator('.area-chips a[href="?area=history#modules-title"]').click();
  assert.equal(await page.locator('#more-topics').isVisible(), false);
  await page.close();
}

async function verifyWithoutJavaScript(browser) {
  const page = await browser.newPage({javaScriptEnabled: false});
  await page.goto(new URL('/?area=english', base).href);
  const first = await links(page);
  assert.equal(first.length, pageSize);
  await page.locator('#more-topics').click();
  const second = await links(page);
  assert.equal(second.length, pageSize);
  assert.equal(new Set([...first, ...second]).size, pageSize * 2);
  assert.equal(new URL(page.url()).searchParams.get('area'), 'english');
  assert.equal(new URL(page.url()).searchParams.get('page'), '2');
  await page.locator('#previous-topics').click();
  assert.deepEqual(await links(page), first);
  await page.close();
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      await verifyScroll(browser, viewport);
      await verifySearch(browser, viewport);
    }
    await verifyRetry(browser);
    await verifyManualAndBack(browser);
    await verifyWithoutJavaScript(browser);
    console.log(`${engine} 首页专题回归通过`);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
