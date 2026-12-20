/* 只在页面内拼句。切换活动时保留上一次出行方式，但不把它拼进活动句。 */
'use strict';

(() => {
  const root = document.getElementById('builder');
  if (!root) return;

  const controls = root.querySelector('[data-builder-controls]');
  const frames = JSON.parse(root.querySelector('#go-builder-frames').textContent);
  const result = root.querySelector('[data-go-say]');
  const field = name => root.querySelector('[data-builder-' + name + ']');
  const selected = name => controls.querySelector('input[name="go-' + name + '"]:checked');

  function compose() {
    const frame = frames[selected('subject').value][selected('time').value];
    const place = selected('place');
    const activity = place.hasAttribute('data-activity');
    const via = activity ? null : selected('via');
    const mode = via?.dataset.en || '';
    const after = ' ' + place.dataset.en + (mode ? ' ' + mode : '') + frame.end;
    const sentence = frame.before + frame.verb + after;

    field('via').hidden = activity;
    field('activity').hidden = !activity;
    field('before').textContent = frame.before;
    field('verb').textContent = frame.verb;
    field('after').textContent = after;
    field('zh').textContent = frame.start_zh + (via?.dataset.zh || '') + place.dataset.zh + frame.end_zh;
    field('tip').textContent = place.dataset.tip;
    result.dataset.goSay = sentence;
    result.setAttribute('aria-label', '朗读 ' + sentence + ' ' + field('zh').textContent);
    root.querySelector('[data-go-audio]').textContent = '';

    root.querySelectorAll('[data-builder-form]').forEach(note => {
      note.hidden = note.dataset.builderForm !== frame.verb;
    });
    root.querySelectorAll('[data-builder-place]').forEach(figure => {
      figure.hidden = figure.dataset.builderPlace !== place.value;
    });
    root.querySelectorAll('[data-builder-mode]').forEach(figure => {
      figure.hidden = figure.dataset.builderMode !== via?.value;
    });
  }

  controls.addEventListener('change', compose);
  compose();
  controls.hidden = false;
})();
