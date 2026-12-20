'use strict';

(() => {
  const root = document.querySelector('#tickets');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-ticket-tab]')];
  const panels = [...root.querySelectorAll('[data-ticket-panel]')];
  const rows = [...root.querySelectorAll('[data-ticket-row]')];
  const next = root.querySelector('[data-ticket-next]');
  const pending = container => container.querySelectorAll('[data-ticket-try]:not([hidden])');

  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    for (const status of root.querySelectorAll('[data-sp-audio]')) status.textContent = '';
  }

  function progress() {
    const left = pending(root).length;
    root.querySelector('[data-ticket-count]').textContent = rows.length - left;
    root.querySelector('[data-ticket-tip]').hidden = left !== 0;
    next.hidden = left === 0;
    panels.forEach((panel, i) => {
      const unfinished = pending(panel).length > 0;
      tabs[i].querySelector('span').hidden = unfinished;
      if (!panel.hidden) next.textContent = unfinished ? '下一句 →' : i === 0 ? '换到回程 →' : '换到去程 →';
    });
  }

  function select(index) {
    stop();
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      tabs[i].setAttribute('aria-pressed', String(i === index));
    });
    progress();
  }

  function reset() {
    for (const row of rows) {
      row.querySelector('[data-ticket-try]').hidden = false;
      row.querySelector('[data-ticket-answer]').hidden = true;
      row.querySelector('[data-ticket-feedback]').textContent = '';
      const group = row.querySelector('.sp-switch');
      const choices = [...group.children];
      while (choices.length) {
        const [button] = choices.splice(Math.floor(Math.random() * choices.length), 1);
        button.removeAttribute('data-retry');
        group.append(button);
      }
    }
    select(0);
  }

  for (const button of root.querySelectorAll('[data-ticket-pick]')) {
    button.addEventListener('click', () => {
      stop();
      const row = button.closest('[data-ticket-row]');
      row.querySelector('[data-ticket-feedback]').textContent = button.dataset.hint;
      if (button.dataset.hint) {
        button.setAttribute('data-retry', '');
        return;
      }
      row.querySelector('[data-ticket-try]').hidden = true;
      const answer = row.querySelector('[data-ticket-answer]');
      answer.hidden = false;
      progress();
      const sentence = answer.querySelector('button');
      sentence.focus();
      sentence.click();
    });
  }

  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    const current = panels.findIndex(panel => !panel.hidden);
    const index = pending(panels[current]).length ? current : 1 - current;
    select(index);
    pending(panels[index])[0].querySelector('button').focus();
  });
  root.querySelector('[data-ticket-reset]').addEventListener('click', () => {
    reset();
    tabs[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-ticket-tabs]').hidden = false;
  root.querySelector('[data-ticket-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
