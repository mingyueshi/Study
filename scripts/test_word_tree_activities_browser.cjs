/* 访客隔离上下文。词题和讲解由测试服务直接提供，发音使用可控回调。 */
const assert = require('node:assert/strict');
const playwright = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const baseURL = process.argv[2] || 'http://127.0.0.1:8012';
const engine = process.argv[3] || 'chromium';
const tree = '/words/tree/?root=';
const practice = tree + 'practice';

async function openPractice(page, url) {
  const response = url ? await page.goto(url) : await page.reload();
  assert.equal(response.status(), 200, page.url());
  await page.locator('[data-practice-live]:visible, [data-bank-error]:visible').waitFor({timeout: 20000});
  assert.ok(await page.locator('[data-practice-live]').isVisible(), '互动练习初始化失败 ' + page.url());
}

async function lab(page) {
  await page.goto('/words/tree/');
  await page.getByRole('link', {name: '构词实验室', exact: true}).click();
  await page.locator('[data-lab-word]:visible').first().waitFor();
  const words = () => page.locator('[data-lab-word]:visible').allTextContents().then(items => items.map(w => w.trim()));
  assert.deepEqual(await words(), ['happy', 'unhappy', 'unhappiness']);
  for (const length of [1, 2, 3]) {
    await page.locator('[data-lab-next]').press('Enter');
    assert.equal((await words()).length, length);
  }
  assert.equal(await page.locator('[data-lab-word] mark').last().innerText(), 'iness');
  await page.locator('[data-lab-say="unhappy"]').click();
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'unhappy');
  await page.locator('.lab-example button').click();
  const sentence = await page.locator('.lab-example [lang="en"]').innerText();
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), sentence);
  await page.evaluate(() => window.spoken.at(-1).onerror());
  assert.match(await page.locator('[data-lab-status]').innerText(), /暂时无法朗读/);
  const select = (name, value) => page.locator('#lab-' + name).selectOption(value);
  const combine = async expect => {
    assert.ok(await page.locator('[data-lab-result]').isHidden());
    await page.locator('[data-lab-build]').click();
    await page.locator('[data-lab-result="' + expect + '"]:visible').waitFor();
  };
  await select('prefix', 'im');
  await combine('invalid');
  await page.locator('[data-lab-suggestion]').click();
  assert.equal((await words()).at(-1), 'unhappiness');
  await select('prefix', 're');
  await select('suffix', '');
  await combine('unknown');
  await select('base', 'read');
  await select('prefix', 'un');
  await select('suffix', 'able');
  await combine('valid');
  assert.deepEqual(await words(), ['read', 'readable', 'unreadable']);
  await page.locator('.lab-links a').first().click();
  await page.locator('[data-relative-card="unreadable"]:visible').waitFor();
  await page.getByRole('link', {name: '专项练习', exact: true}).click();
  await page.locator('[data-round-title]').waitFor();
}

async function dragAndType(page) {
  await openPractice(page, practice + '&kind=build&size=5&question=build-prediction');
  const piece = part => page.locator('[data-piece="' + part + '"]');
  const slot = i => page.locator('[data-slot="' + i + '"]');
  const submit = page.locator('[data-submit]');
  await piece('dict').dragTo(slot(0));
  await piece('pre').dragTo(slot(1));
  await slot(1).dragTo(slot(0));
  assert.equal(await slot(0).innerText(), 'pre');
  assert.equal(await slot(1).innerText(), 'dict');
  await slot(1).press('Enter');
  assert.ok(await submit.isDisabled());
  await page.locator('[data-clear]').click();
  for (const part of ['pre', 'dict', 'ion']) await piece(part).press('Enter');
  await submit.press('Enter');
  assert.match(await page.locator('[data-verdict]').innerText(), /答对了！prediction/);
  await page.locator('[data-round-size="20"]').click();
  assert.match(await page.locator('[data-turn]').innerText(), /1 \/ 20/);
  await page.locator('[data-practice-kind="spell"]').click();
  assert.equal(new URL(page.url()).searchParams.get('kind'), 'spell');
  const input = page.locator('[data-spell]');
  await input.fill('   ');
  assert.ok(await submit.isDisabled());
  await input.fill('123');
  await input.press('Enter');
  assert.ok(await page.locator('[data-result]').isHidden());
  await input.fill('wrongword');
  await input.press('Enter');
  const id = await page.locator('[data-exercise]').getAttribute('data-question');
  assert.equal(await page.locator('[data-mistakes]').textContent(), '1');
  await openPractice(page);
  await page.locator('[data-review]').click();
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), id);
  await input.fill('  ' + id.slice(6).toUpperCase() + '  ');
  await input.press('Enter');
  assert.equal(await page.locator('[data-mistakes]').textContent(), '0');
  await page.locator('[data-next]').click();
  assert.match(await page.locator('[data-total]').textContent(), /1 \/ 1/);
  await page.locator('[data-another]').click();
  assert.ok(await page.locator('[data-review]').isDisabled());
}

