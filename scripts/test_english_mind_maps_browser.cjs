/* 只读验证思维导图及本页练习。复用浏览器测试的 PLAYWRIGHT_MODULE 和站点参数。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/words/maps/', process.argv[2] || 'http://127.0.0.1:8012');
const maps = require('../content_sources/english-mind-maps.json');
const engine = process.argv[3] || 'chromium';
const mode = (page, name) => page.locator(`.mm-modes [data-mode="${name}"]`).click();
const branch = (page, id) => page.locator(`.mm-branch[data-key="${id}"]`);
const chip = (page, id) => page.locator(`.mm-bank [data-word="${id}"]`);

async function open(page, map) {
  assert.equal((await page.goto(url + '?map=' + map.id)).status(), 200);
  await page.waitForSelector('.mm-board .mm-lines path', {state: 'attached'});
  await page.evaluate(() => {
    window.spoken = [];
    window.SpeechKit.speak = (text, options) => {
      window.spoken.push([text, options.lang]);
      if (window.noAudio) options.onerror({error: 'not-supported'});
    };
  });
  assert.equal(await page.locator('.mm-board .mm-lines path').count(), map.nodes.length);
  assert.equal(await page.locator('.mm-card img').evaluateAll(images => images.every(img => img.naturalWidth && img.alt)), true);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
}

async function checkCards(page, map) {
  for (const node of map.nodes) {
    const card = branch(page, node.id);
    await card.locator('.mm-audio').click();
    assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [node.en, 'en-US']);
    await card.locator('.mm-card').press('Enter');
    assert.equal(await page.innerText('#mm-term'), node.en);
    assert.equal(new URL(page.url()).searchParams.get('node'), node.id);
    await page.locator('.mm-example').click();
    assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [node.sentence, 'en-US']);
    await page.keyboard.press('Escape');
  }
  await page.evaluate(() => { window.noAudio = true; });
  await page.locator('.mm-hub').click();
  assert(await page.locator('.mm-sheet .mm-speech').isVisible());
}

async function recall(page, map) {
  await mode(page, 'recall');
  assert.equal(await page.locator('.mm-branch.is-blank').count(), map.nodes.length);
  const first = map.nodes[0];
  await branch(page, first.id).locator('.mm-hint').click();
  assert.match(await page.innerText('#mm-message'), new RegExp(first.hint));
  for (const node of map.nodes) {
    const card = branch(page, node.id);
    assert.equal(await card.locator('strong').innerText(), '···');
    await card.locator('.mm-card').click();
    await page.locator('.mm-rate [data-rate="got"]').click();
    assert(await card.locator('.mm-audio').isVisible());
  }
  await page.locator('[data-retry]').click();
  assert.equal(await page.locator('.mm-branch.is-blank').count(), 1);
  assert(await branch(page, first.id).locator('.mm-card:focus').count());
  await branch(page, first.id).locator('.mm-card').click();
  await page.locator('[data-rate="later"]').click();
  assert(await page.locator('[data-retry]').isVisible());
}

async function fit(page, map) {
  await mode(page, 'fit');
  const [first, second] = map.nodes;
  await chip(page, first.id).press('Enter');
  await branch(page, second.id).locator('.mm-card').press('Enter');
  assert.equal(await page.locator('.mm-branch.is-lit').count(), 0);
  await chip(page, first.id).dragTo(branch(page, first.id));
  assert.equal(await page.locator('.mm-branch.is-lit').count(), 1);
  for (const node of map.nodes.slice(1)) {
    await chip(page, node.id).click();
    await branch(page, node.id).locator('.mm-card').click();
  }
  await page.locator('[data-retry]').click();
  assert.equal(await page.locator('.mm-bank button').count(), 1);
  assert(await page.locator('.mm-bank button:focus').count());
  await chip(page, first.id).click();
  await branch(page, first.id).locator('.mm-card').click();
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').click();
  assert.equal(await page.locator('.mm-bank button').count(), map.nodes.length);
  assert(await page.locator('.mm-bank button:focus').count());
}

async function quiz(page, map) {
  if (!map.nodes[0].quiz) {
    assert.equal(await page.locator('.mm-modes [data-mode="quiz"]').count(), 0);
    return;
  }
  await mode(page, 'quiz');
  const part = page.locator('.mm-quiz');
  const choices = part.locator('.mm-options button');
  const pick = text => part.getByRole('button', {name: text, exact: true}).press('Enter');
  const seen = new Set();
  let retry;
  for (const index of map.nodes.keys()) {
    const translation = await part.locator('h3').innerText();
    const current = map.nodes.find(item => item.translation === translation);
    assert(current);
    const {answer, others} = current.quiz;
    const options = await choices.allTextContents();
    assert.deepEqual([...options].sort(), [answer, ...others].sort());
    assert.equal(await part.locator('.mm-gap').textContent(), current.sentence.replace(current.en, current.en.replace(answer, '___')));
    assert.equal(await part.locator('[data-say]').count(), 0);
    assert(await page.locator('.mm-field').isHidden());
    if (!index) {
      retry = current;
      for (const wrong of others) await pick(wrong);
      assert((await page.innerText('#mm-message')).includes(current.hint));
      assert.equal(await page.innerText('#mm-count'), '已完成 0 / ' + map.nodes.length);
      await mode(page, 'recall');
      await mode(page, 'quiz');
      assert.deepEqual(await choices.allTextContents(), options);
      assert.equal(await part.locator('.mm-options button:disabled').count(), 2);
    }
    await pick(answer);
    assert.equal(await part.locator('.mm-gap').textContent(), current.sentence);
    assert.equal(await part.locator('.mm-primary:focus').count(), 1);
    await part.locator('.mm-audio').click();
    assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [current.sentence, 'en-US']);
    if (!index) {
      await mode(page, 'look');
      await mode(page, 'quiz');
      assert.equal(await part.locator('.mm-gap').textContent(), current.sentence);
    }
    await part.locator('.mm-primary').press('Enter');
    seen.add(current.id);
  }
  assert.equal(seen.size, map.nodes.length);
  await page.locator('[data-retry]').press('Enter');
  assert.equal(await part.locator('h3').innerText(), retry.translation);
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / 1');
  assert.equal(await part.locator('.mm-options button:focus').count(), 1);
  assert.equal(await part.locator('.mm-options button:enabled').count(), 3);
  await pick(retry.quiz.answer);
  await part.locator('.mm-primary').press('Enter');
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').click();
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / ' + map.nodes.length);
  assert.equal(await choices.count(), 3);
}

async function speak(page, map) {
  await mode(page, 'talk');
  if (map.id === 'school') {
    const seen = new Set();
    for (let i = 0; i < 16; i++) {
      for (let slot = 0; slot < 4; slot++) {
        await page.locator('.mm-choices fieldset').nth(slot).getByRole('button').nth((i >> slot) & 1).click();
      }
      await page.locator('.mm-made .mm-primary').click();
      const sentence = await page.innerText('.mm-made strong');
      assert.match(sentence, /^The (teacher|student) (reads (a book|from a notebook)|writes (a book review|in a notebook)) in the (library|classroom)\.$/);
      await page.locator('.mm-made .mm-audio').click();
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [sentence, 'en-US']);
      seen.add(sentence);
    }
    assert.equal(seen.size, 16);
  } else {
    const seen = new Set();
    const prompt = page.locator('.mm-talk .mm-speaking');
    for (let i = 0; i < map.nodes.length; i++) {
      const translation = await prompt.locator('h3').innerText();
      const item = map.nodes.find(n => n.translation === translation);
      assert(item);
      await prompt.locator('.mm-primary').click();
      assert.equal(await prompt.locator('strong').innerText(), item.sentence);
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [item.sentence, 'en-US']);
      await prompt.locator('.mm-rate button').nth(i ? 1 : 0).click();
      seen.add(item.id);
    }
    assert.equal(seen.size, map.nodes.length);
    await page.locator('[data-retry]').click();
    assert.equal(await page.innerText('#mm-count'), '已完成 0 / 1');
    assert(await prompt.locator('button:focus').count());
  }
}

async function main() {
  const browser = await playwright[engine].launch({channel: process.env.PLAYWRIGHT_CHANNEL});
  try {
    const page = await browser.newPage({reducedMotion: 'reduce'});
    const errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    page.on('request', request => {
      if (request.method() !== 'GET' || new URL(request.url()).origin !== url.origin) errors.push(request.url());
    });
    page.setDefaultTimeout(5000);
    for (const [width, height] of [[1920, 1080], [1080, 1920]]) {
      await page.setViewportSize({width, height});
      for (const map of maps) {
        await open(page, map);
        await checkCards(page, map);
        await recall(page, map);
        await fit(page, map);
        await quiz(page, map);
        await speak(page, map);
        assert.deepEqual(errors, []);
        console.log(width, height, map.en, map.nodes[0].quiz ? '点读、回忆、配对、补句和口述通过' : '点读、回忆、配对和口述通过');
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
