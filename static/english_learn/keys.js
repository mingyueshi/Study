'use strict';

(() => {
  const root = document.querySelector('#keys');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-key-tab]')];
  const steps = [...root.querySelectorAll('[data-key-step]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function show(index, focus = false) {
    stop();
    if (steps[index].dataset.keyStep === 'teach') tabs[index].setAttribute('data-done', '');
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(i === index)));
    steps.forEach((step, i) => { step.hidden = i !== index; });
    if (focus) steps[index].querySelector('h3').focus();
  }

  function reset() {
    tabs.forEach(tab => tab.removeAttribute('data-done'));
    for (const step of steps) {
      const demo = step.dataset.keyStep === 'teach';
      step.querySelector('[data-key-line]').hidden = !demo;
      step.querySelector('[data-key-actions]').hidden = !demo;
      step.querySelector('[data-key-feedback]').textContent = '';
      step.querySelector('[data-sp-audio]').textContent = '';
      for (const key of step.querySelectorAll('[data-note]')) {
        key.disabled = false;
        key.textContent = '';
        key.setAttribute('aria-label', key.dataset.position);
        key.removeAttribute('data-hit');
        key.removeAttribute('data-miss');
        key.setAttribute('aria-pressed', 'false');
      }
    }
    root.querySelector('[data-key-groups]').hidden = false;
    show(0);
  }

  steps.forEach((step, index) => {
    const feedback = step.querySelector('[data-key-feedback]');
    const sentence = step.querySelector('[data-key-line] [data-sp-say]');
    const notes = [...step.querySelectorAll('[data-note]')];
    notes.forEach(key => { key.dataset.position = key.getAttribute('aria-label'); });

    function complete(text) {
      feedback.textContent = text;
      tabs[index].setAttribute('data-done', '');
      step.querySelector('[data-key-line]').hidden = false;
      step.querySelector('[data-key-actions]').hidden = false;
      sentence.focus();
      sentence.click();
    }

    step.querySelectorAll('[data-group]').forEach(button => button.addEventListener('click', () => {
      if (button.dataset.group !== 'two') {
        feedback.textContent = '从照片中间找一组完整的黑键。遇到大一点的空隙，就开始数下一组。';
        return;
      }
      button.parentElement.hidden = true;
      complete('对了！两枚一组、三枚一组，交替排列。');
    }));

    step.querySelector('.piano')?.addEventListener('click', event => {
      if (!notes.length || tabs[index].hasAttribute('data-done')) return;
      stop();
      const note = event.target.closest('[data-note]');
      if (!note) {
        feedback.textContent = '黑键能帮你定位。试着点它旁边的白键。';
        return;
      }
      if (note.hasAttribute('data-hit')) {
        feedback.textContent = '这一枚已经找到了。再找另一组相邻的两枚黑键。';
        return;
      }
      const name = note.dataset.note;
      note.textContent = name;
      note.setAttribute('aria-label', note.dataset.position + '，' + name);
      if (name !== 'C') {
        note.setAttribute('data-miss', '');
        feedback.textContent = '这是 ' + name + '。' + (name === 'F'
          ? '你找到的是三枚黑键的左边。试试只有两枚的那组。'
          : '找到两枚一组的黑键，点紧挨着它们左边的白键。');
        return;
      }
      note.setAttribute('data-hit', '');
      note.setAttribute('aria-pressed', 'true');
      if (notes.some(key => key.dataset.note === 'C' && !key.hasAttribute('data-hit'))) {
        feedback.textContent = '找到一个 C 了！还有一个，往另一边看看。';
        return;
      }
      notes.forEach(key => { key.disabled = true; });
      complete(step.dataset.keyStep === 'practice' ? '找对了！再换一段琴键，看你能不能认出来。' : '两个都找到了！它们都叫 C，右边的比左边的高一个八度。');
    });

    tabs[index].addEventListener('click', () => show(index));
    step.querySelector('[data-key-next]')?.addEventListener('click', () => {
      show(index + 1, true);
      if (steps[index + 1].dataset.keyStep === 'teach') steps[index + 1].querySelector('[data-sp-say]').click();
    });
    step.querySelector('[data-key-reset]').addEventListener('click', () => {
      reset();
      tabs[0].focus();
    });
  });

  function follow() {
    const index = steps.findIndex(step => '#' + step.id === location.hash);
    if (index < 0) return;
    show(index);
    root.scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-key-tabs]').hidden = false;
  reset();
  follow();
  window.addEventListener('hashchange', follow);
})();
