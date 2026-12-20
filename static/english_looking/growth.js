/* 预测、在实景中找变化、比较观察方式、分角色复述。没有脚本时三张照片和讲解并排保留。 */
'use strict';

(() => {
  const root = document.getElementById('growth');
  if (!root) return;
  const photos = [...root.querySelectorAll('[data-growth-photo]')];
  const lines = [...root.querySelectorAll('[data-growth-line]')];
  const tasks = [...root.querySelectorAll('[data-growth-task]')];
  const cover = root.querySelector('[data-growth-cover]');
  const feedback = root.querySelector('[data-growth-feedback]');

  function stopReading() {
    root.dispatchEvent(new CustomEvent('lk:stop', {bubbles: true}));
    root.querySelectorAll('[data-lk-audio]').forEach(status => { status.textContent = ''; });
  }

  function coverEnglish(hide) {
    cover.setAttribute('aria-pressed', String(hide));
    cover.textContent = hide ? '显示英文，听一听' : '遮住英文，自己说';
    root.querySelector('[data-growth-conclusion]').hidden = hide;
    lines.forEach(line => { line.querySelector('[data-lk-say]').hidden = hide; });
  }

  function showPhotos(only) {
    const phase = root.dataset.phase;
    const count = phase === 'predict' ? 1 : phase === 'find' ? 2 : 3;
    photos.forEach((figure, index) => {
      figure.hidden = index >= count || Boolean(only && only !== figure);
      const find = figure.querySelector('[data-growth-find]');
      if (find) find.hidden = phase !== 'find';
      const label = figure.querySelector('[data-growth-label]');
      label.hidden = phase === 'find';
      const zoom = figure.querySelector('[data-growth-zoom]');
      zoom.hidden = count < 3;
      zoom.setAttribute('aria-pressed', String(figure === only));
      zoom.firstElementChild.textContent = only ? '看全部' : '单看';
      zoom.setAttribute('aria-label', only ? '看全部照片' : '单看' + label.textContent + '的照片');
    });
  }

  function stage(phase, focusTarget) {
    stopReading();
    root.dataset.phase = phase;
    feedback.textContent = '';
    coverEnglish(false);
    showPhotos();
    tasks.forEach(task => { task.hidden = task.dataset.growthTask !== phase; });
    const active = {predict: 'look', compare: 'see'}[phase];
    lines.forEach(line => { line.hidden = phase !== 'speak' && line.dataset.growthLine !== active; });
    if (focusTarget) root.querySelector(focusTarget).focus();
  }

  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const data = button.dataset;
    if (data.growthPredict) {
      root.querySelector('[data-growth-prediction]').textContent = data.feedback;
      stage('find', '[data-growth-find]');
    } else if (data.growthFind) {
      if (data.growthFind === 'sprout') stage('compare', '[data-growth-line="see"] [data-lk-say]');
      else feedback.textContent = feedback.dataset.hint;
    } else if (data.growthCompare) {
      if (data.growthCompare === 'all') {
        root.querySelector('[data-growth-conclusion]').textContent = data.feedback;
        stage('speak', '[data-growth-line="watch"] [data-lk-say]');
      } else {
        stopReading();
        showPhotos(photos[2]);
        feedback.textContent = data.feedback;
        feedback.scrollIntoView({block: 'nearest', behavior: 'instant'});
      }
    } else if (button.hasAttribute('data-growth-zoom')) {
      stopReading();
      showPhotos(button.getAttribute('aria-pressed') === 'true' ? null : button.closest('[data-growth-photo]'));
    } else if (button === cover) {
      stopReading();
      coverEnglish(cover.getAttribute('aria-pressed') !== 'true');
    } else if (button.hasAttribute('data-growth-reset')) {
      stage('predict', '[data-growth-predict]');
    }
  });
  stage('predict');
})();
