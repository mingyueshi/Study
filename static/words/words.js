/* 场景单词前端：legacy words-app 体验移植。服务端下发的 state 为唯一数据源，
   场景切换/搜索在本地完成；「标记掌握」走 API（游客挂会话、登录挂账号）。 */
'use strict';

(() => {
  const stateEl = document.getElementById('words-state');
  if (!stateEl) return;
  const state = JSON.parse(stateEl.textContent);
  let curUnit = state.scenarios[0] ? state.scenarios[0].id : null;
  let curWord = null;
  let curGroup = null;
  let curBlock = null;
  // 教材词卡不在场景里，单独成页；记下从哪个分块来，页头才有出处。
  let selectedFrom = {topic: '', label: '教材词卡'};
  let query = '';

  const $ = (id) => document.getElementById(id);
  const chipsEl = $('words-chips'), cardsEl = $('words-cards'),
        searchEl = $('words-search'), playBtn = $('words-play-btn'), feedbackEl = $('words-feedback'), scopeEl = $('words-player-scope');

  const stages = $('words-stages'), practice = $('words-practice');
  const stageLabels = {primary: '小学', junior: '初中', senior: '高中', college: '高中以上', all: '全部'};
  const stageOf = word => word.stage || 'primary';
  const sceneWords = state.words.concat(state.extensions || []);
  const allWords = sceneWords.concat(state.textbook_words || []);
  const params = new URLSearchParams(location.search);
  // 默认「全部」，四个学段的词一起看；地址带 ?stage= 时按指定学段进入。
  let stage = Object.hasOwn(stageLabels, params.get('stage')) ? params.get('stage') : 'all';
  const WORDS_BY_ID = new Map(allWords.map((word) => [word.id, word]));
  const units = new Map(state.scenarios.map((unit) => [unit.id, unit]));
  const wordsInUnit = new Map(state.scenarios.map(unit => [unit.id, []]));
  for (const word of sceneWords) wordsInUnit.get(word.scenario)?.push(word);
  const unitButtons = new Map();
  for (const button of chipsEl.querySelectorAll('.chip')) {
    if (button.dataset.unit) unitButtons.set(button.dataset.unit, button);
  }
  // 对应词：侧栏分组与对照页共用服务端下发的一份数据；原词按拼写找回词卡。
  const groups = state.counterparts || [];
  const GROUPS = new Map(groups.map((group) => [group.id, group]));
  const groupButtons = new Map([...chipsEl.querySelectorAll('[data-counterpart]')].map((button) => [button.dataset.counterpart, button]));
  // 同一拼写下释义不一致（同形不同义）时不链接，避免回到错的词卡。
  const sceneByEn = new Map();
  for (const word of state.words) {
    const key = word.en.toLowerCase();
    const seen = sceneByEn.get(key);
    if (!seen) sceneByEn.set(key, word);
    else if (seen.zh !== word.zh) sceneByEn.set(key, null);
  }
  for (const [key, word] of sceneByEn) if (!word) sceneByEn.delete(key);
  // 时间分块：服务端已把已有词回填到词卡；新词没有 card。
  const BLOCKS = new Map((state.blocks || []).flatMap((topic) => topic.blocks.map((block) => [block.id, {...block, topic: topic.zh}])));
  const blockButtons = new Map([...chipsEl.querySelectorAll('[data-block]')].map((button) => [button.dataset.block, button]));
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

  function sideHTML(side, card, from) {
    return `<div class="cp-side"><button class="cp-say" type="button" data-say="${escapeHtml(side.en)}" aria-label="朗读 ${escapeHtml(side.en)}">` +
      `<span class="cp-word">${side.emoji ? `<span class="cp-emoji" aria-hidden="true">${escapeHtml(side.emoji)}</span>` : ''}<b lang="en">${escapeHtml(side.en)}</b>` +
      `${side.tag ? `<em class="cp-tag">${escapeHtml(side.tag)}</em>` : ''}</span>` +
      `${side.ipa ? `<i class="cp-ipa">${escapeHtml(side.ipa)}</i>` : ''}${side.zh ? `<i class="cp-zh">${escapeHtml(side.zh)}</i>` : ''}</button>` +
      (card ? `<button class="cp-go" type="button" data-go="${escapeHtml(card)}"${from ? ` data-from="${escapeHtml(from)}"` : ''} aria-label="看 ${escapeHtml(side.en)} 的词卡">看词卡 ↗</button>` : '') +
      `</div>`;
  }

  function pairHTML(pair) {
    return `<article class="cp-pair">${sideHTML(pair.from, sceneByEn.get(pair.from.en.toLowerCase())?.id)}<span class="cp-arrow" aria-hidden="true">→</span>${sideHTML(pair.to, sceneByEn.get(pair.to.en.toLowerCase())?.id)}` +
      (pair.note ? `<p class="cp-note">${escapeHtml(pair.note)}</p>` : '') + '</article>';
  }

  function phraseHTML(phrase) {
    return `<button class="tb-phrase" type="button" data-say="${escapeHtml(phrase.en)}" aria-label="朗读 ${escapeHtml(phrase.en)}">` +
      `${phrase.form ? `<em class="cp-tag">${escapeHtml(phrase.form)}</em>` : ''}<b lang="en">${escapeHtml(phrase.en)}</b><i>${escapeHtml(phrase.zh)}</i></button>`;
  }

  function sectionHTML(section, block) {
    const word = (item) => sideHTML(item, item.card, block.id);
    // pairs 的小节一词对一语（早中晚配 in／at），其余先列词再列表达。
    if (section.pairs) {
      return `<section class="tb-section"><h2>${escapeHtml(section.label)}</h2><div class="cp-grid">${section.words.map((item, index) =>
        `<article class="cp-pair">${word(item)}<span class="cp-arrow" aria-hidden="true">→</span><div class="cp-side">${phraseHTML(section.phrases[index])}</div></article>`).join('')}</div></section>`;
    }
    const words = section.words.map(word).join(''), phrases = section.phrases.map(phraseHTML).join('');
    return `<section class="tb-section"><h2>${escapeHtml(section.label)}</h2>` +
      (words ? `<div class="tb-words">${words}</div>` : '') + (phrases ? `<div class="tb-phrases">${phrases}</div>` : '') + '</section>';
  }

  function blockHTML(block) {
    const words = block.sections.reduce((sum, section) => sum + section.words.length, 0);
    const phrases = block.sections.reduce((sum, section) => sum + section.phrases.length, 0);
    const related = [
      ...block.scenes.map((id) => units.get(id)).filter(Boolean).map((unit) =>
        `<button class="tb-link" type="button" data-unit="${unit.id}"><span class="chip-emoji" aria-hidden="true">${escapeHtml(unit.emoji)}</span>${escapeHtml(unit.zh)}<span class="tb-count">${unit.learned}/${unit.total}</span></button>`),
      ...block.counterparts.map((id) => GROUPS.get(id)).filter(Boolean).map((group) =>
        `<button class="tb-link" type="button" data-open-counterpart="${escapeHtml(group.id)}"><span class="chip-emoji" aria-hidden="true">${escapeHtml(group.emoji)}</span>${escapeHtml(group.zh)}<span class="tb-count">${group.pairs.length} 组</span></button>`),
      // 时间分块的专题讲解链接沿用「相关」的外观。
      ...(block.topic_link ? [`<a class="tb-link" href="${escapeHtml(block.topic_link.url)}">${escapeHtml(block.topic_link.label)} →</a>`] : []),
    ];
    return `<div class="unit-head"><span class="unit-emoji" aria-hidden="true">${escapeHtml(block.emoji)}</span><h1>${escapeHtml(block.zh)}</h1>` +
      `<p class="unit-progress">${[words && `${words} 词`, phrases && `${phrases} 条表达`].filter(Boolean).join(' · ')}</p></div>` +
      `<p class="cp-rule">${escapeHtml(block.note)}</p>` + block.sections.map((section) => sectionHTML(section, block)).join('') +
      (related.length ? `<div class="tb-related"><span class="tb-related-label">相关</span>${related.join('')}</div>` : '');
  }

  function groupHTML(group) {
    return `<div class="unit-head"><span class="unit-emoji" aria-hidden="true">${escapeHtml(group.emoji)}</span>` +
      `<h1>${escapeHtml(group.zh)}</h1><p class="unit-progress">${group.pairs.length} 组</p></div>` +
      `<p class="cp-rule">${escapeHtml(group.note)}</p><div class="cp-grid">${group.pairs.map(pairHTML).join('')}</div>`;
  }

  function hitsHTML(hits) {
    return hits.map(({group, pairs}) => `<section class="cp-hit" aria-label="${escapeHtml(group.zh)}">` +
      `<button class="cp-open" type="button" data-open-counterpart="${escapeHtml(group.id)}">${escapeHtml(group.emoji)} ${escapeHtml(group.zh)}` +
      `<span>全部 ${group.pairs.length} 组 →</span></button><div class="cp-grid">${pairs.map(pairHTML).join('')}</div></section>`).join('');
  }

  function blockHitsHTML(hits) {
    return hits.map(({block, words, phrases}) => `<section class="cp-hit" aria-label="${escapeHtml(block.zh)}">` +
      `<button class="cp-open" type="button" data-open-block="${escapeHtml(block.id)}">${escapeHtml(block.emoji)} ${escapeHtml(block.zh)}` +
      `<span>全部 →</span></button>` + (words.length ? `<div class="tb-words">${words.map((item) => sideHTML(item, item.card, block.id)).join('')}</div>` : '') +
      (phrases.length ? `<div class="tb-phrases">${phrases.map(phraseHTML).join('')}</div>` : '') + '</section>').join('');
  }

  function counterpartHTML(word) {
    return (word.counterparts || []).map(({group, label, side}) => `<div class="wsec counterpart"><span class="seclabel">${escapeHtml(label)}</span>` +
      `<span class="rels"><span class="cp-arrow" aria-hidden="true">→</span>` +
      `<button class="rel" type="button" data-say="${escapeHtml(side.en)}" aria-label="朗读 ${escapeHtml(side.en)}"><b>${escapeHtml(side.en)}</b>` +
      `${side.tag || side.ipa ? `<i class="rel-ipa">${escapeHtml([side.tag, side.ipa].filter(Boolean).join(' '))}</i>` : ''}` +
      `<i class="rel-zh">${escapeHtml(side.zh)}</i></button>` +
      `<button class="cp-more" type="button" data-open-counterpart="${escapeHtml(group)}">${GROUPS.get(group).pairs.length} 组 →</button></span></div>`).join('');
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
      counterpartHTML(word) +
      (word.topic ? `<div class="wsec"><span class="seclabel">讲</span><a class="cp-more" href="${escapeHtml(word.topic.url)}">${escapeHtml(word.topic.label)} →</a></div>` : '') +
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
           (unit.topic || '').includes(query);
  }

  function matchPair(group, pair) {
    const texts = [group.zh, group.from, group.to, ...[pair.from, pair.to].flatMap((side) => [side.en, side.zh, side.tag || ''])];
    return texts.some((value) => value.toLowerCase().includes(query));
  }

  function matchBlock(block) {
    const words = [], phrases = [];
    // 命中分块名、主题名或小节名时整节列出，否则只列命中的词和表达。
    const whole = [block.zh, block.topic].some((value) => value.toLowerCase().includes(query));
    for (const section of block.sections) {
      if (whole || section.label.includes(query)) {
        words.push(...section.words);
        phrases.push(...section.phrases);
        continue;
      }
      const match = (item) => [item.en, item.zh, item.form].some((value) => (value || '').toLowerCase().includes(query));
      words.push(...section.words.filter(match));
      phrases.push(...section.phrases.filter(match));
    }
    return words.length || phrases.length ? {block, words, phrases} : null;
  }

  function render() {
    const searching = Boolean(query);
    const unit = units.get(curUnit);
    const selected = WORDS_BY_ID.get(curWord);
    // 对照页和分块页只在既不搜索也未选中单词时呈现，工具条按这个状态收起。
    const group = !searching && !selected && GROUPS.get(curGroup);
    const block = !searching && !selected && !group && BLOCKS.get(curBlock);
    const panel = group || block;
    document.getElementById('english-textbook-layout')?.classList.toggle('panel-view', Boolean(panel));
    const hits = searching ? groups.map((item) => ({group: item, pairs: item.pairs.filter((pair) => matchPair(item, pair))}))
      .filter((hit) => hit.pairs.length) : [];
    const blockHits = searching ? [...BLOCKS.values()].map(matchBlock).filter(Boolean) : [];
    const candidates = searching ? allWords.filter(matchSearch)
      : selected ? [selected] : panel ? [] : wordsInUnit.get(curUnit) || [];
    const visible = selected && !searching ? candidates : candidates.filter(atStage);
    if (stages) {
      stages.hidden = !searching && (!!selected || !!panel);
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
    window.TTS?.resetSequence?.(panel ? '这里只点词朗读，不参加连读。'
      : visible.length ? '准备好了，点击开始连读。' : '暂时没有可连读的单词，试着换个搜索词。');

    activeButton?.removeAttribute('aria-current');
    activeButton = searching || selected ? null
      : group ? groupButtons.get(curGroup) : block ? blockButtons.get(curBlock) : unitButtons.get(curUnit);
    activeButton?.setAttribute('aria-current', 'true');

    let scope;
    if (searching) {
      const found = visible.length;
      const pairs = hits.reduce((sum, hit) => sum + hit.pairs.length, 0);
      const themed = blockHits.reduce((sum, hit) => sum + hit.words.length + hit.phrases.length, 0);
      scope = `搜索结果 · ${found} 词`;
      cardsEl.innerHTML = hitsHTML(hits) + blockHitsHTML(blockHits) + (found
        ? `<p class="search-head">找到 ${found} 个单词${pairs ? `，对应词 ${pairs} 条` : ''}${themed ? `，时间主题 ${themed} 条` : ''}</p><div class="wgrid">${visible.map((w) => cardHTML(w, true)).join('')}</div>`
        : candidates.length ? '<div class="empty">这个学段没有匹配的词，选「全部」看看其他学段。</div>'
          : pairs || themed ? '' : '<div class="empty">🐤 没找到，换个词试试？</div>');
    } else if (selected) {
      scope = selected.en;
      cardsEl.innerHTML = `<div class="unit-head"><h1>${selectedFrom.topic ? `<span class="unit-cn">${escapeHtml(selectedFrom.topic)} <span aria-hidden="true">›</span></span> ` : ''}${escapeHtml(selectedFrom.label)}</h1></div>` +
        `<div class="wgrid">${cardHTML(selected, true)}</div>`;
    } else if (group) {
      scope = `${group.emoji || ''} ${group.zh}`.trim();
      cardsEl.innerHTML = groupHTML(group);
    } else if (block) {
      scope = `${block.emoji || ''} ${block.zh}`.trim();
      cardsEl.innerHTML = blockHTML(block);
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

  function syncUrl() {
    // 只在进出对照页、分块页时改写地址，普通场景切换保持原地址不动。
    const wanted = {counterpart: curGroup, block: curBlock};
    if (Object.keys(wanted).every((key) => (params.get(key) || null) === (wanted[key] || null))) return;
    for (const [key, value] of Object.entries(wanted)) value ? params.set(key, value) : params.delete(key);
    history.replaceState(null, '', params.toString() ? `?${params}` : location.pathname);
  }

  function revealTop() {
    // 对照页从主区顶部开始，避开吸顶的随手跟读工具条。
    const offset = parseFloat(getComputedStyle(cardsEl.parentElement).getPropertyValue('--ef-offset')) || 0;
    window.scrollTo({ top: cardsEl.getBoundingClientRect().top + window.scrollY - Math.max(24, offset) });
  }

  function revealWord(word) {
    curGroup = null;
    curBlock = null;
    curWord = null;
    curUnit = word.scenario;
    stage = stageOf(word);
    query = '';
    searchEl.value = '';
    showFeedback('');
    syncUrl();
    updateDirectory();
    render();
    activeButton?.closest('details')?.setAttribute('open', '');
    requestAnimationFrame(() => {
      const card = cardsEl.querySelector(`[data-word="${word.id}"]`);
      if (card) {
        card.classList.add('learned-flash');
        card.scrollIntoView({ block: 'center' });
      }
    });
  }

  function revealCard(id, from) {
    const word = WORDS_BY_ID.get(id);
    if (!word) return;
    if (units.has(word.scenario)) {
      revealWord(word);
      return;
    }
    // 教材词卡不在场景里，单独成页。
    const block = BLOCKS.get(from);
    selectedFrom = block ? {topic: block.topic, label: block.zh} : {topic: '', label: '教材词卡'};
    curGroup = null;
    curBlock = null;
    curWord = word.id;
    curUnit = null;
    stage = stageOf(word);
    query = '';
    searchEl.value = '';
    showFeedback('');
    syncUrl();
    updateDirectory();
    render();
    revealTop();
  }

  function selectChip(chip, inCards = false) {
    curGroup = chip.dataset.counterpart || null;
    curBlock = chip.dataset.block || null;
    curWord = null;
    if (chip.dataset.unit) curUnit = chip.dataset.unit;
    const panel = curGroup || curBlock;
    if (!chip.dataset.unit && !panel) return;
    if (chip.dataset.unit && !wordsInUnit.get(curUnit).some(atStage)) {
      stage = 'primary';
      updateDirectory();
    }
    query = '';
    searchEl.value = '';
    showFeedback('');
    syncUrl();
    render();
    if (!inCards && window.innerWidth < 760) {
      $('reading-sidebar-collapse').click();
      cardsEl.focus({preventScroll: true});
      // 先让工具条根据新的可用宽度和书签位置完成换行。
      requestAnimationFrame(() => requestAnimationFrame(panel ? revealTop : revealStart));
    } else if (panel) {
      revealTop();
    } else {
      revealStart();
    }
  }

  cardsEl.addEventListener('click', (event) => {
    const open = event.target.closest('[data-open-counterpart], [data-open-block]');
    if (open) {
      event.preventDefault();
      curGroup = open.dataset.openCounterpart || null;
      curBlock = open.dataset.openBlock || null;
      curWord = null;
      query = '';
      searchEl.value = '';
      showFeedback('');
      syncUrl();
      render();
      revealTop();
      return;
    }
    const unit = event.target.closest('[data-unit]');
    if (unit) {
      event.preventDefault();
      selectChip(unit, true);
      return;
    }
    const go = event.target.closest('[data-go]');
    if (go) {
      event.preventDefault();
      revealCard(go.dataset.go, go.dataset.from);
      return;
    }
    const learnButton = event.target.closest('[data-learn]');
    if (!learnButton) return;
    event.preventDefault();
    learnButton.disabled = true;
    markWord(learnButton.dataset.learn, !WORDS_BY_ID.get(learnButton.dataset.learn).learned)
      .finally(() => { learnButton.disabled = false; });
  });

  chipsEl.addEventListener('click', (event) => {
    const chip = event.target.closest('[data-unit], [data-counterpart], [data-block]');
    if (!chip) return;
    event.preventDefault();
    selectChip(chip);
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
  else if (GROUPS.has(params.get('counterpart'))) curGroup = params.get('counterpart');
  else if (BLOCKS.has(params.get('block'))) curBlock = params.get('block');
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
