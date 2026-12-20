'use strict';

(() => {
  const root = document.querySelector('#like');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-like-scene]')];
  const panels = [...root.querySelectorAll('[data-like-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-like-row]')];
    const count = panel.querySelector('[data-like-count]');
    const audio = panel.querySelector('[data-sp-audio]');

    function reset() {
      audio.textContent = '';
      count.textContent = '0';
      scenes[index].removeAttribute('data-done');
      rows.forEach(row => {
        row.querySelector('[data-like-try]').hidden = false;
        row.querySelector('[data-like-answer]').hidden = true;
        const hint = row.querySelector('[data-like-hint]');
        hint.textContent = '';
        hint.removeAttribute('data-wrong');
      });
    }

    rows.forEach(row => {
      const expected = row.dataset.likeRow === 'adj' ? 'direct' : 'like';
      const hint = row.querySelector('[data-like-hint]');
      row.querySelectorAll('[data-like-pick]').forEach(pick => {
        pick.addEventListener('click', () => {
          stop();
          audio.textContent = '';
          if (pick.dataset.likePick !== expected) {
            hint.setAttribute('data-wrong', '');
            hint.textContent = hint.dataset.error;
            return;
          }
          hint.textContent = '';
          hint.removeAttribute('data-wrong');
          row.querySelector('[data-like-try]').hidden = true;
          const answer = row.querySelector('[data-like-answer]');
          answer.hidden = false;
          const done = panel.querySelectorAll('[data-like-answer]:not([hidden])').length;
          count.textContent = done;
          scenes[index].toggleAttribute('data-done', done === rows.length);
          const say = answer.querySelector('[data-sp-say]');
          say.focus();
          say.click();
        });
      });
    });

    scenes[index].addEventListener('click', () => select(index));
    panel.querySelector('[data-like-reset]').addEventListener('click', () => {
      stop();
      reset();
      panel.querySelector('[data-like-pick]').focus();
    });
    reset();
    panel.querySelector('[data-like-actions]').hidden = false;
  });

  function showHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-like-intro]').hidden = false;
  root.querySelector('[data-like-scenes]').hidden = false;
  select(0);
  showHash();
  window.addEventListener('hashchange', showHash);
})();
