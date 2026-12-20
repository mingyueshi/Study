'use strict';

(() => {
  const lab = document.querySelector('#lab');
  if (!lab) return;
  const get = selector => lab.querySelector(selector);
  const tasks = JSON.parse(get('#lab-tasks').textContent);
  const view = get('figure');
  const initial = Number(view.dataset.jug);
  const capacity = Number(view.dataset.glass);
  const modes = [...lab.querySelectorAll('[data-mode]')];
  const controls = [...lab.querySelectorAll('[data-pour]')];
  const review = get('[data-lab-review]');
  const samples = get('[data-lab-samples]');
  const feedback = get('[data-lab-feedback]');
  const script = get('[data-lab-script]');
  const listen = get('[data-lab-listen]');
  const next = get('[data-lab-next]');
  let water, task, step;

  function stop() {
    lab.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function draw(result) {
    for (const [key, value] of Object.entries(water)) {
      get('[data-ml="' + key + '"]').textContent = value;
    }
    const levels = {jug: water.jug / initial, glass: water.glass / capacity, tray: water.tray / (initial - capacity)};
    for (const [key, level] of Object.entries(levels)) {
      get('[data-level="' + key + '"]').style.transform = 'scaleY(' + level + ')';
    }
    view.dataset.result = result;
  }

  function report(action, result) {
    samples.hidden = true;
    review.hidden = false;
    for (const line of review.querySelectorAll('[data-report]')) {
      line.hidden = ![action, result].includes(line.dataset.report);
      line.querySelector('.sp-tip').hidden = line.dataset.report !== result;
    }
    return get('[data-report="' + action + '"] button');
  }

  function promptStep() {
    stop();
    const command = task.steps[step].en;
    get('[data-lab-progress]').textContent = '第 ' + (step + 1) + ' / ' + task.steps.length + ' 句';
    controls.forEach(button => { button.disabled = false; });
    script.open = false;
    script.querySelector('b').textContent = command;
    listen.dataset.spSay = command;
    next.hidden = review.hidden = true;
    feedback.textContent = '听指令，选一个动作。';
    listen.click();
  }

  function start(mode) {
    stop();
    task = tasks.find(item => item.id === mode);
    step = 0;
    water = {jug: initial, glass: 0, tray: 0, sink: 0};
    draw('start');
    modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    samples.hidden = Boolean(task);
    get('[data-lab-hint]').hidden = Boolean(task);
    get('[data-lab-task]').hidden = !task;
    if (task) {
      promptStep();
    } else {
      controls.forEach(button => { button.disabled = false; });
      feedback.textContent = '';
      review.hidden = true;
    }
  }

  function operate(action) {
    stop();
    if (task && task.steps[step].action !== action) {
      feedback.textContent = '水量没有变化。再听一遍，注意倒多少，或是要把杯子倒空。';
      return;
    }
    let result;
    if (action === 'empty') {
      if (!water.glass) {
        feedback.textContent = '杯子已经空了。' + (water.jug ? '先倒些水进来。' : '点“自由倒水”再来一次。');
        return;
      }
      water.sink += water.glass;
      water.glass = 0;
      result = 'sink';
    } else {
      const amount = Number(action);
      if (amount > water.jug) {
        feedback.textContent = water.jug ? '壶里只剩 ' + water.jug + ' 毫升，试试换个量。' : '壶里没水了。点“自由倒水”重新装满水壶。';
        return;
      }
      const added = Math.min(amount, capacity - water.glass);
      water.jug -= amount;
      water.glass += added;
      water.tray += amount - added;
      result = amount > added ? 'over' : water.glass === capacity ? 'brim' : 'partial';
    }
    draw(result);
    const sentence = report(action, result);
    if (!task) {
      feedback.textContent = '';
      sentence.click();
      return;
    }
    script.open = true;
    controls.forEach(button => { button.disabled = true; });
    if (step + 1 === task.steps.length) {
      get('[data-mode="' + task.id + '"] span').hidden = false;
      feedback.textContent = task.done;
      sentence.focus({preventScroll: true});
    } else {
      feedback.textContent = '做对了。读完下面的两句，再听下一句。';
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
  controls.forEach(button => button.addEventListener('click', () => operate(button.dataset.pour)));
  modes.forEach(button => button.addEventListener('click', () => start(button.dataset.mode)));
  get('[data-lab-reset]').addEventListener('click', () => {
    modes.slice(1).forEach(button => { button.querySelector('span').hidden = true; });
    start('free');
  });
  get('.lab-modes').hidden = get('.lab-controls').hidden = false;
  start('free');
})();
