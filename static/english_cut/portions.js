'use strict';

(() => {
  const root = document.querySelector('#portions');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-portion-scene]')];
  const panels = [...root.querySelectorAll('[data-portion-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function question(row, progress) {
    const game = row.querySelector('[data-portion-game]');
    const picks = [...row.querySelectorAll('[data-portion-pick]')];
    const feedback = row.querySelector('[data-portion-feedback]');
    const answer = row.querySelector('[data-portion-answer]');
    const sentence = answer.querySelector('[data-sp-say]');

    function mark(choice) {
      picks.forEach(button => button.setAttribute('aria-pressed', String(button === choice)));
      feedback.toggleAttribute('data-wrong', Boolean(choice));
      feedback.textContent = choice ? choice.textContent + ' ' + choice.dataset.meaning + '。再核对一下这句的要求。' : '';
    }
    picks.forEach(button => button.addEventListener('click', () => {
      stop();
      if (button.dataset.portionPick !== row.dataset.portionQuestion) {
        mark(button);
        return;
      }
      mark(null);
      game.hidden = true;
      answer.hidden = false;
      progress();
      sentence.focus({preventScroll: true});
      sentence.click();
    }));
    return () => {
      mark(null);
      game.hidden = false;
      answer.hidden = true;
      row.querySelector('[data-sp-audio]').textContent = '';
    };
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-portion-question]')];
    function progress() {
      const count = panel.querySelectorAll('[data-portion-answer]:not([hidden])').length;
      panel.querySelector('[data-portion-count]').textContent = count;
      tabs[index].querySelector('span').hidden = count !== rows.length;
      panel.querySelector('.sp-takeaway').hidden = count !== rows.length;
    }
    const resets = rows.map(row => question(row, progress));
    function reset() {
      resets.forEach(clear => clear());
      progress();
    }
    reset();
    panel.querySelector('.portion-progress').hidden = false;
    panel.querySelector('[data-portion-reset]').addEventListener('click', () => {
      stop();
      reset();
      panel.querySelector('[data-portion-pick]').focus();
    });
    tabs[index].addEventListener('click', () => select(index));
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-portion-controls]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
