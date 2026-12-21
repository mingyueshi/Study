'use strict';

(() => {
  const lab = document.querySelector('#lab');
  if (!lab) return;
  const get = selector => lab.querySelector(selector);
  const {states, moves, tasks} = JSON.parse(get('#melt-lab-data').textContent);
  const scene = get('figure');
  const modes = [...lab.querySelectorAll('[data-mode]')];
  const buttons = [...lab.querySelectorAll('[data-action]')];
  const results = [...lab.querySelectorAll('[data-lab-result]')];
  const feedback = get('[data-lab-feedback]');
  const guesses = get('[data-lab-predictions]');
  const zoom = get('[data-lab-zoom]');
  const script = get('[data-lab-script]');
  const listen = get('[data-lab-listen]');
  const next = get('[data-lab-next]');
  let state, task, step;

  function stop() {
    lab.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function show(id) {
    state = id;
    scene.dataset.dish = states[id].dish;
    scene.toggleAttribute('data-wet', states[id].wet);
    get('[data-lab-label]').textContent = states[id].label;
    get('[data-lab-hint]').textContent = states[id].hint;
    guesses.hidden = Boolean(task) || id !== 'brine';
    if (!guesses.hidden) {
      for (const choice of guesses.children) choice.setAttribute('aria-pressed', 'false');
    }
    zoom.open = false;
    zoom.hidden = id !== 'brine';
  }

  function promptStep() {
    stop();
    results.forEach(row => { row.hidden = true; });
    buttons.forEach(button => { button.disabled = false; });
    next.hidden = true;
    feedback.textContent = '';
    if (!task) return;
    get('[data-lab-progress]').textContent = '第 ' + (step + 1) + ' / ' + task.steps.length + ' 句';
    script.open = false;
    const action = buttons.find(button => button.dataset.action === task.steps[step]);
    script.querySelector('b').textContent = listen.dataset.spSay = action.dataset.command;
    listen.click();
  }

  function start(mode) {
    task = tasks.find(item => item.id === mode);
    step = 0;
    show(task ? task.start : 'ice');
    modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    get('[data-lab-hint]').hidden = Boolean(task);
    get('[data-lab-task]').hidden = !task;
    promptStep();
  }

  function operate({action, blocked}) {
    stop();
    if (task && action !== task.steps[step]) {
      feedback.textContent = '再听一遍，注意动作和物品。也可以展开英文指令找线索。';
      return;
    }
    const target = moves[action][state];
    if (!target) {
      feedback.textContent = states[state].wet ? '冷板已经收集到水珠了。点「自由操作」再试一条路线。' : blocked;
      return;
    }
    show(target);
    results.forEach(row => { row.hidden = row.dataset.labResult !== state; });
    const line = get('[data-lab-result]:not([hidden]) div:last-of-type button');
    if (!task) {
      const guess = guesses.querySelector('[aria-pressed="true"]');
      feedback.textContent = state === 'crystals' && guess ? guess.dataset.prediction : '';
      line.click();
      return;
    }
    script.open = true;
    buttons.forEach(button => { button.disabled = true; });
    if (step + 1 === task.steps.length) {
      feedback.textContent = task.done;
      get('[data-mode="' + task.id + '"] span').hidden = false;
      line.focus({preventScroll: true});
    } else {
      feedback.textContent = '做对了！先说说发生了什么，再听下一句。';
      next.hidden = false;
      next.focus({preventScroll: true});
    }
    line.click();
  }

  for (const choice of guesses.children) {
    choice.addEventListener('click', () => {
      for (const button of guesses.children) button.setAttribute('aria-pressed', String(button === choice));
      feedback.textContent = '点「等水蒸发」，看看你的猜想对不对。';
    });
  }
  listen.addEventListener('sp:speecherror', () => { script.open = true; });
  next.addEventListener('click', () => {
    step++;
    promptStep();
    listen.focus({preventScroll: true});
  });
  buttons.forEach(button => button.addEventListener('click', () => operate(button.dataset)));
  modes.forEach(button => button.addEventListener('click', () => start(button.dataset.mode)));
  get('[data-lab-reset]').addEventListener('click', () => {
    modes.slice(1).forEach(button => { button.querySelector('span').hidden = true; });
    start('free');
  });
  get('.lab-modes').hidden = get('.lab-controls').hidden = false;
  start('free');
})();
