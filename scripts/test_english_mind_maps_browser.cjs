/* 只读验证思维导图及本页练习。复用浏览器测试的 PLAYWRIGHT_MODULE 和站点参数。 */
'use strict';

const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const url = new URL('/words/maps/', process.argv[2] || 'http://127.0.0.1:8012');
const maps = require('../content_sources/english-mind-maps.json');
const photos = require('../content_sources/english-mindmaps-photos.json');
const audioPartnerMaps = ['letter', 'menu', 'music', 'hidden', 'wear', 'builder',
  'double', 'sport', 'cook', 'vowel', 'travel', 'change', 'silent', 'group', 'visit',
  'join', 'cover', 'season'];
const coverMaps = ['body', 'opposite', 'tool', ...audioPartnerMaps];
const connectMaps = ['sea', 'material', 'habitat', ...coverMaps];
const listenMaps = ['weather', 'job', 'rhyme', ...connectMaps];
const termPattern = en => new RegExp('\\b' + en + '\\b');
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
      window.lastSpeechError = options.onerror;
      if (window.noAudio) options.onerror({error: 'not-supported'});
    };
  });
  assert.equal(await page.locator('.mm-board .mm-lines path').count(), map.nodes.length);
  assert.deepEqual(await page.locator('.mm-card .mm-ipa:visible').allTextContents(), map.nodes.map(node => `/${node.ipa}/`));
  assert.equal(await page.locator('.mm-card img').evaluateAll(images => images.every(img => img.naturalWidth && img.alt)), true);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  if (map.id === 'breakfast' || connectMaps.includes(map.id)) {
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
    assert(inside, map.id + ' 超出中心圆');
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
  await page.evaluate(() => { window.noAudio = false; });
}

