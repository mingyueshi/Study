'use strict';

(() => {
  const root = document.querySelector('#receipt');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-receipt-tab]')];
  const panels = [...root.querySelectorAll('[data-receipt-panel]')];
  const rows = [...root.querySelectorAll('[data-receipt-row]')];
  const next = root.querySelector('[data-receipt-next]');
  const pending = panel => panel.querySelectorAll('[data-receipt-try]:not([hidden])');

  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    for (const status of root.querySelectorAll('[data-sp-audio]')) status.textContent = '';
  }

  function update() {
    const left = pending(root).length;
    root.querySelector('[data-receipt-count]').textContent = rows.length - left;
    root.querySelector('[data-receipt-tip]').hidden = left > 0;
    next.hidden = left === 0;
    panels.forEach((panel, i) => {
      const unfinished = pending(panel).length > 0;
      tabs[i].querySelector('span').hidden = unfinished;
      if (!panel.hidden) next.textContent = unfinished ? '下一句 →' : '换张小票 →';
    });
  }

  function select(index) {
    stop();
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      tabs[i].setAttribute('aria-pressed', String(i === index));
    });
    update();
  }

  function reset() {
    for (const mark of root.querySelectorAll('[data-match]')) mark.removeAttribute('data-match');
    for (const row of rows) {
      row.querySelector('[data-receipt-answer]').hidden = true;
      row.querySelector('[data-receipt-try]').hidden = false;
      row.querySelector('[data-receipt-feedback]').textContent = '';
      const choices = row.querySelector('.sp-switch');
      const picks = [...choices.children];
      while (picks.length) {
        const [button] = picks.splice(Math.floor(Math.random() * picks.length), 1);
        button.removeAttribute('data-retry');
        choices.append(button);
      }
    }
    select(0);
  }

  for (const button of root.querySelectorAll('[data-receipt-pick]')) {
    button.addEventListener('click', () => {
      stop();
      const row = button.closest('[data-receipt-row]');
      const panel = row.closest('[data-receipt-panel]');
      panel.querySelector('[data-match]')?.removeAttribute('data-match');
      const {receiptPick, hint} = button.dataset;
      panel.querySelector('[data-receipt-field="' + receiptPick + '"]').dataset.match = hint ? 'retry' : 'correct';
      row.querySelector('[data-receipt-feedback]').textContent = hint;
      if (hint) {
        button.setAttribute('data-retry', '');
        return;
      }
      row.querySelector('[data-receipt-try]').hidden = true;
      const answer = row.querySelector('[data-receipt-answer]');
      answer.hidden = false;
      update();
      const sentence = answer.querySelector('button');
      sentence.focus();
      sentence.click();
    });
  }

  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    const panel = panels.find(p => !p.hidden && pending(p).length) || panels.find(p => pending(p).length);
    select(panels.indexOf(panel));
    pending(panel)[0].querySelector('button').focus();
  });
  root.querySelector('[data-receipt-reset]').addEventListener('click', () => {
    reset();
    tabs[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-receipt-tabs]').hidden = false;
  root.querySelector('[data-receipt-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
