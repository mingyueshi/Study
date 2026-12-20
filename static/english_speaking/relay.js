/* 同一道指令先读原话，再按听话人和动作拼出转达句。 */
'use strict';

(() => {
  const root = document.querySelector('.sp-relay');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const {frames, hints} = JSON.parse(get('#sp-relay-data').textContent);
  const controls = get('[data-relay-controls]');
  const blank = get('[data-relay-blank]');
  const report = get('[data-relay-report]');
  const tiles = get('[data-relay-tiles]');
  const undo = get('[data-relay-undo]');
  const hint = get('[data-relay-hint]');
  const retry = get('[data-relay-retry]');
  const feedback = get('[data-relay-feedback]');
  const editing = [blank, tiles, hint, undo, get('[data-relay-instruction]')];
  const selected = key => get('input[name="relay-' + key + '"]:checked').value;
  let frame, pair, step;

  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function sentence(holder, example) {
    const button = holder.querySelector('button');
    button.dataset.spSay = example.en;
    button.setAttribute('aria-label', '朗读 ' + example.en + ' ' + example.zh);
    const word = document.createElement('strong');
    word.textContent = example.word;
    button.querySelector('[lang="en"]').replaceChildren(example.before, word, example.after);
    button.querySelector('.sp-zh').textContent = example.zh;
  }

  function showLine() {
    const words = [pair.report.before.trim(), ...pair.tiles.slice(0, step)];
    get('[data-relay-line]').textContent = words.join(' ') + ' ____';
    undo.disabled = !step;
    feedback.textContent = '';
  }

  function showAnswer(done) {
    for (const element of editing) element.hidden = done;
    report.hidden = retry.hidden = !done;
  }

  function clue(reveal = false) {
    const key = ['verb', 'person', pair.tiles[2], 'action'][step];
    feedback.textContent = hints[key] + (reveal ? ' 下一块选 ' + pair.tiles[step] + '。' : '');
    feedback.scrollIntoView({block: 'nearest'});
  }

  function pick(button) {
    if (button.disabled) return;
    stop();
    if (button.dataset.relayTile !== pair.tiles[step]) {
      clue();
      return;
    }
    step++;
    if (step === pair.tiles.length) {
      showAnswer(true);
      feedback.textContent = '传对了！' + frame.why;
      report.querySelector('button').focus({preventScroll: true});
      feedback.scrollIntoView({block: 'nearest'});
    } else {
      const keyboard = button.matches(':focus-visible');
      button.disabled = true;
      showLine();
      if (keyboard) tiles.querySelector('button:enabled').focus();
    }
  }

  function reset() {
    stop();
    const scene = selected('scene');
    for (const photo of root.querySelectorAll('[data-relay-photo]')) {
      photo.hidden = photo.dataset.relayPhoto !== scene;
    }
    frame = frames[scene];
    pair = frame.pairs[selected('person')];
    step = 0;
    sentence(get('[data-relay-direct]'), pair.direct);
    sentence(report, pair.report);
    blank.querySelector('.sp-zh').textContent = pair.report.zh;
    showLine();
    const words = [...pair.tiles, 'said', pair.tiles[2] === 'to' ? 'not to' : 'to'];
    for (let i = words.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [words[i], words[j]] = [words[j], words[i]];
    }
    tiles.replaceChildren(...words.map(word => {
      const button = document.createElement('button');
      button.type = 'button';
      button.lang = 'en';
      button.dataset.relayTile = button.textContent = word;
      button.addEventListener('click', () => pick(button));
      return button;
    }));
    showAnswer(false);
  }

  controls.addEventListener('change', reset);
  undo.addEventListener('click', () => {
    stop();
    const word = pair.tiles[--step];
    const removed = [...tiles.children].find(button => button.dataset.relayTile === word);
    removed.disabled = false;
    showLine();
    removed.focus({preventScroll: true});
  });
  hint.addEventListener('click', () => clue(true));
  retry.addEventListener('click', () => {
    reset();
    tiles.firstElementChild.focus();
  });
  reset();
  controls.hidden = get('[data-relay-actions]').hidden = false;
})();
