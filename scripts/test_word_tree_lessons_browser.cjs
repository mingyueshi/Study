/* 访客只读验收。用受控发音回调检验词句、听辨、重试和失败回退。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const trees = require('../content_sources/word-pedigrees.json').trees;
const groups = require('../content_sources/word-contrasts.json').groups;
const baseURL = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';

async function checkWidth(page) {
  const problems = await page.evaluate(() =>
    [document.documentElement, ...document.querySelectorAll('.relative-word, .word-lesson, .relative-card, .contrast-word, .contrast-quiz')]
      .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 2)
      .map(el => el.className || el.tagName));
  assert.deepEqual(problems, [], page.url());
}

async function checkTree(page, tree) {
  await page.goto('/words/tree/?branch=family-' + tree.id);
  const words = await page.evaluate(() => {
    const rows = [];
    for (const node of document.querySelectorAll('[data-relative]')) {
      node.click();
      const card = document.querySelector('[data-relative-card]:not([hidden])');
      const spoken = window.spoken.at(-1).text;
      card.querySelector('.lesson-sentence button').click();
      const marked = el => [...el.querySelectorAll('mark')].map(mark => mark.textContent);
      rows.push([node.querySelector('b').textContent.trim(), card.dataset.relativeCard,
        new URL(location.href).searchParams.get('word'), spoken, window.spoken.at(-1).text,
        marked(node), marked(card.querySelector('h3')),
        node.querySelector('.relative-ipa').innerText, card.querySelector('.relative-ipa').innerText]);
    }
    return rows;
  });
  assert.deepEqual(words, tree.nodes.map(w => {
    const marks = w.changes ? [...w.changes.matchAll(/\[([a-z]+)\]/g)].map(match => match[1])
      : w.parent ? w.en.split(w.parent).filter(Boolean) : [];
    return [w.en, w.en, w.en, w.speech || w.en, w.example.en, marks, marks, w.ipa, w.ipa];
  }), tree.id);
  await checkWidth(page);
}

async function checkPair(page, group, pair) {
  await page.goto('/words/tree/?branch=contrast-' + pair.id);
  const result = await page.evaluate(() => {
    const get = selector => document.querySelector(selector);
    const feedback = () => get('[data-quiz-feedback]').textContent;
    const listen = get('[data-quiz-listen]');
    const choices = [...document.querySelectorAll('[data-choice]')];
    const locked = choices.every(choice => choice.disabled);
    for (const button of document.querySelectorAll('[data-pronounce]')) button.click();
    const words = window.spoken.map(u => u.text);
    listen.click();
    const sample = window.spoken.at(-1);
    listen.click();
    const replay = window.spoken.at(-1);
    replay.onerror();
    const fallback = feedback();
    get('[data-quiz-hint]').click();
    const hint = feedback();
    const index = [...document.querySelectorAll('.contrast-word')].findIndex(el =>
      [...el.querySelectorAll('[data-pronounce]')].some(b => b.dataset.pronounce === sample.text));
    choices[1 - index].click();
    const wrong = feedback();
    choices[index].click();
    const correct = feedback();
    get('[data-quiz-again]').click();
    sample.onerror();
    return {locked, words, index, sample: sample.text, replay: replay.text, fallback, hint, wrong, correct,
      restarted: choices.every(c => c.disabled) && feedback().includes('准备好')};
  });
  const answer = pair.words[result.index];
  assert.ok(answer && result.locked && result.restarted, pair.id);
  assert.deepEqual(result.words, pair.words.flatMap(w => [w.en, w.example.en]));
  const sentence = group.id === 'homophone';
  assert.equal(result.sample, sentence ? answer.example.en : answer.en);
  assert.equal(result.replay, result.sample);
  assert.match(result.fallback, /暂时无法朗读/);
  assert.ok(result.hint.includes(sentence ? answer.example.zh : answer.zh));
  assert.match(result.wrong, /再试一次/);
  assert.match(result.correct, /答对了/);
  await checkWidth(page);
}

async function navigate(page) {
  await page.goto('/words/tree/');
  await page.getByRole('link', {name: '单词家谱', exact: true}).click();
  await page.locator('[data-relative="carefully"]').press('Enter');
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'carefully');
  await page.reload();
  assert.ok(await page.locator('[data-relative-card="carefully"]').isVisible());
  await page.locator('[name=within]').check();
  await page.locator('#tree-query').fill('粗心');
  await page.locator('#tree-query').press('Enter');
  await page.locator('#tree-results li a').first().click();
  await page.locator('[data-relative="carelessness"]').click();
  assert.equal(new URL(page.url()).searchParams.get('within'), 'family-care');
  await page.locator('[data-tree-clear-search]').click();
  assert.equal(new URL(page.url()).searchParams.get('word'), 'carelessness');
  assert.equal(new URL(page.url()).searchParams.has('q'), false);
  await page.getByRole('link', {name: '拼读辨析', exact: true}).click();
  await page.locator('[data-quiz-listen]').click();
  await page.locator('.lesson-head nav a').last().click();
  assert.ok(await page.locator('[data-choice]').first().isDisabled());
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      const page = await browser.newPage({baseURL, viewport, reducedMotion: 'reduce'});
      const errors = [];
      page.on('pageerror', err => errors.push(err.message));
      page.setDefaultTimeout(6000);
      page.setDefaultNavigationTimeout(20000);
      await page.addInitScript(() => {
        window.spoken = [];
        window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
        Object.defineProperty(window, 'speechSynthesis', {value: {
          speak: utterance => window.spoken.push(utterance), cancel() {}, getVoices() { return []; },
        }});
      });
      await navigate(page);
      for (const tree of trees) await checkTree(page, tree);
      for (const group of groups) for (const pair of group.pairs) await checkPair(page, group, pair);
      assert.deepEqual(errors, []);
      console.log(engine, viewport.width, '单词家谱和拼读辨析通过');
      await page.close();
    }
    const plain = await browser.newPage({baseURL, javaScriptEnabled: false});
    await plain.goto('/words/tree/?branch=family-care');
    await plain.locator('[data-relative="carefulness"]').click();
    assert.ok(await plain.locator('[data-relative-card="carefulness"]').isVisible());
    const term = trees[0].nodes.find(node => node.en === 'carefulness');
    assert.equal(await plain.locator('[data-relative-card="carefulness"] .relative-ipa').innerText(), term.ipa);
    await plain.goto('/words/tree/?branch=contrast-right-write');
    assert.equal(await plain.locator('.contrast-word').count(), 2);
    assert.ok(await plain.locator('.contrast-quiz').isHidden());
    console.log(engine, '无脚本阅读通过');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