async function allQuestions(page) {
  await openPractice(page, practice + '&size=all');
  const totals = await page.evaluate(async () => {
    const {questions} = await window.readPracticeBank();
    const get = key => document.querySelector('[data-' + key + ']');
    const click = key => get(key).click();
    const check = (ok, msg) => { if (!ok) throw Error(get('exercise').dataset.question + ' ' + msg); };
    const coverage = new Set();
    const wrong = new Set();
    const kinds = new Set();
    function attempt(retry) {
      const id = get('exercise').dataset.question;
      const q = questions.find(item => item.id === id);
      check(get('sound-pair').hidden && !get('sound-pair').childElementCount, '答前没有辨析例词');
      check(get('result').hidden && !get('answer-ipa').textContent, '答前隐藏读音，换题清空旧音标');
      check(retry ? wrong.delete(id) : !coverage.has(id), '错题或题序');
      coverage.add(id);
      const miss = !kinds.has(q.kind);
      if (miss) wrong.add(id);
      kinds.add(q.kind);
      check(get('prompt').textContent === q.prompt && get('submit').disabled, '初始题干和按钮');
      if (q.kind === 'listen' || q.transfer_mode === 'listen') {
        check([...get('options').children].every(b => b.disabled), '听音前可答');
        click('listen');
        check(window.spoken.at(-1).text === q.speech, '听音');
        if (miss) {
          window.spoken.at(-1).onerror();
          check(get('hint-text').textContent.includes(q.hint), '无声回退');
        }
      }
      if (q.kind === 'homophone') {
        check(!get('listen').hidden && get('listen').textContent === '听句子', '同音词听句子');
        click('listen');
        check(window.spoken.at(-1).text === q.speech && q.speech.includes(' '), '同音词语境');
      }
      if (['apply', 'context'].includes(q.kind) || q.transfer_mode === 'sentence') {
        check(get('listen').hidden, '提交前隐藏整句朗读');
      }
      const pictured = q.kind === 'picture' || q.recall_mode === 'image' || (q.kind === 'usage' && q.image);
      check(get('picture').hidden === !pictured && get('result-image').hidden, '配图时机');
      if (q.kind === 'correct') {
        get('typo').children[q.marks[0]].click();
        get('spell').value = miss ? q.typo : q.answer;
        get('spell').dispatchEvent(new Event('input'));
        [...get('reasons').children].find(b => b.textContent === q.reasons[0]).click();
      } else if (q.kind === 'recall' || q.kind === 'usage') {
        check(!get('spell').hidden && get('options').hidden, '独立写词只允许键入');
        check(get('listen').hidden === (q.recall_mode !== 'audio'), '听写朗读时机');
        if (q.recall_mode === 'audio') {
          check(get('spell').disabled, '听写先听示范或看提示');
          click('listen');
          check(window.spoken.at(-1).text === (q.skill === 'homophone' ? q.speech : q.word), '听写示范');
        }
        if (q.recall_mode === 'image') check(get('picture').getAttribute('src') === q.image, '看图写整词');
        if (q.recall_mode === 'family') check(get('stem').textContent === q.base, '家谱词基');
        check(!get('spell').disabled && get('target').textContent === q.target, '独立写词题面');
        get('spell').value = miss ? 'incorrect' : q.answer.toUpperCase();
        get('spell').dispatchEvent(new Event('input'));
      } else if (['spell', 'fill', 'reading'].includes(q.transfer_mode || q.kind)) {
        check(!get('spell').hidden && get('options').hidden && get('listen').hidden, '键入题不提前给出答案');
        if (q.base) check(get('stem').textContent === q.base, '显示词基');
        get('spell').value = miss ? 'incorrect' : q.answer;
        get('spell').dispatchEvent(new Event('input'));
      } else if (['build', 'picture'].includes(q.kind)) {
        const pieces = [...get('pieces').children];
        if (q.kind === 'build') check(pieces.map(p => p.textContent).join('') !== q.answer, '构词未打乱');
        else check(get('picture').getAttribute('src') === q.image && pieces.length === 2, '图片与词块');
        for (const part of miss ? q.choices.slice().reverse() : q.choices) {
          pieces.find(p => p.dataset.piece === part).click();
        }
      } else {
        const choice = [...get('options').children].find(b => (b.textContent !== q.answer) === miss);
        choice.click();
        if (['odd', 'meaning', 'form', 'apply', 'context'].includes(q.kind)) {
          click('preview');
          check(window.spoken.at(-1).text === (q.target && q.kind === 'meaning' ? q.target : choice.textContent), '选项点读');
        }
      }
      if (retry) click('hint');
      click('submit');
      check(!get('result').hidden && get('result').classList.contains('is-wrong') === miss, '判定');
      check(get('sound-pair').hidden === !q.sound_pair, '答后辨析时机');
      if (q.sound_pair) {
        for (const [i, card] of q.sound_pair.entries()) {
          const panel = get('sound-pair').children[i];
          check([card.en, card.ipa, card.zh, card.example.en, card.example.zh]
            .every(value => panel.textContent.includes(value)), '辨析双语例句');
          panel.querySelector('button').click();
          check(window.spoken.at(-1).text === card.en, '辨析点读');
        }
      }
      if (q.kind === 'usage') {
        check(get('target').querySelector('mark')?.textContent === q.cue, '标明判断用词的依据');
        check(get('target').textContent === q.speech, '语境原句');
        check((q.more_lessons || []).every((link, i) =>
          get('more-lessons').children[i]?.getAttribute('href') === link.url), '回到同义原课');
      }
      if (q.kind === 'recall' && q.target) check(get('target').textContent === q.speech, '答后还原原句');
      check(get('explanation').textContent === q.explanation && get('source').getAttribute('href') === q.url, '解析和链接');
      check(q.ipa && get('result').innerText.includes(q.ipa), '解析显示目标词的整词音标');
      if (q.explanation.includes(q.ipa) || q.sound_pair) {
        check(get('answer-ipa').hidden, '解析或辨音卡已有目标词的音标');
      } else {
        check(!get('answer-ipa').hidden && get('answer-ipa').textContent === q.word + ' ' + q.ipa, '整词与读音对应');
      }
      if (['split', 'context'].includes(q.kind)) {
        check(!get('result-image').hidden && get('result-image').getAttribute('src') === q.image, '答后插图');
      }
      check(new URL(get('explore').href).searchParams.get('q') === q.word, '一词多学');
      click('hear-answer');
      check(window.spoken.at(-1).text === q.speech, '答案点读');
      check([document.documentElement, get('exercise'), get('result'), ...get('exercise').querySelectorAll('button')]
        .every(el => !el.clientWidth || el.scrollWidth <= el.clientWidth + 2), '横向溢出');
      click('next');
    }
    const locks = new Set(), trains = new Set(), pears = new Set();
    let phase = 1;
    for (let i = 0; i < questions.length; i++) {
      if (!get('finish').hidden) {
        check(!get('continue-round').hidden, '按轮继续');
        click('continue-round');
        phase++;
      }
      if (/^usage-.*-lock$/.test(get('exercise').dataset.question)) locks.add(phase);
      if (/^usage-.*-train$/.test(get('exercise').dataset.question)) trains.add(phase);
      if (/^usage-contrast-(pair|pear)$/.test(get('exercise').dataset.question)) pears.add(phase);
      attempt(false);
    }
    check(locks.size === 2 && trains.size === 2 && pears.size === 2, '同形异义、同音对照分轮');
    check(get('total').textContent.includes('2983 / 3000') && wrong.size === 17, '混合轮统计');
    for (let i = 0; i < 17; i++) {
      if (!get('finish').hidden) click('redo');
      attempt(true);
    }
    check(/看提示后答对 [1-9]\d* 题/.test(get('summary').textContent) && get('redo').hidden, '错题反馈');
    return [coverage.size, kinds.size, wrong.size, get('mistakes').textContent];
  });
  assert.deepEqual(totals, [3000, 17, 0, '0']);
}

