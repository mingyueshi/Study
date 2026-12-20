'use strict';

(() => {
  const root = document.querySelector('#bus');
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const cases = JSON.parse(one('#bus-cases').textContent);
  const slider = one('#bus-start');
  const shifts = all('[data-bus-shift]');
  const walks = all('[data-bus-walk]');
  const sentences = all('[data-bus-lines] [data-sp-say]');
  const goals = all('[data-bus-goal]');
  const tasks = all('[data-bus-task]');
  const initial = one('[data-bus-walk][aria-pressed="true"]');
  let walk = initial;
  let active = -1;

  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    one('[data-sp-audio]').textContent = '';
  }

  function updateGoal() {
    if (active < 0) return;
    const at = slider.valueAsNumber + Number(walk.dataset.busWalk);
    const goal = goals[active];
    const task = tasks[active];
    const target = Number(goal.dataset.busGoal);
    const matched = at === target;
    if (matched) goal.querySelector('span').hidden = false;
    task.querySelector('[data-bus-hint]').hidden = matched;
    const delta = Math.abs(at - target);
    task.querySelector('[data-bus-feedback]').textContent = matched
      ? '时间对了！试着读出上面的四句话。'
      : '现在' + (at > target ? '晚' : '早') + '了 ' + delta + ' 分钟。';
  }

  function updateLine(button, line) {
    const word = document.createElement('strong');
    word.textContent = line.word;
    button.parentElement.className = 'sp-' + line.family;
    button.querySelector('[lang=en]').replaceChildren(line.before, word, line.after);
    button.querySelector('.sp-zh').textContent = line.zh;
    button.dataset.spSay = line.en;
    button.setAttribute('aria-label', '朗读 ' + line.en + ' ' + line.zh);
  }

  function show() {
    stop();
    const start = slider.valueAsNumber;
    const time = String(Math.floor(start / 60)).padStart(2, '0') + ':' + String(start % 60).padStart(2, '0');
    slider.setAttribute('aria-valuetext', time);
    one('[data-bus-start]').textContent = time;
    for (const shift of shifts) {
      const value = start + Number(shift.dataset.busShift);
      shift.disabled = value < Number(slider.min) || value > Number(slider.max);
    }
    for (const button of walks) button.setAttribute('aria-pressed', String(button === walk));
    const arrival = cases.arrivals[start + Number(walk.dataset.busWalk)];
    one('[data-bus-state]').dataset.busState = arrival.state;
    one('[data-bus-time]').textContent = arrival.time;
    one('[data-bus-label]').textContent = arrival.label;
    const lines = [cases.starts[start], ...arrival.lines];
    sentences.forEach((button, i) => updateLine(button, lines[i]));
    updateGoal();
  }

  function choose(index) {
    stop();
    active = index;
    goals.forEach((button, i) => {
      button.setAttribute('aria-pressed', String(i === active));
      tasks[i].hidden = i !== active;
    });
    updateGoal();
    if (active >= 0) tasks[active].querySelector('[data-sp-say]').click();
  }

  slider.addEventListener('input', show);
  for (const shift of shifts) {
    shift.addEventListener('click', () => {
      slider.stepUp(Number(shift.dataset.busShift));
      show();
      if (shift.disabled) slider.focus();
    });
  }
  for (const button of walks) {
    button.addEventListener('click', () => {
      walk = button;
      show();
    });
  }
  goals.forEach((button, i) => button.addEventListener('click', () => choose(i === active ? -1 : i)));
  one('[data-bus-reset]').addEventListener('click', () => {
    slider.value = slider.defaultValue;
    walk = initial;
    for (const goal of goals) goal.querySelector('span').hidden = true;
    choose(-1);
    show();
  });
  show();
  one('[data-bus-controls]').hidden = false;
  one('[data-bus-challenge]').hidden = false;
})();
