'use strict';

(() => {
  const root = document.querySelector('#desk');
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const picture = one('.desk-picture');
  const history = one('[data-desk-history]');
  const tabs = all('[data-desk-tab]');
  const tasks = all('[data-desk-task]');
  const actions = all('[data-desk-action]');
  const feedback = one('[data-desk-feedback]');
  const next = one('[data-desk-next]');
  const reset = one('[data-desk-reset]');
  const restart = one('[data-desk-restart]');
  const done = new Set();
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let index, state;

  function render(value) {
    stop();
    state = value;
    const target = tasks[index].dataset.deskTask;
    const start = state === 'start';
    const success = state === target;
    const locked = !start && (success || target !== 'both');
    if (success) done.add(index);
    picture.toggleAttribute('data-tidy', state === 'tidy' || state === 'both');
    picture.toggleAttribute('data-clean', state === 'clean' || state === 'both');
    const current = one('[data-desk-state="' + state + '"]');
    picture.setAttribute('aria-label', current.dataset.alt);
    one('[data-desk-caption]').textContent = current.dataset.alt;
    for (const item of all('[data-desk-state]')) item.hidden = item !== current;
    history.hidden = start;
    tabs.forEach((tab, i) => {
      tasks[i].hidden = index !== i;
      tab.setAttribute('aria-pressed', String(i === index));
      tab.querySelector('span').hidden = !done.has(i);
    });
    for (const button of actions) {
      const selected = state === button.dataset.deskAction || state === 'both';
      button.disabled = locked || selected;
      button.setAttribute('aria-pressed', String(selected));
      one('[data-desk-did="' + button.dataset.deskAction + '"]').hidden = !selected;
    }
    const complete = done.size === tasks.length;
    next.hidden = !success || complete;
    reset.disabled = start;
    restart.hidden = one('[data-desk-tip]').hidden = !complete;
    one('[data-sp-audio]').textContent = '';
    feedback.textContent = start ? '' : success
      ? (complete ? '三个任务都完成了！' : '做到了！点读上面的句子，说说书桌变成了什么样。')
      : tasks[index].dataset.hint;
  }

  function select(i, focus) {
    index = i;
    render('start');
    if (focus) actions[0].focus();
  }

  actions.forEach(button => button.addEventListener('click', () => {
    // 先清洁再整理时，复述也按读者的操作顺序排列。
    history.append(one('[data-desk-did="' + button.dataset.deskAction + '"]'));
    render(state === 'start' ? button.dataset.deskAction : 'both');
    const answer = one('[data-desk-state]:not([hidden]) [data-sp-say]');
    const remaining = actions.find(item => !item.disabled);
    (remaining || (state === tasks[index].dataset.deskTask ? answer : reset)).focus();
    answer.click();
  }));
  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i, false)));
  next.addEventListener('click', () => select(tabs.findIndex((_, i) => !done.has(i)), true));
  reset.addEventListener('click', () => select(index, true));
  restart.addEventListener('click', () => {
    done.clear();
    select(0, true);
  });
  for (const el of all('[data-desk-tabs], [data-desk-controls], [data-desk-actions]')) el.hidden = false;
  select(0, false);
})();
