/* 六个“看”的点读、视线示意、搭配和对照。练习和实景活动通过冒泡事件共用点读。 */
'use strict';

(() => {
  const root = document.querySelector('[data-lk]');
  if (!root) return;
  let playing;
  function stop() {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  }

  function say(button) {
    const feedback = button.closest('[data-lk-unit], .lk-section').querySelector('[data-lk-audio]');
    stop();
    const playback = {button};
    playing = playback;
    feedback.textContent = '';
    button.setAttribute('data-playing', '');
    function finish(failed = false) {
      if (playing !== playback) return;
      button.removeAttribute('data-playing');
      playing = null;
      if (failed) {
        feedback.textContent = '暂时无法点读，请检查设备是否有可用的英语语音。';
        button.dispatchEvent(new CustomEvent('lk:speecherror', {bubbles: true}));
      }
    }
    if (!window.SpeechKit) return finish(true);
    window.SpeechKit.speak(button.dataset.lkSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(!['canceled', 'interrupted'].includes(error)),
    });
  }
  root.addEventListener('lk:stop', stop);
  window.addEventListener('pagehide', stop);

  const viewer = root.querySelector('[data-lk-viewer]');
  if (viewer.showModal) {
    const frame = viewer.querySelector('.lk-viewer-frame');
    root.querySelectorAll('[data-lk-expand]').forEach(link => link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      stop();
      viewer.querySelector('p').textContent = link.dataset.caption;
      frame.replaceChildren(link.querySelector('img').cloneNode());
      viewer.showModal();
    }));
    viewer.addEventListener('click', event => {
      if (event.target === viewer) viewer.close();
    });
  }

  const spots = [...root.querySelectorAll('[data-lk-spot]')];
  const sights = [...root.querySelectorAll('[data-lk-view]')];
  spots.forEach(spot => spot.addEventListener('click', () => {
    sights.forEach(sight => sight.classList.toggle('is-on', sight.dataset.lkView === spot.dataset.lkSpot));
    root.querySelector('[data-lk-scene] title').textContent = spot.dataset.lkCaption;
    root.querySelector('[data-lk-caption-text]').textContent = spot.dataset.lkCaption;
    spots.forEach(button => button.setAttribute('aria-pressed', String(button === spot)));
  }));

  const filters = root.querySelector('[data-lk-filters]');
  const chips = [...root.querySelectorAll('[data-lk-chip]')];
  const cover = filters.querySelector('[data-lk-cover]');
  function setCovered(hide) {
    cover.setAttribute('aria-pressed', String(hide));
    cover.textContent = hide ? '显示中文' : '遮住中文';
    chips.forEach(chip => { chip.querySelector('i').hidden = hide; });
  }
  cover.addEventListener('click', () => setCovered(cover.getAttribute('aria-pressed') !== 'true'));
  filters.querySelectorAll('[data-lk-filter]').forEach(button => button.addEventListener('click', () => {
    stop();
    filters.querySelectorAll('[data-lk-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    chips.forEach(chip => {
      chip.hidden = button.dataset.lkFilter !== 'all' && chip.dataset.lkChip !== button.dataset.lkFilter;
    });
    setCovered(cover.getAttribute('aria-pressed') === 'true');
  }));
  filters.hidden = false;

  root.addEventListener('click', event => {
    const button = event.target.closest('button[data-lk-say]');
    if (!button) return;
    if (button.closest('[data-lk-chip]')) {
      button.querySelector('i').hidden = false;
      if (chips.every(chip => chip.hidden || !chip.querySelector('i').hidden)) setCovered(false);
    }
    say(button);
  });

  const menu = root.querySelector('[data-lk-pairs]');
  const pairs = [...root.querySelectorAll('.lk-pair')];
  const all = menu.querySelector('button');
  const back = root.querySelector('[data-lk-return]');
  let current = pairs[0];
  function showPair(pair, expanded = false) {
    current = pair;
    if (!back.hidden && back.closest('.lk-pair') && !pair.contains(back)) pair.append(back);
    pairs.forEach(item => { item.hidden = !expanded && item !== pair; });
    menu.querySelectorAll('a').forEach(link => {
      if (!expanded && link.hash === '#' + pair.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    all.setAttribute('aria-pressed', String(expanded));
    all.textContent = expanded ? '只看一组' : '全部展开';
  }
  all.addEventListener('click', () => showPair(current, all.getAttribute('aria-pressed') !== 'true'));
  menu.hidden = false;

  // 先展开题目指向的卡片或对照，再交给浏览器的原生锚点导航。
  function reveal(hash, review = false) {
    const target = document.getElementById(hash.slice(1));
    if (!target || !root.contains(target)) return;
    const pair = target.closest('.lk-pair');
    if (pair) showPair(pair);
    const unit = pair || target.closest('.lk-card');
    if (review && unit) {
      unit.querySelector('details').open = true;
      unit.append(back);
      back.hidden = false;
    }
    if (target.closest('.lk-references')) root.querySelector('.lk-references').open = true;
  }
  root.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    stop();
    reveal(link.hash, link.hasAttribute('data-lk-review'));
  });
  window.addEventListener('hashchange', () => {
    reveal(location.hash);
    if (location.hash === '#quiz' && !back.hidden) {
      back.hidden = true;
      // 等浏览器完成锚点导航后再恢复焦点，键盘可直接继续答题。
      const heading = root.querySelector('[data-lk-question]:not([hidden]) h3');
      heading.focus({preventScroll: true});
      heading.scrollIntoView({block: 'start'});
    }
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches('.lk-pair')) target.scrollIntoView();
  });
  showPair(current);
  reveal(location.hash);
})();
