'use strict';

(() => {
  const root = document.querySelector('#route');
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const tabs = all('[data-way-tab]');
  const trips = all('[data-way-trip]').map(panel => ({
    panel, steps: [...panel.querySelectorAll('[data-way-step]')], count: 0, answered: false,
  }));
  const marker = one('[data-way-marker]');
  const trail = one('[data-way-trail]');
  const feedback = one('[data-way-feedback]');
  const next = one('[data-way-next]');
  const undo = one('[data-way-undo]');
  const listen = one('[data-way-listen]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let current = 0, listening = false;

  function draw(trip, animate) {
    const visited = [trip.panel, ...trip.steps.slice(0, trip.count)];
    const position = visited.at(-1).dataset;
    const angle = Number(position.angle);
    marker.style.transitionProperty = animate ? '' : 'none';
    // 返程的箭头从左转向上，只旋转九十度。
    marker.style.transform = 'translate(' + position.x + 'px, ' + position.y + 'px) rotate(' +
      (angle === 270 ? -90 : angle) + 'deg)';
    marker.removeAttribute('visibility');
    trail.setAttribute('points', visited.map(el => el.dataset.x + ',' + el.dataset.y).join(' '));
    one('[data-way-location]').textContent = '面朝' + position.facing + ' · 已走完 ' + trip.count + ' / ' + trip.steps.length + ' 步';
  }

  function show({focus = false, speak = false, move = false} = {}) {
    stop();
    const trip = trips[current];
    const {steps, count, answered} = trip;
    const arrived = count === steps.length;
    const active = steps[count - Number(answered)];
    draw(trip, move);
    trips.forEach((item, i) => {
      item.panel.hidden = current !== i;
      tabs[i].setAttribute('aria-pressed', String(i === current));
      tabs[i].querySelector('span').hidden = item.count !== item.steps.length;
    });
    listen.setAttribute('aria-pressed', String(listening));
    listen.textContent = listening ? '显示英文口令' : '只听口令';
    trip.panel.querySelector('h3').hidden = !arrived;
    for (const step of steps) {
      step.hidden = !arrived && step !== active;
      step.querySelector('[data-way-picks]').hidden = answered || step.hidden;
      step.querySelector('.sp-zh').hidden = !answered;
      step.querySelector('[lang=en]').hidden = listening && !answered;
      step.querySelector('[data-way-replay]').hidden = !listening || answered;
    }
    one('[data-way-progress]').textContent = arrived ? '到达了！点读整条路线，再试着复述。' :
      '第 ' + (steps.indexOf(active) + 1) + ' 步 · ' + (answered ? '看箭头的新位置和朝向' : '该怎么走？');
    feedback.textContent = one('[data-sp-audio]').textContent = '';
    next.hidden = !answered;
    next.textContent = arrived ? '切换到' + tabs[1 - current].firstChild.textContent.trim() : '下一步 →';
    undo.disabled = !count;
    one('[data-way-tip]').hidden = trips.some(item => item.count !== item.steps.length);
    const command = active.querySelector('[data-sp-say]');
    if (focus) {
      const target = arrived ? steps[0].querySelector('[data-sp-say]') : answered ? next : command;
      target.focus();
    }
    if (speak && (!answered || move)) command.click();
  }

  function select(i) {
    current = i;
    show({focus: true, speak: listening});
  }
  function restart(trip) {
    trip.count = 0;
    trip.answered = false;
    for (const row of trip.steps) {
      const group = row.querySelector('[data-way-picks]');
      if (Math.random() < .5) group.append(group.firstElementChild);
    }
  }
  for (const button of all('[data-way-choice]')) {
    button.addEventListener('click', () => {
      stop();
      if (button.dataset.hint) {
        feedback.textContent = button.dataset.hint;
        return;
      }
      const trip = trips[current];
      trip.count++;
      trip.answered = true;
      show({focus: true, speak: !listening, move: true});
    });
  }
  next.addEventListener('click', () => {
    const trip = trips[current];
    if (trip.count === trip.steps.length) return select(1 - current);
    trip.answered = false;
    show({focus: true, speak: listening});
  });
  undo.addEventListener('click', () => {
    trips[current].count--;
    trips[current].answered = false;
    show({focus: true, speak: listening});
  });
  one('[data-way-reset]').addEventListener('click', () => {
    restart(trips[current]);
    select(current);
  });
  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i)));
  listen.addEventListener('click', () => {
    listening = !listening;
    show({speak: listening});
  });
  root.addEventListener('sp:speecherror', () => {
    if (!listening) return;
    listening = false;
    show();
    one('[data-sp-audio]').textContent = '暂时无法点读，已显示英文口令。';
  });
  trips.forEach(restart);
  for (const item of all('[data-way-tabs], [data-way-progress], [data-way-location], [data-way-intro], [data-way-actions]')) {
    item.hidden = false;
  }
  show();
})();
