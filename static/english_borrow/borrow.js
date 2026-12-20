/* 借用双方和物品方向不变，切换说法时保留每一句的作答。 */
'use strict';

(() => {
  const root = document.querySelector('#exchange');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-loan-item]')];
  const panels = [...root.querySelectorAll('[data-exchange]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function showItem(index) {
    stop();
    items.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }
  items.forEach((button, i) => button.addEventListener('click', () => showItem(i)));
  root.querySelector('[data-loan-items]').hidden = false;
  panels.forEach((panel, index) => {
    const modes = [...panel.querySelectorAll('[data-loan-mode]')];
    const steps = [...panel.querySelectorAll('[data-loan-step]')];
    const actions = panel.querySelector('[data-loan-actions]');
    const next = panel.querySelector('[data-loan-next]');
    let current = 0;
    function update() {
      const step = steps[current];
      const done = !step.querySelector('[data-loan-try]:not([hidden])');
      step.querySelector('[data-loan-tip]').hidden = actions.hidden = !done;
      next.textContent = current === 0 ? '换成过去式说' : '换件东西试试';
    }
    function showMode(i) {
      stop();
      current = i;
      modes.forEach((button, j) => button.setAttribute('aria-pressed', String(i === j)));
      steps.forEach((step, j) => { step.hidden = i !== j; });
      panel.querySelector('[data-sp-audio]').textContent = '';
      update();
    }
    function reset(step) {
      step.querySelectorAll('[data-loan-try]').forEach(el => { el.hidden = false; });
      step.querySelectorAll('[data-loan-hint], [data-loan-answer]').forEach(el => { el.hidden = true; });
      step.querySelectorAll('[data-wrong]').forEach(button => button.removeAttribute('data-wrong'));
    }
    for (const step of steps) {
      reset(step);
      step.addEventListener('click', event => {
        const pick = event.target.closest('[data-loan-pick]');
        if (!pick) return;
        stop();
        const line = pick.closest('[data-loan-line]');
        if (pick.dataset.loanPick !== line.dataset.loanLine) {
          pick.setAttribute('data-wrong', '');
          line.querySelector('[data-loan-hint]').hidden = false;
          return;
        }
        line.querySelector('[data-loan-try]').hidden = true;
        line.querySelector('[data-loan-answer]').hidden = false;
        update();
        const sentence = line.querySelector('[data-sp-say]');
        sentence.focus({preventScroll: true});
        sentence.click();
      });
    }
    panel.querySelector('[data-loan-modes]').hidden = false;
    modes.forEach((button, i) => button.addEventListener('click', () => showMode(i)));
    panel.querySelector('[data-loan-reset]').addEventListener('click', () => {
      reset(steps[current]);
      showMode(current);
      steps[current].querySelector('[data-loan-pick]').focus();
    });
    next.addEventListener('click', () => {
      if (current === 0) {
        showMode(1);
        modes[1].focus();
      } else {
        const i = (index + 1) % panels.length;
        showItem(i);
        items[i].focus();
      }
    });
    showMode(0);
  });
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    const panel = target?.closest('[data-exchange]');
    if (!panel) return;
    showItem(panels.indexOf(panel));
    if (target.dataset.loanStep) panel.querySelector('[aria-controls="' + target.id + '"]').click();
    panel.scrollIntoView({block: 'start'});
  }
  showItem(0);
  reveal();
  window.addEventListener('hashchange', reveal);
})();
