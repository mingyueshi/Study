'use strict';

(() => {
  const studio = document.getElementById('studio');
  if (!studio) return;
  const scenes = [...studio.querySelectorAll('[data-studio-scene]')];
  const tabs = [...studio.querySelectorAll('[data-studio-tab]')];
  const stop = () => studio.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function select(id) {
    const index = scenes.findIndex(scene => scene.id === id);
    if (index < 0) return;
    stop();
    scenes.forEach((scene, i) => {
      scene.hidden = i !== index;
      if (i === index) tabs[i].setAttribute('aria-current', 'location');
      else tabs[i].removeAttribute('aria-current');
    });
  }

  for (const scene of scenes) {
    const reading = scene.querySelector('[data-studio-reading]');
    const build = scene.querySelector('[data-studio-build]');
    const steps = [...build.querySelectorAll('[data-studio-step]')];
    const modes = [...scene.querySelectorAll('[data-studio-mode]')];
    const progress = scene.querySelector('[data-studio-progress]');
    const audio = scene.querySelector('[data-sp-audio]');
    const tips = [...reading.querySelectorAll('.gd-tip')];

    function update() {
      const count = steps.filter(step => !step.querySelector('[data-studio-solution]').hidden).length;
      progress.textContent = '拼对 ' + count + ' / ' + steps.length;
    }
    function visit(index) {
      stop();
      audio.textContent = '';
      steps.forEach((step, i) => { step.hidden = i !== index; });
      steps[index].querySelector('h3').focus({preventScroll: true});
    }
    function prepare(step, index) {
      const tiles = step.querySelector('[data-studio-tiles]');
      const answer = step.querySelector('[data-studio-answer]');
      const feedback = step.querySelector('[data-studio-feedback]');
      const solution = step.querySelector('[data-studio-solution]');
      const next = step.querySelector('[data-studio-next]');
      const original = [...tiles.children];
      const instruction = feedback.textContent;
      let cursor = 0;
      function reset() {
        cursor = 0;
        solution.hidden = next.hidden = true;
        answer.hidden = tiles.hidden = false;
        answer.textContent = '';
        feedback.textContent = instruction;
        const shuffled = [...original];
        for (let n = shuffled.length - 1; n > 0; n--) {
          const swap = Math.floor(Math.random() * (n + 1));
          [shuffled[n], shuffled[swap]] = [shuffled[swap], shuffled[n]];
        }
        if (shuffled.every((item, i) => item === original[i])) shuffled.push(shuffled.shift());
        for (const button of shuffled) {
          button.disabled = false;
          button.removeAttribute('data-missed');
          tiles.append(button);
        }
      }
      for (const button of original) {
        button.addEventListener('click', () => {
          if (button !== original[cursor]) {
            button.setAttribute('data-missed', '');
            feedback.textContent = '再想想。' + tips[index].textContent;
            return;
          }
          cursor++;
          original.forEach(tile => tile.removeAttribute('data-missed'));
          button.disabled = true;
          const done = cursor === original.length;
          if (done) {
            answer.hidden = tiles.hidden = true;
            solution.hidden = next.hidden = false;
            feedback.textContent = index === steps.length - 1 ? '三种夸法都拼对了！换张照片再试试。' : '拼对了！点句子听一遍。';
            update();
            solution.querySelector('button').focus();
          } else {
            answer.textContent = original.slice(0, cursor).map(tile => tile.textContent).join(' ');
            feedback.textContent = '接下来放哪一块？';
            tiles.querySelector('button:enabled').focus({preventScroll: true});
          }
        });
      }
      step.querySelector('[data-studio-reset]').addEventListener('click', () => {
        reset();
        visit(index);
        update();
      });
      next.addEventListener('click', () => {
        if (index === steps.length - 1) {
          resets.forEach(restart => restart());
          update();
        }
        visit((index + 1) % steps.length);
      });
      reset();
      return reset;
    }
    const resets = steps.map(prepare);
    steps[0].hidden = false;
    update();
    scene.querySelector('.gd-toolbar').hidden = false;
    for (const button of modes) {
      button.addEventListener('click', () => {
        stop();
        audio.textContent = '';
        for (const mode of modes) mode.setAttribute('aria-pressed', String(button === mode));
        reading.hidden = button.dataset.studioMode === 'build';
        build.hidden = !reading.hidden;
      });
    }
  }
  studio.querySelector('[data-studio-menu]').hidden = false;
  const sync = () => select(location.hash.slice(1));
  select(scenes[0].id);
  sync();
  for (const link of tabs) link.addEventListener('click', event => {
    if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) select(link.hash.slice(1));
  });
  window.addEventListener('hashchange', sync);
})();
