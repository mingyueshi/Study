'use strict';

(() => {
  const root = document.querySelector('#patterns');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-pattern-scene]')];
  const panels = [...root.querySelectorAll('[data-pattern-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function question(row, completed) {
    const game = row.querySelector('[data-pattern-game]');
    const answer = row.querySelector('[data-pattern-answer]');
    const feedback = row.querySelector('[data-pattern-feedback]');
    const nouns = [...row.querySelectorAll('[data-pattern-first]')];
    const preps = [...row.querySelectorAll('[data-pattern-prep]')];
    const firstSlot = row.querySelector('[data-first-slot]');
    const prepSlot = row.querySelector('[data-prep-slot]');
    const lastSlot = row.querySelector('[data-last-slot]');
    let first, prep;

    function draw() {
      nouns.forEach(button => button.setAttribute('aria-pressed', String(button === first)));
      preps.forEach(button => button.setAttribute('aria-pressed', String(button === prep)));
      firstSlot.textContent = first?.textContent || '';
      lastSlot.textContent = first ? nouns.find(button => button !== first).textContent : '';
      prepSlot.textContent = prep?.textContent || '';
      const wrongFirst = first && prep && first.dataset.patternFirst !== row.dataset.first;
      const wrongPrep = first && prep && prep.dataset.patternPrep !== row.dataset.prep;
      for (const slot of [firstSlot, lastSlot]) slot.toggleAttribute('data-wrong', Boolean(wrongFirst));
      prepSlot.toggleAttribute('data-wrong', Boolean(wrongPrep));
      feedback.toggleAttribute('data-wrong', Boolean(wrongFirst || wrongPrep));
      if (!first || !prep) {
        feedback.textContent = first ? '再选一个介词。' : prep ? '再选紧跟动词的词块。' : '';
      } else if (wrongFirst || wrongPrep) {
        feedback.textContent = wrongFirst ? row.dataset.firstHint : row.dataset.prepHint;
      } else {
        game.hidden = true;
        answer.hidden = false;
        completed();
        const sentence = answer.querySelector('[data-sp-say]');
        sentence.focus({preventScroll: true});
        sentence.click();
      }
    }

    for (const button of [...nouns, ...preps]) {
      button.addEventListener('click', () => {
        stop();
        if (nouns.includes(button)) first = button;
        else prep = button;
        draw();
      });
    }
    return () => {
      first = prep = null;
      row.querySelector('[data-sp-audio]').textContent = '';
      game.hidden = false;
      answer.hidden = true;
      draw();
    };
  }

  panels.forEach((panel, index) => {
    const rows = [...panel.querySelectorAll('[data-pattern-question]')];
    function progress() {
      const done = panel.querySelectorAll('[data-pattern-answer]:not([hidden])').length;
      panel.querySelector('[data-pattern-count]').textContent = done;
      tabs[index].querySelector('span').hidden = done !== rows.length;
    }
    const resets = rows.map(row => question(row, progress));
    function reset() {
      resets.forEach(clear => clear());
      progress();
    }
    reset();
    panel.querySelector('.pattern-progress').hidden = false;
    panel.querySelector('[data-pattern-reset]').addEventListener('click', () => {
      stop();
      reset();
      panel.querySelector('[data-pattern-first]').focus();
    });
    tabs[index].addEventListener('click', () => select(index));
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-pattern-controls]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
