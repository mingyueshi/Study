/* 否定句专题。实景问答、缩写和课文分角色练习共享点读和照片查看。 */
'use strict';

(() => {
  const root = document.querySelector('[data-neg]');
  if (!root) return;
  let playing;
  function stop() {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  }

  function say(button) {
    const feedback = button.closest('[data-neg-unit], .neg-section').querySelector('[data-neg-audio]');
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
        button.dispatchEvent(new CustomEvent('neg:speecherror', {bubbles: true}));
      }
    }
    if (!window.SpeechKit) return finish(true);
    window.SpeechKit.speak(button.dataset.negSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(!['canceled', 'interrupted'].includes(error)),
    });
  }
  root.addEventListener('neg:stop', stop);
  window.addEventListener('pagehide', stop);

  const viewer = root.querySelector('[data-neg-viewer]');
  if (viewer.showModal) {
    const frame = viewer.querySelector('.neg-viewer-frame');
    root.querySelectorAll('[data-neg-expand]').forEach(link => link.addEventListener('click', event => {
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

  const spots = [...root.querySelectorAll('[data-neg-spot]')];
  const states = [...root.querySelectorAll('[data-neg-view]')];
  const drawing = root.querySelector('.neg-drawing');
  for (const spot of spots) {
    const keepVisible = () => requestAnimationFrame(() => {
      if (!spot.matches(':focus-visible')) return;
      const box = spot.getBoundingClientRect();
      if (box.top < drawing.getBoundingClientRect().bottom || box.bottom > innerHeight) {
        spot.scrollIntoView({block: 'nearest', behavior: 'instant'});
      }
    });
    spot.addEventListener('focus', keepVisible);
    spot.addEventListener('click', () => {
      states.forEach(state => state.classList.toggle('is-on', state.dataset.negView === spot.dataset.negSpot));
      root.querySelector('[data-neg-scene] title').textContent = spot.dataset.negCaption;
      root.querySelector('[data-neg-caption-text]').textContent = spot.dataset.negCaption;
      spots.forEach(button => button.setAttribute('aria-pressed', String(button === spot)));
      keepVisible();
    });
  }

  // 两道问答各自保留选择，错一次后给语境线索，选对再读完整答句。
  for (const cup of root.querySelectorAll('[data-neg-cup]')) {
    const task = cup.querySelector('.neg-complete');
    const solution = cup.querySelector('.neg-solution');
    const hint = cup.querySelector('[data-neg-cup-hint]');
    const result = cup.querySelector('[data-neg-cup-result]');
    const reason = solution.querySelector('p');
    const success = document.createElement('b');
    success.textContent = '答对了！';
    reason.prepend(success);
    const retry = cup.querySelector('[data-neg-again]');
    const options = [...task.querySelectorAll('[data-neg-pick]')];
    task.hidden = retry.hidden = false;
    solution.hidden = true;
    function reset() {
      stop();
      task.hidden = false;
      solution.hidden = hint.hidden = true;
      result.textContent = '';
      options.forEach(option => option.removeAttribute('aria-disabled'));
      options[0].focus();
    }
    retry.addEventListener('click', reset);
    for (const option of options) {
      option.addEventListener('click', () => {
        if (option.hasAttribute('aria-disabled')) return;
        stop();
        if (option.dataset.negPick === cup.dataset.negCup) {
          task.hidden = true;
          solution.hidden = false;
          result.textContent = reason.textContent;
          solution.querySelector('button').focus();
        } else {
          option.setAttribute('aria-disabled', 'true');
          hint.hidden = false;
          result.textContent = hint.textContent;
          hint.scrollIntoView({block: 'nearest'});
        }
      });
    }
  }

  const full = [...root.querySelectorAll('[data-neg-full]')];
  const hideFull = root.querySelector('[data-neg-hide-full]');
  function coverForms(hide) {
    hideFull.setAttribute('aria-pressed', String(hide));
    hideFull.textContent = hide ? '显示完整写法' : '遮住完整写法';
    for (const button of full) {
      button.textContent = hide ? '点我核对' : button.dataset.negSay;
      button.lang = hide ? 'zh' : 'en';
    }
  }
  hideFull.addEventListener('click', () => {
    stop();
    coverForms(hideFull.getAttribute('aria-pressed') !== 'true');
  });
  for (const button of full) {
    button.addEventListener('click', () => {
      button.textContent = button.dataset.negSay;
      button.lang = 'en';
      if (full.every(item => item.lang === 'en')) coverForms(false);
    });
  }
  root.querySelector('[data-neg-form-tools]').hidden = false;

  const roles = root.querySelector('[data-neg-roles]');
  const lines = [...root.querySelectorAll('[data-neg-line]')];
  function showLine(line, covered) {
    line.querySelector('.neg-sentence').hidden = covered;
    line.querySelector('[data-neg-guess]').hidden = !covered;
    line.querySelector('details').open = false;
    line.querySelector('details').hidden = covered;
    line.querySelector('[data-neg-audio]').textContent = '';
  }
  for (const choice of roles.querySelectorAll('button')) {
    choice.addEventListener('click', () => {
      stop();
      roles.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === choice)));
      lines.forEach(line => showLine(line, line.dataset.negLine === choice.dataset.negRole));
    });
  }
  for (const line of lines) {
    line.querySelector('[data-neg-guess]').addEventListener('click', () => {
      showLine(line, false);
      const sentence = line.querySelector('.neg-sentence');
      sentence.focus();
      say(sentence);
    });
  }
  roles.hidden = false;

  const filters = root.querySelector('[data-neg-filters]');
  const chips = [...root.querySelectorAll('[data-neg-chip]')];
  const cover = filters.querySelector('[data-neg-cover]');
  function setCovered(hide) {
    cover.setAttribute('aria-pressed', String(hide));
    cover.textContent = hide ? '显示中文' : '遮住中文';
    chips.forEach(chip => { chip.querySelector('i').hidden = hide; });
  }
  cover.addEventListener('click', () => setCovered(cover.getAttribute('aria-pressed') !== 'true'));
  filters.querySelectorAll('[data-neg-filter]').forEach(button => button.addEventListener('click', () => {
    stop();
    filters.querySelectorAll('[data-neg-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    chips.forEach(chip => {
      chip.hidden = button.dataset.negFilter !== 'all' && chip.dataset.negChip !== button.dataset.negFilter;
    });
    setCovered(cover.getAttribute('aria-pressed') === 'true');
  }));
  filters.hidden = false;

  root.addEventListener('click', event => {
    const button = event.target.closest('button[data-neg-say]');
    if (!button) return;
    if (button.closest('[data-neg-chip]')) {
      button.querySelector('i').hidden = false;
      if (chips.every(chip => chip.hidden || !chip.querySelector('i').hidden)) setCovered(false);
    }
    say(button);
  });

  const menu = root.querySelector('[data-neg-pairs]');
  const pairs = [...root.querySelectorAll('.neg-pair')];
  const all = menu.querySelector('button');
  const back = root.querySelector('[data-neg-return]');
  let current = pairs[0];
  function showPair(pair, expanded = false) {
    current = pair;
    if (!back.hidden && back.closest('.neg-pair') && !pair.contains(back)) pair.append(back);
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
    const pair = target.closest('.neg-pair');
    if (pair) showPair(pair);
    const unit = pair || target.closest('.neg-card');
    if (review && unit) {
      unit.querySelector('details').open = true;
      unit.append(back);
      back.hidden = false;
    }
    if (target.closest('.neg-references')) root.querySelector('.neg-references').open = true;
  }
  root.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    stop();
    reveal(link.hash, link.hasAttribute('data-neg-review'));
  });
  window.addEventListener('hashchange', () => {
    reveal(location.hash);
    if (location.hash === '#quiz' && !back.hidden) {
      back.hidden = true;
      // 等浏览器完成锚点导航后再恢复焦点，键盘可直接继续答题。
      const heading = root.querySelector('[data-neg-question]:not([hidden]) h3');
      heading.focus({preventScroll: true});
      heading.scrollIntoView({block: 'start'});
    }
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches('.neg-pair')) target.scrollIntoView();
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
    observer.observe(root.querySelector('.neg-reading'));
    for (const event of ['pointerdown', 'wheel', 'keydown', 'hashchange', 'pagehide']) {
      window.addEventListener(event, release, {passive: true, signal: listener.signal});
    }
  }
})();
