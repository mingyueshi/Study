/* 访客 GET 真实页面。模拟英语语音回调，检查轮流说、核对订单和设备无语音时的降级。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const topics = [
  ['timeline', '?action=read&moment=plan&person=she', '.timeline-sentence', 'moment', '#compare'],
  ['comparison', '?scene=balls&direction=low&item=red&item=green', '.ec-result-en', 'direction', '#forms'],
  ['sentence-lab', '?example=apples&mode=question', '.lab-sentence', 'mode', '#compare'],
  ['shop', '?product=milk&quantity=2', '.shop-dialogue-en', 'quantity', '#choices'],
];
const url = (name, query = '') => new URL('/english-' + name + '/' + query, base).href;
const action = name => '[data-turn-' + name + ']';
const choice = (name, value) => 'input[name="' + name + '"][value="' + value + '"] + span';

async function checkLayout(p) {
  const overflow = await p.evaluate(() => [document.documentElement,
    ...document.querySelectorAll('[data-turn-stage], [data-turn-switch], [data-turn-panel], [data-order]')]
    .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName));
  assert.deepEqual(overflow, [], p.url() + ' ' + overflow);
}
async function speaking(p, [name, query, answer, field, related]) {
  await p.goto(url(name, query));
  assert.ok(await p.isVisible(answer + ':visible'));
  await p.locator('[data-turn-mode=speak]').press('Enter');
  const hidden = async () => {
    assert.equal(await p.locator('[data-turn-answer]:visible').count(), 0);
    assert.ok(await p.isHidden(related));
    assert.ok(await p.isHidden('#practice'));
    assert.equal(await p.locator('[data-turn-stage] [aria-label^="听整句"]:visible').count(), 0);
    await checkLayout(p);
  };
  await hidden();
  if (name === 'sentence-lab') {
    assert.equal(await p.innerText(action('source')), 'She likes apples.');
    assert.doesNotMatch(await p.innerText(action('panel')), /Does she/);
  }
  if (name === 'comparison') {
    const colors = await p.locator('.ec-object:visible').evaluateAll(rows => rows.map(r => getComputedStyle(r).backgroundColor));
    assert.equal(new Set(colors).size, 1);
  }
  await p.click(action('reveal'));
  assert.ok(await p.isVisible(answer + ':visible'));
  await p.locator('input[name="' + field + '"]:not(:checked) + span').first().click();
  await hidden();
  if (name === 'comparison') {
    await p.locator('input[type=checkbox]:checked + span').first().click();
    assert.ok(await p.isDisabled(action('reveal')));
    await hidden();
  }
  const before = p.url();
  await p.click(action('next'));
  assert.notEqual(p.url(), before);
  await hidden();
  await p.click(action('reveal'));
  assert.ok(await p.isVisible(answer + ':visible'));
  if (name === 'comparison') {
    assert.equal(await p.locator('.ec-object:visible').count(), Number(new URL(p.url()).searchParams.get('count')));
  }
  const prompt = await p.innerText(action('cue'));
  await p.click(action('swap'));
  assert.match(await p.innerText(action('role')), /家长/);
  assert.equal(await p.innerText(action('cue')), prompt);
  await hidden();
  await p.locator(action('swap')).press('Escape');
  assert.ok(await p.isHidden(action('panel')));
  assert.ok(await p.isVisible(related));
  assert.ok(await p.isVisible(answer + ':visible'));
  assert.equal(await p.evaluate(() => document.activeElement.dataset.turnMode), 'speak');
  if (p.viewportSize().width >= 1080) {
    await p.click('[data-turn-mode=speak]');
    await p.click('aside a[href="' + related + '"]');
    assert.ok(await p.isHidden(action('panel')));
    assert.ok(await p.isVisible(related));
  }
}

async function shop(p) {
  await p.goto(url('shop', '?quantity=1&product=apple'));
  await p.evaluate(() => {
    window.orders = [];
    window.TTS.speak = (sentence, handlers) => window.orders.push({sentence, handlers});
    window.TTS.stopSequence = () => { if (window.orders.length) window.orders.at(-1).cancelled = true; };
  });
  await p.click('[data-turn-mode=order]');
  await checkLayout(p);
  assert.ok(await p.isDisabled('[data-order-check]'));
  await p.click('[data-order-listen]');
  await p.click(action('next'));
  await p.evaluate(() => window.orders[0].handlers.onerror({error: 'interrupted'}));
  assert.ok(await p.isHidden('#order-line'));
  assert.ok(await p.isDisabled('[data-order-check]'));
  await p.click('[data-order-listen]');
  const ticket = await p.evaluate(() => {
    const products = Object.values(JSON.parse(document.getElementById('english-shop-products').textContent));
    for (const product of products) {
      for (const line of Object.values(product.dialogues)) {
        if (line.customer.en === window.orders[1].sentence) {
          return {product: product.id, quantity: line.quantity, sentence: line.customer.en, confirmation: line.clerk.en};
        }
      }
    }
    return null;
  });
  assert.ok(ticket);
  assert.notEqual(await p.evaluate(() => window.orders[0].sentence), ticket.sentence);
  assert.ok(await p.isHidden('.shop-conversation'));
  await p.click(choice('product', ticket.product));
  assert.ok(!await p.evaluate(() => window.orders[1].cancelled));
  await p.evaluate(() => window.orders[1].handlers.onend());
  await p.click(choice('quantity', ticket.quantity === '1' ? '3' : '1'));
  await p.click('[data-order-check]');
  assert.match(await p.innerText('[data-order-feedback]'), /再听听/);
  assert.ok(await p.isHidden('.shop-conversation'));
  await p.click(choice('quantity', ticket.quantity));
  await p.click('[data-order-check]');
  assert.match(await p.innerText('[data-order-feedback]'), /配齐了/);
  assert.equal(await p.innerText('[data-order-count]'), '已配好 1 单');
  assert.equal(await p.innerText('[data-shop-line=clerk] .shop-dialogue-en'), ticket.confirmation);
  assert.ok(await p.isDisabled('[data-order-check]'));
  await p.click(action('swap'));
  assert.match(await p.innerText(action('role')), /家长当店员/);
  assert.ok(await p.isHidden('.shop-conversation'));
  await p.evaluate(() => { window.TTS.speak = (_, handlers) => handlers.onerror({error: 'not-supported'}); });
  await p.click('[data-order-listen]');
  assert.match(await p.innerText('[data-order-status]'), /无法朗读/);
  assert.match(await p.innerText('#order-line'), /^Can I have /);
  assert.ok(await p.isEnabled('[data-order-check]'));
  await checkLayout(p);
  await p.click('[data-order-text]');
  assert.ok(await p.isHidden('#order-line'));
  await p.click(action('exit'));
  assert.ok(await p.isVisible('.shop-conversation'));
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const [width, height] of [[1080,1920],[1440,2560],[390,844]]) {
      const p = await browser.newPage({viewport: {width,height}});
      p.setDefaultTimeout(4500);
      const errors = [];
      p.on('pageerror', error => errors.push(error.message));
      await p.route('**/*', route => {
        const method = route.request().method();
        if (method === 'GET') return route.continue();
        errors.push(method + ' ' + route.request().url());
        return route.abort();
      });
      if (width !== 1080) await p.addInitScript(() => {
        localStorage.setItem('study_reading_v1', JSON.stringify({theme:'dark', size:'large'}));
      });
      for (const topic of topics) await speaking(p, topic);
      await shop(p);
      assert.deepEqual(errors, []);
      await p.close();
      console.log(engine + ' ' + width + '×' + height + ' 亲子口语与听单配货通过');
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
