/* 桌面环境只读回归。模拟系统语音，核对实际传给朗读组件的英文。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {quiz} = require('./verb_quiz_browser.cjs');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const url = new URL('/english-buy/', base).href;

async function open(page, href) {
  assert.equal((await page.goto(href)).status(), 200);
  await page.evaluate(() => {
    window.SpeechKit.speak = (text, opts) => {
      window.spoken = text;
      if (window.failure) opts.onerror({error: window.failure});
      else opts.onend();
    };
  });
}

async function trade(page) {
  const root = page.locator('#trade');
  for (const theme of ['dark', 'warm', 'light']) {
    const contrast = await root.evaluate(async (el, theme) => {
      window.StudyReading.setPreferences({theme});
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const light = color => {
        const [r, g, b] = color.match(/\d+/g).map(x => Number(x) / 255)
          .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
        return .2126 * r + .7152 * g + .0722 * b;
      };
      const ink = light(getComputedStyle(el.querySelector('.trade-money')).color);
      const bg = light(getComputedStyle(el.querySelector('.trade-stall')).backgroundColor);
      return (Math.max(ink, bg) + .05) / (Math.min(ink, bg) + .05);
    }, theme);
    assert.ok(contrast >= 4.5, theme + ' 金额对比度 ' + contrast);
  }
  const lines = root.locator('[data-trade-lines] button');
  const swap = root.locator('[data-trade-swap]');
  const reset = root.locator('[data-trade-reset]');
  const spoken = () => page.evaluate(() => window.spoken);
  const product = name => root.locator('[data-product="' + name + '"]');
  const quantity = n => root.locator('[data-quantity="' + n + '"]');
  const facts = await root.locator('#trade-cases').evaluate(el => JSON.parse(el.textContent));
  assert.equal(Object.keys(facts).length, 18);
  for (const [item, price] of [['notebook', 6], ['pencil', 1], ['apple', 2]]) {
    await product(item).press('Enter');
    for (const n of [1, 2, 3]) {
      await quantity(n).press('Enter');
      for (const buyer of ['Mia', 'Ben']) {
        const deal = facts[[item, n, buyer].join('-')];
        const state = await root.evaluate(async el => {
          // 减弱动效时，伪元素的方向变换也要到下一次绘制才结束。
          await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
          const get = sel => el.querySelector(sel);
          const arrow = name => {
            const matrix = getComputedStyle(get(name), '::after').transform;
            return matrix !== 'none' && new DOMMatrix(matrix).a < 0;
          };
          return {
            buyer: get('[data-buyer]').dataset.buyer,
            mia: get('[data-role=Mia]').textContent, ben: get('[data-role=Ben]').textContent,
            goods: get('[data-trade-goods]').textContent, amount: get('[data-trade-amount]').textContent,
            right: [arrow('.trade-goods'), arrow('.trade-money')],
            labels: [...el.querySelectorAll('[data-trade-lines] button')].map(node =>
              [node.dataset.spSay, node.querySelector('[lang=en]').textContent, node.querySelector('.sp-zh').textContent]),
          };
        });
        assert.deepEqual(state, {
          buyer, mia: buyer === 'Mia' ? '买家' : '卖家', ben: buyer === 'Ben' ? '买家' : '卖家',
          goods: deal.goods, amount: n * price + ' 元', right: [buyer === 'Ben', buyer === 'Mia'],
          labels: deal.lines.map(l => [l.en, l.en, l.zh]),
        });
        for (const [i, line] of deal.lines.entries()) {
          await lines.nth(i).press('Enter');
          assert.equal(await spoken(), line.en);
        }
        await swap.press('Enter');
      }
    }
  }
  await reset.click();
  for (const [item, n, buyer] of [['apple', 2, 'Ben'], ['pencil', 3, 'Mia'], ['notebook', 2, 'Ben']]) {
    const key = [item, n, buyer].join('-');
    const goal = root.locator('[data-trade-goal="' + key + '"]');
    await goal.press('Enter');
    const task = root.locator('[data-trade-task]:visible');
    assert.equal(await spoken(), await task.locator('[lang=en]').textContent());
    assert.ok(await task.locator('[lang=en]').isHidden());
    assert.ok(await task.locator('[data-trade-hint]').isVisible());
    if (item === 'apple') {
      await page.evaluate(() => { window.failure = 'not-supported'; });
      await task.locator('[data-sp-say]').press('Enter');
      assert.ok(await task.locator('[lang=en]').isVisible());
      await page.evaluate(() => { window.failure = null; });
    }
    await product(item).click();
    await quantity(n).click();
    await swap.press('Enter');
    assert.ok(await goal.locator('span').isVisible());
    assert.ok(await task.locator('.sp-zh').isVisible());
    assert.match(await task.innerText(), /对上了/);
  }
  assert.equal(await root.locator('[data-trade-goal] span:visible').count(), 3);
  await reset.click();
  assert.equal(await root.locator('[data-trade-goal] span:visible').count(), 0);
  assert.equal(await lines.first().getAttribute('data-sp-say'), 'Mia bought a notebook from Ben.');
  await page.evaluate(() => { window.failure = 'not-supported'; });
  await lines.first().click();
  assert.match(await root.locator('.trade-story [data-sp-audio]').innerText(), /暂时无法点读/);
  await page.evaluate(() => { window.failure = null; });
  await lines.first().click();
  assert.equal(await root.locator('.trade-story [data-sp-audio]').innerText(), '');
}

async function receipts(page) {
  const panel = page.locator('[data-receipt-panel]:visible');
  const count = page.locator('[data-receipt-count]');
  const next = page.locator('[data-receipt-next]');
  let done = 0;
  const orders = {
    notebook: {cost: 'total', cash: 'cash', paid: 'total', time: 'time'},
    apple: {cost: 'total', change: 'change', spent: 'total', time: 'time'},
  };
  for (const [item, answers] of Object.entries(orders)) {
    assert.equal(await panel.getAttribute('data-receipt-panel'), item);
    for (const [role, answer] of Object.entries(answers)) {
      const row = panel.locator('[data-receipt-row=' + role + ']');
      const hints = new Set();
      for (const wrong of await row.locator('[data-receipt-pick]:not([data-hint=""])').all()) {
        await wrong.press('Enter');
        hints.add(await row.locator('[data-receipt-feedback]').innerText());
        assert.equal(await panel.locator('[data-match=retry]').getAttribute('data-receipt-field'),
          await wrong.getAttribute('data-receipt-pick'));
      }
      assert.equal(hints.size, 2);
      await row.locator('[data-receipt-pick=' + answer + ']').press('Enter');
      const line = row.locator('[data-receipt-answer] [lang=en]');
      assert.ok(await line.isVisible());
      assert.equal(await panel.locator('[data-match=correct]').getAttribute('data-receipt-field'), answer);
      assert.equal(await page.evaluate(() => window.spoken), await line.textContent());
      assert.equal(await count.innerText(), String(++done));
      if (done === 1) {
        await page.click('[data-receipt-tab=apple]');
        await page.click('[data-receipt-tab=notebook]');
        assert.ok(await line.isVisible());
      }
      if (done < 8) {
        await next.press('Enter');
        assert.ok(await panel.locator('[data-receipt-pick]:focus').isVisible());
      }
    }
  }
  assert.ok(await next.isHidden());
  assert.ok(await page.isVisible('[data-receipt-tip]'));
  await page.click('[data-receipt-reset]');
  assert.equal(await count.innerText(), '0');
  assert.equal(await page.locator('[data-receipt-answer]:visible').count(), 0);
}

async function readings(page) {
  for (const [i, unit] of ['4b-u1', '4b-u5', 'u-shopping'].entries()) {
    if (i) await open(page, url + '#reading');
    const article = page.locator('#reading article').nth(i);
    const line = article.locator('[data-sp-say]');
    await line.click();
    const en = await line.getAttribute('data-sp-say');
    assert.equal(await page.evaluate(() => window.spoken), en);
    await article.locator('.sp-more').click();
    await page.waitForURL(target => target.searchParams.get(i === 2 ? 'scenario' : 'unit') === unit);
    const target = page.locator(new URL(page.url()).hash);
    if (i < 2) await target.locator('.word-talk:not([open]) summary').click();
    const original = target.locator('button[data-say="' + en + '"]');
    assert.ok(await original.isVisible());
  }
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    const page = await browser.newPage({viewport: {width: 1920, height: 1080}, reducedMotion: 'reduce'});
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => { if (req.method() !== 'GET') errors.push(req.url()); });
    page.on('response', res => { if (res.status() >= 400) errors.push(res.url()); });
    await open(page, url + '#receipt-apple');
    assert.ok(await page.isVisible('#receipt-apple'));
    await page.goto('about:blank');
    await open(page, url + '#pair-money');
    assert.ok(await page.isVisible('#pair-money'));
    await trade(page);
    await page.click('#word-cost + .sp-photo');
    assert.ok(await page.isVisible('dialog[open] img'));
    await page.keyboard.press('Escape');
    await page.setViewportSize({width: 1080, height: 1920});
    await receipts(page);
    assert.equal(await page.locator('.sp-card').count(), 5);
    assert.equal(await page.locator('.sp-pair').count(), 6);
    assert.equal(await page.locator('[data-sp-chip]').count(), 20);
    await page.click('[data-sp-pairs] a[href="#pair-time"]');
    assert.equal(await page.locator('#pair-time .sp-sentence:visible').count(), 2);
    await page.click('[data-sp-filter=spend]');
    assert.equal(await page.locator('[data-sp-chip]:visible').count(), 4);
    assert.equal(await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.sp img')];
      await Promise.all(imgs.map(img => { img.loading = 'eager'; return img.decode(); }));
      return new Set(imgs.map(img => img.src)).size;
    }), 15);
    const ids = await page.locator('[id]').evaluateAll(els => els.map(el => el.id));
    assert.equal(ids.length, new Set(ids).size);
    for (const hash of await page.locator('.sp a[href^="#"]').evaluateAll(els => els.map(el => el.hash))) {
      assert.ok(ids.includes(hash.slice(1)), hash);
    }
    await quiz(page, ['from-lin', 'fruit-stall', 'change'], 'pair-price', 30);
    await readings(page);
    const plain = await browser.newPage({javaScriptEnabled: false, viewport: {width: 1080, height: 1920}});
    await plain.goto(url);
    for (const [selector, count] of [['#overview tbody tr', 5], ['.trade-story button', 10],
      ['[data-receipt-answer]', 8], ['[data-receipt-panel]', 2], ['.sp-pair', 6], ['#quiz noscript li', 30], ['#extensions button', 4]]) {
      assert.equal(await plain.locator(selector + ':visible').count(), count, selector);
    }
    assert.deepEqual(errors, []);
    console.log(engine, '18 笔交易、三项挑战、两张小票、词卡与对照、购物对话定位、30 题与错题重练、无脚本均通过');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
