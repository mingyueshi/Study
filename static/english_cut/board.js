'use strict';

(() => {
  const board = document.querySelector('#board');
  if (!board) return;
  const get = selector => board.querySelector(selector);
  const {shapes, tasks, order} = JSON.parse(get('#cut-board-data').textContent);
  const figure = get('figure');
  const modes = [...board.querySelectorAll('[data-mode]')];
  const actions = [...board.querySelectorAll('[data-action]')];
  const results = [...board.querySelectorAll('[data-board-result]')];
  const feedback = get('[data-board-feedback]');
  const skin = get('[data-board-skin]');
  const script = get('[data-board-script]');
  const english = get('[data-board-english]');
  const listen = get('[data-board-listen]');
  const next = get('[data-board-next]');
  let mode, task, step, expected, selected, peeled;

  function stop() {
    board.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function show(action) {
    selected = action;
    const id = action?.dataset.action;
    figure.dataset.shape = shapes[id] || 'whole';
    figure.toggleAttribute('data-peeled', peeled);
    get('[data-board-label]').textContent = (peeled ? '去皮' : '带皮') + ' · ' +
      (!id || id === 'peel' ? '整根黄瓜' : action.dataset.shapeLabel);
    skin.hidden = mode !== 'free' || !id || id === 'peel';
    skin.textContent = peeled ? '换成带皮的' : '换成去皮的';
  }

  function promptStep() {
    stop();
    results.forEach(row => { row.hidden = true; });
    actions.forEach(button => {
      button.disabled = false;
      button.removeAttribute('data-picked');
    });
    next.hidden = true;
    feedback.textContent = '';
    if (!task) return;
    const predict = mode === 'predict';
    if (predict) {
      peeled = false;
      show(null);
    }
    expected = actions.find(button => button.dataset.action === task.steps[step]);
    get('[data-board-progress]').textContent = '第 ' + (step + 1) + ' / ' + task.steps.length + (predict ? ' 题' : ' 步');
    get('[data-board-guess]').hidden = !predict;
    script.open = false;
    script.hidden = predict;
    english.hidden = !predict;
    listen.querySelector('span').textContent = predict ? '听一听' : '再听一遍';
    listen.dataset.spSay = expected.dataset.command;
    script.querySelector('b').textContent = predict ? '' : expected.dataset.command;
    english.textContent = predict ? expected.dataset.command : '';
    if (!predict) listen.click();
  }

  function start(id) {
    mode = id;
    task = mode === 'predict' ? {steps: order, done: '五种操作都找到了！再试试只听英文，按顺序备菜。'} :
      tasks.find(item => item.id === mode);
    step = 0;
    peeled = false;
    show(null);
    modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    get('[data-board-hint]').hidden = Boolean(task);
    get('[data-board-task]').hidden = !task;
    promptStep();
  }

  function choose(action) {
    stop();
    if (task && action !== expected) {
      feedback.textContent = expected.dataset.clue;
      return;
    }
    const id = action.dataset.action;
    if (id === 'peel') peeled = true;
    show(action);
    actions.forEach(button => {
      button.toggleAttribute('data-picked', button === action);
      button.disabled = Boolean(task);
    });
    results.forEach(row => { row.hidden = row.dataset.boardResult !== id; });
    const line = get('[data-board-result]:not([hidden]) div:last-of-type button');
    if (task) {
      script.open = true;
      if (step + 1 < task.steps.length) {
        feedback.textContent = mode === 'predict' ? '猜对了！对照图和句子，再猜下一题。' : '这一步做对了！接着处理这根黄瓜。';
        next.textContent = mode === 'predict' ? '下一题 →' : '听下一步 →';
        next.hidden = false;
        next.focus({preventScroll: true});
      } else {
        feedback.textContent = task.done;
        get('[data-mode="' + mode + '"] span').hidden = false;
        line.focus({preventScroll: true});
      }
    }
    line.click();
  }

  skin.addEventListener('click', () => {
    peeled = !peeled;
    show(selected);
  });
  listen.addEventListener('sp:speecherror', () => { script.open = true; });
  next.addEventListener('click', () => {
    step++;
    promptStep();
    listen.focus({preventScroll: true});
  });
  actions.forEach(button => button.addEventListener('click', () => choose(button)));
  modes.forEach(button => button.addEventListener('click', () => start(button.dataset.mode)));
  get('[data-board-reset]').addEventListener('click', () => {
    modes.slice(1).forEach(button => { button.querySelector('span').hidden = true; });
    start('free');
  });
  get('.board-modes').hidden = get('.board-controls').hidden = false;
  start('free');
})();
