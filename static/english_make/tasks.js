'use strict';

(() => {
  const root = document.querySelector('#tasks');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-task-scene]')];
  const panels = [...root.querySelectorAll('[data-task-panel]')];
  const rows = [...root.querySelectorAll('[data-task-row]')];
  const count = root.querySelector('[data-task-count]');
  const next = root.querySelector('[data-task-next]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let current;

  function select(index) {
    stop();
    current = index;
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function progress() {
    const done = root.querySelectorAll('[data-task-answer]:not([hidden])').length;
    count.textContent = done;
    panels.forEach((panel, index) => {
      const complete = !panel.querySelector('[data-task-answer][hidden]');
      scenes[index].toggleAttribute('data-done', complete);
      scenes[index].querySelector('span').hidden = !complete;
    });
    next.hidden = done === rows.length;
    root.querySelector('[data-task-tip]').hidden = !next.hidden;
  }

  function reset() {
    for (const row of rows) {
      row.querySelector('[data-task-try]').hidden = false;
      row.querySelector('[data-task-answer]').hidden = true;
      const hint = row.querySelector('[data-task-hint]');
      hint.textContent = '';
      hint.removeAttribute('data-wrong');
    }
    panels.forEach(panel => { panel.querySelector('[data-sp-audio]').textContent = ''; });
    progress();
    select(0);
  }

  rows.forEach(row => {
    const hint = row.querySelector('[data-task-hint]');
    const audio = row.closest('[data-task-panel]').querySelector('[data-sp-audio]');
    row.querySelectorAll('[data-task-pick]').forEach(pick => {
      pick.addEventListener('click', () => {
        stop();
        audio.textContent = '';
        if (pick.dataset.taskPick !== row.dataset.taskRow) {
          hint.setAttribute('data-wrong', '');
          hint.textContent = hint.dataset.taskHint;
          return;
        }
        hint.removeAttribute('data-wrong');
        hint.textContent = '';
        row.querySelector('[data-task-try]').hidden = true;
        const answer = row.querySelector('[data-task-answer]');
        answer.hidden = false;
        progress();
        const say = answer.querySelector('[data-sp-say]');
        say.focus();
        say.click();
      });
    });
  });

  scenes.forEach((button, i) => button.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    // 从下一张开始循环，最后再回到本张未完成的句子。
    for (let i = 1; i <= panels.length; i++) {
      const index = (current + i) % panels.length;
      const first = panels[index].querySelector('[data-task-try]:not([hidden]) [data-task-pick]');
      if (first) {
        select(index);
        first.focus();
        return;
      }
    }
  });
  root.querySelector('[data-task-reset]').addEventListener('click', () => {
    reset();
    scenes[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-task-intro]').hidden = false;
  root.querySelector('[data-task-scenes]').hidden = false;
  root.querySelector('[data-task-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
