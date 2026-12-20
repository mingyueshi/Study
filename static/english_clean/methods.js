'use strict';

(() => {
  const root = document.querySelector('#methods');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-method-scene]')];
  const panels = [...root.querySelectorAll('[data-method-panel]')];
  const rows = [...root.querySelectorAll('[data-method-row]')];
  const next = root.querySelector('[data-method-next]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  const pending = panel => panel.querySelectorAll('[data-method-try]:not([hidden])');
  let current;

  function nextIndex() {
    if (pending(panels[current]).length === 1) return current;
    for (let step = 1; step < panels.length; step++) {
      const index = (current + step) % panels.length;
      if (pending(panels[index]).length) return index;
    }
    return -1;
  }

  function progress() {
    const left = pending(root).length;
    root.querySelector('[data-method-count]').textContent = rows.length - left;
    root.querySelector('[data-method-tip]').hidden = left > 0;
    panels.forEach((panel, i) => {
      const unfinished = pending(panel).length > 0;
      panel.querySelector('[data-method-compare]').hidden = unfinished;
      scenes[i].querySelector('span').hidden = unfinished;
    });
    const target = nextIndex();
    next.hidden = target < 0;
    next.textContent = target === current ? '看另一问 →' : '下一张 →';
  }

  function select(index) {
    stop();
    current = index;
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      scenes[i].setAttribute('aria-pressed', String(i === index));
      panel.querySelector('[data-sp-audio]').textContent = '';
    });
    progress();
  }

  function reset() {
    for (const row of rows) {
      row.querySelector('[data-method-try]').hidden = false;
      row.querySelector('[data-method-answer]').hidden = true;
      row.querySelector('[data-method-feedback]').textContent = '';
      row.querySelectorAll('[data-retry]').forEach(button => button.removeAttribute('data-retry'));
      const choices = row.querySelector('.sp-switch');
      if (Math.random() < .5) choices.append(choices.firstElementChild);
    }
    select(0);
  }

  for (const row of rows) {
    for (const button of row.querySelectorAll('[data-method-pick]')) {
      button.addEventListener('click', () => {
        stop();
        panels[current].querySelector('[data-sp-audio]').textContent = '';
        row.querySelector('[data-method-feedback]').textContent = button.dataset.hint;
        // 两个句尾都合乎语法。没有答到所问时只作提示，保留原来的说法。
        if (button.dataset.hint) {
          button.setAttribute('data-retry', '');
          return;
        }
        row.querySelector('[data-method-try]').hidden = true;
        const answer = row.querySelector('[data-method-answer]');
        answer.hidden = false;
        progress();
        const speaker = answer.querySelector('[data-sp-say]');
        speaker.focus();
        speaker.click();
      });
    }
  }

  scenes.forEach((button, index) => button.addEventListener('click', () => select(index)));
  next.addEventListener('click', () => {
    const index = nextIndex();
    if (index < 0) return;
    select(index);
    pending(panels[index])[0].closest('[data-method-row]').querySelector('.method-question').focus();
  });
  root.querySelector('[data-method-reset]').addEventListener('click', () => {
    reset();
    scenes[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-method-intro]').hidden = false;
  root.querySelector('[data-method-scenes]').hidden = false;
  root.querySelector('[data-method-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
