/* 表单和链接使用同一套服务端组合判定，脚本只负责预览、逐步展示和点读。 */
'use strict';

(() => {
  const lab = document.querySelector('.tree-lab');
  if (!lab) return;
  const form = lab.querySelector('[data-lab-form]');
  const guide = lab.querySelector('[data-lab-guide]');
  const originalGuide = guide.textContent;
  const result = lab.querySelector('[data-lab-result]');
  const choices = lab.querySelectorAll('[data-lab-choices]');
  const current = lab.querySelector('[data-lab-choice][aria-current]');
  const status = lab.querySelector('[data-lab-status]');
  const steps = [...lab.querySelectorAll('[data-lab-step]')];
  const next = lab.querySelector('[data-lab-next]');
  const conclusion = lab.querySelector('[data-lab-conclusion]');
  const demo = lab.querySelector('[data-lab-demo]');
  const openDemo = lab.querySelector('[data-demo-open]');
  const demoLinks = new Map([...document.querySelectorAll('[data-demo-link]')].map(a => [a.dataset.demoLink, a.href]));
  let playback = 0;

  function stop() {
    playback++;
    window.TTS?.stopSequence();
    status.textContent = '';
    if (demo) demo.querySelector('[data-demo-status]').textContent = '';
  }
  function preview() {
    stop();
    let changed = false;
    for (const select of form.querySelectorAll('select')) {
      const option = select.selectedOptions[0];
      select.parentElement.querySelector('[data-part-note]').textContent = option.dataset.note;
      if (!option.defaultSelected) changed = true;
    }
    result.hidden = changed;
    if (current) {
      if (changed) current.removeAttribute('aria-current');
      else current.setAttribute('aria-current', 'true');
    }
    const base = form.elements.base.value;
    for (const group of choices) group.hidden = group.dataset.labChoices !== base;
    if (demo) {
      demo.hidden = demo.dataset.labDemo !== base;
      lab.querySelector('[data-demo-combine]').hidden = demo.hidden;
      openDemo.hidden = !demo.hidden;
    }
    const key = demoLinks.has(base) ? base : demoLinks.keys().next().value;
    openDemo.querySelector('span').textContent = key;
    openDemo.href = demoLinks.get(key);
    guide.textContent = changed ? '先想一想，再点「试着组合」，也可以直接选下面的例词。' : originalGuide;
  }
  form.addEventListener('change', preview);
  window.addEventListener('pageshow', preview);
  // 目标页相同、仅定位锚点时浏览器不会重载表单。
  document.addEventListener('click', event => {
    const link = event.target.closest('[data-lab-base], [data-lab-choice], [data-demo-link], [data-demo-open]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    if (link.search === location.search) {
      form.reset();
      preview();
    }
  });

  if (next) {
    let count = steps.length;
    next.hidden = false;
    next.addEventListener('click', () => {
      stop();
      count = count === steps.length ? 1 : count + 1;
      steps.forEach((step, i) => { step.hidden = i >= count; });
      conclusion.hidden = count !== steps.length;
      next.textContent = count === steps.length ? '再分步看' : '下一步 · ' + steps[count].querySelector('.lab-stage').textContent;
    });
  }
  if (demo) {
    const frames = [...demo.querySelectorAll('[data-demo-frame]')];
    const prev = demo.querySelector('[data-demo-prev]');
    const advance = demo.querySelector('[data-demo-next]');
    const reset = demo.querySelector('[data-demo-reset]');
    let index = 0;
    const cancel = () => demo.getAnimations?.({subtree: true}).forEach(effect => effect.cancel());

    function animate(frame) {
      const before = frame.querySelector('[data-demo-before]');
      if (!before || !before.animate || window.StudyEffects?.motion !== 'full') return;
      // 两行之间用实际字母位置对齐，前缀让原词右移，去掉字母后右边的字母会向前补位。
      const source = [...before.children].map(el => el.getBoundingClientRect());
      for (const tile of frame.querySelector('[data-demo-word]').children) {
        const start = source[tile.dataset.from];
        const end = tile.getBoundingClientRect();
        const from = start
          ? {transform: 'translate(' + (start.left - end.left) + 'px,' + (start.top - end.top) + 'px)'}
          : {transform: tile.classList.contains('swap') ? 'rotateX(90deg)' : 'translateY(.5em)', opacity: 0};
        tile.animate([from, {transform: 'none', opacity: 1}], {
          duration: 430, delay: start ? 0 : 160, fill: 'backwards', easing: 'ease-out',
        });
      }
      for (const tile of before.querySelectorAll('.swap, .drop')) {
        tile.animate([{opacity: 1}, {opacity: 0, transform: 'scale(.7)'}, {opacity: 1}], {duration: 550});
      }
    }

    function show(position) {
      stop();
      cancel();
      index = position;
      frames.forEach((frame, i) => { frame.hidden = i !== index; });
      const focused = document.activeElement;
      prev.disabled = reset.disabled = index === 0;
      advance.disabled = index === frames.length - 1;
      if (focused === advance && advance.disabled) reset.focus({preventScroll: true});
      if ((focused === prev || focused === reset) && prev.disabled) advance.focus({preventScroll: true});
      animate(frames[index]);
    }
    document.addEventListener('study:effects-change', cancel);
    window.StudyEffects?.watch(demo, cancel);
    prev.onclick = () => show(index - 1);
    advance.onclick = () => show(index + 1);
    reset.onclick = () => show(0);
    demo.querySelector('[data-demo-controls]').hidden = false;
    show(0);
  }
  for (const button of lab.querySelectorAll('[data-lab-say], [data-demo-say]')) {
    button.hidden = false;
    button.addEventListener('click', () => {
      stop();
      const id = playback;
      const onerror = () => {
        const message = button.dataset.demoSay ? demo.querySelector('[data-demo-status]') : status;
        if (id === playback) message.textContent = '暂时无法朗读，可以先看拼写和例句。';
      };
      if (window.TTS) window.TTS.speak(button.dataset.labSay || button.dataset.demoSay, {onerror});
      else onerror();
    });
  }
})();
