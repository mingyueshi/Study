/* 每次只走一段，切换任务时保留当前位置。无脚本时直接看完整路线和两种说法。 */
'use strict';

(() => {
  const root = document.querySelector('.br-route');
  if (!root) return;
  const switches = [...root.querySelectorAll('[data-route-scene]')];
  const panels = [...root.querySelectorAll('[data-route-panel]')];
  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  }

  function select(index) {
    stop();
    switches.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  }

  panels.forEach((panel, index) => {
    const questions = [...panel.querySelectorAll('[data-route-question]')];
    const picks = [...panel.querySelectorAll('[data-route-pick]')];
    const task = panel.querySelector('[data-route-task]');
    const summary = panel.querySelector('[data-route-summary]');
    const feedback = panel.querySelector('[data-route-feedback]');
    const replay = panel.querySelector('[data-route-replay]');
    let step;

    function show(next, focus = true) {
      stop();
      step = next;
      panel.dataset.step = step;
      const done = step === questions.length;
      task.hidden = done;
      summary.hidden = !done;
      feedback.textContent = '';
      panel.querySelector('[data-sp-audio]').textContent = '';
      questions.forEach((question, i) => { question.hidden = i !== step; });
      picks.forEach(button => button.removeAttribute('aria-disabled'));
      if (focus) {
        (done ? summary.querySelector('h3') : questions[step]).focus({preventScroll: true});
        panel.querySelector('.br-map').scrollIntoView({block: 'nearest'});
      }
    }

    for (const button of picks) {
      button.addEventListener('click', () => {
        if (button.hasAttribute('aria-disabled')) return;
        const question = questions[step];
        if (button.dataset.routePick === question.dataset.routeQuestion) {
          show(step + 1);
        } else {
          stop();
          button.setAttribute('aria-disabled', 'true');
          feedback.textContent = question.dataset.hint;
          feedback.scrollIntoView({block: 'nearest'});
        }
      });
    }
    replay.addEventListener('click', () => show(0));
    replay.parentElement.hidden = false;
    switches[index].addEventListener('click', () => select(index));
    show(0, false);
  });
  // 分享某一条取物路线时，先显示对应任务再定位，否则浏览器会跳过隐藏的目标。
  function openRoute() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }
  select(0);
  openRoute();
  window.addEventListener('hashchange', openRoute);
  root.querySelector('[data-route-scenes]').hidden = false;
})();
