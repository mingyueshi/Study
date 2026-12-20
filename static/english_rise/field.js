'use strict';

(() => {
  const field = document.querySelector('#field');
  if (!field) return;
  const get = selector => field.querySelector(selector);
  const {states, actions, tasks} = JSON.parse(get('#field-data').textContent);
  const scene = get('figure');
  const initial = {flag: scene.dataset.flag, ball: scene.dataset.ball};
  const modes = [...field.querySelectorAll('[data-mode]')];
  const controls = [...field.querySelectorAll('[data-action]')];
  const reports = [...field.querySelectorAll('[data-report]')];
  const feedback = get('[data-field-feedback]');
  const script = get('[data-field-script]');
  const listen = get('[data-field-listen]');
  const next = get('[data-field-next]');
  let task, step;

  function stop() {
    field.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function move(device, position) {
    scene.dataset[device] = position;
    get('[data-position="' + device + '"]').textContent = states[device][position];
  }

  function review(id) {
    reports.forEach(row => { row.hidden = row.dataset.report !== id; });
  }

  function promptStep() {
    stop();
    review(null);
    get('[data-field-progress]').textContent = '第 ' + (step + 1) + ' / ' + task.steps.length + ' 句';
    script.open = false;
    script.querySelector('b').textContent = listen.dataset.spSay = actions[task.steps[step]].command;
    controls.forEach(button => { button.disabled = false; });
    next.hidden = true;
    feedback.textContent = '听清动作和物品，再按按钮。';
    listen.click();
  }

  function start(mode) {
    stop();
    task = tasks.find(item => item.id === mode);
    step = 0;
    delete scene.dataset.pick;
    for (const [device, position] of Object.entries(task ? task.start : initial)) move(device, position);
    modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    get('[data-field-hint]').hidden = Boolean(task);
    get('[data-field-task]').hidden = !task;
    if (task) {
      promptStep();
    } else {
      controls.forEach(button => { button.disabled = false; });
      feedback.textContent = '试试升旗。说完自己做的动作，再换成旗子作主语。';
      review(null);
    }
  }

  function operate(id) {
    stop();
    const action = actions[id];
    if (task && id !== task.steps[step]) {
      feedback.textContent = action.device === actions[task.steps[step]].device ?
        '物品找对了。再听一遍，注意开头的动作。' : '听听说的是 flag 还是 ball。';
      return;
    }
    const position = action.moves[scene.dataset[action.device]];
    if (!position) {
      feedback.textContent = action.device === 'ball' && scene.dataset.ball === 'mat' ?
        '球在垫上。先用机械爪抓起球。' : action.blocked;
      return;
    }
    if (action.device === 'ball') scene.toggleAttribute('data-pick', id === 'pick');
    move(action.device, position);
    review(id);
    const line = get('[data-report="' + id + '"] button');
    if (!task) {
      feedback.textContent = '听下面的两句话，找出主语和动词。';
      line.click();
      return;
    }
    script.open = true;
    controls.forEach(button => { button.disabled = true; });
    if (step + 1 === task.steps.length) {
      feedback.textContent = task.done;
      get('[data-mode="' + task.id + '"] span').hidden = false;
      line.focus({preventScroll: true});
    } else {
      feedback.textContent = '做对了。读读下面的两种说法，再听下一句。';
      next.hidden = false;
      next.focus({preventScroll: true});
    }
  }

  listen.addEventListener('sp:speecherror', () => { script.open = true; });
  next.addEventListener('click', () => {
    step++;
    promptStep();
    listen.focus({preventScroll: true});
  });
  controls.forEach(button => button.addEventListener('click', () => operate(button.dataset.action)));
  modes.forEach(button => button.addEventListener('click', () => start(button.dataset.mode)));
  get('[data-field-reset]').addEventListener('click', () => {
    modes.slice(1).forEach(button => { button.querySelector('span').hidden = true; });
    start('free');
  });
  get('.field-modes').hidden = get('.field-controls').hidden = false;
  start('free');
})();