async function recall(page, map) {
  await mode(page, 'recall');
  assert.equal(await page.locator('.mm-card .mm-ipa:visible').count(), 0);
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
  assert.equal(await page.locator('.mm-card .mm-ipa:visible').count(), 0);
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

async function listen(page, map, pairing = false) {
  const toggle = page.locator(pairing ? 'input[value="audioPartner"]' : '.mm-listen-toggle input');
  if (!(pairing ? audioPartnerMaps : listenMaps).includes(map.id)) {
    assert.equal(await toggle.count(), 0);
    return;
  }
  const part = page.locator('.mm-listen');
  const choices = part.locator('.mm-listen-grid button.mm-pick');
  const status = page.locator('.mm-sheet .mm-speech');
  const sources = await page.locator('.mm-branch').evaluateAll(cards =>
    Object.fromEntries(cards.map(card => [card.dataset.key, card.querySelector('img').src])));
  const images = () => choices.locator('img').evaluateAll(items => items.map(img => img.alt && img.naturalWidth && img.src));
  const retry = new Set();
  const seen = new Set();
  const parent = pairing ? 'partner' : 'fit';
  const original = page.locator('.mm-quiz .mm-options button');
  const before = pairing ? await original.allTextContents() : [];
  await page.evaluate(() => { window.spoken = []; });
  await toggle.press('Space');
  assert.equal(await page.locator('.mm').getAttribute('data-mode'), pairing ? 'audioPartner' : 'listen');
  assert.equal(await page.locator('.mm-modes [data-mode="' + parent + '"]').getAttribute('aria-pressed'), 'true');
  assert.equal(await part.getAttribute('aria-label'), pairing ? '听音配对' : '听音找图');
  if (pairing) assert.equal(await page.innerText('#mm-question'), map.audio_partner_prompt);
  else if (map.listen_prompt) assert.equal(await page.innerText('#mm-question'), map.listen_prompt);
  assert(await part.isVisible());
  assert(await page.locator('.mm-field').isHidden());
  assert(await page.locator('.mm-bank').isHidden());

  async function answer(index) {
    const spoken = await page.evaluate(() => window.spoken.splice(0));
    const node = map.nodes.find(item => item.en === spoken[0]?.[0]);
    assert(node, '出题时应自动朗读导图中的单词');
    assert.deepEqual(spoken, [[node.en, 'en-US']]);
    const text = await page.innerText('.mm-sheet');
    assert.equal(await part.locator('.mm-listen-example').count(), 0);
    assert.doesNotMatch(text, termPattern(node.en));
    assert(!text.includes(node.zh) && !text.includes(node.translation));
    const options = await images();
    assert.equal(await choices.count(), 4);
    assert.equal(new Set(options).size, 4);
    assert(options.every(src => Object.values(sources).includes(src)));
    assert(options.includes(sources[node.partner.id]));
    const answer = pairing ? map.nodes.find(item => item.id === node.partner.id) : node;
    if (pairing) {
      assert.doesNotMatch(text, termPattern(answer.en));
      const half = map.nodes.length / 2;
      const column = map.nodes.indexOf(node) < half ? map.nodes.slice(half) : map.nodes.slice(0, half);
      assert.deepEqual([...options].sort(), column.map(n => sources[n.id]).sort());
    }
    const correct = options.indexOf(sources[answer.id]);
    assert(correct >= 0);
    if (index === undefined) assert(retry.delete(node.id));
    else seen.add(node.id);
    if (index === 0) {
      retry.add(node.id);
      await page.evaluate(() => { window.oldError = window.lastSpeechError; window.noAudio = true; });
      await part.locator('[data-replay]').press('Enter');
      assert.deepEqual(await page.evaluate(() => window.spoken), [[node.en, 'en-US']]);
      assert(await status.isVisible());
      const wrong = choices.nth((correct + 1) % 4);
      await wrong.press('Space');
      assert(await wrong.isDisabled());
      assert.equal(await page.innerText('#mm-count'), '已完成 0 / 8');
      await mode(page, 'look');
      await page.evaluate(() => { window.noAudio = false; window.oldError({error: 'not-supported'}); });
      assert(await status.isHidden());
      assert(await toggle.isHidden());
      await mode(page, parent);
      assert(await toggle.isChecked());
      assert.deepEqual(await images(), options);
      assert(await wrong.isDisabled());
      if (pairing) {
        await page.getByRole('radio', {name: '选英文'}).check();
        assert(await part.isHidden());
        assert.deepEqual(await original.allTextContents(), before);
        await toggle.check();
        assert.deepEqual(await images(), options);
        assert(await wrong.isDisabled());
      }
    }
    if (index === 1) {
      retry.add(node.id);
      await part.locator('[data-hint]').press('Enter');
      const hint = await page.innerText('.mm-sheet');
      assert(hint.includes(node.zh) || hint.includes(node.hint));
      assert.doesNotMatch(hint, termPattern(node.en));
      if (pairing) assert(hint.includes(node.partner.prompt));
    }
    await choices.nth(correct).press('Enter');
    assert.deepEqual(await part.locator('.mm-listen-actions strong').allTextContents(),
      pairing ? [node.en, answer.en] : [node.en]);
    assert.equal(await choices.nth(correct).innerText(), '✓ ' + answer.en);
    assert.equal(await part.locator('.mm-primary:focus').count(), 1);
    if (pairing) {
      const model = map.nodes.indexOf(node) < map.nodes.length / 2 ? node : answer;
      const example = part.locator('.mm-listen-example');
      assert.deepEqual(await example.locator('span').allTextContents(), [model.sentence, model.translation]);
      await example.locator('button').press('Enter');
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [model.sentence, 'en-US']);
    }
    if (pairing && index === 0) {
      await mode(page, 'quiz');
      await mode(page, parent);
      for (const item of [node, answer]) {
        await part.getByRole('button', {name: '朗读 ' + item.en, exact: true}).press('Enter');
        assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [item.en, 'en-US']);
      }
    }
    await page.evaluate(() => { window.spoken = []; });
    await part.locator('.mm-primary').press('Enter');
  }
  for (const index of map.nodes.keys()) await answer(index);
  assert.equal(seen.size, map.nodes.length);
  await page.locator('[data-retry]').press('Enter');
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / 2');
  while (retry.size) await answer();
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').press('Enter');
  if (pairing) {
    await page.getByRole('radio', {name: '选英文'}).check();
    assert.deepEqual(await original.allTextContents(), before);
  } else {
    await toggle.uncheck();
    assert.equal(await page.locator('.mm-bank button:visible').count(), map.nodes.length);
  }
  assert(await part.isHidden());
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
    assert.equal(await part.locator('.mm-gap').textContent(), current.sentence.replace(termPattern(current.en), current.en.replace(answer, '___')));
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

