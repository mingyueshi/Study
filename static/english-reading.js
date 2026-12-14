/* 只在英语教材、场景词卡里连接原播放器。侧栏收起时仍使用同一条队列。 */
(() => {
  'use strict';
  const bar = document.getElementById('english-reading-bar');
  const play = document.getElementById('tts-unit-play') || document.getElementById('words-play-btn');
  if (!bar || !play || !window.TTS?.readingItems) return;
  const root = document.getElementById('english-dialogues') || document.getElementById('english-cards') || document.getElementById('words-cards');
  if (!root) return;
  const stop = document.getElementById('tts-sequence-stop');
  const player = document.getElementById('tts-sequence-player');
  const toggle = bar.querySelector('[data-play]');
  const halt = bar.querySelector('[data-stop]');
  const label = bar.querySelector('[data-position]');
  const open = bar.querySelector('[data-family-open]');
  const buttons = [...bar.querySelectorAll('[data-skip]')];
  const noun = root.id === 'english-dialogues' ? '句' : '个';
  const resume = document.createElement('button');
  resume.type = 'button';
  bar.insertBefore(resume, open);

  // 仅保存当前位置的稳定词卡或篇目标识，不保存搜索词和学习结果。
  const key = ['english_reading_place_v1', bar.dataset.owner, location.pathname, bar.dataset.readingUnit, root.id].join(':');
  function itemKey(item) {
    const section = item.closest('.dialogue-card');
    if (!section) return item.dataset.wordId || item.dataset.readingTargetId;
    return section.id + ':' + [...section.querySelectorAll('[data-say-seq]')].indexOf(item);
  }
  let bookmark;
  try { bookmark = localStorage.getItem(key); } catch { /* 当前页仍可使用 */ }
  function remember(item) {
    const value = itemKey(item);
    if (!value || value === bookmark) return;
    bookmark = value;
    try { localStorage.setItem(key, value); } catch { /* 只记在当前页 */ }
  }

  function position() {
    const items = window.TTS.readingItems();
    const current = items.find(item => item.matches('.tts-playing, .reading-selected'));
    const linked = items.find(item => item.matches('.learned-flash, :target') || item.closest('.dialogue-card:target'));
    return {items, current, index: Math.max(0, items.indexOf(current || linked))};
  }

  function render() {
    const {items, current, index} = position();
    const playing = play.classList.contains('tts-active');
    if (current) remember(current);
    const saved = !current && bookmark ? items.findIndex(el => itemKey(el) === bookmark) : -1;
    const wasHidden = resume.hidden;
    resume.hidden = saved <= 0 || play.disabled;
    if (!resume.hidden) resume.textContent = '接上次 · 第 ' + (saved + 1) + ' ' + noun;
    label.textContent = current ? (index + 1) + ' / ' + items.length : '共 ' + items.length + ' ' + noun;
    for (const button of buttons) {
      const target = index + Number(button.dataset.skip);
      button.disabled = play.disabled || !items[target];
    }
    buttons[1].textContent = current ? '重听' : '听一听';
    toggle.disabled = play.disabled;
    toggle.textContent = playing ? (player.dataset.state === 'paused' ? '继续' : '暂停') : current ? '接着读' : '连读';
    halt.disabled = stop.disabled;
    open.disabled = !items.length;
    bar.hidden = false;
    if (wasHidden !== resume.hidden) measure();
  }

  function jump(step) {
    const {items, index} = position();
    const item = items[index + step];
    if (play.disabled || !item) return;
    if (play.classList.contains('tts-active') && player.dataset.state !== 'paused') {
      window.TTS.readFrom(item);
    } else {
      const speaker = item.matches('[data-say]') ? item : item.querySelector('.wtop [data-say]');
      speaker?.click();
      item.scrollIntoView({block: 'center', behavior: 'instant'});
    }
  }
  for (const button of buttons) button.addEventListener('click', () => jump(Number(button.dataset.skip)));
  toggle.addEventListener('click', () => play.click());
  halt.addEventListener('click', () => stop.click());
  resume.addEventListener('click', () => {
    const item = window.TTS.readingItems().find(el => itemKey(el) === bookmark);
    if (!item || play.disabled) return;
    window.TTS.readFrom(item);
    buttons[1].focus({preventScroll: true});
  });
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.isComposing || event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.shiftKey ||
        event.target.closest('input, select, textarea, summary, a, [contenteditable], [role=slider], .site-masthead') ||
        document.querySelector('dialog[open], #reading-settings[open]')) return;
    const button = event.target.closest('button');
    if (event.key === ' ' && !button) {
      event.preventDefault();
      play.click();
    } else if (['ArrowLeft','ArrowRight'].includes(event.key) && (!button || bar.contains(button) || button.closest('[data-say-seq]'))) {
      event.preventDefault();
      jump(event.key === 'ArrowLeft' ? -1 : 1);
    }
  });
  // 原页的筛选、单词重绘、选中和语音播放都会改变以下节点。
  const observer = new MutationObserver(render);
  observer.observe(root, {subtree: true, childList: true, attributeFilter: ['class', 'hidden']});
  observer.observe(player, {subtree: true, childList: true, attributeFilter: ['data-state', 'disabled']});
  render();
  // 大字、侧栏折叠或恢复书签时工具条会换行，为词卡深链接留出实际高度。
  function measure() {
    const height = getComputedStyle(bar).position === 'sticky' ? bar.offsetHeight : 0;
    // 场景学段栏和词卡是同级元素，跳转时共同避开吸顶工具条。
    root.parentElement.style.setProperty('--ef-offset', (height + 20) + 'px');
  }
  measure();
  if (window.ResizeObserver) new ResizeObserver(measure).observe(bar);
})();
