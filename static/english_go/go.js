/* go 出门指南：点读例句，切换说法和页签，并把选择写进地址，刷新后仍停在原处。 */
'use strict';

(() => {
  const root = document.querySelector('[data-go]');
  if (!root) return;
  const params = new URLSearchParams(location.search);

  let playing;
  function say(button) {
    const feedback = button.closest('.go-section').querySelector('[data-go-audio]');
    const unavailable = '暂时无法点读，请检查设备是否有可用的英语语音。';
    if (playing) playing.button.removeAttribute('data-playing');
    const playback = {button};
    playing = playback;
    feedback.textContent = '';
    button.setAttribute('data-playing', '');

    function finish(message = '') {
      if (playing !== playback) return;
      button.removeAttribute('data-playing');
      feedback.textContent = message;
      playing = null;
    }
    if (!window.SpeechKit) {
      finish(unavailable);
      return;
    }
    window.SpeechKit.speak(button.dataset.goSay, {
      lang: 'en-US', rate: .85,
      onend: () => finish(),
      onerror: ({error}) => finish(['canceled', 'interrupted'].includes(error) ? '' : unavailable),
    });
  }

  function syncUrl(key, value, first) {
    if (value === first) params.delete(key);
    else params.set(key, value);
    history.replaceState(null, '', params.toString() ? `?${params}` : location.pathname);
  }

  const switcher = root.querySelector('[data-go-switch]');
  const demos = [...root.querySelectorAll('[data-go-demo-panel]')];
  function showDemo(id) {
    demos.forEach((panel) => { panel.hidden = panel.dataset.goDemoPanel !== id; });
    switcher.querySelectorAll('[data-go-demo]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.goDemo === id));
    });
    syncUrl('demo', id, demos[0].dataset.goDemoPanel);
  }

  const tabs = [...root.querySelectorAll('[data-go-tab]')];
  const panels = [...root.querySelectorAll('[data-go-panel]')];
  function showRoute(id, focus) {
    tabs.forEach((tab) => {
      const current = tab.dataset.goTab === id;
      tab.setAttribute('aria-selected', String(current));
      tab.tabIndex = current ? 0 : -1;
      if (current && focus) tab.focus();
    });
    panels.forEach((panel) => { panel.hidden = panel.dataset.goPanel !== id; });
    syncUrl('route', id, tabs[0].dataset.goTab);
  }
  tabs.forEach((tab, index) => tab.addEventListener('keydown', (event) => {
    const last = tabs.length - 1;
    const next = {ArrowRight: index === last ? 0 : index + 1, ArrowLeft: index === 0 ? last : index - 1,
      Home: 0, End: last}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    showRoute(tabs[next].dataset.goTab, true);
  }));

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-go-say')) say(button);
    else if (button.hasAttribute('data-go-demo')) showDemo(button.dataset.goDemo);
    else if (button.hasAttribute('data-go-tab')) showRoute(button.dataset.goTab);
  });

  window.addEventListener('pagehide', () => {
    if (!playing) return;
    playing.button.removeAttribute('data-playing');
    playing = null;
    window.speechSynthesis?.cancel();
  });

  /* 服务端已按地址标好当前项；有脚本时才收起其余项并显示切换按钮。 */
  const currentDemo = demos.find((panel) => panel.hasAttribute('data-go-current')) || demos[0];
  const currentRoute = panels.find((panel) => panel.hasAttribute('data-go-current')) || panels[0];
  showDemo(currentDemo.dataset.goDemoPanel);
  showRoute(currentRoute.dataset.goPanel);
  switcher.hidden = false;
  root.querySelector('[data-go-tabs]').hidden = false;
})();