async function spelling(page, map) {
  const toggle = page.getByRole('checkbox', {name: '自己拼写'});
  if (!['baby', 'food', 'shape', ...listenMaps].includes(map.id)) {
    assert.equal(await page.locator('.mm-spell-toggle').count(), 0);
    return;
  }
  await mode(page, 'quiz');
  await toggle.check();
  const part = page.locator('.mm-quiz');
  const input = part.getByRole('textbox', {name: '拼写缺少的单词'});
  const feedback = part.locator('.mm-feedback');
  const seen = new Set();
  const retry = new Set();
  const enter = async text => {
    await input.fill(text);
    await input.press('Enter');
  };
  const current = async () => {
    const translation = await part.locator('h3').innerText();
    return map.nodes.find(item => item.translation === translation);
  };
  for (const index of map.nodes.keys()) {
    const node = await current();
    assert(!seen.has(node.id));
    seen.add(node.id);
    assert(await toggle.isChecked());
    assert.equal(await input.inputValue(), '');
    assert.equal(await part.locator('.mm-options, [data-say]').count(), 0);
    if (index === 0) {
      await enter('   ');
      assert.match(await feedback.innerText(), /先写/);
      assert.equal(await page.innerText('#mm-count'), '已完成 0 / 8');
    }
    if (index === 1) {
      const draft = node.en.slice(0, -1);
      await enter(draft);
      assert((await feedback.innerText()).includes('第 ' + node.en.length + ' 个字母'));
      await mode(page, 'partner');
      assert(await toggle.isHidden());
      await mode(page, 'quiz');
      assert.equal(await input.inputValue(), draft);
      assert((await feedback.innerText()).includes('第 ' + node.en.length + ' 个字母'));
      await enter(node.en + 'x');
      assert.match(await feedback.innerText(), /末尾/);
      await enter(node.en.slice(1));
      await page.keyboard.type(node.en[0]);
      assert.equal(await input.inputValue(), node.en);
      retry.add(node.id);
    }
    if (index === 2) {
      await part.getByRole('button', {name: '看选项'}).press('Enter');
      assert.equal(await part.locator('.mm-options button:focus').count(), 1);
      await mode(page, 'look');
      await mode(page, 'quiz');
      assert.equal(await part.locator('.mm-options button').count(), 3);
      await part.getByRole('button', {name: node.en, exact: true}).press('Enter');
      retry.add(node.id);
    } else {
      await enter(' ' + node.en.toUpperCase() + ' ');
    }
    assert.equal(await part.locator('.mm-gap').textContent(), node.sentence);
    assert.equal(await part.locator('.mm-primary:focus').count(), 1);
    await part.locator('.mm-primary').press('Enter');
  }
  assert.equal(seen.size, 8);
  await page.locator('[data-retry]').press('Enter');
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / 2');
  while (retry.size) {
    const node = await current();
    assert(retry.delete(node.id));
    assert.equal(await input.inputValue(), '');
    assert.equal(await part.locator('input:focus').count(), 1);
    await enter(node.en);
    await part.locator('.mm-primary').press('Enter');
  }
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').press('Enter');
  await input.fill('unfinished');
  await page.locator('[data-restart]').press('Enter');
  assert.equal(await input.inputValue(), '');
  await toggle.uncheck();
  assert.equal(await part.locator('.mm-options button').count(), 3);
}

