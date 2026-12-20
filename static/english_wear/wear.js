'use strict';

(() => {
  const root = document.querySelector('#stages');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-wear-item]')];
  const scenes = [...root.querySelectorAll('[data-wear-scene]')];
  const moments = [...root.querySelectorAll('[data-wear-moment]')];
  const steps = [...root.querySelectorAll('[data-wear-step]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function show(index) {
    stop();
    const scene = steps[index].closest('[data-wear-scene]');
    scenes.forEach((panel, i) => {
      panel.hidden = panel !== scene;
      items[i].setAttribute('aria-pressed', String(!panel.hidden));
      panel.querySelector('[data-sp-audio]').textContent = '';
    });
    steps.forEach((step, i) => {
      if (!scene.contains(step)) return;
      step.hidden = index !== i;
      moments[i].setAttribute('aria-pressed', String(!step.hidden));
    });
    const accessory = moments[index].querySelector('.wear-accessory');
    for (const animation of accessory.getAnimations()) animation.currentTime = 0;
  }

  function showScene(i) {
    const scene = scenes[i];
    const step = scene.querySelector('[data-wear-step]:not([hidden])') || scene.querySelector('[data-wear-step]');
    show(steps.indexOf(step));
  }

  scenes.forEach((scene, i) => {
    items[i].addEventListener('click', () => showScene(i));
    scene.querySelector('[data-wear-moments]').hidden = false;
  });

  steps.forEach((step, i) => {
    const attempt = step.querySelector('[data-wear-try]');
    const answer = step.querySelector('[data-wear-answer]');
    const hint = step.querySelector('[data-wear-hint]');
    // 只在初次进入时打乱，换时刻或重试时保留当前选项的位置。
    const choices = attempt.querySelector('.sp-picks');
    for (let n = choices.children.length; n > 1; n--) {
      choices.append(choices.children[Math.floor(Math.random() * n)]);
    }
    const picks = [...choices.children];
    answer.hidden = true;
    attempt.hidden = false;
    step.querySelector('[data-wear-actions]').hidden = false;
    moments[i].addEventListener('click', () => show(i));
    for (const button of picks) {
      button.addEventListener('click', () => {
        if (button.dataset.wearPick !== step.dataset.wearStep) {
          button.setAttribute('data-wrong', '');
          hint.textContent = button.dataset.wearPick === 'wear'
            ? 'wearing 表示已经穿戴好。再看箭头，物品正往哪里移动？'
            : step.dataset.wearStep === 'wear'
              ? '物品一直在原处。哪个词说的是穿戴好的样子？'
              : '方向反了。看箭头，物品是往身上戴，还是从身上取下来？';
          return;
        }
        moments[i].setAttribute('data-done', '');
        attempt.hidden = true;
        answer.hidden = false;
        const sentence = answer.querySelector('[data-sp-say]');
        sentence.focus();
        sentence.click();
      });
    }
    step.querySelector('[data-wear-again]').addEventListener('click', () => {
      show(i);
      moments[i].removeAttribute('data-done');
      answer.hidden = true;
      attempt.hidden = false;
      hint.textContent = '';
      picks.forEach(button => button.removeAttribute('data-wrong'));
      picks[0].focus();
    });
    step.querySelector('[data-wear-next]').addEventListener('click', () => {
      const next = (i + 1) % steps.length;
      show(next);
      moments[next].focus();
    });
  });

  function visitHash() {
    const index = scenes.findIndex(scene => '#' + scene.id === location.hash);
    if (index < 0) return;
    showScene(index);
    scenes[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-wear-items]').hidden = false;
  show(0);
  visitHash();
  window.addEventListener('hashchange', visitHash);
})();