async function dailyReview(page) {
  await openPractice(page, practice + '&kind=form&question=form-planning');
  await page.evaluate(() => {
    localStorage.removeItem('words_tree_review_v1:guest');
    localStorage.setItem('words_tree_mistakes_v1:guest', JSON.stringify(['form-planning', 'form-writer']));
  });
  await openPractice(page);
  await page.locator('[data-daily]').press('Enter');
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'form-writer');
  await page.locator('[data-hint]').click();
  await page.locator('[data-options] button').filter({hasText: /^writer$/}).click();
  await page.locator('[data-submit]').click();
  assert.match(await page.locator('[data-daily-progress]').textContent(), /1 \/ 5/);
  await openPractice(page);
  await page.locator('[data-daily]').click();
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'form-planning');
  await page.locator('[data-options] button').filter({hasText: /^planned$/}).click();
  await page.locator('[data-submit]').click();
  await page.locator('[data-analysis] summary').click();
  const card = page.locator('[data-skill=double]');
  await card.waitFor();
  assert.match(await card.innerText(), /答错 1/);
  assert.match(await page.locator('[data-skill=drop-e]').innerText(), /提示答对 1/);
  assert.match(await card.locator('a').first().getAttribute('href'), /family-plan&word=planning/);
  await card.locator('button').press('Enter');
  assert.equal(await page.locator('[data-round-title]').innerText(), '双写末尾辅音');
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'form-planning');
  await page.locator('[data-options] button').filter({hasText: /^planning$/}).click();
  await page.locator('[data-submit]').click();
  assert.equal(await page.locator('[data-mistakes]').textContent(), '0');
  await openPractice(page);
  assert.match(await page.locator('[data-daily-progress]').textContent(), /2 \/ 5/);
}

