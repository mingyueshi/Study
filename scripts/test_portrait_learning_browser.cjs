/* 竖屏桌面实测。使用已恢复基础内容的本地服务，所有页面只读。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';

async function open(page, path, width = 1080) {
  await page.setViewportSize({width, height: Math.round(width * 16 / 9)});
  const response = await page.goto(new URL(path, base).href);
  assert.equal(response.status(), 200, path);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, path);
}

async function directories(page) {
  const courses = ['/mathbook/4a/', '/chinesebook/4a/', '/science/lab/', '/science/matter/',
    '/science/microbes/', '/probability/', '/computing/', '/interdisciplinary/food/'];
  for (const path of courses) {
    for (const width of courses.indexOf(path) < 2 ? [864, 900, 999, 1000] : [900]) {
      await open(page, path, width);
      // 课文、例题和知识卡在前端生成，检查渲染后的正文。
      assert.equal(await page.locator('#cards [data-act="say"], #cards [data-say], #cards [data-say-seq]').count(), 0, path);
      if (width < 1000) await page.getByRole('button', {name: '展开侧栏'}).click();
      await page.waitForFunction(() => {
        const list = document.querySelector('.sl-scroll');
        const chip = list?.querySelector('#chips button');
        return chip && chip.offsetHeight > 0 && list.clientHeight >= chip.offsetHeight;
      });
      // 确认能完整看到真实单元。自动化点击可能滚到只剩十像素的可见条，单靠点击无法识别裁切。
      for (const chip of [page.locator('#chips button').first(), page.locator('#chips button').last()]) {
        await chip.scrollIntoViewIfNeeded();
        assert.ok(await chip.evaluate(el => {
          const box = el.getBoundingClientRect(), list = el.closest('.sl-scroll').getBoundingClientRect();
          return box.top >= list.top - 1 && box.bottom <= list.bottom + 1
            && el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
        }), path + ' ' + width);
      }
    }
  }
  await open(page, '/phonetics/', 900);
  const tools = await page.locator('.site-scroll-tools').boundingBox();
  const side = await page.locator('.sl-header').boundingBox();
  assert.ok(tools && side.x + side.width < tools.x);
}

async function maps(page) {
  await open(page, '/poetry/map/?place=weicheng');
  const pins = page.locator('.map-marker');
  await pins.first().waitFor();
  assert.ok(await pins.evaluateAll(items => items.every(pin => {
    const box = pin.getBoundingClientRect();
    return pin.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
  })));
  const cluster = page.locator('button.map-marker.on');
  await cluster.click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('[data-name="渭城"]').waitFor();
  await dialog.locator('[data-name="长安"]').click();
  await page.waitForURL(url => url.searchParams.get('place') === 'changan');
  assert.match(await page.locator('.place-head h2').innerText(), /长安/);
  await page.locator('.chip[data-province="陕西"]').click();
  assert.equal(await page.locator('.map-list a:visible').count(), 2);
  const search = page.locator('#map-search');
  await search.fill('没有这个地点');
  assert.equal(await pins.count(), 0);
  assert.ok(await page.locator('#map-empty').isVisible());
  await search.fill('渭城');
  await pins.click();
  await page.waitForURL(url => url.searchParams.get('place') === 'weicheng');
  assert.equal(await search.inputValue(), '渭城');
  assert.equal(await page.locator('.chip.on').innerText(), '陕西');
  assert.equal(await page.locator('.map-list a:visible').count(), 1);
  assert.equal(await page.locator('[data-say]').count(), 0);

  await open(page, '/geography/atlas/china.html');
  const checkSize = min => page.waitForFunction(limit => {
    const labels = [...document.querySelectorAll('.gm-prov-label')].filter(n => n.textContent);
    return labels.length > 15 && labels.every(n =>
      parseFloat(getComputedStyle(n).fontSize) * n.getScreenCTM().a >= limit - .1);
  }, min);
  await checkSize(15);
  await page.locator('#reading-settings summary').click();
  await page.locator('button[data-reading-size="large"]').click();
  await checkSize(18);
  await page.keyboard.press('Escape');
  await page.getByRole('button', {name: '放大地图'}).click();
  await page.locator('#gm-svg.gm-zoomed').waitFor();
  await checkSize(18);
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({reducedMotion: 'reduce'});
    page.setDefaultTimeout(8000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await directories(page);
    await maps(page);
    assert.deepEqual(errors, []);
    console.log(engine + ' 竖屏目录、浮窗、诗词地图和中国地图字号检查通过');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
