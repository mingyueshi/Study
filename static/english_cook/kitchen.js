'use strict';

(() => {
  const root = document.querySelector('#kitchen');
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const picks = [...root.querySelectorAll('[data-kitchen-pick]')];
  const answers = [...root.querySelectorAll('[data-kitchen-answer]')];
  const start = one('[data-kitchen-start]');
  const exit = one('[data-kitchen-exit]');
  const next = one('[data-kitchen-next]');
  const replay = one('[data-kitchen-replay]');
  const text = one('[data-kitchen-text]');
  const progress = one('[data-kitchen-progress]');
  const feedback = one('[data-kitchen-feedback]');
  const guide = progress.textContent;
  let round = [], index = 0, revealed = false;
  const sentence = () => round[index].querySelector('[data-sp-say]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function show(answer, {solved = false, read = false} = {}) {
    stop();
    const listening = round.length > 0;
    const blind = listening && !solved;
    const last = index === round.length - 1;
    const key = answer.dataset.kitchenAnswer;
    root.toggleAttribute('data-listening', blind);
    for (const pick of picks) {
      pick.disabled = solved;
      pick.removeAttribute('data-retry');
      if (listening) pick.removeAttribute('aria-pressed');
      else pick.setAttribute('aria-pressed', String(pick.dataset.kitchenPick === key));
      pick.toggleAttribute('data-match', !blind && pick.dataset.kitchenPick === key);
    }
    start.hidden = listening;
    exit.hidden = !listening;
    text.hidden = !blind || revealed;
    replay.hidden = !blind;
    next.hidden = !solved;
    next.textContent = last ? '再听一轮' : '下一句 →';
    feedback.textContent = solved ? (last ? '五句都选对了！' : '选对了！') : '';
    one('[data-sp-audio]').textContent = '';
    one('[data-kitchen-tip]').hidden = listening && !(solved && last);
    progress.textContent = listening ? '第 ' + (index + 1) + ' / ' + round.length + ' 句' +
      (blind ? ' · 选一幅图，或选“没说具体做法”。' : '') : guide;
    for (const row of answers) {
      row.hidden = row !== answer || (blind && !revealed);
      row.querySelector('.sp-zh').hidden = blind;
      row.querySelector('[data-kitchen-clue]').hidden = blind;
    }
    if (listening) (solved ? next : replay).focus();
    if (read) answer.querySelector('[data-sp-say]').click();
  }

  function begin() {
    round = [...answers];
    for (let i = round.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [round[i], round[j]] = [round[j], round[i]];
    }
    index = 0;
    revealed = false;
    show(round[index], {read: true});
  }
  function reveal() {
    revealed = true;
    text.hidden = true;
    round[index].hidden = false;
  }
  start.addEventListener('click', begin);
  replay.addEventListener('click', () => sentence().click());
  text.addEventListener('click', () => {
    reveal();
    sentence().focus();
  });
  root.addEventListener('sp:speecherror', () => {
    if (!round.length || !next.hidden) return;
    reveal();
    one('[data-sp-audio]').textContent = '暂时无法点读，已显示英文。读句子也能继续选。';
  });
  next.addEventListener('click', () => {
    if (++index === round.length) return begin();
    revealed = false;
    show(round[index], {read: true});
  });
  exit.addEventListener('click', () => {
    round = [];
    show(answers[0]);
    start.focus();
  });
  for (const pick of picks) {
    pick.addEventListener('click', () => {
      const key = pick.dataset.kitchenPick;
      if (!round.length) {
        show(answers.find(item => item.dataset.kitchenAnswer === key), {read: true});
      } else if (key !== round[index].dataset.kitchenAnswer) {
        pick.setAttribute('data-retry', '');
        feedback.textContent = round[index].dataset.hint;
      } else {
        show(round[index], {solved: true});
      }
    });
  }
  one('[data-kitchen-actions]').hidden = false;
  show(answers[0]);
})();