async function joinWords(page, part, first, last, reverse) {
  const buttons = part.locator('.mm-join-options button');
  const order = await buttons.allTextContents();
  assert.deepEqual([...order].sort(), [first.en, last.en].sort());
  assert.equal(await part.locator('.mm-join-options button:focus').count(), 1);
  assert.equal(await part.locator('.mm-primary, .mm-compound').count(), 0);
  assert.equal(await part.locator('img').count(), 2);
  assert(!(await part.innerText()).includes(first.compound.en));
  if (reverse) {
    await buttons.nth(order.indexOf(last.en)).press('Enter');
    assert.match(await part.innerText('.mm-feedback'), /放在后面/);
    await mode(page, 'look');
    await mode(page, 'partner');
    assert.deepEqual(await buttons.allTextContents(), order);
    assert(await buttons.nth(order.indexOf(last.en)).isDisabled());
  }
  await buttons.nth(order.indexOf(first.en)).press('Space');
  const result = part.locator('.mm-compound');
  assert.equal(await result.locator('button:focus').count(), 1);
  assert((await result.innerText()).includes(first.compound.zh));
  const [topic, key] = first.compound.photo.split('/');
  const photo = require('../content_sources/english-' + topic + '-photos.json')[key];
  assert((await result.locator('img').getAttribute('src')).endsWith('/' + photo.file));
  assert.equal(await result.locator('img').evaluate(async img => { await img.decode(); return img.alt; }), photo.alt);
  for (const href of [photo.url, photo.license_url]) {
    assert(await result.locator('figcaption a[href="' + href + '"]').isVisible());
  }
  await checkCredit(result, first.compound);
}

async function partner(page, map) {
  if (!map.nodes[0].partner) {
    assert.equal(await page.locator('.mm-modes [data-mode="partner"]').count(), 0);
    return;
  }
  await mode(page, 'partner');
  const part = page.getByRole('region', {name: '找搭档'});
  const pairAudio = part.locator('[data-pair-audio]');
  const choices = part.locator('.mm-options button');
  const terms = part.locator('.mm-partner-card strong');
  const swap = map.id === 'vowel';
  const join = map.id === 'join';
  const silent = map.id === 'silent';
  const letterTask = map.id === 'hidden' || map.id === 'double' || swap || silent;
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
    assert.equal(await pairAudio.count(), 0);
    if (!index) retry = cue;
    // 有字母练习时首题只点错字母，单独验证这个错误也会触发重练。
    if (!index && !letterTask && !join) {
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
    if (join) {
      const [first, last] = cue.compound ? [cue, target] : [target, cue];
      await joinWords(page, part, first, last, !index);
    } else if (letterTask) {
      const [short, long] = swap ? [word.match(/[aeiou]/)[0], word]
        : silent ? [cue.silent_letter, target.en]
        : map.id === 'double' ? [target.en.match(/([a-z])\1/)[0], target.en]
        : word.length === 3 ? [word, target.en] : [target.en, word];
      const letters = part.locator('.mm-letters button');
      const start = long.indexOf(short);
      const marked = part.locator('.mm-letters .is-picked');
      assert.deepEqual(await letters.allTextContents(), [...long]);
      assert.equal(await part.locator('.mm-letters button:focus').count(), 1);
      assert.equal(await marked.count(), 0);
      if (!index) {
        const wrong = map.id === 'double' ? start + 1 : silent ? long.search(/[aeiou]/) : long.length - 1;
        await letters.nth(wrong).press('Enter');
        assert.match(await part.innerText('.mm-feedback'), map.id === 'double' ? /往左移一格/ : /再找找/);
        if (silent) assert.match(await part.innerText('.mm-feedback'), /元音字母/);
        await mode(page, 'look');
        await mode(page, 'partner');
        assert.deepEqual(await marked.allTextContents(), [...long.slice(wrong, wrong + short.length)]);
      }
      await letters.nth(start).press('Space');
      assert.deepEqual(await marked.allTextContents(), swap ? [target.en[start]] : [...short]);
      if (swap) {
        assert.equal(await marked.getAttribute('aria-label'), '第 ' + (start + 1) + ' 个字母 ' + target.en[start]);
        assert((await part.innerText('.mm-feedback')).includes(word + ' 就变成了 ' + target.en));
      }
      assert.match(await part.innerText('.mm-feedback'), /找到了/);
      assert.equal(await part.locator('.mm-letters [aria-disabled="true"]').count(), long.length);
    } else {
      assert.equal(await part.locator('.mm-primary:focus').count(), 1);
      assert.equal(await part.locator('.mm-letters').count(), 0);
    }
    if (!index) {
      await mode(page, 'look');
      await mode(page, 'partner');
    }
    assert.deepEqual(await terms.allTextContents(), [word, target.en]);
    if (swap) assert.deepEqual(await part.locator('.mm-letters button').allTextContents(), [...target.en]);
    if (silent) {
      assert.equal(await part.locator('.mm-letters .is-picked').innerText(), cue.silent_letter);
      assert((await part.innerText('.mm-feedback')).includes(cue.silent_letter + ' 都不发音'));
    }
    const sample = join ? (map.nodes.indexOf(cue) < half ? cue : target).compound : target;
    assert.equal(await part.locator('.mm-partner-model strong').innerText(), sample.sentence);
    assert.equal(await part.locator('.mm-partner-model p').innerText(), sample.translation);
    for (const [pos, node] of [cue, target].entries()) {
      const card = part.locator('.mm-partner-card').nth(pos);
      assert.equal(await card.locator('img').getAttribute('src'), await branch(page, node.id).locator('img').getAttribute('src'));
      await checkCredit(card, node);
    }
    for (const text of [cue.en, target.en, sample.sentence]) {
      await part.getByRole('button', {name: '朗读 ' + text, exact: true}).click();
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [text, 'en-US']);
    }
    if (join) {
      const [first, last] = cue.compound ? [cue, target] : [target, cue];
      assert.equal(await pairAudio.innerText(), first.en + ' + ' + last.en + ' → ' + first.compound.en);
      await pairAudio.press('Enter');
      const phrase = [first.en, last.en, first.compound.en].join(', ') + '.';
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [phrase, 'en-US']);
    } else if (map.id === 'group') {
      const [animal, collective] = map.nodes.indexOf(cue) < half ? [cue, target] : [target, cue];
      const one = 'one ' + animal.en;
      const many = 'a ' + collective.en + ' of ' + animal.plural;
      assert.equal(await pairAudio.innerText(), one + ' → ' + many);
      await pairAudio.press('Enter');
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [one + ', ' + many + '.', 'en-US']);
    } else if (map.id === 'rhyme' || swap || silent) {
      await pairAudio.press('Enter');
      assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [cue.en + ', ' + target.en + '.', 'en-US']);
    } else {
      assert.equal(await pairAudio.count(), 0);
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
  const mate = map.nodes.find(node => node.id === retry.partner.id);
  await pick(mate.en);
  if (join) {
    const [first, last] = retry.compound ? [retry, mate] : [mate, retry];
    await joinWords(page, part, first, last, false);
  }
  await part.locator('.mm-primary').press('Enter');
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').click();
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / ' + map.nodes.length);
}

