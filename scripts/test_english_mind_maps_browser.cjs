/* 只读验证思维导图及本页练习。复用浏览器测试的 PLAYWRIGHT_MODULE 和站点参数。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/words/maps/', process.argv[2] || 'http://127.0.0.1:8012');
const maps = require('../content_sources/english-mind-maps.json');
const photos = require('../content_sources/english-mindmaps-photos.json');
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
  if (map.id === 'breakfast') {
    // 大字下中心词的两个端点也要留在圆形底色内。
    const inside = await page.evaluate(async () => {
      const doc = document.documentElement;
      const old = doc.dataset.readingSize;
      doc.dataset.readingSize = 'large';
      await document.fonts.ready;
      const {x, y, width, height} = document.querySelector('.mm-hub').getBoundingClientRect();
      const label = document.querySelector('.mm-hub strong').getBoundingClientRect();
      if (old) doc.dataset.readingSize = old;
      else delete doc.dataset.readingSize;
      return [label.left, label.right].every(px => [label.top, label.bottom].every(py =>
        Math.hypot((px - x) / width - .5, (py - y) / height - .5) < .5));
    });
    assert(inside, 'breakfast 超出中心圆');
  }
}

async function checkCredit(view, node) {
  const [topic, key] = node.photo.split('/');
  if (topic === 'mindmaps' && photos[key].author_url) {
    assert(await view.locator('figcaption a[href="' + photos[key].author_url + '"]').isVisible());
  }
}

async function checkCards(page, map) {
  for (const node of map.nodes) {
    const card = branch(page, node.id);
    await card.locator('.mm-audio').click();
    assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [node.en, 'en-US']);
    await card.locator('.mm-card').press('Enter');
    assert.equal(await page.innerText('#mm-term'), node.en);
    await checkCredit(page.locator('.mm-dialog'), node);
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
  const toggle = page.getByRole('checkbox', {name: '只看照片'});
  if (map.photo_prompt) {
    await toggle.press('Space');
    assert.equal(await page.innerText('#mm-message'), map.photo_prompt);
    assert.equal(await page.locator('.mm-branch.is-photo img:visible').count(), map.nodes.length);
    assert.equal(await page.locator('.mm-branch .mm-copy:visible, .mm-branch .mm-audio:visible').count(), 0);
    await mode(page, 'look');
    assert(await toggle.isHidden());
    assert.equal(await page.locator('.mm-branch .mm-copy:visible').count(), map.nodes.length);
    await mode(page, 'recall');
    assert(await toggle.isChecked());
    assert.equal(await page.locator('.mm-branch.is-photo').count(), map.nodes.length);
  } else {
    assert.equal(await page.locator('.mm-photo-toggle').count(), 0);
  }
  await branch(page, first.id).locator('.mm-hint').click();
  assert.match(await page.innerText('#mm-message'), new RegExp(first.hint));
  for (const node of map.nodes) {
    const card = branch(page, node.id);
    if (map.photo_prompt) {
      assert(await card.locator('.mm-copy').isHidden());
      assert(!(await card.locator('.mm-hint').getAttribute('aria-label')).includes(node.zh));
    } else {
      assert.equal(await card.locator('strong').innerText(), '···');
    }
    await card.locator('.mm-card').click();
    await page.locator('.mm-rate [data-rate="got"]').click();
    assert(await card.locator('.mm-audio').isVisible());
    assert.equal(await card.locator('strong').innerText(), node.en);
  }
  await page.locator('[data-retry]').click();
  assert.equal(await page.locator('.mm-branch.is-blank').count(), 1);
  assert(await branch(page, first.id).locator('.mm-card:focus').count());
  if (map.photo_prompt) {
    assert.equal(await page.locator('.mm-branch.is-photo').count(), 1);
    await toggle.uncheck();
    assert(await branch(page, first.id).locator('.mm-zh').isVisible());
    assert.equal(await branch(page, first.id).locator('strong').innerText(), '···');
    assert.equal(await page.innerText('#mm-count'), '已完成 0 / 1');
  }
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
    await checkCredit(part, current);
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

async function partner(page, map) {
  if (!map.nodes[0].partner) {
    assert.equal(await page.locator('.mm-modes [data-mode="partner"]').count(), 0);
    return;
  }
  await mode(page, 'partner');
  const part = page.getByRole('region', {name: '找搭档'});
  const choices = part.locator('.mm-options button');
  const terms = part.locator('.mm-partner-card strong');
  const pick = text => part.getByRole('button', {name: text, exact: true}).press('Enter');
  const seen = new Set();
  let retry;
  for (const index of map.nodes.keys()) {
    const [word] = await terms.allTextContents();
    const cue = map.nodes.find(node => node.en === word);
    const target = map.nodes.find(node => node.id === cue.partner.id);
    const half = map.nodes.length / 2;
    const column = map.nodes.indexOf(cue) < half ? map.nodes.slice(half) : map.nodes.slice(0, half);
    const options = await choices.allTextContents();
    assert.deepEqual([...options].sort(), column.map(node => node.en).sort());
    assert.equal(await part.locator('h3').innerText(), cue.partner.prompt);
    assert.equal(await part.locator('img').count(), 1);
    assert.equal(await part.locator('[data-say]').getAttribute('data-say'), cue.en);
    if (!index) {
      retry = cue;
      await pick(options.find(text => text !== target.en));
      assert((await page.innerText('#mm-message')).includes(target.hint));
      assert.equal(await page.innerText('#mm-count'), '已完成 0 / ' + map.nodes.length);
      await mode(page, 'quiz');
      await mode(page, 'partner');
      assert.deepEqual(await choices.allTextContents(), options);
      assert.equal(await part.locator('.mm-options button:disabled').count(), 1);
      assert((await page.innerText('#mm-message')).includes(target.hint));
    }
    await pick(target.en);
    assert.equal(await part.locator('.mm-primary:focus').count(), 1);
    if (!index) {
      await mode(page, 'look');
      await mode(page, 'partner');
    }
    assert.deepEqual(await terms.allTextContents(), [word, target.en]);
    assert.equal(await part.locator('.mm-partner-model strong').innerText(), target.sentence);
    assert.equal(await part.locator('.mm-partner-model p').innerText(), target.translation);
    for (const [pos, node] of [cue, target].entries()) {
      const card = part.locator('.mm-partner-card').nth(pos);
      assert.equal(await card.locator('img').getAttribute('src'), await branch(page, node.id).locator('img').getAttribute('src'));
      await checkCredit(card, node);
    }
    for (const text of [cue.en, target.en, target.sentence]) {
      await part.getByRole('button', {name: '朗读 ' + text, exact: true}).click();
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [text, 'en-US']);
    }
    await part.locator('.mm-primary').press('Enter');
    seen.add(cue.id);
  }
  assert.equal(seen.size, map.nodes.length);
  await page.locator('[data-retry]').press('Enter');
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / 1');
  assert.deepEqual(await terms.allTextContents(), [retry.en]);
  assert.equal(await choices.count(), map.nodes.length / 2);
  assert.equal(await part.locator('.mm-options button:focus').count(), 1);
  await pick(map.nodes.find(node => node.id === retry.partner.id).en);
  await part.locator('.mm-primary').press('Enter');
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').click();
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / ' + map.nodes.length);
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
      await checkCredit(page.locator('.mm-talk'), item);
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
    // 连续加载有缓存的页面，短屏上的末几项也要在目录可视范围内，正文保持在页首。
    await page.setViewportSize({width: 1366, height: 768});
    for (const map of maps.filter(item => item.nodes[0].partner)) {
      await open(page, map);
      await page.waitForFunction(() => {
        const link = document.querySelector('.mm-map-link[aria-current]');
        const list = link.closest('.sl-scroll');
        if (!list?.clientHeight) return false;
        const rect = link.getBoundingClientRect();
        const box = list.getBoundingClientRect();
        return rect.top >= box.top && rect.bottom <= box.bottom && box.bottom <= innerHeight;
      });
      assert.equal(await page.evaluate(() => scrollY), 0);
    }
    for (const [width, height] of [[1920, 1080], [1080, 1920]]) {
      await page.setViewportSize({width, height});
      for (const map of maps) {
        await open(page, map);
        await checkCards(page, map);
        await recall(page, map);
        await fit(page, map);
        await quiz(page, map);
        await partner(page, map);
        await speak(page, map);
        assert.deepEqual(errors, []);
        console.log(width, height, map.en, '点读、回忆、配对' + (map.nodes[0].quiz ? '、补句' : '')
          + (map.nodes[0].partner ? '、找搭档' : '') + '和口述通过');
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
