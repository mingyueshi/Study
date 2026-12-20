'use strict';

(() => {
  const root = document.querySelector('#subjects');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-subject-scene]')];
  const panels = [...root.querySelectorAll('[data-subject-panel]')];
  const rows = [...root.querySelectorAll('[data-subject-row]')];
  const next = root.querySelector('[data-subject-next]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let current;

  function nextScene() {
    // 还差一句时留在同一张图上。否则找下一张有空格的图。
    if (panels[current].querySelectorAll('[data-subject-answer][hidden]').length === 1) return current;
    for (let i = 1; i < panels.length; i++) {
      const index = (current + i) % panels.length;
      if (panels[index].querySelector('[data-subject-answer][hidden]')) return index;
    }
    return -1;
  }

  function progress() {
    const done = root.querySelectorAll('[data-subject-answer]:not([hidden])').length;
    root.querySelector('[data-subject-count]').textContent = done;
    root.querySelector('[data-subject-tip]').hidden = done !== rows.length;
    panels.forEach((panel, index) => {
      const complete = !panel.querySelector('[data-subject-answer][hidden]');
      panel.querySelector('[data-subject-compare]').hidden = !complete;
      scenes[index].querySelector('span').hidden = !complete;
    });
    const target = nextScene();
    next.hidden = target < 0;
    next.textContent = target === current ? '换个主语 →' : '下一张 →';
  }

  function select(index) {
    stop();
    current = index;
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      scenes[i].setAttribute('aria-pressed', String(i === index));
    });
    progress();
  }

  function reset() {
    rows.forEach(row => {
      row.querySelector('[data-subject-try]').hidden = false;
      row.querySelector('[data-subject-answer]').hidden = true;
      row.querySelector('[data-subject-feedback]').textContent = '';
      row.querySelectorAll('[data-wrong]').forEach(pick => pick.removeAttribute('data-wrong'));
      const options = row.querySelector('.sp-switch');
      if (Math.random() < .5) options.append(options.firstElementChild);
    });
    panels.forEach(panel => { panel.querySelector('[data-sp-audio]').textContent = ''; });
    select(0);
  }

  rows.forEach(row => {
    const feedback = row.querySelector('[data-subject-feedback]');
    row.querySelectorAll('[data-subject-pick]').forEach(pick => pick.addEventListener('click', () => {
      stop();
      row.closest('[data-subject-panel]').querySelector('[data-sp-audio]').textContent = '';
      feedback.textContent = pick.dataset.hint;
      if (pick.dataset.hint) {
        pick.setAttribute('data-wrong', '');
        return;
      }
      row.querySelector('[data-subject-try]').hidden = true;
      const answer = row.querySelector('[data-subject-answer]');
      answer.hidden = false;
      progress();
      const button = answer.querySelector('[data-sp-say]');
      button.focus();
      button.click();
    }));
  });

  scenes.forEach((button, i) => button.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    const target = nextScene();
    if (target < 0) return;
    select(target);
    panels[target].querySelector('[data-subject-try]:not([hidden]) button').focus();
  });
  root.querySelector('[data-subject-reset]').addEventListener('click', () => {
    reset();
    scenes[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-subject-intro]').hidden = false;
  root.querySelector('[data-subject-scenes]').hidden = false;
  root.querySelector('[data-subject-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
