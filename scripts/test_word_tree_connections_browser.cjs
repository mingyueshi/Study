/* 用真实页面核对跨课程深链接、错题兼容和复合词工坊。浏览器上下文互相隔离。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const baseURL = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const tree = '/words/tree/?root=';

async function layout(page) {
  assert.ok(await page.evaluate(() => [document.documentElement,
    ...document.querySelectorAll('.tree-main, .tree-related, .tree-routes, .tree-search-actions, .tree-compound, .compound-letters')]
    .every(el => !el.clientWidth || el.scrollWidth <= el.clientWidth + 2)), page.url());
}

async function connections(page) {
  await page.goto(tree + 'spelling&branch=spelling-ite');
  await page.locator('.family-memory-detail[href*="word=write"]').click();
  const related = page.locator('#tree-word-card .tree-related');
  assert.equal(await related.locator('a').count(), 7);
  await layout(page);
  await related.locator('[href*="root=family"]').click();
  await page.locator('[data-relative-card=write]:visible').waitFor();
  await page.locator('[data-relative=rewrite]').press('Enter');
  await page.locator('[data-relative-card=rewrite] .tree-related [href*="root=lab"]').click();
  assert.equal((await page.locator('[data-lab-word]').last().textContent()).trim(), 'rewrite');
  await page.locator('.tree-related [href*="question=apply-rewrite"]').click();
  await page.locator('[data-exercise][data-question=apply-rewrite]').waitFor();
  assert.ok(await page.locator('[data-listen]').isHidden());
  const selectedSize = page.locator('[data-round-size][aria-pressed=true]');
  assert.equal(await selectedSize.innerText(), '10 题');
  assert.equal(await page.locator('[data-round-size]:visible').count(), 4);
  await page.locator('[data-options] button').filter({hasText: /^rewrite$/}).click();
  await page.locator('[data-submit]').press('Enter');
  assert.match(await page.locator('[data-source]').getAttribute('href'), /family-write&word=rewrite/);
  await page.locator('[data-hear-answer]').click();
  assert.match(await page.evaluate(() => window.spoken.at(-1).text), /\brewrite\b/);

  await page.goto(tree + 'spelling&branch=spelling-at');
  await page.locator('[name=within]').check();
  await page.locator('#tree-query').fill('  WRITE  ');
  await page.locator('button[name=scope]').click();
  const write = page.locator('[data-explore-word=write]');
  await write.waitFor();
  assert.equal(new URL(page.url()).searchParams.has('within'), false);
  assert.equal(await write.locator('a').count(), 8);
  await layout(page);
  await write.locator('[href*="question=homophone-write"]').click();
  await page.locator('[data-exercise][data-question=homophone-write]').waitFor();
  assert.equal(await selectedSize.innerText(), '全部 8 题');
  assert.equal(await page.locator('[data-round-size]:visible').count(), 2);
  await page.locator('[data-listen]').click();
  assert.match(await page.evaluate(() => window.spoken.at(-1).text), /\bwrite\b.+/i);
  await page.locator('[data-options] button').filter({hasText: /^right$/}).click();
  await page.locator('[data-submit]').click();
  assert.match(await page.locator('[data-source]').getAttribute('href'), /contrast-right-write&word=write/);
  await page.reload();
  await page.locator('[data-review]').click();
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'homophone-write');
  await page.locator('[data-options] button').filter({hasText: /^write$/}).click();
  await page.locator('[data-submit]').click();
  assert.equal(await page.locator('[data-mistakes]').textContent(), '0');
  await page.evaluate(() => localStorage.setItem('words_tree_mistakes_v1:guest', '["build-prediction"]'));
  await page.reload();
  await page.locator('[data-review]').click();
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'build-prediction');

  await page.locator('[data-leave-review]').click();
  await page.locator('[data-practice-kind=spell]').click();
  assert.equal(await selectedSize.innerText(), '10 题');
  await page.goto(tree + 'explore&q=train');
  const uses = page.locator('[data-explore-word=train]');
  assert.equal(await uses.count(), 2);
  assert.match(await uses.first().innerText(), /火车/);
  assert.match(await uses.last().innerText(), /训练/);
  await uses.first().locator('a').first().click();
  assert.equal(await related.locator('[href*="root=family"]').count(), 0);
  await related.locator('[href*="root=explore"]').click();
  await page.locator('#tree-query').fill('向日葵');
  await page.locator('#tree-query').press('Enter');
  await page.locator('[data-explore-word=sunflower] [href*="root=compound"]').click();
  await page.locator('[data-compound-word]').waitFor();
}

async function workshop(page) {
  const current = page.locator('[data-compound-word]');
  const wholeIpa = page.locator('.compound-term .compound-ipa');
  const partIpa = page.locator('.compound-parts .compound-ipa:visible');
  const select = (key, value) => page.locator('#compound-' + key).selectOption(value);
  assert.equal(await current.innerText(), 'sunflower');
  assert.deepEqual(await partIpa.allTextContents(), ['/sʌn/', '/ˈflaʊə/']);
  const image = page.locator('.tree-compound img');
  assert.equal(await image.evaluate(async img => { await img.decode(); return img.naturalWidth; }) > 0, true);
  await page.locator('[data-compound-say=sunflower]').click();
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'sunflower');
  await page.locator('.compound-copy button[data-compound-say]').last().click();
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text),
    await page.locator('.compound-example [lang=en]').innerText());
  await page.evaluate(() => window.spoken.at(-1).onerror());
  assert.match(await page.locator('[data-compound-audio]').innerText(), /无法朗读/);
  await layout(page);
  await select('left', 'rain');
  assert.ok(await current.isHidden());
  assert.ok(await wholeIpa.isHidden());
  assert.equal(await partIpa.count(), 0);
  await page.locator('[data-compound-build]').click();
  await page.locator('[data-compound-result=unknown]').waitFor();
  await select('right', 'bow');
  await page.locator('[data-compound-build]').press('Enter');
  await page.locator('[data-compound-result=valid]').waitFor();
  assert.equal(await current.innerText(), 'rainbow');
  assert.equal(await wholeIpa.innerText(), '/ˈreɪnbəʊ/');
  assert.deepEqual(await partIpa.allTextContents(), ['/reɪn/', '/bəʊ/']);
  await page.locator('.tree-related [href*="root=family"]').click();
  await page.locator('[data-relative-card=rainbow]:visible').waitFor();
  await page.locator('[data-relative-card=rainbow] [href*="root=compound"]').click();
  assert.equal(await current.innerText(), 'rainbow');
  await page.goto(tree + 'compound&word=butterfly');
  assert.match(await page.locator('.compound-sense').innerText(), /特殊词义/);
  await page.locator('[data-compound-split]').click();
  const splitIpa = page.locator('.compound-meanings .compound-ipa:visible');
  await page.locator('[data-cut="2"]').press('Enter');
  assert.match(await page.locator('[data-split-feedback]').innerText(), /再试/);
  assert.ok(await current.isHidden());
  assert.equal(await splitIpa.count(), 0);
  await page.locator('[data-cut="6"]').press('Enter');
  assert.deepEqual(await splitIpa.allTextContents(), ['/ˈbʌtə/', '/flaɪ/']);
  await page.locator('[data-meaning]:not([data-meaning="蝴蝶"])').first().click();
  assert.ok(await current.isHidden());
  await page.locator('[data-meaning="蝴蝶"]').click();
  assert.ok(await current.isVisible());
  assert.equal(await wholeIpa.innerText(), '/ˈbʌtəflaɪ/');
  await layout(page);
  await page.locator('[data-back-to-pair]').click();
  assert.equal(await page.locator('#compound-left').inputValue(), 'butter');
}

async function plainReading(browser) {
  const page = await browser.newPage({baseURL, javaScriptEnabled: false});
  await page.goto(tree + 'spelling&word=write');
  await page.locator('.tree-related [href*="question=homophone-write"]').click();
  await page.locator('[data-practice-static] summary').click();
  await page.locator('[data-practice-static] [href*="root=contrast"]').click();
  await page.waitForURL(/branch=contrast-right-write&word=write#tree-panel/);
  await page.locator('[data-contrast-word=write][aria-current=true]').waitFor({state: 'visible'});
  await page.goto(tree + 'compound');
  await page.locator('#compound-left').selectOption('snow');
  await page.locator('#compound-right').selectOption('man');
  await page.locator('[data-compound-build]').click();
  await page.waitForURL(/left=snow&right=man#tree-workspace/);
  assert.equal(await page.locator('[data-compound-word]').innerText(), 'snowman');
  await page.locator('[data-compound-split]').click();
  assert.equal(await page.locator('.compound-ipa:visible').count(), 0);
  await page.locator('[data-split-answer] summary').click();
  assert.equal(await page.locator('.compound-ipa:visible').count(), 3);
  assert.match(await page.locator('.compound-sense').innerText(), /雪人/);
  await page.close();
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      const page = await browser.newPage({baseURL, viewport, reducedMotion: 'reduce'});
      page.setDefaultTimeout(10000);
      page.setDefaultNavigationTimeout(25000);
      const errors = [];
      page.on('pageerror', err => errors.push(err.message));
      await page.addInitScript(() => {
        window.spoken = [];
        window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
        Object.defineProperty(window, 'speechSynthesis', {value: {
          speak: item => window.spoken.push(item), getVoices: () => [], cancel() {},
        }});
      });
      await connections(page);
      await workshop(page);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(engine, viewport.width, '跨课程搜索、词卡、练习和复合词工坊通过');
    }
    await plainReading(browser);
    console.log(engine, '无脚本通过');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
