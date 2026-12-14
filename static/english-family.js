/* 共学只读取本页现有词句与例子。轮次、提示和留练清单只在本次打开期间使用。 */
(() => {
  'use strict';
  const dialog = document.getElementById('english-family');
  const start = document.querySelector('[data-family-open]');
  if (!dialog?.showModal || !start) return;
  const kind = dialog.dataset.kind;
  const $ = selector => dialog.querySelector(selector);
  const text = (el, selector) => el.querySelector(selector)?.textContent.trim() || '';
  const all = selector => Array.from(document.querySelectorAll(selector));
  const status = $('.ef-status');
  const form = $('.ef-form');
  const input = form.querySelector('input');
  const reveal = $('[data-reveal]');
  const hint = $('[data-hint]');
  const listen = $('[data-listen]');
  const save = $('[data-save]');
  const next = $('[data-next]');
  const prev = $('[data-prev]');
  const modes = $('.ef-modes');
  const heading = $('#ef-title');
  const title = heading.textContent;
  const storySelect = $('[data-story]');
  const picked = new Set();
  let cards = [], deck = [], index = 0, mode = '', swap = false, soundId = 0;
  const shuffle = items => {
    const shuffled = [...items];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  };

  function cloze(line) {
    const copy = line.cloneNode(true);
    copy.querySelector('strong').textContent = '____';
    return copy.textContent.trim();
  }

  function collect() {
    if (kind === 'grammar') {
      return all('.grammar-word-class-table tbody tr').map(row => ({
        question: text(row, '.grammar-word-class-example'), clue: text(row, 'td small'),
        answer: text(row, 'th strong'), detail: text(row, 'th small'), hint: text(row, 'abbr'),
        en: text(row, '.grammar-word-class-example').replaceAll('·', ','),
      }));
    }
    if (kind === 'pronouns') {
      return all('.pronoun-word').filter(el => !el.closest('details:not([open])') && el.querySelector('.pronoun-example strong')).map(el => {
        const line = el.querySelector('.pronoun-example [lang=en]');
        return {question: cloze(line), clue: text(el, '.pronoun-example p + p'), answer: line.textContent.trim(),
          detail: text(el, '.pronoun-meaning'), hint: text(el, '.pronoun-role') || text(el, '.pronoun-meaning'),
          en: line.textContent.trim()};
      });
    }
    if (kind === 'rhyme') {
      return all('.mnemonic-card').map(el => {
        const examples = el.querySelectorAll('.mnemonic-pair li');
        const row = examples[Math.floor(Math.random() * examples.length)];
        const line = row.querySelector('[lang=en]');
        return {question: cloze(line), clue: text(row, '.mnemonic-translation'), answer: line.textContent.trim(),
          detail: text(el, '.mnemonic-rhyme'), hint: text(el, '.mnemonic-card-title'),
          en: line.textContent.trim().replaceAll(' → ', '. '), source: el};
      });
    }
    const items = window.TTS?.readingItems?.() || all('[data-say-seq]:not([hidden])');
    if (kind === 'texts') {
      return items.map(el => ({
        source: el, en: el.dataset.saySeq, zh: text(el, '.bubble-zh'),
        who: text(el.closest('.dialogue-row'), '.bubble-who-name'), picture: text(el.closest('.dialogue-row'), '.bubble-who'),
        story: el.closest('.dialogue-card'),
      }));
    }
    return items.map(el => ({source: el, en: el.dataset.saySeq, zh: text(el, '.wmeta .zh'),
      ipa: text(el, '.wmeta .ipa'), picture: text(el, '.pic-emoji')}));
  }

  function silence() {
    ++soundId;
    try { window.speechSynthesis?.cancel(); } catch { /* 仍可看提示和答案 */ }
  }

  function example() {
    const id = ++soundId;
    const speak = window.TTS?.speak || window.SpeechKit?.speak;
    const fail = () => {
      if (id === soundId) status.textContent = '暂时听不到示范，可以看提示或揭晓后请家长读。';
    };
    status.textContent = '';
    if (speak) speak(deck[index].en, {onerror: fail});
    else fail();
  }

  function turn() {
    const card = deck[index];
    const child = kind === 'texts' && mode !== 'alternate' ? card.who === mode : index % 2 === 0;
    const badge = $('[data-turn]');
    badge.classList.toggle('ef-parent', child === swap);
    badge.textContent = (child !== swap ? '孩子' : '家长') + (card.who ? '演 ' + card.picture + ' ' + card.who : '先答');
    for (const button of modes.querySelectorAll('[data-role]')) {
      button.textContent = (swap ? '家长演 ' : '孩子演 ') + button.dataset.role;
    }
  }

  function updateSave() {
    const saved = picked.has(deck[index]);
    save.setAttribute('aria-pressed', String(saved));
    save.textContent = saved ? '已留下 · ' + picked.size : '留着再练';
  }

  function questionFor(card) {
    if (kind === 'texts') {
      return {task: '看中文，试着说出这句台词', question: card.zh, answer: card.en,
        hint: '开头是 ' + card.en.split(/\s+/)[0] + ' …'};
    }
    if (kind === 'words') {
      if (card.headword) {
        return {task: '用 ' + card.headword + ' 说出这组搭配', question: card.zh,
          answer: card.en, hint: '开头是 ' + card.en.split(/\s+/)[0] + ' …'};
      }
      const spelling = mode === 'spell';
      const english = mode === 'meaning';
      return {
        task: spelling ? '听一听，拼出这个词' : english ? '这个词是什么意思？' : '用英语怎么说？',
        question: english ? card.en : spelling ? card.en.replace(/[A-Za-z]/g, '＿') : card.picture + ' ' + card.zh,
        answer: english ? card.zh : card.en,
        detail: [card.ipa, spelling ? card.zh : ''].filter(Boolean).join(' · '),
        hint: english ? card.picture || card.zh.slice(0, 2) : spelling ? card.zh : card.en[0] + ' …',
      };
    }
    const task = {grammar: '看这一组例子，猜它们的词类', pronouns: '补上代词，再说一句完整的话', rhyme: '补出空缺，再接一句口诀'};
    return {...card, task: task[kind]};
  }

  function showAnswer(visible) {
    const question = questionFor(deck[index]);
    $('.ef-answer').hidden = !visible;
    $('[data-answer]').textContent = visible ? question.answer : '';
    $('[data-detail]').textContent = visible ? question.detail || '' : '';
    reveal.setAttribute('aria-expanded', String(visible));
    reveal.textContent = visible ? '再遮住' : '看答案';
    hint.hidden = visible || !question.hint;
    if (!visible) $('[data-clue]').textContent = question.clue || '';
    status.textContent = '';
  }

  function draw() {
    silence();
    const card = deck[index];
    const question = questionFor(card);
    const spelling = mode === 'spell';
    $('.ef-end').hidden = true;
    modes.hidden = !modes.children.length;
    $('.ef-stage').hidden = $('.ef-move').hidden = false;
    const progress = $('progress');
    progress.max = deck.length;
    progress.value = index + 1;
    $('[data-count]').textContent = (index + 1) + ' / ' + deck.length;
    prev.disabled = index === 0;
    next.textContent = index === deck.length - 1 ? '结束这轮' : kind === 'texts' ? '下一句' : '下一个';
    prev.textContent = kind === 'texts' ? '上一句' : '上一个';
    turn();
    $('[data-task]').textContent = question.task;
    $('[data-question]').textContent = question.question.trim();
    $('[data-question]').classList.toggle('ef-blanks', spelling);
    $('[data-question]').lang = kind === 'texts' || kind === 'words' && mode !== 'meaning' ? 'zh' : 'en';
    $('[data-answer]').lang = kind === 'grammar' || mode === 'meaning' ? 'zh' : 'en';
    input.value = '';
    form.hidden = !spelling;
    listen.textContent = spelling ? '听单词' : '听示范';
    showAnswer(false);
    updateSave();
    dialog.scrollTop = 0;
  }

  function begin(batch, position = 0) {
    deck = batch;
    picked.clear();
    index = position;
    draw();
  }

  function setupModes() {
    const options = [];
    if (kind === 'words') options.push(['say','看中文说英语'], ['meaning','猜词义'], ['spell','听音拼写']);
    if (kind === 'texts') {
      options.push(['alternate', '轮流读']);
      const roles = [...new Set(cards.map(c => c.who))];
      if (roles.length > 1) roles.forEach(role => options.push([role, '孩子演 ' + role]));
    }
    mode = options[0]?.[0] || '';
    modes.replaceChildren();
    for (const [key, label] of options) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      if (kind === 'texts' && key !== 'alternate') button.dataset.role = key;
      button.setAttribute('aria-pressed', String(mode === key));
      button.addEventListener('click', () => {
        if (mode === key) return;
        mode = key;
        for (const el of modes.children) el.setAttribute('aria-pressed', String(el === button));
        draw();
      });
      modes.append(button);
    }
  }

  function finish() {
    silence();
    modes.hidden = $('.ef-stage').hidden = $('.ef-move').hidden = true;
    $('.ef-end').hidden = false;
    $('.ef-end p').textContent = picked.size ? '留下了 ' + picked.size + ' ' + (kind === 'texts' ? '句' : '题') + '，再试一次吧。' : '换个人先来，再试一次吧。';
    $('[data-review]').hidden = !picked.size;
    (picked.size ? $('[data-review]') : $('[data-again]')).focus();
  }

  function readStory(lines, selected) {
    const story = selected.story;
    cards = lines.filter(c => c.story === story);
    heading.textContent = storySelect.hidden ? text(story, '.dialogue-head p') || title : title;
    storySelect.value = story.id;
    swap = false;
    setupModes();
    begin(cards, cards.indexOf(selected));
  }
  storySelect?.addEventListener('change', () => {
    const lines = collect();
    const firstLine = lines.find(line => line.story.id === storySelect.value);
    if (firstLine) readStory(lines, firstLine);
  });
  function firstCard(items) {
    const selected = items.findIndex(c => c.source?.matches('.reading-selected,.tts-playing'));
    if (selected >= 0) return selected;
    return Math.max(0, items.findIndex(c => c.source?.matches(':target,.learned-flash') || c.story?.matches(':target')));
  }
  start.addEventListener('click', () => {
    cards = collect();
    if (!cards.length) return;
    const first = firstCard(cards);
    if (document.querySelector('.tts-active')) window.TTS?.resetSequence();
    if (kind === 'texts') {
      storySelect.hidden = cards.every(card => card.story === cards[0].story);
      readStory(cards, cards[first]);
    } else {
      const startAt = cards[first];
      if (kind === 'words') cards = [...cards.slice(first), ...cards.slice(0, first)];
      else cards = [startAt, ...shuffle(cards.filter(c => c !== startAt))];
      swap = false;
      setupModes();
      begin(cards.slice(0, 5));
    }
    dialog.showModal();
    dialog.focus();
  });
  start.hidden = false;
  // 搭配练习单独取当前画面里的短语，优先从刚点读的那一条开始。
  const practice = document.getElementById('words-practice');
  if (practice) {
    practice.hidden = false;
    practice.addEventListener('click', () => {
      const words = collect().filter(c => c.source.querySelector('.word-pairs'));
      if (!words.length) return;
      const first = firstCard(words);
      const groups = [...words.slice(first), ...words.slice(0, first)].map(word => {
        const pairs = [...word.source.querySelectorAll('.word-pairs button')];
        if (pairs[1]?.matches('.reading-selected-detail')) pairs.reverse();
        return pairs.map(pair => ({headword: word.en, en: pair.dataset.say, zh: text(pair, 'i')}));
      });
      if (document.querySelector('.tts-active')) window.TTS?.resetSequence();
      cards = groups.map(group => group[0]).concat(groups.flatMap(group => group.slice(1)));
      modes.replaceChildren();
      mode = 'pairs';
      swap = false;
      begin(cards.slice(0, 5));
      dialog.showModal();
      dialog.focus();
    });
  }
  listen.addEventListener('click', example);
  hint.addEventListener('click', () => {
    const question = questionFor(deck[index]);
    $('[data-clue]').textContent = [question.clue, question.hint].filter(Boolean).join(' · ');
  });
  reveal.addEventListener('click', () => showAnswer($('.ef-answer').hidden));
  $('[data-switch]').addEventListener('click', () => { swap = !swap; draw(); });
  save.addEventListener('click', () => {
    const current = deck[index];
    if (picked.has(current)) picked.delete(current);
    else picked.add(current);
    updateSave();
  });
  prev.addEventListener('click', () => { if (index > 0) { --index; draw(); } });
  next.addEventListener('click', () => {
    if (index + 1 >= deck.length) finish();
    else { ++index; draw(); }
  });
  $('[data-again]').addEventListener('click', () => {
    swap = !swap;
    begin(kind === 'texts' ? cards : shuffle(cards).slice(0, 5));
    dialog.focus();
  });
  $('[data-review]').addEventListener('click', () => { begin([...picked]); dialog.focus(); });
  // 鼠标操作后可直接用空格听、回车看答案。Tab 聚焦按钮时保留原生键盘操作。
  dialog.addEventListener('click', event => {
    if (event.detail && event.target.closest('.ef-modes button,.ef-move button,.ef-turn button,.ef-actions button') &&
        !$('.ef-stage').hidden) dialog.focus({preventScroll: true});
  });
  const normalize = value => value.trim().toLowerCase().replaceAll('’', "'").replace(/\s+/g, ' ');
  input.addEventListener('input', () => {
    if (!$('.ef-answer').hidden) showAnswer(false);
    status.textContent = '';
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!input.value.trim()) { status.textContent = '先输入你听到的英文。'; input.focus(); return; }
    const attempt = normalize(input.value);
    const answer = normalize(deck[index].en);
    if (attempt === answer) {
      showAnswer(true);
      status.textContent = '拼对了！再读一次吧。';
    } else {
      let message = '和词卡的拼写不一样，再听一次试试。';
      if (/^[a-z]+$/.test(answer) && /^[a-z]+$/.test(attempt)) {
        const mismatch = [...attempt].findIndex((letter, i) => letter !== answer[i]);
        if (mismatch === -1) message = '开头拼对了！还差 ' + (answer.length - attempt.length) + ' 个字母。';
        else if (mismatch === answer.length) message = '前面拼对了，看看末尾是不是多了字母。';
        else message = '再听一次，检查第 ' + (mismatch + 1) + ' 个字母。';
      }
      status.textContent = message;
      input.focus();
    }
  });
  dialog.addEventListener('keydown', event => {
    if (event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        event.target.closest('input,textarea,select,[contenteditable]')) return;
    const action = {ArrowRight: next, ArrowLeft: prev, ' ': listen, Enter: reveal}[event.key];
    if (!action || $('.ef-stage').hidden || ([' ', 'Enter'].includes(event.key) && event.target.closest('button'))) return;
    event.preventDefault();
    if (!event.repeat) action.click();
  });
  $('[data-exit]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => { silence(); input.value = ''; picked.clear(); });
  window.addEventListener('pagehide', () => { if (dialog.open) dialog.close(); });
})();