async function compoundAndTransfer(page) {
  await page.evaluate(() => {
    localStorage.removeItem('words_tree_review_v1:guest');
    localStorage.removeItem('words_tree_mistakes_v1:guest');
  });
  const get = key => page.locator('[data-' + key + ']');
  await openPractice(page, practice + '&kind=picture&question=picture-sunflower');
  await get('picture').evaluate(image => image.decode());
  await page.locator('[data-piece=sun]').dragTo(page.locator('[data-slot="0"]'));
  await page.locator('[data-piece=flower]').press('Enter');
  await get('submit').press('Enter');
  assert.match(await get('verdict').innerText(), /答对了！sunflower/);
  await openPractice(page, practice + '&kind=form&question=form-planning&size=5');
  const answer = async word => {
    await get('options').getByRole('button', {name: new RegExp(word + '$')}).press('Enter');
    await get('submit').press('Enter');
  };
  await answer('planned');
  await get('follow').click();
  await answer('planning');
  assert.match(await get('transfer-status').innerText(), /原题已改对.*独立答对 0 \/ 2/);
  await get('follow').click();
  assert.match(await get('turn').innerText(), /1 \/ 2/);
  await answer('running');
  assert.ok(await get('contrast').isHidden());
  await get('next').click();
  await get('hint').click();
  await answer('swimming');
  assert.match(await get('contrast').innerText(), /planning.*running.*swimming/s);
  assert.match(await get('transfer-status').innerText(), /独立答对 1 \/ 2/);
  await get('next').click();
  await get('another').click();
  assert.match(await get('turn').innerText(), /2 \/ 5/);
  assert.equal(await get('mistakes').innerText(), '0');
  await openPractice(page);
  await page.locator('[data-transfer-log] summary').click();
  const row = page.locator('[data-origin="form-planning"]');
  assert.match(await row.innerText(), /换词后独立答对 1 \/ 2.*running 独立答对.*swimming 提示答对/s);
  assert.equal(await get('rule').locator('option').count(), 60);
  await get('rule').selectOption('double-ing');
  await get('start-rule').click();
  await answer('running');
  assert.ok(await get('contrast').isHidden());
  await get('next').click();
  await answer('swimming');
  assert.match(await get('transfer-status').innerText(), /独立答对 2 \/ 2/);
  await openPractice(page);
  await answer('planned');
  await page.locator('[data-transfer-log] summary').click();
  assert.match(await row.innerText(), /先改对原题/);
  assert.doesNotMatch(await row.innerText(), /独立答对 2/);

  // 先改对 teacher，再独立完成 actor，最后才改对同组的 learner。
  await page.evaluate(() => {
    const item = (question_id, outcome) => ({question_id, outcome, day: '2026-12-26', due: '2026-12-27',
      step: 0, daily_size: 0});
    localStorage.setItem('words_tree_review_v1:guest', JSON.stringify([
      item('form-learner', 'solo'), item('form-learner', 'miss'), item('transfer-actor', 'solo'),
      item('form-teacher', 'solo'), item('form-teacher', 'miss'),
    ]));
  });
  await openPractice(page);
  await page.locator('[data-transfer-log] summary').click();
  await page.locator('[data-origin=form-teacher] button').click();
  await answer('painter');
  assert.match(await get('transfer-status').innerText(), /teacher.*独立答对 2 \/ 2/);
  await page.locator('[data-transfer-log] summary').click();
  await page.locator('[data-origin=form-learner]').getByText(/独立答对 1 \/ 2/).waitFor();

  await openPractice(page, practice + '&kind=spell&question=spell-cat&size=5');
  const type = async word => {
    await get('spell').fill(word);
    await get('spell').press('Enter');
  };
  await type('mistake');
  await get('follow').click();
  await type('cat');
  await get('follow').click();
  assert.equal(await get('exercise').getAttribute('data-question'), 'transfer-hat');
  await type('HAT');
  assert.ok(await get('contrast').isHidden());
  await get('next').click();
  await get('hint').click();
  await type('mat');
  assert.match(await get('contrast').innerText(), /cat.*hat.*mat/);
  assert.match(await get('transfer-status').innerText(), /独立答对 1 \/ 2/);
  await get('next').click();
  await get('another').click();
  assert.match(await get('turn').innerText(), /2 \/ 5/);

  await openPractice(page, practice + '&kind=transfer&question=transfer-kindness');
  assert.equal(await get('stem').innerText(), 'kind');
  assert.ok(await get('listen').isHidden());
  await type('kind');
  assert.match(await get('writing-feedback').innerText(), /词形要换/);
  await get('hear-answer').click();
  assert.match(await page.evaluate(() => window.spoken.at(-1).text), /her kindness to the lost kitten/);
}

