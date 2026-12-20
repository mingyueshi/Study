'use strict';

(() => {
  const root = document.querySelector('#score');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const teams = all('[data-team]');
  const goals = teams.map(team => team.querySelector('[data-score-value]'));
  const initial = goals.map(value => Number(value.textContent));
  const words = root.dataset.numbers.split(',');
  const phases = all('[data-phase]');
  const sides = all('[data-side]');
  const panels = all('[data-result]');
  let phase, side, points;

  function show() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    get('[data-sp-audio]').textContent = '';
    phases.forEach(button => button.setAttribute('aria-pressed', String(button === phase)));
    sides.forEach((button, i) => button.setAttribute('aria-pressed', String(i === side)));
    teams.forEach((team, i) => {
      goals[i].textContent = points[i];
      team.toggleAttribute('data-us', i === side);
      for (const button of team.querySelectorAll('[data-score-delta]')) {
        const target = points[i] + Number(button.dataset.scoreDelta);
        button.disabled = target < 0 || target >= words.length;
      }
    });
    get('[data-score-phase]').textContent = phase.textContent;
    const us = points[side], them = points[1 - side];
    const opponent = teams[1 - side].dataset;
    const lead = Math.abs(us - them);
    const relation = us > them ? 'ahead' : us < them ? 'behind' : 'even';
    const result = phase.dataset.phase + '-' + relation;
    const panel = get('[data-result="' + result + '"]');
    const english = {
      team: 'the ' + opponent.en, score: words[us] + ' to ' + words[them],
      margin: words[lead] + (lead === 1 ? ' goal' : ' goals'), equal: words[us],
    };
    const chinese = {
      team: opponent.name, score: us + ' 比 ' + them, margin: lead + ' 球', equal: us,
    };
    const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, slot) => values[slot]);
    for (const row of panel.querySelectorAll('[data-ending]')) {
      row.querySelector('[data-tail]').textContent = fill(row.dataset.ending, english);
      row.querySelector('.sp-zh').textContent = fill(row.dataset.translation, chinese);
      const say = row.querySelector('[data-sp-say]');
      say.dataset.spSay = say.querySelector('[lang=en]').textContent;
      say.setAttribute('aria-label', '朗读 ' + say.dataset.spSay + ' ' + row.querySelector('.sp-zh').textContent);
    }
    panels.forEach(item => { item.hidden = item !== panel; });
    get('[data-score-status]').textContent = phase.textContent + '，红队 ' + points[0] + ' 比蓝队 ' +
      points[1] + '，' + teams[side].dataset.name + '视角，' + panel.querySelector('h3').textContent;
  }

  function reset() {
    phase = phases[0];
    side = 0;
    points = [...initial];
    show();
  }
  sides.forEach((button, i) => button.addEventListener('click', () => { side = i; show(); }));
  phases.forEach(button => button.addEventListener('click', () => { phase = button; show(); }));
  teams.forEach((team, i) => {
    for (const button of team.querySelectorAll('[data-score-delta]')) {
      button.addEventListener('click', () => {
        points[i] += Number(button.dataset.scoreDelta);
        show();
        if (button.disabled) team.querySelector('button:enabled').focus({preventScroll: true});
      });
    }
  });
  get('[data-score-reset]').addEventListener('click', reset);
  get('[data-score-board]').hidden = get('[data-score-controls]').hidden = get('[data-score-challenge]').hidden = false;
  reset();
})();
