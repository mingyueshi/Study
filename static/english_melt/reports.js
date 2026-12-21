'use strict';

(() => {
  const root = document.querySelector('#reports');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-report-scene]')];
  const panels = [...root.querySelectorAll('[data-report-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function question(row, progress) {
    const game = row.querySelector('[data-report-game]');
    const picks = [...game.querySelectorAll('[data-report-pick]')];
    const feedback = row.querySelector('[data-report-feedback]');
    const answer = row.querySelector('[data-report-answer]');
    const line = answer.querySelector('[data-sp-say]');
    const clue = answer.querySelector('.report-clue').textContent;

    function mark(choice) {
      picks.forEach(pick => pick.setAttribute('aria-pressed', String(pick === choice)));
      feedback.toggleAttribute('data-wrong', Boolean(choice));
      feedback.textContent = choice ? choice.dataset.hint + clue + '再试一次。' : '';
    }
    picks.forEach(pick => pick.addEventListener('click', () => {
      stop();
      if (pick.dataset.reportPick !== row.dataset.reportQuestion) {
        mark(pick);
        return;
      }
      mark(null);
      game.hidden = true;
      answer.hidden = false;
      progress();
      line.focus({preventScroll: true});
      line.click();
    }));
    return () => {
      mark(null);
      game.hidden = false;
      answer.hidden = true;
      row.querySelector('[data-sp-audio]').textContent = '';
    };
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-report-question]')];
    function progress() {
      const count = panel.querySelectorAll('[data-report-answer]:not([hidden])').length;
      panel.querySelector('[data-report-count]').textContent = count;
      tabs[index].querySelector('span').hidden = count !== rows.length;
      panel.querySelector('.sp-takeaway').hidden = count !== rows.length;
    }
    const resets = rows.map(row => question(row, progress));
    function reset() {
      resets.forEach(clear => clear());
      progress();
    }
    reset();
    panel.querySelector('.report-progress').hidden = false;
    panel.querySelector('[data-report-reset]').addEventListener('click', () => {
      stop();
      reset();
      panel.querySelector('[data-report-pick]').focus();
    });
    tabs[index].addEventListener('click', () => select(index));
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-report-controls]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
