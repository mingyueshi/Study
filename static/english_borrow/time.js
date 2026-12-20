/* 借入日作为零点，先按时长找出归还日，再与截止日比较。 */
'use strict';

(() => {
  const root = document.querySelector('#timeline');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-time-scene]')];
  const panels = [...root.querySelectorAll('[data-time-panel]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(index) {
    stop();
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const get = selector => panel.querySelector(selector);
    const days = [...panel.querySelectorAll('[data-time-day]')];
    const lengths = [...panel.querySelectorAll('[data-time-length]')];
    const returns = [...panel.querySelectorAll('[data-time-return]')];
    const check = get('[data-time-check]');
    const result = get('[data-time-result]');
    const feedback = get('[data-time-feedback]');
    const reset = get('[data-time-reset]');
    let target = lengths.findIndex(item => !item.hidden);

    function restart(focus) {
      stop();
      lengths.forEach((item, i) => { item.hidden = i !== target; });
      returns.forEach(item => { item.hidden = true; });
      check.hidden = result.hidden = reset.hidden = true;
      feedback.textContent = get('[data-sp-audio]').textContent = '';
      for (const day of days) {
        day.setAttribute('aria-pressed', 'false');
        day.removeAttribute('data-elapsed');
      }
      if (focus) {
        get('[data-time-prompt]').focus({preventScroll: true});
        panel.scrollIntoView({block: 'nearest'});
      }
    }

    days.forEach((button, i) => button.addEventListener('click', () => {
      stop();
      days.forEach((day, j) => {
        day.setAttribute('aria-pressed', String(j === i));
        day.toggleAttribute('data-elapsed', j <= i);
      });
      reset.hidden = false;
      result.hidden = true;
      check.hidden = returns[target].hidden = i !== target;
      if (i !== target) {
        const move = i < target ? '往后' : '往前';
        feedback.textContent = '周一是起点，到你选的这天相隔 ' + (i + 1) + ' 天。再' + move + '数 ' + Math.abs(target - i) + ' 天。';
        return;
      }
      feedback.textContent = '';
      check.querySelector('h3').focus();
    }));

    for (const button of panel.querySelectorAll('[data-time-judge]')) {
      button.addEventListener('click', () => {
        stop();
        const record = returns[target].dataset;
        if (record.answer !== button.dataset.timeJudge) {
          feedback.textContent = 'on 说的是哪天还的，by 说的是最晚哪天还。比较这两天的先后，再选一次。';
          return;
        }
        feedback.textContent = '';
        check.hidden = true;
        result.textContent = record.result;
        result.hidden = false;
        result.focus();
      });
    }

    get('[data-time-next]').addEventListener('click', () => {
      target = (target + 1) % lengths.length;
      restart(true);
    });
    reset.addEventListener('click', () => restart(true));
    reset.parentElement.hidden = false;
    get('[data-time-game]').hidden = false;
    scenes[index].addEventListener('click', () => select(index));
    restart(false);
  });

  function showHash() {
    const i = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (i < 0) return;
    select(i);
    panels[i].scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-time-scenes]').hidden = false;
  select(0);
  showHash();
  window.addEventListener('hashchange', showHash);
})();
