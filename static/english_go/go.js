/* 同一页切换场景和搭配，保留其他参数、当前位置和练习进度。 */
'use strict';

(() => {
  const root = document.querySelector('[data-go]');
  if (!root) return;
  let playing;
  function stop() {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  }

  function say(button) {
    const feedback = button.closest('[data-go-unit], .go-section').querySelector('[data-go-audio]');
    const playback = {button};
    stop();
    playing = playback;
    feedback.textContent = '';
    button.setAttribute('data-playing', '');

    function finish(failed = false) {
      if (playing !== playback) return;
      button.removeAttribute('data-playing');
      playing = null;
      if (failed) {
        feedback.textContent = '暂时无法点读，请检查设备是否有可用的英语语音。';
        button.dispatchEvent(new CustomEvent('go:speecherror', {bubbles: true}));
      }
    }
    if (!window.SpeechKit) return finish(true);
    window.SpeechKit.speak(button.dataset.goSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(!['canceled', 'interrupted'].includes(error)),
    });
  }
  window.addEventListener('pagehide', stop);
  root.addEventListener('go:stop', stop);
  root.addEventListener('change', stop);

  const cover = root.querySelector('[data-go-cover]');
  const prompt = root.querySelector('[data-go-prompt]');
  const originalPrompt = prompt.textContent;
  const lines = [...root.querySelectorAll('.go-scene .go-english')];
  cover.hidden = false;
  function setCover(hide) {
    cover.setAttribute('aria-pressed', String(hide));
    cover.textContent = hide ? '显示全部英文' : '遮住英文';
    prompt.textContent = hide ? '看图，先自己说一句。再点照片，听一听、对一对。' : originalPrompt;
    lines.forEach(line => { line.hidden = hide; });
  }
  cover.addEventListener('click', () => {
    stop();
    setCover(cover.getAttribute('aria-pressed') !== 'true');
  });

  const switcher = root.querySelector('[data-go-switch]');
  const demos = [...root.querySelectorAll('[data-go-demo-panel]')];
  const tabs = [...root.querySelectorAll('[data-go-tab]')];
  const panels = [...root.querySelectorAll('[data-go-panel]')];
  const back = root.querySelector('[data-go-return]');

  function syncUrl(key, value, first) {
    const url = new URL(location.href);
    if (value === first) url.searchParams.delete(key);
    else url.searchParams.set(key, value);
    if (url.href !== location.href) history.replaceState(history.state, '', url);
  }
  function showDemo(id) {
    stop();
    demos.forEach(panel => { panel.hidden = panel.dataset.goDemoPanel !== id; });
    switcher.querySelectorAll('[data-go-demo]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.goDemo === id));
    });
    syncUrl('demo', id, demos[0].dataset.goDemoPanel);
  }
  function showRoute(id, focus) {
    stop();
    tabs.forEach(tab => {
      const current = tab.dataset.goTab === id;
      tab.setAttribute('aria-selected', String(current));
      tab.tabIndex = current ? 0 : -1;
      if (current && focus) tab.focus();
    });
    panels.forEach(panel => { panel.hidden = panel.dataset.goPanel !== id; });
    syncUrl('route', id, tabs[0].dataset.goTab);
  }
  tabs.forEach((tab, index) => tab.addEventListener('keydown', event => {
    const last = tabs.length - 1;
    const next = {ArrowRight: index === last ? 0 : index + 1, ArrowLeft: index === 0 ? last : index - 1,
      Home: 0, End: last}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    showRoute(tabs[next].dataset.goTab, true);
  }));

  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (button?.hasAttribute('data-go-say')) {
      const line = button.querySelector('.go-english');
      if (line?.hidden) {
        line.hidden = false;
        if (lines.every(item => !item.hidden)) setCover(false);
      }
      say(button);
    } else if (button?.hasAttribute('data-go-demo')) showDemo(button.dataset.goDemo);
    else if (button?.hasAttribute('data-go-tab')) showRoute(button.dataset.goTab);

    const review = event.target.closest('[data-go-review]');
    if (review && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      showRoute(review.dataset.goReview, true);
      back.hidden = false;
      location.hash = 'routes';
      root.querySelector('#routes').scrollIntoView();
    }
  });
  back.addEventListener('click', () => {
    stop();
    back.hidden = true;
    root.querySelector('[data-go-question]:not([hidden]) h3')?.focus({preventScroll: true});
  });

  // 从书签或浏览器历史恢复时，不清掉锚点，也不重置练习。
  function restore() {
    const params = new URLSearchParams(location.search);
    showDemo(demos.find(panel => panel.dataset.goDemoPanel === params.get('demo'))?.dataset.goDemoPanel
        || demos[0].dataset.goDemoPanel);
    showRoute(tabs.find(tab => tab.dataset.goTab === params.get('route'))?.dataset.goTab || tabs[0].dataset.goTab);
  }
  window.addEventListener('popstate', restore);
  showDemo(demos.find(panel => panel.hasAttribute('data-go-current')).dataset.goDemoPanel);
  showRoute(panels.find(panel => panel.hasAttribute('data-go-current')).dataset.goPanel);
  switcher.hidden = false;
  root.querySelector('[data-go-tabs]').hidden = false;
})();
