'use strict';

(() => {
  const root = document.getElementById('replies');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-reply-tab]')];
  const scenes = [...root.querySelectorAll('[data-reply-scene]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  for (const scene of scenes) {
    const replies = [...scene.querySelectorAll('[data-reply-option]')];
    const count = scene.querySelector('[data-reply-count]');
    const tip = scene.querySelector('[data-reply-tip]');
    const check = scene.querySelector('[data-reply-check]');
    const reset = scene.querySelector('[data-reply-reset]');
    function update() {
      const visible = replies.filter(item => item.open).length;
      count.textContent = visible;
      tip.hidden = visible !== replies.length;
      check.disabled = !tip.hidden;
      reset.disabled = !visible;
    }
    function expand(open) {
      stop();
      replies.forEach(item => { item.open = open; });
      scene.querySelectorAll('[data-sp-audio]').forEach(status => { status.textContent = ''; });
      update();
      replies[0].querySelector('summary').focus({preventScroll: true});
    }
    check.addEventListener('click', () => expand(true));
    reset.addEventListener('click', () => expand(false));
    replies.forEach(item => item.addEventListener('toggle', () => {
      if (!item.open && item.querySelector('[data-playing]')) stop();
      update();
    }));
    scene.querySelectorAll('.reply-say, .reply-actions').forEach(el => { el.hidden = false; });
    update();
  }

  function select(index) {
    stop();
    tabs.forEach((tab, i) => {
      if (i === index) tab.setAttribute('aria-current', 'location');
      else tab.removeAttribute('aria-current');
    });
    scenes.forEach((scene, i) => { scene.hidden = i !== index; });
  }

  const current = () => tabs.findIndex(tab => tab.hash === location.hash);
  select(Math.max(0, current()));
  // 先显示目标对话，再让浏览器处理链接和后退操作。
  tabs.forEach((tab, index) => tab.addEventListener('click', event => {
    if (!(event.metaKey || event.ctrlKey || event.altKey || event.shiftKey)) select(index);
  }));
  window.addEventListener('hashchange', () => {
    const index = current();
    if (index === -1) return;
    select(index);
    root.scrollIntoView({block: 'start'});
  });
})();