async function writingExercises(page) {
  await openPractice(page, practice + '&kind=fill&question=fill-rewritten');
  const input = page.locator('[data-spell]');
  const hint = page.locator('[data-hint]');
  const clue = page.locator('[data-hint-text]');
  const feedback = page.locator('[data-writing-feedback]');
  for (let i = 0; i < 2; i++) {
    await hint.press('Enter');
    assert.doesNotMatch(await clue.innerText(), /rewritten/);
  }
  await hint.press('Enter');
  assert.match(await clue.innerText(), /write → rewrite → rewritten/);
  await input.fill('REWRITTEN');
  await input.press('Enter');
  assert.match(await page.locator('[data-verdict]').innerText(), /看提示后答对/);
  await openPractice(page, practice + '&kind=fill&question=fill-careless');
  await input.fill('carefully');
  await input.press('Enter');
  assert.match(await feedback.innerText(), /词形要换/);

  await openPractice(page, practice + '&kind=correct&question=correct-running');
  await page.locator('[data-typo] button').nth(3).press('Enter');
  await input.fill('running');
  assert.ok(await page.locator('[data-submit]').isDisabled());
  const q = await page.evaluate(async () => (await window.readPracticeBank()).questions
    .find(item => item.id === 'correct-running'));
  await page.getByRole('button', {name: q.reasons[1], exact: true}).click();
  await page.locator('[data-submit]').click();
  assert.match(await feedback.innerText(), /拼写正确.*再想想原因/);
  assert.deepEqual(await page.locator('[data-comparison] > div').allTextContents(), ['runing', 'running']);
  assert.ok(await page.locator('[data-replay-fix]').isHidden());
  await page.locator('[data-hear-answer]').click();
  assert.deepEqual(await page.evaluate(() => window.spoken.map(s => s.text)), [q.speech]);

  await openPractice(page, practice + '&kind=reading&question=reading-strength');
  assert.equal(await page.locator('[data-exercise]').getAttribute('data-question'), 'reading-strength');
  assert.equal(await page.locator('[data-reading-choice]').inputValue(), 'strong');
  await page.locator('[data-translate]').click();
  assert.ok(await page.locator('.line-zh').first().isVisible());
  await page.locator('[data-translate]').click();
  assert.ok(await page.locator('.line-zh').first().isHidden());
  await page.locator('[data-reading-choice]').selectOption('all');
  assert.match(await page.locator('[data-turn]').innerText(), /1 \/ 90/);
  // 逐句走完全部文章。对照每一段朗读，未填的空只读 blank。
  await page.evaluate(async () => {
    const {passages: stories, questions} = await window.readPracticeBank();
    const bank = new Map(questions.map(q => [q.id, q]));
    const get = key => document.querySelector('[data-' + key + ']');
    const check = (ok, msg) => { if (!ok) throw Error(get('exercise').dataset.question + ' ' + msg); };
    for (const story of Object.values(stories)) {
      const done = new Set();
      const hear = () => {
        get('narrate').click();
        for (const line of story.lines) {
          const expected = !line.question || done.has(line.question)
            ? line.en : bank.get(line.question).target.replace('___', 'blank');
          const last = window.spoken.at(-1);
          check(last.text === expected, '短文朗读与当前进度不符');
          last.onend();
        }
      };
      for (const line of story.lines.filter(row => row.question)) {
        check(get('exercise').dataset.question === line.question, '短文题序');
        check(get('story-title').textContent === story.title, '短文标题');
        check(get('lines').querySelectorAll('.line-gap').length === 3 - done.size, '未作答的空');
        hear();
        get('spell').value = bank.get(line.question).answer;
        get('spell').dispatchEvent(new Event('input'));
        get('submit').click();
        done.add(line.question);
        check(get('lines').querySelector('.reading-active mark').textContent === get('spell').value, '原文还原');
        hear();
        get('next').click();
      }
    }
    check(get('total').textContent.includes('90 / 90'), '全部短文');
  });
}

async function recallExercises(page) {
  const get = key => page.locator('[data-' + key + ']');
  const route = practice + '&kind=recall&size=all';
  await openPractice(page, route + '&mode=audio&question=recall-won');
  assert.equal(await get('turn').innerText(), '第 1 / 58 题');
  assert.ok(await get('spell').isDisabled());
  assert.match(await get('target').innerText(), /sister ___ a prize/);
  await get('listen').press('Enter');
  await get('listen').press('Enter');
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'My sister won a prize for her painting.');
  await page.evaluate(() => window.spoken.at(-1).onerror());
  assert.match(await get('hint-text').innerText(), /无法朗读/);
  await get('spell').fill('WON');
  await get('spell').press('Enter');
  assert.match(await get('verdict').innerText(), /看提示后答对/);
  assert.match(await get('explanation').innerText(), /one/);
  assert.match(await get('target').innerText(), /sister won/);
  assert.match(await get('source').getAttribute('href'), /branch=contrast-one-won&word=won/);

  for (const [mode, word] of [['image', 'airplane'], ['definition', 'bilingual']]) {
    await openPractice(page, route + '&mode=' + mode + '&question=recall-' + word);
    assert.equal(await get('exercise').getAttribute('data-question'), 'recall-' + word);
    assert.ok(await get('builder').isHidden() && await get('options').isHidden());
    assert.equal(await get('picture').isVisible(), mode === 'image');
    await get('hint').press('Enter');
    const first = await get('hint-text').innerText();
    assert.ok(first && !first.includes(word));
    await get('hint').press('Enter');
    const both = await get('hint-text').innerText();
    assert.ok(both.startsWith(first) && both.length > first.length && !both.includes(word));
    assert.ok(await get('hint').isHidden());
    await get('spell').fill(word);
    await get('spell').press('Enter');
    assert.match(await get('verdict').innerText(), /看提示后答对/);
  }
  await openPractice(page, route + '&mode=audio&question=recall-pool');
  for (const [mode, count] of [['image', 91], ['definition', 557], ['family', 322], ['all', 1028]]) {
    const filter = page.locator('[data-recall-mode="' + mode + '"]');
    await filter.press('Enter');
    assert.equal(await filter.getAttribute('aria-current'), 'true');
    assert.equal(new URL(page.url()).searchParams.get('mode'), mode === 'all' ? null : mode);
    assert.equal(await get('turn').innerText(), '第 1 / ' + count + ' 题');
    if (mode !== 'all') {
      assert.equal(await get('picture').isVisible(), mode === 'image');
      assert.ok(await get('listen').isHidden());
      assert.ok(await get('spell').isEnabled());
    }
    assert.ok(await get('options').isHidden());
  }
  await openPractice(page, route + '&mode=family&question=recall-carefully');
  await get('hint').press('Enter');
  await get('hint').press('Enter');
  assert.doesNotMatch(await get('hint-text').innerText(), /carefully/);
  await get('hint').press('Enter');
  assert.match(await get('hint-text').innerText(), /care → careful → carefully/);
  await get('spell').fill('careful');
  await get('spell').press('Enter');
  assert.match(await get('writing-feedback').innerText(), /词形要换/);
  await page.locator('[data-practice-kind="spell"]').click();
  assert.ok(await get('recall-picker').isHidden());
  assert.equal(new URL(page.url()).searchParams.get('mode'), null);
}

