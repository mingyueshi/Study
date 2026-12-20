'use strict';

(() => {
  const root = document.querySelector('#report');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-report-scene]')];
  const panels = [...root.querySelectorAll('[data-report-panel]')];
  const rows = [...root.querySelectorAll('[data-report-row]')];
  const next = root.querySelector('[data-report-next]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  const blanks = panel => panel.querySelectorAll('[data-report-try]:not([hidden])');
  let current;

  function nextPanel() {
    // 补完一句后，先对照同一张照片上的另一个时间。
    if (blanks(panels[current]).length === 1) return current;
    for (let offset = 1; offset < panels.length; offset++) {
      const index = (current + offset) % panels.length;
      if (blanks(panels[index]).length) return index;
    }
    return -1;
  }

  function progress() {
    const left = blanks(root).length;
    root.querySelector('[data-report-count]').textContent = rows.length - left;
    root.querySelector('[data-report-tip]').hidden = left > 0;
    panels.forEach((panel, i) => {
      const pending = blanks(panel).length > 0;
      panel.querySelector('[data-report-compare]').hidden = pending;
      tabs[i].querySelector('span').hidden = pending;
    });
    const index = nextPanel();
    next.hidden = index < 0;
    next.textContent = index === current ? '补另一句 →' : '下一张 →';
  }

  function select(index) {
    stop();
    current = index;
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      tabs[i].setAttribute('aria-pressed', String(i === index));
      panel.querySelector('[data-sp-audio]').textContent = '';
    });
    progress();
  }

  function reset() {
    for (const row of rows) {
      row.querySelector('[data-report-try]').hidden = false;
      row.querySelector('[data-report-answer]').hidden = true;
      row.querySelector('[data-report-feedback]').textContent = '';
      const choices = row.querySelector('.sp-switch');
      const buttons = [...choices.children];
      while (buttons.length) {
        const [button] = buttons.splice(Math.floor(Math.random() * buttons.length), 1);
        button.removeAttribute('data-retry');
        choices.append(button);
      }
    }
    select(0);
  }

  for (const row of rows) {
    for (const button of row.querySelectorAll('[data-report-pick]')) {
      button.addEventListener('click', () => {
        stop();
        panels[current].querySelector('[data-sp-audio]').textContent = '';
        row.querySelector('[data-report-feedback]').textContent = button.dataset.hint;
        if (button.dataset.hint) {
          button.setAttribute('data-retry', '');
          return;
        }
        row.querySelector('[data-report-try]').hidden = true;
        const answer = row.querySelector('[data-report-answer]');
        answer.hidden = false;
        progress();
        const speaker = answer.querySelector('[data-sp-say]');
        speaker.focus();
        speaker.click();
      });
    }
  }
  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    const index = nextPanel();
    if (index < 0) return;
    select(index);
    blanks(panels[index])[0].querySelector('button').focus();
  });
  root.querySelector('[data-report-reset]').addEventListener('click', () => {
    reset();
    tabs[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-report-scenes]').hidden = false;
  root.querySelector('[data-report-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
