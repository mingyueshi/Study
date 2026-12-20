'use strict';

(() => {
  const root = document.querySelector('#changes');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-change-scene]')];
  const panels = [...root.querySelectorAll('[data-change-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function question(row, progress) {
    const get = selector => row.querySelector(selector);
    const game = get('[data-change-game]');
    const answer = get('[data-change-answer]');
    const feedback = get('[data-change-feedback]');
    const groups = [
      {key: 'prep', expected: row.dataset.changeQuestion, buttons: [...game.querySelectorAll('[data-change-prep]')]},
      {key: 'value', expected: row.dataset.value, buttons: [...game.querySelectorAll('[data-change-value]')]},
    ];
    function draw() {
      const complete = groups.every(group => group.choice);
      let wrong;
      for (const group of groups) {
        const slot = get('[data-' + group.key + '-slot]');
        const selected = group.choice?.textContent || '';
        slot.textContent = selected;
        group.buttons.forEach(button => button.setAttribute('aria-pressed', String(group.choice === button)));
        const error = complete && selected !== group.expected;
        slot.toggleAttribute('data-wrong', error);
        if (error && !wrong) wrong = group.key;
      }
      feedback.toggleAttribute('data-wrong', Boolean(wrong));
      if (!complete) {
        feedback.textContent = groups[0].choice ? '再选一个数字。' : groups[1].choice ? '再选一个介词。' : '';
      } else if (wrong) {
        feedback.textContent = row.dataset[wrong + 'Hint'];
      } else {
        game.hidden = true;
        answer.hidden = false;
        progress();
        const line = answer.querySelector('button');
        line.focus({preventScroll: true});
        line.click();
      }
    }
    for (const group of groups) {
      group.buttons.forEach(button => button.addEventListener('click', () => {
        stop();
        group.choice = button;
        draw();
      }));
    }
    return () => {
      groups.forEach(group => { group.choice = null; });
      get('[data-sp-audio]').textContent = '';
      game.hidden = false;
      answer.hidden = true;
      draw();
    };
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-change-question]')];
    function progress() {
      const count = panel.querySelectorAll('[data-change-answer]:not([hidden])').length;
      panel.querySelector('[data-change-count]').textContent = count;
      tabs[index].querySelector('span').hidden = count !== rows.length;
    }
    const resets = rows.map(row => question(row, progress));
    function reset() {
      resets.forEach(clear => clear());
      progress();
    }
    reset();
    panel.querySelector('.change-progress').hidden = false;
    panel.querySelector('[data-change-reset]').addEventListener('click', () => {
      stop();
      reset();
      panel.querySelector('[data-change-prep]').focus();
    });
    tabs[index].addEventListener('click', () => select(index));
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-change-controls]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