async function checkWires(board, paired) {
  // 把路径两端换算到屏幕坐标，再找实际相接的圆标，兼顾单对重练和侧栏变化。
  const wires = await board.evaluate(el => {
    const badges = [...el.querySelectorAll('.mm-end')];
    return [...el.querySelectorAll('.mm-lines path')].map(path => {
      function end(length) {
        const point = path.getPointAtLength(length).matrixTransform(path.getScreenCTM());
        const badge = badges.find(item => {
          const box = item.getBoundingClientRect();
          return Math.hypot(point.x - box.left - box.width / 2, point.y - box.top - box.height / 2) < 4;
        });
        return badge?.closest('button').dataset.choice;
      }
      return [end(0), end(path.getTotalLength())];
    });
  });
  assert.deepEqual(wires.sort(), paired.map(node => [node.id, node.partner.id]).sort());
}

async function connect(page, map) {
  const cover = page.locator('.mm-cover-toggle input');
  const canCover = coverMaps.includes(map.id);
  assert.equal(await cover.count(), Number(canCover));
  assert(await cover.isHidden());
  if (!connectMaps.includes(map.id)) {
    assert.equal(await page.locator('.mm-connect-toggle, .mm-connect').count(), 0);
    return;
  }
  const hasModes = audioPartnerMaps.includes(map.id);
  const toggle = page.getByRole(hasModes ? 'radio' : 'checkbox', {name: '照片连线'});
  const board = page.getByRole('region', {name: '照片连线'});
  const tile = id => board.locator(`[data-choice="${id}"]`);
  const columns = () => board.locator('[role="group"]').evaluateAll(groups =>
    groups.map(group => [...group.querySelectorAll('button')].map(btn => btn.dataset.choice)));
  const normal = page.locator('.mm-quiz .mm-options button');
  const options = await normal.allTextContents();
  const left = map.nodes.slice(0, 4);
  const [first, retry, third] = left;
  // 仅在首次出题时固定随机数，避免随机碰巧排回原序或两列恰好同行。
  await toggle.evaluate(input => {
    const random = Math.random;
    let n = 0;
    try {
      Math.random = () => (n++ % 2) * .4;
      input.click();
    } finally {
      Math.random = random;
    }
  });
  assert(await board.isVisible());
  assert(await page.locator('.mm-quiz').isHidden());
  assert.equal(await page.locator('.mm-modes [data-mode="partner"]').getAttribute('aria-pressed'), 'true');
  const order = await columns();
  for (const [i, nodes] of [left, map.nodes.slice(4)].entries()) {
    const ids = nodes.map(node => node.id);
    assert.notDeepEqual(order[i], ids);
    assert.deepEqual([...order[i]].sort(), ids.sort());
  }
  assert.notDeepEqual(order[1], order[0].map(id => left.find(node => node.id === id).partner.id));
  assert.equal(await board.locator('strong, [data-say]').count(), 0);
  assert.equal(await board.locator('button:disabled').count(), 4);
  for (const node of map.nodes) {
    assert.equal(await tile(node.id).locator('img').getAttribute('src'), await branch(page, node.id).locator('img').getAttribute('src'));
  }
  await checkWires(board, []);
  if (canCover) {
    const right = board.locator('div:last-child button');
    const letters = ['A', 'B', 'C', 'D'];
    assert.deepEqual(await right.locator('.mm-end').allTextContents(), letters);
    await cover.press('Space');
    assert.deepEqual(await right.locator('.mm-back').allTextContents(), letters);
    assert.deepEqual(await right.evaluateAll(tiles => tiles.map(t => t.getAttribute('aria-label'))),
      letters.map(letter => '翻开右图 ' + letter));
    assert.equal(await right.locator('img, strong, [title]').count(), 0);
    await cover.uncheck();
    assert.deepEqual(await columns(), order);
    assert.equal(await right.locator('img').count(), 4);
    await cover.check();
  }
  await tile(first.id).press('Space');
  assert.equal(await board.locator('div:last-child button:focus:enabled').count(), 1);
  await tile(first.partner.id).press('Enter');
  await tile(retry.id).press('Enter');
  const wrong = tile(third.partner.id);
  await wrong.press('Space');
  assert(await wrong.isDisabled());
  assert.equal(await wrong.locator('.mm-end').innerText(), '×');
  if (canCover) {
    assert(await wrong.locator('img').isVisible());
    assert.equal(await board.locator('.mm-back').count(), 2);
    await tile(first.partner.id).press('Enter');
    assert.deepEqual(await page.evaluate(() => window.spoken.at(-1)), [first.partner.id, 'en-US']);
  }
  if (hasModes) await page.getByRole('radio', {name: '选英文'}).check();
  else await toggle.uncheck();
  assert(await cover.isHidden());
  assert(await board.isHidden());
  assert.deepEqual(await normal.allTextContents(), options);
  await toggle.press('Space');
  await mode(page, 'quiz');
  assert(await toggle.isHidden());
  await mode(page, 'partner');
  assert(await toggle.isChecked());
  assert.deepEqual(await columns(), order);
  assert.equal(await page.innerText('#mm-count'), '已完成 1 / 4 对');
  assert.equal(await tile(retry.id).getAttribute('aria-pressed'), 'true');
  if (canCover) {
    assert(await cover.isChecked());
    assert.equal(await board.locator('.mm-back').count(), 2);
    await tile(third.id).press('Enter');
    assert(await wrong.locator('.mm-back').isVisible());
    await tile(retry.id).press('Enter');
  }
  assert(await wrong.isDisabled());
  assert((await page.innerText('#mm-message')).includes(retry.partner.prompt));
  await checkWires(board, [first]);
  for (const node of left.slice(1)) {
    if (node !== retry) await tile(node.id).press('Enter');
    await tile(node.partner.id).press('Space');
  }
  assert.equal(await page.innerText('#mm-count'), '已完成 4 / 4 对');
  assert(await cover.isHidden());
  await checkWires(board, left);
  const sidebar = page.locator('.mm-layout .sl-collapse');
  await sidebar.click();
  await checkWires(board, left);
  await sidebar.click();
  await page.evaluate(() => { window.spoken = []; });
  for (const node of map.nodes) {
    assert.equal(await tile(node.id).locator('strong').innerText(), node.en);
    await tile(node.id).press('Enter');
  }
  assert.deepEqual(await page.evaluate(() => window.spoken), map.nodes.map(node => [node.en, 'en-US']));
  await page.getByRole('button', {name: '再练这 1 对'}).press('Enter');
  const [sources, targets] = await columns();
  assert.deepEqual(sources, [retry.id]);
  assert.deepEqual(targets.sort(), [...order[1]].sort());
  assert.equal(await board.locator('button:focus').getAttribute('data-choice'), retry.id);
  await checkWires(board, []);
  if (canCover) {
    assert(!await cover.isChecked());
    assert.equal(await board.locator('img').count(), 5);
    await cover.press('Space');
    await tile(retry.id).focus();
  }
  await page.keyboard.press('Enter');
  assert(await wrong.isEnabled());
  await tile(retry.partner.id).press('Space');
  assert.equal(await page.innerText('#mm-count'), '已完成 1 / 1 对');
  assert.equal(await board.locator('.mm-back').count(), 0);
  await checkWires(board, [retry]);
  assert(await page.locator('[data-retry]').isHidden());
  await page.locator('[data-again]').press('Enter');
  assert.equal(await page.innerText('#mm-count'), '已完成 0 / 4 对');
  if (canCover) assert(!await cover.isChecked());
  await checkWires(board, []);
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
  for (const id of listenMaps) assert(maps.some(map => map.id === id), '缺少听音导图 ' + id);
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
    const currentInView = () => {
      const link = document.querySelector('.mm-map-link[aria-current]');
      const list = link.closest('.sl-scroll');
      if (!list?.clientHeight) return false;
      const rect = link.getBoundingClientRect();
      const box = list.getBoundingClientRect();
      return rect.top >= box.top && rect.bottom <= box.bottom && box.bottom <= innerHeight;
    };
    for (const map of maps.filter(item => item.nodes[0].partner)) {
      await open(page, map);
      await page.waitForFunction(currentInView);
      if (connectMaps.includes(map.id)) {
        // 缩小字号时目录也会变短，原来的滚动位置可能把当前项留在上方。
        for (const size of ['large', 'medium', 'large']) {
          await page.evaluate(async size => {
            document.documentElement.dataset.readingSize = size;
            await document.fonts.ready;
            for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame);
          }, size);
          await page.waitForFunction(currentInView);
        }
      }
      assert.equal(await page.evaluate(() => scrollY), 0);
    }
    // 已主动滚回第一项时，改变窗口高度不能把目录再次拉到底部。
    const directory = page.locator('.mm-side .sl-scroll');
    const before = await directory.evaluate(list => {
      list.scrollTop = 0;
      return list.clientHeight;
    });
    await page.setViewportSize({width: 1366, height: 858});
    await page.waitForFunction(height => document.querySelector('.mm-side .sl-scroll').clientHeight > height, before);
    assert.equal(await directory.evaluate(list => list.scrollTop), 0);
    for (const [width, height] of [[1920, 1080], [1080, 1920]]) {
      await page.setViewportSize({width, height});
      for (const map of maps) {
        await open(page, map);
        await checkCards(page, map);
        await recall(page, map);
        await fit(page, map);
        await listen(page, map);
        await quiz(page, map);
        await spelling(page, map);
        await partner(page, map);
        await listen(page, map, true);
        await connect(page, map);
        await speak(page, map);
        assert.deepEqual(errors, []);
        console.log(width, height, map.en, '点读、回忆、配对' + (listenMaps.includes(map.id) ? '、听音找图' : '')
          + (map.nodes[0].quiz ? '、补句' : '')
          + (map.nodes[0].partner ? '、找搭档' : '') + (connectMaps.includes(map.id) ? '、照片连线' : '')
          + (coverMaps.includes(map.id) ? '、盖住右图' : '')
          + (audioPartnerMaps.includes(map.id) ? '、听音配对' : '')
          + (await page.locator('.mm-spell-toggle').count() ? '、拼写' : '')
          + '和口述通过');
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