async function usageExercises(page) {
  const route = practice + '&kind=usage';
  const get = key => page.locator('[data-' + key + ']');
  await openPractice(page, route + '&size=all&mode=family&question=usage-family-careful');
  assert.equal(await get('stem').innerText(), 'care');
  assert.equal(await get('target').innerText(), 'Mia is a ___ reader.');
  await get('spell').fill('carefully');
  await get('spell').press('Enter');
  assert.match(await get('writing-feedback').innerText(), /词形要换/);
  for (const [mode, count] of [['spelling', 362], ['morphology', 432], ['family', 25], ['base', 81], ['contrast', 46], ['compound', 91], ['all', 1037]]) {
    await page.locator('[data-usage-mode="' + mode + '"]').press('Enter');
    assert.equal(new URL(page.url()).searchParams.get('mode'), mode === 'all' ? null : mode);
    assert.equal(await get('turn').innerText(), '第 1 / ' + count + ' 题');
    assert.ok(await get('recall-picker').isHidden() && await get('usage-picker').isVisible());
  }
  await openPractice(page, route + '&question=usage-family-predict');
  assert.ok(await get('picture').isVisible());
  assert.ok(await get('picture').evaluate(img => img.naturalWidth > 0 && !img.alt.includes('predict')));
  assert.ok(await get('base-row').isHidden());
  assert.ok(await get('listen').isHidden() && await get('preview').isHidden());
  await get('hint').press('Enter');
  assert.doesNotMatch(await get('exercise').innerText(), /predict/i);
  await get('spell').fill('  PREDICT ');
  await get('spell').press('Enter');
  assert.match(await get('verdict').innerText(), /看提示后答对/);
  assert.equal(await get('target').locator('mark').innerText(), 'Can you');
  assert.equal(await get('more-lessons').locator('a').count(), 2);
  await get('hear-answer').press('Enter');
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'Can you predict which paper boat will sink first?');
  await get('next').press('Enter');
  assert.equal(await get('target').locator('mark').count(), 0);
  await page.evaluate(() => localStorage.setItem('words_tree_mistakes_v1:guest',
    JSON.stringify(['usage-spelling-light', 'recall-light'])));
  await openPractice(page);
  await get('review').press('Enter');
  const first = await get('exercise').getAttribute('data-question');
  for (const remaining of [1, 0]) {
    assert.equal(await get('turn').innerText(), '第 1 / 1 题');
    if (!remaining) assert.notEqual(await get('exercise').getAttribute('data-question'), first);
    if (await get('listen').isVisible()) await get('listen').press('Enter');
    await get('spell').fill('light');
    await get('spell').press('Enter');
    await get('next').press('Enter');
    assert.equal(await get('mistakes').textContent(), String(remaining));
    if (remaining) await get('redo').press('Enter');
  }
  assert.ok(await get('redo').isHidden());
  await openPractice(page, practice + '&kind=spell&size=5&question=spell-sun');
  await get('spell').fill('sun');
  await get('spell').press('Enter');
  await get('try-usage').press('Enter');
  assert.equal(await get('exercise').getAttribute('data-question'), 'usage-family-sun');
  assert.ok(await get('base-row').isHidden() && await get('listen').isHidden());
  assert.doesNotMatch(await get('exercise').innerText(), /sun/i);
  await get('spell').fill('sun');
  await get('spell').press('Enter');
  await get('next').press('Enter');
  assert.equal(await get('another').innerText(), '返回原练习');
  await get('another').press('Enter');
  assert.equal(await get('turn').innerText(), '第 2 / 5 题');
  const extra = await page.evaluate(() => JSON.parse(localStorage.getItem('words_tree_review_v1:guest'))[0]);
  assert.equal(extra.question_id, 'usage-family-sun');
  assert.equal(extra.daily_size, 0);
  await openPractice(page, practice + '&kind=spell&question=spell-train');
  await get('spell').fill('train');
  await get('spell').press('Enter');
  await get('try-usage').press('Enter');
  assert.equal(await get('exercise').getAttribute('data-question'), 'usage-spelling-train');
  // 全量轮还会练 toothpaste，它的原课解析提到 toothbrush，应避免加练互相提示。
  await openPractice(page, practice + '&kind=recall&mode=image&size=all&question=recall-toothbrush');
  await get('spell').fill('toothbrush');
  await get('spell').press('Enter');
  assert.ok(await get('try-usage').isHidden());
  await openPractice(page, practice + '&kind=recall&mode=image&size=5&question=recall-airplane');
  const image = await get('picture').getAttribute('src');
  await get('spell').fill('airplane');
  await get('spell').press('Enter');
  assert.ok(await get('try-usage').isVisible());
  await get('try-usage').press('Enter');
  assert.equal(await get('exercise').getAttribute('data-question'), 'usage-compound-airplane');
  assert.equal(await get('picture').getAttribute('src'), image);
  assert.ok(await get('picture').isVisible() && await get('listen').isHidden());
  assert.doesNotMatch(await get('exercise').innerText(), /airplane/i);
  await get('spell').fill('airplane');
  await get('spell').press('Enter');
  assert.match(await get('explanation').innerText(), /air.*[+] plane.*→ airplane/);
  assert.match(await get('source').getAttribute('href'), /root=compound&word=airplane/);
  await get('hear-answer').press('Enter');
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), await get('target').innerText());
  await get('next').press('Enter');
  await get('another').press('Enter');
  assert.equal(await get('turn').innerText(), '第 2 / 5 题');
  await openPractice(page, route + '&mode=contrast&size=20&question=usage-contrast-pear');
  assert.equal(await get('turn').innerText(), '第 1 / 20 题');
  assert.ok(await get('sound-pair').isHidden() && await get('listen').isHidden());
  await get('spell').fill('pair');
  await get('spell').press('Enter');
  assert.match(await get('verdict').innerText(), /正确答案是 pear/);
  assert.equal(await get('sound-pair').locator('button').count(), 2);
  await get('sound-pair').locator('button').first().press('Enter');
  assert.equal(await page.evaluate(() => window.spoken.at(-1).text), 'pair');
  await get('next').press('Enter');
  assert.ok(await get('sound-pair').isHidden());
}

