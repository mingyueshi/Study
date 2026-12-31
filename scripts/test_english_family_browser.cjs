/* 竖屏共读回归。访客只取 GET，拦截掌握上报，使用可控的语音回调。 */
'use strict';
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const book = '/books/primary-english-first/';
const story = book + '?unit=4a-u6&tab=texts';
const family = '#english-family';
const open = '[data-family-open]';
const url = path => new URL(path, base).href;
const spoken = page => page.evaluate(() => window.utterances.at(-1)?.text);
const read = (page, field) => page.innerText(family + ' [data-' + field + ']');
const press = (page, field) => page.click(family + ' [data-' + field + ']');
const mode = (page, name) => page.locator('.ef-modes').getByRole('button', {name, exact:true}).click();

function speech() {
  window.utterances = [];
  Object.defineProperty(window, 'SpeechSynthesisUtterance', {value: class { constructor(text) { this.text = text; } }});
  Object.defineProperty(window, 'speechSynthesis', {value: {
    getVoices: () => [], addEventListener() {},
    speak(utterance) { window.utterances.push(utterance); },
    pause() { this.paused = true; }, resume() { this.paused = false; }, cancel() {},
  }});
}
async function layout(page) {
  const overflow = await page.evaluate(() => [document.documentElement,
    ...document.querySelectorAll('.ef-bar,.ef-dialog[open],.ef-stage,.ef-modes,.ef-form,.ef-move,.word-expressions,.word-talk,.word-turns,#words-stages,.scene-phrases,.word-pairs')]
    .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName));
  assert.deepEqual(overflow, [], page.url() + ' ' + overflow.join(', '));
}
async function player(page) {
  await page.goto(url(story));
  const lines = page.locator('.dialogue-card').nth(1).locator('.bubble');
  const play = '#tts-unit-play';
  const sample = 'At the hospital, she turns right.';
  await page.locator('.inline-choice-options button').filter({hasText:'Where does Susu go'}).click();
  await lines.nth(5).click();
  assert.equal(await spoken(page), sample);
  assert.equal(await page.innerText('.ef-bar [data-position]'), '6 / 10');
  await page.click(play);
  assert.equal(await spoken(page), sample);
  assert.equal(await page.innerText('#tts-sequence-current'), sample);
  await page.click('#reading-sidebar-collapse');
  assert.ok(await page.isVisible('.ef-bar [data-play]'));
  await page.click('.ef-bar [data-skip="1"]');
  const following = await lines.nth(6).getAttribute('data-say');
  assert.equal(await spoken(page), following);
  await page.evaluate(() => window.utterances.at(-2).onend());
  assert.equal(await page.innerText('#tts-sequence-current'), following);
  await page.click('.ef-bar [data-play]');
  assert.equal(await page.getAttribute('#tts-sequence-player', 'data-state'), 'paused');
  await page.click('.ef-bar [data-play]');
  assert.equal(await page.getAttribute('#tts-sequence-player', 'data-state'), 'playing');
  await page.click('.ef-bar [data-skip="-1"]');
  await page.click('.ef-bar [data-skip="0"]');
  assert.equal(await spoken(page), sample);
  await page.click('.ef-bar [data-stop]');
  assert.equal(await page.locator('.tts-playing').count(), 0);
  await layout(page);
  await page.reload();
  await page.getByRole('button', {name:/接上次/}).click();
  assert.equal(await spoken(page), sample);
  await page.click('#reading-sidebar-collapse');
  await page.click('#tts-sequence-restart');
  assert.equal(await spoken(page), await page.locator('.bubble').first().getAttribute('data-say'));
  await page.click('#tts-sequence-stop');
  await page.locator('#tts-sequence-player .inline-choice-options button').nth(1).click();
  await lines.nth(9).click();
  assert.ok(await page.isDisabled('.ef-bar [data-skip="1"]'));
  assert.equal(await page.locator('#tts-text-scope').evaluate(el => el.selectedIndex), 2);
  await page.click(open);
  assert.ok(await page.isHidden(family+' [data-story]'));
  assert.equal(await read(page, 'count'), '10 / 10');
  await press(page, 'exit');
}
async function roleplay(page) {
  await page.goto(url(story));
  await page.locator('.dialogue-card').nth(1).locator('.bubble').nth(5).click();
  await page.click(open);
  assert.equal(await read(page, 'count'), '6 / 10');
  assert.match(await read(page, 'question'), /医院/);
  assert.ok(await page.isHidden('#ef-answer'));
  await page.keyboard.press('Enter');
  assert.equal(await read(page, 'answer'), 'At the hospital, she turns right.');
  await page.keyboard.press('Space');
  assert.equal(await spoken(page), await read(page, 'answer'));
  await mode(page, '孩子演 机器人');
  assert.match(await read(page, 'turn'), /孩子演.*机器人/);
  await page.keyboard.press('ArrowRight');
  assert.match(await read(page, 'turn'), /孩子演.*机器人/);
  await press(page, 'switch');
  assert.match(await read(page, 'turn'), /家长演.*机器人/);
  await mode(page, '家长演 机器人');
  await mode(page, '家长演 Lingling');
  assert.match(await read(page, 'turn'), /孩子演.*机器人/);
  await mode(page, '家长演 机器人');
  await press(page, 'next');
  assert.match(await read(page, 'turn'), /家长演.*机器人/);
  await press(page, 'next');
  assert.match(await read(page, 'turn'), /孩子演.*Lingling/);
  await page.keyboard.press('Enter');
  assert.equal(await read(page, 'count'), '9 / 10');
  assert.ok(await page.isVisible('#ef-answer'));
  await layout(page);
  await page.selectOption(family+' [data-story]', {index:0});
  assert.ok(await page.isHidden('#ef-answer'));
  assert.match(await read(page, 'count'), /^1 \/ /);
  await page.keyboard.press('Escape');
  assert.ok(await page.isHidden(family));
}
async function words(page, path) {
  await page.goto(url(path));
  const first = page.locator('.wcard:visible').first();
  const term = await first.getAttribute('data-say-seq');
  await page.click(open);
  await mode(page, '猜词义');
  assert.equal(await read(page, 'question'), term);
  await mode(page, '听音拼写');
  assert.doesNotMatch(await read(page, 'question'), /[a-z]/i);
  await press(page, 'listen');
  assert.equal(await spoken(page), term);
  const input = page.locator('.ef-form input');
  await input.fill('zzzzzz');
  await input.press('Enter');
  assert.ok(await page.isHidden('#ef-answer'));
  assert.match(await page.innerText('.ef-status'), /再听/);
  await input.fill(term.slice(0,-1));
  await input.press('Enter');
  assert.match(await page.innerText('.ef-status'), /还差 1 个字母/);
  await input.fill('  ' + term.toUpperCase());
  await input.press('Enter');
  assert.equal(await read(page, 'answer'), term);
  assert.match(await page.innerText('.ef-status'), /拼对/);
  await layout(page);
  await press(page, 'save');
  for (let i = 0; i < 5; i++) await press(page, 'next');
  assert.ok(await page.isHidden('.ef-modes'));
  await press(page, 'review');
  assert.equal(await read(page, 'count'), '1 / 1');
  assert.equal(await input.inputValue(), '');
  await press(page, 'reveal');
  assert.equal(await read(page, 'answer'), term);
  await press(page, 'exit');
  if (path === book) {
    const card = page.locator('.wcard').nth(8);
    await card.locator('.word-select').click();
    if (await page.isHidden('.ef-bar [data-stop]')) await page.click('#reading-sidebar-collapse');
    await page.click('.ef-bar [data-stop]');
    await page.getByRole('button', {name:/接上次/}).waitFor();
    await page.goto(url(book + '#' + await card.getAttribute('id')));
    await page.waitForFunction(() => {
      const bar = document.querySelector('.ef-bar').getBoundingClientRect();
      const target = document.querySelector('.wcard:target')?.getBoundingClientRect();
      return target && target.top >= bar.bottom && target.top < innerHeight;
    });
    if (page.viewportSize().width >= 760) await page.click('#reading-sidebar-collapse');
  }
  if (page.viewportSize().width < 760) return;
  if (path === book) {
    await first.locator('[data-word-mark=tricky]').click();
    await page.click('[data-word-filter=tricky]');
    await page.click(open);
    assert.equal(await read(page, 'count'), '1 / 1');
    await press(page, 'exit');
    await page.click('[data-word-filter=mastered]');
    assert.ok(await page.isDisabled(open));
  } else {
    const second = page.locator('.wcard').nth(1);
    const word = await second.getAttribute('data-say-seq');
    await second.locator('.word-select').click();
    await page.click('#words-play-btn');
    assert.equal(await spoken(page), word);
    await second.locator('[data-learn]').click();
    await second.locator('[data-learn][aria-pressed=true]').waitFor();
    assert.equal(await page.innerText('#tts-sequence-current'), word);
    assert.equal(await spoken(page), word);
    assert.equal(await page.locator('.wcard.tts-playing').getAttribute('data-say-seq'), word);
    await page.fill('#words-search', 'zzzzzzzzzzzzz');
    assert.ok(await page.isDisabled(open));
    await page.fill('#words-search', 'classroom');
    assert.equal(await page.locator('.tts-playing').count(), 0);
    assert.ok(await page.isEnabled(open));
  }
}
async function sceneStages(page) {
  await page.goto(url('/words/'));
  const cards = page.locator('#words-cards .wcard');
  const stage = key => page.click('#words-stages [data-stage="' + key + '"]');
  // 默认「全部」：四个学段一起列出并逐卡标学段，只有小学词能标记掌握（教室小学 16、初中 23、高中 6、高中以上 18）。
  assert.equal(await page.getAttribute('#words-stages [aria-pressed=true]', 'data-stage'), 'all');
  assert.equal(await cards.count(), 63);
  assert.equal(await cards.locator('.word-pairs mark').count(), 126);
  assert.equal(await cards.locator('[data-learn]').count(), 16);
  assert.deepEqual([...new Set(await cards.locator('.unit-tag').allInnerTexts())], ['小学', '初中', '高中', '高中以上']);
  // 地址指定学段时按指定学段进入。
  await page.goto(url('/words/?stage=primary'));
  assert.equal(await page.getAttribute('#words-stages [aria-pressed=true]', 'data-stage'), 'primary');
  assert.equal(await cards.count(), 16);
  assert.equal(await cards.locator('.word-pairs mark').count(), 32);
  await stage('junior');
  assert.equal(await cards.count(), 23);
  await page.click('.ef-bar [data-skip="0"]');
  assert.equal(await spoken(page), 'row');
  await stage('senior');
  assert.equal(await page.locator('.wcard.reading-selected').count(), 0);
  await stage('college');
  assert.equal(await cards.count(), 18);
  assert.equal(await cards.locator('[data-learn]').count(), 0);
  // 从深链接进入后，手选的搭配优先于旧锚点。
  await page.goto(url('/words/?word=projector'));
  assert.equal(await cards.locator('[data-learn]').count(), 0);
  const second = cards.nth(2).locator('.word-pairs button').nth(1);
  await second.click();
  const phrase = await second.getAttribute('data-say');
  assert.equal(await spoken(page), phrase);
  await page.click('#words-practice');
  assert.equal(await read(page, 'question'), await second.locator('i').innerText());
  assert.equal(await read(page, 'count'), '1 / 5');
  await press(page, 'listen');
  assert.equal(await spoken(page), phrase);
  await press(page, 'reveal');
  assert.equal(await read(page, 'answer'), phrase);
  await layout(page);
  await press(page, 'exit');
  await page.click(open);
  await mode(page, '听音拼写');
  await press(page, 'listen');
  assert.equal(await spoken(page), 'participate');
  await press(page, 'exit');
  await stage('all');
  assert.equal(await cards.count(), 63);
  assert.equal(await cards.locator('[data-learn]').count(), 16);
  assert.equal(await cards.locator('.word-pairs mark').count(), 126);
  await layout(page);
  if (page.viewportSize().width >= 760) {
    await page.fill('#words-search', 'encourage everyone to participate');
    assert.equal(await cards.count(), 1);
    await page.fill('#words-search', '鼓励每个人参与');
    assert.equal(await cards.first().getAttribute('data-say-seq'), 'participate');
    await stage('junior');
    assert.ok(await page.isDisabled('#words-practice'));
    await stage('senior');
    await page.click('#words-play-btn');
    assert.equal(await spoken(page), 'participate');
    await page.click('#words-chips .chip[data-unit] >> nth=1');
    assert.equal(await page.locator('.tts-playing').count(), 0);
    assert.equal(await cards.count(), 6);
    assert.equal(await page.inputValue('#words-search'), '');
  } else {
    await page.click('#reading-sidebar-collapse');
    await page.locator('#words-chips .chip[data-unit]').nth(1).click();
    await page.waitForFunction(() => {
      const top = document.querySelector('#words-stages').getBoundingClientRect().top;
      return top > document.querySelector('.ef-bar').getBoundingClientRect().bottom && top < innerHeight;
    });
  }
  await page.goto(url('/words/?word=participate'));
  assert.equal(await page.locator('.wcard.learned-flash').getAttribute('data-say-seq'), 'participate');
  assert.equal(await page.getAttribute('#words-stages [aria-pressed=true]', 'data-stage'), 'senior');
}
async function expressions(page) {
  for (const [path, word, sample] of [
    [book + '?unit=4a-u2', 'dish', 'dry the dishes'],
    ['/books/primary-english-second/?unit=4b-u6', 'coat', 'take off your coat'],
  ]) {
    await page.goto(url(path));
    const panel = page.locator('[data-expression-word="' + word + '"]');
    const pairs = panel.locator('.word-pairs button');
    assert.equal(await pairs.count(), 2);
    assert.equal(await pairs.locator('mark').count(), 2);
    assert.equal(await pairs.first().getAttribute('data-say'), sample);
    await pairs.first().click();
    assert.equal(await spoken(page), sample);
    const talk = panel.locator('.word-talk');
    const turns = talk.locator('[data-say]');
    assert.ok(await turns.first().isHidden());
    await talk.locator('summary').press('Enter');
    assert.equal(await turns.count(), 2);
    await talk.locator('[data-swap-roles]').click();
    assert.deepEqual(await talk.locator('.word-role').allTextContents(), ['孩子', '家长']);
    await talk.locator('[data-cover-english]').click();
    assert.equal(await talk.locator('[lang=en]:visible').count(), 0);
    assert.equal(await talk.locator('[lang=zh]:visible').count(), 2);
    await turns.first().click();
    assert.equal(await spoken(page), await turns.first().getAttribute('data-say'));
    await talk.locator('[data-cover-english]').click();
    assert.equal(await talk.locator('[lang=en]:visible').count(), 2);
    await layout(page);
    await page.click('#tts-unit-play:visible, .ef-bar [data-play]:visible');
    assert.equal(await spoken(page), word);
    await page.click('#tts-sequence-stop:visible, .ef-bar [data-stop]:visible');
    const lines = await panel.locator('[data-say]').evaluateAll(nodes => nodes.map(n => n.dataset.say));
    const detail = page.locator('.wcard[data-say-seq="' + word + '"] .card-link');
    await page.goto(url(await detail.getAttribute('href')));
    assert.ok(await turns.first().isVisible());
    assert.deepEqual(await panel.locator('[data-say]').evaluateAll(nodes => nodes.map(n => n.dataset.say)), lines);
    await turns.last().click();
    assert.equal(await spoken(page), lines.at(-1));
    await layout(page);
  }
}
async function examples(page) {
  for (const path of ['/grammar/', '/pronouns/', '/pronouns/possessive/', '/english-mnemonics/']) {
    await page.goto(url(path));
    await page.click(open);
    const question = await read(page, 'question');
    assert.ok(question.length);
    if (path !== '/grammar/') assert.match(question, /____/);
    await press(page, 'hint');
    assert.ok(await read(page, 'clue'));
    await press(page, 'listen');
    assert.match(await spoken(page), /[a-z]/i);
    await press(page, 'reveal');
    assert.ok(await read(page, 'answer'));
    await layout(page);
    await press(page, 'next');
    assert.ok(await page.isHidden('#ef-answer'));
    assert.match(await read(page, 'turn'), /家长/);
    await press(page, 'exit');
  }
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const [width,height] of [[1080,1920],[1440,2560],[390,844]]) {
      const page = await browser.newPage({viewport: {width,height}});
      page.setDefaultTimeout(4500);
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/*', route => {
        const request = route.request();
        if (request.method() === 'GET') return route.continue();
        if (request.method() === 'POST' && request.url() === url('/words/api/learn/')) {
          const {target_id,revision,learned} = request.postDataJSON();
          return route.fulfill({json:{target_id, revision:revision+1, learned}});
        }
        errors.push(request.method() + ' ' + request.url());
        return route.abort();
      });
      await page.addInitScript(speech);
      if (width !== 1080) await page.addInitScript(() => {
        localStorage.setItem('study_reading_v1', JSON.stringify({theme:'dark', size:'large'}));
      });
      if (width >= 760) await player(page);
      await roleplay(page);
      await words(page, book);
      await words(page, '/words/');
      await sceneStages(page);
      await expressions(page);
      await examples(page);
      await page.evaluate(() => { delete window.SpeechKit; });
      await page.click(open);
      await press(page, 'listen');
      assert.match(await page.innerText('.ef-status'), /暂时听不到/);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(engine + ' ' + width + '×' + height + ' 共学、遮挡和留练通过');
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
