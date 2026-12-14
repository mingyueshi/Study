/* 场景单词前端：legacy words-app 体验移植。服务端下发的 state 为唯一数据源，
   场景切换/搜索在本地完成；「标记掌握」走 API（游客挂会话、登录挂账号）。 */
'use strict';

(() => {
  const stateEl = document.getElementById('words-state');
  if (!stateEl) return;
  const state = JSON.parse(stateEl.textContent);
  let curUnit = state.scenarios[0] ? state.scenarios[0].id : null;
  let curWord = null;
  let query = '';

  const $ = (id) => document.getElementById(id);
  const chipsEl = $('words-chips'), cardsEl = $('words-cards'),
        searchEl = $('words-search'), playBtn = $('words-play-btn'), feedbackEl = $('words-feedback'), scopeEl = $('words-player-scope');

  const stages = $('words-stages'), practice = $('words-practice');
  const stageLabels = {primary: '小学', junior: '初中', senior: '高中', all: '全部'};
  const stageOf = word => word.stage || 'primary';
  const sceneWords = state.words.concat(state.extensions || []);
  const allWords = sceneWords.concat(state.textbook_words || []);
  const params = new URLSearchParams(location.search);
  let stage = Object.hasOwn(stageLabels, params.get('stage')) ? params.get('stage') : 'primary';
  const WORDS_BY_ID = new Map(allWords.map((word) => [word.id, word]));
  const units = new Map(state.scenarios.map((unit) => [unit.id, unit]));
  const wordsInUnit = new Map(state.scenarios.map(unit => [unit.id, []]));
  for (const word of sceneWords) wordsInUnit.get(word.scenario)?.push(word);
  const unitButtons = new Map(), wordButtons = new Map();
  for (const button of chipsEl.querySelectorAll('.chip')) {
    if (button.dataset.unit) unitButtons.set(button.dataset.unit, button);
    else wordButtons.set(button.dataset.shortcut, button);
  }
  const topicOf = (button) => button?.closest('details').dataset.topic || '';
  let activeButton = null;
  const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (ch) => (
    {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));

  const csrf = () => decodeURIComponent((document.cookie.match(/(?:^|;\s*)primary_csrftoken=([^;]*)/) || [])[1] || '');

  function showFeedback(message, failed = false) {
    feedbackEl.textContent = message;
    feedbackEl.classList.toggle('error', failed);
  }

  function atStage(word) {
    return stage === 'all' || stageOf(word) === stage;
  }

  function updateDirectory() {
    for (const [id, button] of unitButtons) {
      const count = button.querySelector('.chip-num');
      const unit = units.get(id);
      const primary = stage === 'primary';
      const size = wordsInUnit.get(id).filter(atStage).length;
      count.textContent = primary ? `${unit.learned}/${unit.total}` : `${size} 词`;
      count.classList.toggle('full', primary && unit.total > 0 && unit.learned === unit.total);
      count.setAttribute('aria-label', primary ? `小学已掌握 ${unit.learned}，共 ${unit.total} 词` : `${stageLabels[stage]} ${size} 词`);
    }
  }

  async function markWord(wordId, learned) {
    showFeedback('正在保存掌握状态……');
    const selected = WORDS_BY_ID.get(wordId);
    let response, data;
    try {
      response = await fetch('/words/api/learn/', {
        method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf()},
        body: JSON.stringify({schema_version: 3, chinese_version_id: selected.chinese_version_id, presentation_revision: selected.presentation_revision, target_id: selected.target_id, revision: selected.revision, learned}),
      });
      data = await response.json().catch(() => ({}));
    } catch (error) {
      showFeedback('连接中断，尚未确认是否保存。请刷新页面核对后再试。', true);
      return;
    }
    if (!response.ok || typeof data?.learned !== 'boolean' || data?.target_id !== selected.target_id || !Number.isInteger(data?.revision)) {
      showFeedback(response.status === 403
        ? '登录状态或安全校验已变化，请刷新页面后重新标记。'
        : data?.error || '保存未成功，请刷新页面核对后再试。', true);
      return;
    }
    const word = WORDS_BY_ID.get(wordId);
    if (window.rewardToast && data.rewards) window.rewardToast(data.rewards);
    for (const item of state.words) {
      if (item.target_id === data.target_id) { item.learned = data.learned; item.revision = data.revision; }
    }
    for (const scenario of state.scenarios) {
      scenario.learned = wordsInUnit.get(scenario.id).filter(w => w.learned).length;
    }
    updateDirectory();
    // 在朗读或点读时保留原节点，避免中断、丢失焦点或抢读提示音。
    if (document.getElementById('english-family')?.open || cardsEl.classList.contains('tts-focus-mode') || cardsEl.classList.contains('has-reading-selection')) {
      for (const button of cardsEl.querySelectorAll('[data-learn]')) {
        const entry = WORDS_BY_ID.get(button.dataset.learn);
        if (entry.target_id !== data.target_id) continue;
        button.closest('.wcard').classList.toggle('learned', data.learned);
        button.classList.toggle('on', data.learned);
        button.setAttribute('aria-pressed', String(data.learned));
        button.setAttribute('aria-label', entry.en + (data.learned ? '：取消掌握' : '：标记掌握'));
        button.lastChild.textContent = data.learned ? ' 已掌握' : ' 标记掌握';
      }
      const count = cardsEl.querySelector('.unit-progress strong');
      if (count) count.textContent = units.get(curUnit).learned;
    } else {
      render();
      if (data.learned && window.TTS) window.TTS.speak('Great!', { rate: 0.9 });
    }
    showFeedback(`${word?.en || '单词'}：${data.learned ? '已标记掌握' : '已取消掌握'}。`);
  }

  function picHTML(word) {
    if (word.emoji) return `<span class="pic-emoji">${escapeHtml(word.emoji)}</span>`;
    return `<span class="pic-fallback">${escapeHtml(word.en.slice(0, 2))}</span>`;
  }

  function phrasesHTML(word) {
    if (!word.phrases?.length) return '';
    const head = word.en.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const pattern = new RegExp('\\b(' + head + '(?:es|s)?)\\b', 'i');
    const pairs = word.phrases.map(([en, zh]) => {
      const line = en.split(pattern).map((s, i) => i === 1 ? `<mark>${escapeHtml(s)}</mark>` : escapeHtml(s)).join('');
      return `<button class="phrase" type="button" data-say="${escapeHtml(en)}" title="点读搭配"><b lang="en">${line}</b><i>${escapeHtml(zh)}</i></button>`;
    });
    return `<div class="wsec scene-phrases"><span class="seclabel">常用搭配</span><div class="word-pairs">${pairs.join('')}</div></div>`;
  }

  function cardHTML(word, showUnitTag) {
    const unit = units.get(word.scenario) || {};
    const parts = (word.segments || []).map((part) =>
      `<button class="part" type="button" data-say="${escapeHtml(part.say || part.t)}" aria-label="跟读 ${escapeHtml(part.t)}"><b>${escapeHtml(part.t)}</b><i>${escapeHtml(part.d)}</i></button>`).join('<span class="plus">＋</span>');
    const related = (word.related || []).map((r) =>
      `<button class="rel" type="button" data-say="${escapeHtml(r.en)}" aria-label="朗读 ${escapeHtml(r.en)}">` +
      `<b>${escapeHtml(r.en)}</b>${r.ipa ? `<i class="rel-ipa">${escapeHtml(r.ipa)}</i>` : ''}` +
      `${r.zh ? `<i class="rel-zh">${escapeHtml(r.zh)}</i>` : ''}</button>`).join('');
    const tag = word.textbook_url ? '教材词卡' : [showUnitTag && unit.zh, stage === 'all' && stageLabels[stageOf(word)]].filter(Boolean).join(' · ');
    const unitTag = tag && (showUnitTag || stage === 'all') ? `<span class="unit-tag">${escapeHtml(tag)}</span>` : '';
    return `<article class="wcard${word.learned ? ' learned' : ''}" data-word="${escapeHtml(word.id)}" data-reading-target-id="${escapeHtml(word.target_id || word.id)}" data-say-seq="${escapeHtml(word.en)}" style="--c:${escapeHtml(unit.color || '#4d96ff')}">${unitTag}` +
      `<div class="wtop"><button class="pic" type="button" data-say="${escapeHtml(word.en)}" aria-label="朗读 ${escapeHtml(word.en)}">${picHTML(word)}</button>` +
      `<div class="winfo"><div class="wline"><h2 class="word"><button class="word-select" type="button" data-reading-select aria-pressed="false" aria-label="选中单词 ${escapeHtml(word.en)}">${escapeHtml(word.en)}</button></h2><button class="say" type="button" data-say="${escapeHtml(word.en)}" aria-label="朗读 ${escapeHtml(word.en)}">🔊</button></div>` +
      `<div class="wmeta"><span class="ipa">${escapeHtml(word.ipa)}</span><span class="zh">${escapeHtml(word.zh || word.source_status || '')}</span></div></div></div>` +
      phrasesHTML(word) +
      (word.chinese_example ? `<p class="memo">例：${escapeHtml(word.chinese_example)}</p>` : '') +
      (parts ? `<div class="wsec"><span class="seclabel">记</span><span class="parts">${parts}</span></div>` : '') +
      (word.memo ? `<p class="memo">💡 ${escapeHtml(word.memo)}</p>` : '') +
      (related ? `<div class="wsec"><span class="seclabel">联</span><span class="rels">${related}</span></div>` : '') +
      (word.stage ? '' : '<div class="wcard-footer">' + (word.textbook_url
        ? `<a class="learn-btn" href="${escapeHtml(word.textbook_url)}">查看教材词卡 →</a>`
        : `<button class="learn-btn${word.learned ? ' on' : ''}" type="button" data-learn="${escapeHtml(word.id)}" aria-pressed="${word.learned}" aria-label="${escapeHtml(word.en)}：${word.learned ? '取消掌握' : '标记掌握'}"><span aria-hidden="true">✓</span> ${word.learned ? '已掌握' : '标记掌握'}</button>`) + '</div>') + '</article>';
  }

  function matchSearch(word) {
    if (!query) return true;
    const unit = units.get(word.scenario) || {};
    return word.en.toLowerCase().includes(query) || (word.zh || '').includes(query) ||
           word.phrases?.some(([en, zh]) => en.toLowerCase().includes(query) || zh.includes(query)) ||
           (unit.zh || '').includes(query) || (unit.name || '').toLowerCase().includes(query) ||
           topicOf(unitButtons.get(unit.id) || wordButtons.get(word.id)).includes(query);
  }

  function render() {
    const searching = Boolean(query);
    const unit = units.get(curUnit);
    const selected = WORDS_BY_ID.get(curWord);
    const candidates = searching ? allWords.filter(matchSearch)
      : selected ? [selected] : wordsInUnit.get(curUnit) || [];
    const visible = selected && !searching ? candidates : candidates.filter(atStage);
    if (stages) {
      stages.hidden = !searching && !!selected;
      for (const button of stages.querySelectorAll('[data-stage]')) {
        const key = button.dataset.stage;
        const count = key === 'all' ? candidates.length : candidates.filter(w => stageOf(w) === key).length;
        button.querySelector('span').textContent = count;
        button.setAttribute('aria-pressed', String(key === stage));
        button.disabled = !count && !searching;
      }
    }
    if (practice) practice.disabled = !visible.some(word => word.phrases?.length);
    // 重画词卡前使旧队列与回调失效，场景和搜索都从新范围开始。
    window.TTS?.resetSequence?.(visible.length ? '准备好了，点击开始连读。' : '暂时没有可连读的单词，试着换个搜索词。');

    activeButton?.removeAttribute('aria-current');
    activeButton = searching ? null : selected ? wordButtons.get(curWord) : unitButtons.get(curUnit);
    activeButton?.setAttribute('aria-current', 'true');

    let scope;
    if (searching) {
      const hits = visible.length;
      scope = `搜索结果 · ${hits} 词`;
      cardsEl.innerHTML = hits
        ? `<p class="search-head">找到 ${hits} 个单词</p><div class="wgrid">${visible.map((w) => cardHTML(w, true)).join('')}</div>`
        : candidates.length ? '<div class="empty">这个学段没有匹配的词，选「全部」看看其他学段。</div>'
          : '<div class="empty">🐤 没找到，换个词试试？</div>';
    } else if (selected) {
      const label = activeButton.querySelector('.chip-name').textContent;
      scope = selected.en;
      cardsEl.innerHTML = `<div class="unit-head"><h1><span class="unit-cn">${escapeHtml(topicOf(activeButton))} <span aria-hidden="true">›</span></span> ${escapeHtml(label)}</h1></div>` +
        `<div class="wgrid">${cardHTML(selected, true)}</div>`;
    } else if (unit) {
      scope = `${unit.emoji || ''} ${unit.zh} · ${visible.length} 词`.trim();
      const progress = stage === 'primary' || stage === 'all'
        ? `小学已掌握 <strong>${unit.learned}</strong> / ${unit.total} 词`
        : `${stageLabels[stage]}拓展 · ${visible.length} 词`;
      cardsEl.innerHTML = `<div class="unit-head"><span class="unit-emoji" aria-hidden="true">${escapeHtml(unit.emoji)}</span>` +
        `<h1>${escapeHtml(unit.name)} <span class="unit-cn">${escapeHtml(unit.zh)}</span></h1><p class="unit-progress">${progress}</p></div>` +
        `<div class="wgrid">${visible.map((w) => cardHTML(w, false)).join('')}</div>`;
    } else {
      scope = '场景正在准备中';
      cardsEl.innerHTML = '<div class="empty">场景正在准备中。</div>';
    }
    playBtn.disabled = !visible.length || !('speechSynthesis' in window);
    if (scopeEl) scopeEl.textContent = scope;
  }

  stages?.addEventListener('click', event => {
    const button = event.target.closest('[data-stage]');
    if (!button || stage === button.dataset.stage) return;
    stage = button.dataset.stage;
    updateDirectory();
    showFeedback('');
    render();
  });

  cardsEl.addEventListener('click', (event) => {
    const learnButton = event.target.closest('[data-learn]');
    if (!learnButton) return;
    event.preventDefault();
    learnButton.disabled = true;
    markWord(learnButton.dataset.learn, !WORDS_BY_ID.get(learnButton.dataset.learn).learned)
      .finally(() => { learnButton.disabled = false; });
  });

  chipsEl.addEventListener('click', (event) => {
    const chip = event.target.closest('[data-unit], [data-shortcut]');
    if (!chip) return;
    event.preventDefault();
    curWord = chip.dataset.shortcut || null;
    curUnit = chip.dataset.unit || WORDS_BY_ID.get(curWord)?.scenario || null;
    if (!curWord && !wordsInUnit.get(curUnit).some(atStage)) {
      stage = 'primary';
      updateDirectory();
    }
    query = '';
    searchEl.value = '';
    showFeedback('');
    render();
    if (window.innerWidth < 760) {
      $('reading-sidebar-collapse').click();
      cardsEl.focus({preventScroll: true});
      // 先让工具条根据新的可用宽度和书签位置完成换行。
      requestAnimationFrame(() => requestAnimationFrame(revealStart));
    } else {
      revealStart();
    }
  });

  function revealStart() {
    const top = stages && !stages.hidden ? stages : cardsEl;
    if (window.innerWidth < 760 || top.getBoundingClientRect?.().top < ($('english-reading-bar')?.offsetHeight || 0) + 8) {
      top.scrollIntoView({block: 'start'});
    }
  }

  searchEl.addEventListener('input', () => {
    query = searchEl.value.trim().toLowerCase();
    showFeedback('');
    render();
    if (window.innerWidth >= 760) revealStart();
  });

  /* 学习足迹按词条定位，词以类聚等旧链接仍可用英文拼写定位。 */
  const target = params.get('target'), word = params.get('word');
  const hit = target
    ? state.words.find((w) => w.target_id === target)
    : word && allWords.find((w) => w.en.toLowerCase() === word.toLowerCase());
  if (hit) stage = stageOf(hit);
  if (hit?.textbook_url) curWord = hit.id;
  else if (hit) curUnit = hit.scenario;
  updateDirectory();
  render();
  if (activeButton) activeButton.closest('details').open = true;
  if (hit) {
    requestAnimationFrame(() => {
      const card = cardsEl.querySelector(`[data-word="${hit.id}"]`);
      if (card) {
        card.classList.add('learned-flash');
        card.scrollIntoView({ block: 'center' });
      }
    });
  } else if (target) {
    showFeedback('这张词卡找不到了，可以在这里搜单词。', true);
  }
})();
