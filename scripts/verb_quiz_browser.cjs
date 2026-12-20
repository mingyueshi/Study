/* 动词专题用同一套错题操作。按题目 ID 核对回看后保留的作答和焦点。 */
'use strict';

const assert = require('node:assert/strict');

async function quiz(page, mistakes, alternatePair, total = 24) {
  const card = page.locator('[data-sp-question]:visible');
  const choose = () => card.locator('[data-sp-option][data-hint=""]').click();
  await page.click('[data-sp-kind=listen]');
  for (const failure of ['canceled', 'not-supported']) {
    await page.evaluate(error => { window.failure = error; }, failure);
    await card.locator('[data-sp-listen]').click();
    assert.equal(await card.locator('[data-sp-transcript]').evaluate(el => el.open), failure !== 'canceled');
  }
  await page.evaluate(() => { window.failure = null; });
  await page.click('[data-sp-kind=fill]');
  const seen = new Set();
  for (let i = 0; i < total; i++) {
    const id = await card.getAttribute('data-sp-question');
    seen.add(id);
    if (mistakes.includes(id)) {
      const wrong = card.locator('[data-sp-option]:not([data-hint=""])');
      await wrong.first().click();
      assert.equal(await card.locator('[data-wrong]').count(), 1, id);
      const hint = await card.locator('[data-sp-feedback]').innerText();
      await wrong.last().click();
      assert.notEqual(await card.locator('[data-sp-feedback]').innerText(), hint);
      const link = card.locator('[data-sp-review]');
      const target = await link.getAttribute('href');
      await link.click();
      assert.ok(await page.isVisible(target));
      if (id === mistakes[0]) {
        await page.click('[data-sp-pairs] a[href="#' + alternatePair + '"]');
        assert.ok(await page.isVisible('#' + alternatePair + ' [data-sp-return]'));
      }
      await page.locator('[data-sp-return]').press('Enter');
      await page.waitForSelector('[data-sp-question] h3:focus');
      assert.equal(await card.locator('[data-wrong]').count(), 2);
      assert.equal(await card.getAttribute('data-sp-question'), id);
    }
    if (await card.getAttribute('data-kind') === 'listen') {
      await card.locator('[data-sp-listen]').click();
      assert.equal(await page.evaluate(() => window.spoken), await card.locator('[data-sp-transcript] p').textContent());
    }
    await choose();
    assert.ok(await card.locator('[data-sp-answer]').isVisible());
    if (i < total - 1) await page.click('[data-sp-next]');
  }
  assert.equal(seen.size, total);
  assert.match(await page.innerText('[data-sp-complete]'), new RegExp(total + ' 道全部完成'));
  assert.match(await page.innerText('[data-sp-stats]'), new RegExp('首次答对 ' + (total - mistakes.length) + ' · 已订正 ' + mistakes.length));
  await page.click('[data-sp-missed]');
  assert.match(await page.innerText('[data-sp-progress]'), new RegExp('0 / ' + mistakes.length));
  await choose();
  await page.click('[data-sp-all]');
  assert.match(await page.innerText('[data-sp-progress]'), new RegExp(total + ' / ' + total));
  await card.locator('[data-sp-retry]').click();
  assert.match(await page.innerText('[data-sp-stats]'), new RegExp('首次答对 ' + (total - mistakes.length - 1) + ' · 已订正 ' + mistakes.length));
  await page.click('[data-sp-reset]');
  assert.match(await page.innerText('[data-sp-progress]'), new RegExp('0 / ' + total));
}

module.exports = {quiz};
