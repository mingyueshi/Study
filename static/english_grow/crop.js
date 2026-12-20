'use strict';

(() => {
  const root = document.querySelector('#crop');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const steps = all('[data-crop-step]');
  const tabs = all('[data-crop-tab]');
  const photos = all('[data-crop-photo]');
  const fruits = all('[data-tomato]');
  const tray = all('.vine-tray svg');
  const counts = all('[data-crop-count]');
  const next = get('[data-crop-next]');
  const feedback = get('[data-crop-feedback]');
  const picked = new Set();
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
  let index, completed;

  function draw() {
    const key = steps[index].dataset.cropStep;
    const round = key === 'first' ? 1 : 2;
    // 重看第一轮时，第二轮的果实仍在枝上，已经完成的操作不回退。
    const visible = [...picked].filter(item => Number(item.dataset.round) <= round);
    for (const fruit of fruits) {
      const gone = visible.includes(fruit);
      const ripe = Number(fruit.dataset.round) === round;
      fruit.disabled = gone || index < completed;
      fruit.toggleAttribute('data-picked', gone);
      fruit.querySelector('use').setAttribute('href', ripe ? '#crop-ripe' : '#crop-unripe');
      const label = gone ? '已摘下' : ripe ? '红番茄，有星标，可以摘' : '青番茄，还没熟';
      fruit.setAttribute('aria-label', '第' + fruit.dataset.tomato + '个，' + label);
    }
    tray.forEach((slot, i) => slot.toggleAttribute('data-filled', i < visible.length));
    counts.forEach((count, i) => {
      count.textContent = visible.filter(item => Number(item.dataset.round) === i + 1).length;
      count.parentElement.hidden = i >= round;
    });
  }

  function show(position, focus = true) {
    stop();
    index = position;
    const key = steps[index].dataset.cropStep;
    const done = index < completed;
    const summary = done && key === 'harvest';
    const picking = key === 'first' || key === 'second';
    tabs.forEach((button, i) => {
      button.disabled = i > completed;
      button.setAttribute('aria-pressed', String(i === index));
      button.toggleAttribute('data-done', i < completed);
    });
    photos.forEach(photo => { photo.hidden = photo.dataset.cropPhoto !== key; });
    get('[data-crop-vine]').hidden = !picking;
    get('[data-crop-counts]').hidden = !picking && key !== 'harvest';
    get('[data-crop-summary]').hidden = !summary;
    get('[data-crop-tip]').hidden = !summary;
    if (picking || key === 'harvest' || !completed) draw();
    steps.forEach((item, i) => {
      item.hidden = !summary && i !== index;
      item.querySelector('[data-crop-try]').hidden = done;
      item.querySelector('[data-crop-answer]').hidden = !done;
    });
    feedback.textContent = get('[data-sp-audio]').textContent = '';
    next.hidden = !done || summary;
    if (!focus) return;
    if (done) steps[index].querySelector('[data-sp-say]').focus();
    else if (picking) get('[data-tomato]:enabled').focus();
    else steps[index].querySelector('h3').focus();
  }

  function finish() {
    completed = index + 1;
    show(index);
    steps[index].querySelector('[data-sp-say]').click();
  }

  for (const choice of all('[data-crop-choice]')) {
    choice.addEventListener('click', () => {
      stop();
      if (choice.dataset.hint) feedback.textContent = choice.dataset.hint;
      else finish();
    });
  }
  for (const fruit of fruits) {
    fruit.addEventListener('click', () => {
      stop();
      const group = steps[index].dataset.cropStep === 'first' ? '1' : '2';
      if (fruit.dataset.round !== group) {
        feedback.textContent = '这颗还没有星标，先留在枝上。找找已经变红的。';
        return;
      }
      picked.add(fruit);
      const remaining = fruits.filter(other => other.dataset.round === group && !picked.has(other));
      if (!remaining.length) {
        finish();
        return;
      }
      draw();
      feedback.textContent = '这次还有 ' + remaining.length + ' 个红番茄可以摘。';
      remaining[0].focus({preventScroll: true});
    });
  }
  function reset(focus) {
    picked.clear();
    completed = 0;
    show(0, focus);
  }
  next.addEventListener('click', () => show(index + 1));
  tabs.forEach((tab, i) => tab.addEventListener('click', () => show(i)));
  get('[data-crop-reset]').addEventListener('click', () => reset(true));
  get('[data-crop-tabs]').hidden = get('[data-crop-intro]').hidden = get('.crop-actions').hidden = false;
  reset(false);
})();
