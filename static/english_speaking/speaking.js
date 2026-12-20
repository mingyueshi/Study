'use strict';

(() => {
  const root = document.querySelector('[data-sp]');
  if (!root) return;
  let playing;
  function stop() {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  }

  function say(button) {
    const feedback = button.closest('[data-sp-unit], .sp-section').querySelector('[data-sp-audio]');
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
        button.dispatchEvent(new CustomEvent('sp:speecherror', {bubbles: true}));
      }
    }
    if (!window.SpeechKit) return finish(true);
    window.SpeechKit.speak(button.dataset.spSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(!['canceled', 'interrupted'].includes(error)),
    });
  }
  root.addEventListener('sp:stop', stop);
  window.addEventListener('pagehide', stop);

  const viewer = root.querySelector('[data-sp-viewer]');
  if (viewer.showModal) {
    const frame = viewer.querySelector('.sp-viewer-frame');
    root.querySelectorAll('[data-sp-expand]').forEach(link => link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      stop();
      viewer.querySelector('p').textContent = link.dataset.caption;
      const image = link.querySelector('img').cloneNode();
      image.loading = 'eager';
      frame.replaceChildren(image);
      viewer.showModal();
    }));
    viewer.addEventListener('click', event => {
      if (event.target === viewer) viewer.close();
    });
  }

  // 切换场景保留各自的作答状态。无脚本时直接显示完整例句。
  const stops = [...root.querySelectorAll('[data-sp-stop]')];
  const scenes = [...root.querySelectorAll('[data-sp-scene]')];
  function visit(index) {
    stop();
    stops.forEach((button, i) => button.setAttribute('aria-pressed', String(index === i)));
    scenes.forEach((scene, i) => { scene.hidden = index !== i; });
  }
  scenes.forEach((scene, index) => {
    const attempt = scene.querySelector('[data-sp-attempt]');
    const solution = scene.querySelector('[data-sp-solution]');
    const hint = scene.querySelector('[data-sp-hint]');
    const picks = [...scene.querySelectorAll('[data-sp-pick]')];
    stops[index].addEventListener('click', () => visit(index));
    solution.querySelector('[data-sp-actions]').hidden = false;
    attempt.hidden = false;
    solution.hidden = true;
    for (const pick of picks) {
      pick.addEventListener('click', () => {
        if (pick.dataset.spPick !== scene.dataset.spScene) {
          hint.hidden = false;
          pick.setAttribute('data-wrong', '');
          return;
        }
        attempt.hidden = true;
        solution.hidden = false;
        const sentence = solution.querySelector('[data-sp-say]');
        sentence.focus();
        say(sentence);
        stops[index].setAttribute('data-done', '');
        stops[index].querySelector('span').textContent = '✓';
        stops[index].setAttribute('aria-label', scene.getAttribute('aria-label') + '，已完成');
      });
    }
    scene.querySelector('[data-sp-again]').addEventListener('click', () => {
      stop();
      solution.hidden = hint.hidden = true;
      stops[index].removeAttribute('data-done');
      stops[index].removeAttribute('aria-label');
      stops[index].querySelector('span').textContent = index + 1;
      attempt.hidden = false;
      picks.forEach(pick => pick.removeAttribute('data-wrong'));
      scene.querySelector('[data-sp-audio]').textContent = '';
      picks[0].focus();
    });
    scene.querySelector('[data-sp-next-scene]').addEventListener('click', () => {
      const next = (index + 1) % scenes.length;
      visit(next);
      stops[next].focus();
      stops[next].scrollIntoView({block: 'nearest'});
    });
  });
  if (scenes.length) {
    root.querySelector('[data-sp-stops]').hidden = false;
    visit(0);
  }

  for (const verse of root.querySelectorAll('.sp-verse')) {
    const guess = verse.querySelector('[data-sp-guess]');
    const line = verse.querySelector('[data-sp-line]');
    const sentence = line.querySelector('[data-sp-say]');
    guess.hidden = false;
    line.hidden = true;
    line.querySelector('.sp-switch').hidden = false;
    guess.addEventListener('click', () => {
      guess.hidden = true;
      line.hidden = false;
      sentence.focus();
      say(sentence);
    });
    line.querySelector('[data-sp-recite]').addEventListener('click', () => {
      stop();
      line.hidden = true;
      guess.hidden = false;
      guess.focus();
    });
  }

  const filters = root.querySelector('[data-sp-filters]');
  const chips = [...root.querySelectorAll('[data-sp-chip]')];
  const cover = filters.querySelector('[data-sp-cover]');
  function setCovered(hide) {
    cover.setAttribute('aria-pressed', String(hide));
    cover.textContent = hide ? '显示中文' : '遮住中文';
    chips.forEach(chip => { chip.querySelector('i').hidden = hide; });
  }
  cover.addEventListener('click', () => setCovered(cover.getAttribute('aria-pressed') !== 'true'));
  filters.querySelectorAll('[data-sp-filter]').forEach(button => button.addEventListener('click', () => {
    stop();
    filters.querySelectorAll('[data-sp-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    chips.forEach(chip => {
      chip.hidden = button.dataset.spFilter !== 'all' && chip.dataset.spChip !== button.dataset.spFilter;
    });
    setCovered(cover.getAttribute('aria-pressed') === 'true');
  }));
  filters.hidden = false;

  root.addEventListener('click', event => {
    const button = event.target.closest('button[data-sp-say]');
    if (!button) return;
    if (button.closest('[data-sp-chip]')) {
      button.querySelector('i').hidden = false;
      if (chips.every(chip => chip.hidden || !chip.querySelector('i').hidden)) setCovered(false);
    }
    say(button);
  });

  const menu = root.querySelector('[data-sp-pairs]');
  const pairs = [...root.querySelectorAll('.sp-pair')];
  const all = menu.querySelector('button');
  const back = root.querySelector('[data-sp-return]');
  let current = pairs[0];
  function showPair(pair, expanded = false) {
    current = pair;
    if (!back.hidden && back.closest('.sp-pair') && !pair.contains(back)) pair.append(back);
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
    const scene = target.closest('[data-sp-scene]');
    if (scene) visit(scenes.indexOf(scene));
    const pair = target.closest('.sp-pair');
    if (pair) showPair(pair);
    const unit = pair || target.closest('.sp-card');
    if (review && unit) {
      unit.querySelector('details').open = true;
      unit.append(back);
      back.hidden = false;
    }
    if (target.closest('.sp-references')) root.querySelector('.sp-references').open = true;
  }
  root.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    stop();
    reveal(link.hash, link.hasAttribute('data-sp-review'));
  });
  window.addEventListener('hashchange', () => {
    reveal(location.hash);
    if (location.hash === '#quiz' && !back.hidden) {
      back.hidden = true;
      // 等浏览器完成锚点导航后再恢复焦点，键盘可直接继续答题。
      const heading = root.querySelector('[data-sp-question]:not([hidden]) h3');
      if (!heading) return;
      heading.focus({preventScroll: true});
      heading.scrollIntoView({block: 'start'});
    }
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches('.sp-pair')) target.scrollIntoView();
  });
  showPair(current);
  reveal(location.hash);

  // 阅读字号和窄屏目录可能在浏览器定位锚点后才改变版面。仅在首次操作前校准。
  const initial = document.getElementById(location.hash.slice(1));
  if (initial && root.contains(initial) && window.ResizeObserver &&
      performance.getEntriesByType('navigation')[0]?.type === 'navigate') {
    const listener = new AbortController();
    const observer = new ResizeObserver(() => {
      initial.scrollIntoView({block: 'start', behavior: 'instant'});
    });
    const release = () => {
      observer.disconnect();
      listener.abort();
    };
    observer.observe(root.querySelector('.sp-reading'));
    for (const event of ['pointerdown', 'wheel', 'keydown', 'hashchange', 'pagehide']) {
      window.addEventListener(event, release, {passive: true, signal: listener.signal});
    }
  }
})();