async function fallback(browser) {
  const plain = await browser.newPage({baseURL, javaScriptEnabled: false});
  await plain.goto(tree + 'lab');
  await plain.locator('#lab-prefix').selectOption('im');
  await plain.locator('[data-lab-build]').click();
  assert.ok(await plain.locator('[data-lab-suggestion]').isVisible());
  await plain.goto(practice + '&kind=build&question=build-prediction');
  const sample = plain.locator('[data-practice-static]');
  assert.ok(await sample.isVisible());
  await sample.locator('summary').click();
  assert.match(await sample.innerText(), /prediction/);
  await sample.getByText('下一题 →').click();
  assert.notEqual(new URL(plain.url()).searchParams.get('question'), 'build-prediction');
  await plain.goto(practice + '&kind=picture&question=picture-sunflower');
  assert.ok(await sample.locator('img').isVisible());
  await plain.goto(practice + '&kind=transfer&question=transfer-running');
  await sample.locator('summary').click();
  assert.match(await sample.innerText(), /swimming/);
  await plain.goto(practice + '&kind=transfer&question=transfer-kindness');
  assert.match(await sample.innerText(), /词基 kind/);
  assert.doesNotMatch(await sample.innerText(), /kindness/);
  await sample.getByText('看答案和解析').click();
  assert.match(await sample.innerText(), /kindness/);
  await plain.goto(practice + '&kind=usage&mode=family&question=usage-family-predict');
  assert.doesNotMatch(await sample.innerText(), /predict/i);
  await sample.getByText('看答案和解析').click();
  assert.equal(await sample.locator('mark').innerText(), 'Can you');
  assert.equal(await sample.locator('a[href*="entry="]').count(), 2);
  await sample.getByText('下一题 →').click();
  assert.equal(new URL(plain.url()).searchParams.get('mode'), 'family');
  await plain.goto(practice + '&kind=reading&passage=strong');
  assert.match(await sample.innerText(), /A Strong Paper Bridge/);
  assert.doesNotMatch(await sample.innerText(), /stronger|strength/);
  await sample.getByText('看答案和解析').click();
  assert.match(await sample.innerText(), /stronger/);
  await sample.getByText('选短文').click();
  assert.equal(await sample.locator('a[href*="passage="]').count(), 30);
  await plain.goto(practice + '&kind=recall&mode=image&question=recall-toothbrush');
  assert.ok(await sample.locator('img').isVisible());
  assert.doesNotMatch(await sample.innerText(), /toothbrush/);
  assert.ok(await sample.locator('.practice-answer-ipa').isHidden());
  await sample.getByText('看答案和解析').click();
  assert.match(await sample.locator('.practice-answer-ipa').innerText(), /^toothbrush \/[^/]+\/$/);
  await sample.getByText('下一题 →').click();
  assert.equal(new URL(plain.url()).searchParams.get('mode'), 'image');
  assert.ok(await sample.locator('img').isVisible());
  await plain.goto(practice + '&kind=recall&mode=definition&question=recall-bilingual');
  await sample.getByText('看提示', {exact: true}).click();
  await sample.getByText('再看构词提示').click();
  assert.doesNotMatch(await sample.innerText(), /bilingual/i);
  await sample.getByText('看答案和解析').click();
  assert.match(await sample.innerText(), /bilingual/);
  const compound = practice + '&kind=usage&mode=compound&question=usage-compound-toothbrush';
  await plain.goto(compound);
  assert.ok(await sample.locator('img').isVisible());
  assert.doesNotMatch(await sample.innerText(), /toothbrush/i);
  await sample.getByText('看答案和解析').click();
  assert.match(await sample.innerText(), /tooth.*[+] brush.*→ toothbrush/);
  await sample.getByText('下一题 →').click();
  assert.equal(new URL(plain.url()).searchParams.get('mode'), 'compound');
  await plain.close();

  // 题库失效、内容损坏和依赖脚本缺失都应保留原题、分组及普通导航。
  for (const [pattern, fail] of [
    ['**/tree/bank/*.json', route => route.fulfill({status: 404})],
    ['**/tree/bank/*.json', async route => {
      const bank = await (await route.fetch()).json();
      bank.questions[0] = null;
      await route.fulfill({json: bank});
    }],
    ...['writing', 'review', 'review_plan'].map(name => ['**/tree_' + name + '.js*']),
  ]) {
    const retry = await browser.newPage({baseURL});
    const errors = [];
    retry.on('pageerror', e => errors.push(e.message));
    // 题库只在首次加载时失效，依赖脚本在点「重试」前一直缺失。
    // WebKit 会为同一个脚本先后发出预读和正式两次请求，只拦第一次会让脚本照常加载。
    let broken = true;
    await retry.route(pattern, route => {
      if (!broken) return route.continue();
      if (!fail) return route.abort();
      broken = false;
      return fail(route);
    });
    await retry.goto(compound);
    await retry.locator('[data-bank-error]').waitFor();
    const question = retry.locator('[data-practice-static]');
    assert.ok(await question.isVisible());
    assert.ok(await retry.locator('[data-usage-mode=compound]').isVisible());
    assert.ok(await retry.locator('[data-practice-live]').isHidden());
    assert.doesNotMatch(await question.innerText(), /toothbrush/i);
    await question.getByText('看答案和解析').click();
    assert.match(await question.innerText(), /toothbrush/);
    broken = false;
    await retry.locator('[data-bank-retry]').click();
    await retry.locator('[data-practice-live]').waitFor();
    assert.equal(await retry.locator('[data-exercise]').getAttribute('data-question'), 'usage-compound-toothbrush');
    assert.deepEqual(errors, []);
    await retry.close();
  }

  const offline = await browser.newPage({baseURL});
  await offline.addInitScript(() => {
    Object.defineProperty(window, 'speechSynthesis', {value: undefined});
    Object.defineProperty(window, 'localStorage', {get: () => { throw new Error('storage unavailable'); }});
  });
  await offline.goto(practice + '&kind=listen&question=listen-cow');
  await offline.locator('[data-listen]').click();
  assert.match(await offline.locator('[data-hint-text]').innerText(), /奶牛/);
  await offline.getByRole('button', {name: /snow/}).click();
  await offline.locator('[data-submit]').click();
  assert.match(await offline.locator('[data-storage]').innerText(), /无法保存/);
  await offline.locator('[data-review]').click();
  assert.equal(await offline.locator('[data-exercise]').getAttribute('data-question'), 'listen-cow');
  await offline.goto(practice + '&kind=recall&mode=audio&question=recall-pool');
  await offline.locator('[data-listen]').click();
  assert.match(await offline.locator('[data-hint-text]').innerText(), /无法朗读/);
  await offline.locator('[data-spell]').fill('pool');
  await offline.locator('[data-submit]').click();
  assert.match(await offline.locator('[data-verdict]').innerText(), /看提示后答对/);
  await offline.close();
}

(async () => {
  const browser = await playwright[engine].launch();
  try {
    for (const viewport of [{width: 1080, height: 1920}, {width: 1920, height: 1080}]) {
      const page = await browser.newPage({baseURL, viewport, reducedMotion: 'reduce'});
      page.setDefaultTimeout(7000);
      page.setDefaultNavigationTimeout(20000);
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.addInitScript(() => {
        window.readPracticeBank = async () => {
          const url = document.querySelector('.tree-practice').dataset.bankUrl;
          return (await fetch(url, {credentials: 'omit'})).json();
        };
        window.spoken = [];
        window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
        Object.defineProperty(window, 'speechSynthesis', {value: {
          speak: item => window.spoken.push(item), getVoices: () => [], cancel() {},
        }});
      });
      await lab(page);
      await dragAndType(page);
      await allQuestions(page);
      await dailyReview(page);
      await compoundAndTransfer(page);
      await writingExercises(page);
      await recallExercises(page);
      await usageExercises(page);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(engine, viewport.width, '构词实验、3000 题、语境写词、独立写词、拖放、键盘、今日复习、薄弱点和举一反三通过');
    }
    await fallback(browser);
    console.log(engine, '无脚本、朗读与存储不可用通过');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
