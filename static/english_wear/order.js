/* 选择词块和位置，保留每组已经拼出的正确说法。 */
'use strict';

(() => {
  const root = document.querySelector('#order');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-order-scene]')];
  const panels = [...root.querySelectorAll('[data-order-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const get = selector => panel.querySelector(selector);
    const forms = [...panel.querySelectorAll('[data-order-form]')];
    const slots = [...panel.querySelectorAll('[data-order-slot]')];
    const labels = slots.map(slot => slot.textContent);
    const answers = [...panel.querySelectorAll('[data-order-answer]')];
    const feedback = get('[data-order-feedback]');
    const count = get('[data-order-count]');
    let current;

    function place(selected) {
      stop();
      get('[data-sp-audio]').textContent = '';
      const pronoun = current.dataset.orderForm === 'pronoun';
      const wrong = pronoun && selected?.dataset.orderSlot === 'end';
      slots.forEach((slot, i) => {
        const filled = slot === selected && !wrong;
        slot.setAttribute('aria-pressed', String(filled));
        const label = slot.querySelector('span');
        label.textContent = filled ? current.querySelector('b').textContent : labels[i];
        label.lang = filled ? 'en' : 'zh';
      });
      feedback.toggleAttribute('data-wrong', wrong);
      if (!selected || wrong) {
        feedback.textContent = wrong ? feedback.dataset.orderError : feedback.dataset.orderHint;
        return;
      }

      const key = pronoun ? 'pronoun' : selected.dataset.orderSlot;
      const answer = get('[data-order-answer="' + key + '"]');
      answer.hidden = false;
      const found = answers.filter(item => !item.hidden).length;
      count.textContent = found;
      if (found === answers.length) {
        feedback.textContent = '三句都对！点例句，听听语序的变化。';
      } else if (pronoun || !get('[data-order-answer="pronoun"]').hidden) {
        feedback.textContent = '对了！再试试名词词组的放法。';
      } else if (found === 2) {
        feedback.textContent = '两种放法都对！换成代词试试。';
      } else {
        feedback.textContent = '对了！把词组挪到另一个位置试试。';
      }
      answer.querySelector('[data-sp-say]').click();
    }

    function choose(form) {
      current = form;
      forms.forEach(button => button.setAttribute('aria-pressed', String(button === form)));
      place(null);
    }

    function restart() {
      answers.forEach(item => { item.hidden = true; });
      count.textContent = '0';
      choose(forms[0]);
    }

    forms.forEach(form => form.addEventListener('click', () => choose(form)));
    slots.forEach(slot => slot.addEventListener('click', () => place(slot)));
    get('[data-order-reset]').addEventListener('click', () => {
      restart();
      forms[0].focus();
    });
    scenes[index].addEventListener('click', () => select(index));
    restart();
    get('[data-order-game]').hidden = false;
  });

  function showHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-order-scenes]').hidden = false;
  select(0);
  showHash();
  window.addEventListener('hashchange', showHash);
})();
