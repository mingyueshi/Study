'use strict';

(() => {
  const root = document.querySelector('#skills');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-skill-scene]')];
  const panels = [...root.querySelectorAll('[data-skill-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-skill-row]')];
    const count = panel.querySelector('[data-skill-count]');
    const audio = panel.querySelector('[data-sp-audio]');
    const spelling = panel.querySelector('[data-skill-spelling]');

    function reset() {
      stop();
      spelling.hidden = true;
      audio.textContent = '';
      count.textContent = '0';
      scenes[index].removeAttribute('data-done');
      rows.forEach(row => {
        row.querySelector('[data-skill-try]').hidden = false;
        row.querySelector('[data-skill-answer]').hidden = true;
        const hint = row.querySelector('[data-skill-hint]');
        hint.textContent = '';
        hint.removeAttribute('data-wrong');
      });
    }

    rows.forEach(row => {
      const hint = row.querySelector('[data-skill-hint]');
      row.querySelectorAll('[data-skill-pick]').forEach(pick => {
        pick.addEventListener('click', () => {
          stop();
          audio.textContent = '';
          hint.textContent = pick.dataset.hint;
          hint.toggleAttribute('data-wrong', Boolean(pick.dataset.hint));
          if (pick.dataset.hint) return;
          row.querySelector('[data-skill-try]').hidden = true;
          const answer = row.querySelector('[data-skill-answer]');
          answer.hidden = false;
          if (row.dataset.skillRow === 'practice') spelling.hidden = false;
          const done = panel.querySelectorAll('[data-skill-answer]:not([hidden])').length;
          count.textContent = done;
          scenes[index].toggleAttribute('data-done', done === rows.length);
          const say = answer.querySelector('[data-sp-say]');
          say.focus();
          say.click();
        });
      });
    });

    scenes[index].addEventListener('click', () => select(index));
    panel.querySelector('[data-skill-reset]').addEventListener('click', () => {
      reset();
      panel.querySelector('[data-skill-pick]').focus();
    });
    reset();
    panel.querySelector('[data-skill-actions]').hidden = false;
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-skill-intro]').hidden = false;
  root.querySelector('[data-skill-scenes]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
