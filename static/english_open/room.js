'use strict';

(() => {
  const room = document.querySelector('#room');
  if (!room) return;
  const get = selector => room.querySelector(selector);
  const {actions, states, tasks} = JSON.parse(get('#room-data').textContent);
  const view = get('[data-room-view]');
  const initial = {door: view.dataset.door, lamp: view.dataset.lamp, tv: view.dataset.tv};
  const review = get('[data-room-review]');
  const lines = [...review.querySelectorAll('button')];
  const modes = [...room.querySelectorAll('[data-mode]')];
  const controls = [...room.querySelectorAll('[data-room-action]')];
  const script = get('[data-room-script]');
  const listen = get('[data-room-listen]');
  const next = get('[data-room-next]');
  const feedback = get('[data-room-feedback]');
  let task, step, current;

  function stop() {
    room.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
  }

  function draw() {
    for (const [object, value] of Object.entries(current)) {
      view.dataset[object] = value;
      get('[data-state="' + object + '"]').textContent = states[object][value].label;
    }
  }

  function report(action) {
    review.hidden = false;
    review.className = 'room-review sp-' + action.family;
    [action.command, action.reported, action.result].forEach((line, index) => {
      const button = lines[index];
      const mark = document.createElement('strong');
      mark.textContent = line.word;
      button.querySelector('[lang=en]').replaceChildren(line.before, mark, line.after);
      button.querySelector('.sp-zh').textContent = line.zh;
      button.dataset.spSay = line.en;
      button.setAttribute('aria-label', '朗读 ' + line.en + ' ' + line.zh);
    });
    get('.room-review .sp-tip').textContent = action.tip;
  }

  function promptStep() {
    const command = actions[task.steps[step]].command.en;
    get('[data-room-progress]').textContent = '第 ' + (step + 1) + ' / ' + task.steps.length + ' 句';
    script.open = false;
    script.querySelector('b').textContent = command;
    listen.dataset.spSay = command;
    next.hidden = true;
    review.hidden = true;
    feedback.textContent = '听完后，点下面的动作。';
    controls.forEach(button => { button.disabled = false; });
    listen.click();
  }

  function start(mode) {
    stop();
    task = tasks.find(item => item.id === mode);
    current = {...(task ? task.start : initial)};
    step = 0;
    draw();
    modes.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    get('[data-room-tip]').hidden = Boolean(task);
    get('[data-room-task]').hidden = !task;
    if (task) {
      promptStep();
    } else {
      controls.forEach(button => { button.disabled = false; });
      feedback.textContent = '';
      report(actions.close);
    }
  }

  function blocked(action) {
    if (action.id === 'open' && current.door === 'locked') return '门锁着。先解锁，再开门。';
    if (action.id === 'lock' && current.door === 'open') return '这扇门还开着。先关上，再上锁。';
    if (action.id === 'unlock') return '门没有上锁，不用解锁。';
    if (action.id === 'close' && current.door === 'locked') return '门已经关好，也锁上了。';
    return '现在已经是这个状态了。试试别的动作。';
  }

  function operate(button) {
    stop();
    const id = button.dataset.roomAction;
    const action = actions[id];
    if (task && id !== task.steps[step]) {
      const expected = actions[task.steps[step]];
      feedback.textContent = action.device === expected.device ?
        '找对物品了。再听一遍，要做的是哪一个动作？' : '先听清指令里说的是 door、lamp 还是 TV。';
      return;
    }
    if (current[action.device] !== action.start) {
      feedback.textContent = blocked(action);
      return;
    }
    feedback.textContent = '';
    current[action.device] = action.end;
    draw();
    report(action);
    if (!task) {
      lines[0].click();
      return;
    }
    script.open = true;
    controls.forEach(control => { control.disabled = true; });
    if (step + 1 === task.steps.length) {
      feedback.textContent = task.done;
      const mode = get('[data-mode="' + task.id + '"]');
      mode.querySelector('span').hidden = false;
      lines[1].focus({preventScroll: true});
    } else {
      feedback.textContent = '做对了。看看房间有什么变化，再听下一句。';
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
  controls.forEach(button => button.addEventListener('click', () => operate(button)));
  modes.forEach(button => button.addEventListener('click', () => start(button.dataset.mode)));
  get('[data-room-reset]').addEventListener('click', () => {
    modes.slice(1).forEach(button => { button.querySelector('span').hidden = true; });
    start('free');
  });
  get('[data-room-modes]').hidden = false;
  get('[data-room-panel]').hidden = false;
  start('free');
})();
