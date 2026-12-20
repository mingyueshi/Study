'use strict';

(() => {
  const root = document.querySelector('#reports');
  if (!root) return;
  const scenes = [...root.querySelectorAll('[data-report-scene]')];
  const panels = [...root.querySelectorAll('[data-report-panel]')];
  const next = root.querySelector('[data-report-next]');
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let current;

  function select(index) {
    stop();
    current = index;
    scenes.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)));
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
    progress();
  }

  function progress() {
    let done = 0;
    panels.forEach((panel, i) => {
      const complete = !panel.querySelector('[data-report-answer]').hidden;
      if (complete) done++;
      scenes[i].toggleAttribute('data-done', complete);
      scenes[i].querySelector('span').hidden = !complete;
    });
    root.querySelector('[data-report-count]').textContent = done;
    next.hidden = scenes.every((scene, i) => i === current || scene.hasAttribute('data-done'));
    root.querySelector('[data-report-tip]').hidden = done < panels.length;
  }

  function reset() {
    panels.forEach(panel => {
      panel.querySelector('[data-report-try]').hidden = false;
      panel.querySelector('[data-report-answer]').hidden = true;
      panel.querySelector('[data-report-script]').open = false;
      panel.querySelector('[data-report-feedback]').textContent = '';
      panel.querySelector('[data-sp-audio]').textContent = '';
      panel.querySelectorAll('[data-wrong]').forEach(pick => pick.removeAttribute('data-wrong'));
      // 重练时打乱选项，队名和得分始终一起移动。
      const options = panel.querySelector('.report-picks');
      const order = [...options.children];
      for (let i = order.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [order[i], order[j]] = [order[j], order[i]];
      }
      options.replaceChildren(...order);
    });
    select(0);
  }

  panels.forEach((panel, index) => {
    scenes[index].addEventListener('click', () => select(index));
    panel.querySelector('[data-report-listen]').addEventListener('sp:speecherror', () => {
      panel.querySelector('[data-report-script]').open = true;
    });
    panel.querySelectorAll('[data-report-pick]').forEach(pick => pick.addEventListener('click', () => {
      stop();
      const feedback = panel.querySelector('[data-report-feedback]');
      feedback.textContent = pick.dataset.hint;
      if (pick.dataset.hint) {
        pick.setAttribute('data-wrong', '');
        return;
      }
      panel.querySelector('[data-report-try]').hidden = true;
      const answer = panel.querySelector('[data-report-answer]');
      answer.hidden = false;
      progress();
      const say = answer.querySelector('[data-sp-say]');
      say.focus();
      say.click();
    }));
  });

  next.addEventListener('click', () => {
    for (let i = 1; i < panels.length; i++) {
      const index = (current + i) % panels.length;
      if (panels[index].querySelector('[data-report-answer]').hidden) {
        select(index);
        panels[index].querySelector('[data-report-listen]').focus();
        return;
      }
    }
  });
  root.querySelector('[data-report-reset]').addEventListener('click', () => {
    reset();
    scenes[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-report-intro]').hidden = false;
  root.querySelector('[data-report-scenes]').hidden = false;
  root.querySelector('[data-report-actions]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
