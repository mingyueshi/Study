'use strict';

(() => {
  const root = document.querySelector('#order');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-order-scene]')];
  const panels = [...root.querySelectorAll('[data-order-panel]')];
  const hints = JSON.parse(root.querySelector('#order-hints').textContent);
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  function hint(keys, particle, pronoun) {
    const directions = keys.filter(key => key === 'on' || key === 'off');
    if (!directions.length) return hints.particle;
    if (directions.length === 2) return hints.object;
    if (directions[0] !== particle) return hints[particle];
    if (!keys.includes(pronoun)) return hints[pronoun];
    return hints.position;
  }

  panels.forEach((panel, index) => {
    const {particle, pronoun} = panel.dataset;
    const picks = [...panel.querySelectorAll('[data-order-pick]')];
    const slots = [...panel.querySelectorAll('[data-order-slot]')];
    const answers = [...panel.querySelectorAll('[data-order-answer]')];
    const feedback = panel.querySelector('[data-order-feedback]');
    const count = panel.querySelector('[data-order-count]');
    const undo = panel.querySelector('[data-order-undo]');
    const selected = [];

    function draw() {
      stop();
      panel.querySelector('[data-sp-audio]').textContent = '';
      slots.forEach((slot, i) => { slot.textContent = selected[i]?.textContent || ''; });
      undo.disabled = !selected.length;
      feedback.removeAttribute('data-wrong');
      picks.forEach(button => button.setAttribute('aria-pressed', String(selected.includes(button))));
      if (selected.length < 2) {
        feedback.textContent = selected.length ? '再选一个词块，补全指令。' : '按顺序点两个词块，接在 Turn 后面。';
        return;
      }

      const keys = selected.map(button => button.dataset.orderPick);
      const answer = answers.find(line => line.dataset.orderSequence === keys.join(' '));
      if (!answer) {
        feedback.textContent = hint(keys, particle, pronoun) + ' 可以退一格或直接重新选。';
        feedback.setAttribute('data-wrong', '');
        return;
      }

      const repeated = !answer.hidden;
      answer.hidden = false;
      const found = answers.filter(line => !line.hidden).length;
      count.textContent = found;
      tabs[index].querySelector('span').hidden = found !== answers.length;
      if (found === answers.length) {
        feedback.textContent = '三句都对！点读下面三句，比较同一个意思的三种说法。';
      } else {
        const other = panel.querySelector('[data-order-answer="pronoun"]').hidden && found === 2
          ? '换成代词再试试。'
          : '把电器名称放在 ' + particle +
            (panel.querySelector('[data-order-answer="end"]').hidden ? ' 后面试试。' : ' 前面试试。');
        feedback.textContent = (repeated ? '这句已经拼过了。' : '对了！') + other;
      }
      answer.querySelector('[data-sp-say]').click();
    }

    function reset() {
      answers.forEach(line => { line.hidden = true; });
      count.textContent = '0';
      tabs[index].querySelector('span').hidden = true;
      selected.length = 0;
      draw();
    }

    picks.forEach(button => button.addEventListener('click', () => {
      if (selected.length === 2) selected.length = 0;
      selected.push(button);
      draw();
    }));
    undo.addEventListener('click', () => {
      const previous = selected.pop();
      draw();
      previous.focus();
    });
    panel.querySelector('[data-order-reset]').addEventListener('click', () => {
      reset();
      picks[0].focus();
    });
    tabs[index].addEventListener('click', () => select(index));
    reset();
    panel.querySelector('[data-order-game]').hidden = false;
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-order-scenes]').hidden = false;
  select(0);
  followHash();
  window.addEventListener('hashchange', followHash);
})();
