'use strict';

(() => {
  const root = document.querySelector('#garden');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const steps = all('[data-garden-step]');
  const marks = all('[data-garden-mark]');
  const board = get('[data-garden-board]');
  const plots = all('[data-plot]');
  const fences = all('[data-fence]');
  const plans = all('[data-garden-plan]');
  const next = get('[data-garden-next]');
  const edit = get('[data-garden-edit]');
  const undo = get('[data-garden-undo]');
  const names = ['红色郁金香', '黄色向日葵', '紫色小花'];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  const history = [];
  let index, plan, flowers;
  const feedback = text => { steps[index].querySelector('[data-garden-feedback]').textContent = text; };

  function draw() {
    const counts = names.map(() => 0);
    plots.forEach((plot, i) => {
      const flower = flowers[i];
      counts[flower]++;
      plot.querySelector('use').setAttribute('href', '#garden-flower-' + flower);
      plot.setAttribute('aria-label', '第' + (i + 1) + '株，' + names[flower] + (plot.disabled ? '' : '，点击换花'));
    });
    get('[data-garden-counts]').textContent = names.map((name, i) => name + ' ' + counts[i] + ' 株').join('　');
    undo.disabled = !history.length;
  }

  function choose(button) {
    stop();
    history.length = 0;
    plans.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    plan = button.dataset.flowers.split(',').map(Number);
    flowers = [...plan];
    draw();
  }

  function show(position, focus = true) {
    stop();
    index = position;
    const step = steps[index];
    const key = step.dataset.gardenStep;
    marks.forEach((mark, i) => {
      if (i === index) mark.setAttribute('aria-current', 'step');
      else mark.removeAttribute('aria-current');
      mark.toggleAttribute('data-done', i < index);
    });
    steps.forEach((item, i) => {
      item.hidden = i !== index;
      item.querySelector('[data-garden-start]').hidden = false;
      item.querySelector('[data-garden-answer]').hidden = true;
      item.querySelector('[data-garden-controls]').hidden = false;
      item.querySelector('[data-sp-audio]').textContent = '';
    });
    next.hidden = edit.hidden = get('[data-garden-finished]').hidden = true;
    board.hidden = key === 'do';
    get('[data-garden-photo]').hidden = !board.hidden;
    board.dataset.stage = key;
    fences.forEach(fence => { fence.disabled = key !== 'build'; });
    plots.forEach(plot => { plot.disabled = key !== 'create'; });
    if (key === 'make') choose(plans[0]);
    if (key === 'create') draw();
    feedback('');
    if (focus) {
      if (key === 'build') fences[0].focus();
      else if (key === 'create') plots[0].focus();
      else step.querySelector('h3').focus();
    }
  }

  function complete() {
    const step = steps[index];
    const final = index === steps.length - 1;
    marks[index].setAttribute('data-done', '');
    step.querySelector('[data-garden-controls]').hidden = true;
    step.querySelector('[data-garden-answer]').hidden = false;
    next.hidden = final;
    if (final) {
      plots.forEach(plot => { plot.disabled = true; });
      draw();
      board.dataset.stage = 'finished';
      edit.hidden = get('[data-garden-finished]').hidden = false;
      steps.forEach(item => {
        item.hidden = false;
        item.querySelector('[data-garden-start]').hidden = true;
        item.querySelector('[data-garden-answer]').hidden = false;
        item.querySelector('[data-sp-audio]').textContent = '';
      });
    }
    const answer = step.querySelector('[data-garden-answer] button');
    answer.focus();
    answer.click();
  }

  all('[data-garden-guess]').forEach(button => button.addEventListener('click', () => {
    if (Number(button.dataset.gardenGuess) !== plots.length) {
      feedback('每排有 4 株。试试把 3 个 4 加起来，一共是多少？');
      return;
    }
    complete();
  }));
  plans.forEach(button => button.addEventListener('click', () => choose(button)));
  get('[data-garden-choose]').addEventListener('click', complete);
  fences.forEach(fence => fence.addEventListener('click', () => {
    stop();
    fence.setAttribute('aria-pressed', 'true');
    fence.disabled = true;
    const todo = fences.filter(part => !part.disabled);
    if (!todo.length) {
      complete();
      return;
    }
    feedback('还差 ' + todo.length + ' 段围栏。');
    todo[0].focus({preventScroll: true});
  }));
  plots.forEach((plot, i) => plot.addEventListener('click', () => {
    stop();
    history.push(i);
    flowers[i] = (flowers[i] + 1) % names.length;
    draw();
    feedback('第 ' + (i + 1) + ' 株换成了' + names[flowers[i]] + '。');
  }));
  undo.addEventListener('click', () => {
    const i = history.pop();
    flowers[i] = (flowers[i] + names.length - 1) % names.length;
    draw();
    feedback('已撤销第 ' + (i + 1) + ' 株的改动。');
    if (undo.disabled) plots[i].focus();
  });
  get('[data-garden-save]').addEventListener('click', () => {
    if (flowers.every((value, i) => value === plan[i])) {
      feedback('图案和原方案一样。选一株花换个品种，再看看变化。');
      return;
    }
    complete();
  });
  next.addEventListener('click', () => show(index + 1));
  edit.addEventListener('click', () => show(steps.length - 1));
  get('[data-garden-reset]').addEventListener('click', () => {
    fences.forEach(fence => fence.removeAttribute('aria-pressed'));
    show(0);
  });
  get('[data-garden-intro]').hidden = get('.garden-steps').hidden = get('.garden-actions').hidden = false;
  show(0, false);
})();
