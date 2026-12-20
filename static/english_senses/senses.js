'use strict';

(() => {
  const root = document.querySelector('#observe');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-sense-item]')];
  const records = [...root.querySelectorAll('[data-sense-record]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function show(index) {
    stop();
    records.forEach((record, i) => {
      record.hidden = i !== index;
      items[i].setAttribute('aria-pressed', String(i === index));
    });
  }

  const tasks = records.map((record, index) => {
    const buttons = [...record.querySelectorAll('[data-sense-step]')];
    const clues = [...record.querySelectorAll('[data-sense-clue]')];
    const audio = record.querySelector('[data-sp-audio]');

    function visit(current) {
      stop();
      audio.textContent = '';
      clues.forEach((clue, i) => {
        clue.hidden = current !== i;
        buttons[i].setAttribute('aria-pressed', String(i === current));
      });
    }

    items[index].addEventListener('click', () => show(index));
    clues.forEach((clue, i) => {
      const attempt = clue.querySelector('[data-sense-try]');
      const answer = clue.querySelector('[data-sense-answer]');
      const hint = clue.querySelector('[data-sense-hint]');
      const picks = [...attempt.querySelectorAll('[data-sense-pick]')];
      buttons[i].addEventListener('click', () => visit(i));
      attempt.hidden = false;
      answer.hidden = true;
      answer.querySelector('[data-sense-actions]').hidden = false;
      for (const pick of picks) {
        pick.addEventListener('click', () => {
          if (pick.dataset.sensePick !== clue.dataset.senseClue) {
            pick.setAttribute('data-wrong', '');
            hint.textContent = pick.dataset.hint;
            return;
          }
          buttons[i].querySelector('span').textContent = '✓';
          buttons[i].setAttribute('data-done', '');
          attempt.hidden = true;
          answer.hidden = false;
          const sentence = answer.querySelector('[data-sp-say]');
          sentence.focus();
          sentence.click();
        });
      }
      clue.querySelector('[data-sense-again]').addEventListener('click', () => {
        stop();
        buttons[i].querySelector('span').textContent = i + 1;
        buttons[i].removeAttribute('data-done');
        picks.forEach(pick => pick.removeAttribute('data-wrong'));
        audio.textContent = hint.textContent = '';
        answer.hidden = true;
        attempt.hidden = false;
        picks[0].focus();
      });
      clue.querySelector('[data-sense-next]').addEventListener('click', () => {
        const next = (i + 1) % clues.length;
        const target = next ? index : (index + 1) % records.length;
        show(target);
        tasks[target].visit(next);
        tasks[target].buttons[next].focus();
      });
    });
    record.querySelector('[data-sense-steps]').hidden = false;
    visit(0);
    return {buttons, visit};
  });

  function follow() {
    const index = records.findIndex(record => '#' + record.id === location.hash);
    if (index < 0) return;
    show(index);
    records[index].scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-sense-items]').hidden = false;
  show(0);
  follow();
  window.addEventListener('hashchange', follow);
})();
