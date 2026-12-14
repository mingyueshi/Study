/* 练习与浏览使用同一次筛选。服务器为每道选择题签发独立的作答标识，
   轮流说只取当前列表里的整句，隐藏选择题和原文，不提交作答。 */
'use strict';

(() => {
  const results = document.querySelector('[data-results]');
  const search = document.querySelector('[data-phrases-search]');
  const error = document.querySelector('.phrase-error');
  let activeChip = document.querySelector('[data-chip-row] [aria-pressed="true"]');
  let controller;
  let timer;

  function bindRound() {
    const round = results.querySelector('[data-phrases-round]');
    if (!round) return;
    const options = [...round.querySelectorAll('[data-phrases-option]')];
    const feedback = round.querySelector('[data-phrases-feedback]');
    const storageKey = 'phrases_stats_v1';
    let stats = {streak: 0, correct: 0, asked: 0};
    try {
      stats = {...stats, ...JSON.parse(localStorage.getItem(storageKey) || '{}')};
    } catch { /* 仍可练习 */ }
    const render = () => {
      for (const name of ['streak', 'correct', 'asked']) {
        results.querySelector('[data-phrases-' + name + ']').textContent = stats[name];
      }
    };
    render();
    options.forEach(option => option.addEventListener('click', () => {
      if (round.classList.contains('done') || results.inert) return;
      const answer = round.dataset.answer;
      const ok = option.dataset.en === answer;
      round.classList.add('done');
      options.forEach(button => {
        button.disabled = true;
        if (button.dataset.en === answer) button.classList.add('right');
      });
      if (!ok) option.classList.add('wrong');
      const say = document.createElement('button');
      say.type = 'button';
      say.className = 'say-chip';
      say.dataset.say = answer;
      say.textContent = '听整句';
      feedback.classList.add(ok ? 'ok' : 'bad');
      feedback.append(ok ? '答对啦！再跟读一遍。' : '正确答案是 ' + answer + ' ', say);
      stats.asked += 1;
      stats.streak = ok ? stats.streak + 1 : 0;
      if (ok) stats.correct += 1;
      try { localStorage.setItem(storageKey, JSON.stringify(stats)); } catch { /* 仍可练习 */ }
      render();
      window.reportTopicAttempt(round, {id: round.dataset.id, chosen: option.dataset.en, answer}, feedback);
    }));
  }

  function bindTurns() {
    const toggle = results.querySelector('[data-turn-toggle]');
    if (!toggle) return;
    const turns = results.querySelector('#phrase-turn');
    const browse = results.querySelector('[data-browse]');
    const cards = [...browse.querySelectorAll('.phrase-card:not(.collocation)')];
    const answer = turns.querySelector('[data-turn-en]');
    const reveal = turns.querySelector('[data-turn-reveal]');
    const hint = turns.querySelector('[data-turn-hint]');
    const next = turns.querySelector('[data-turn-next]');
    let index = 0;
    let child = true;
    let voice;
    const showAnswer = visible => {
      answer.hidden = !visible;
      reveal.setAttribute('aria-expanded', String(visible));
      reveal.textContent = visible ? '遮住英文' : '看英文';
      if (!turns.hidden && turns.getBoundingClientRect().bottom > innerHeight) {
        turns.scrollIntoView({block: 'nearest'});
      }
    };
    const reset = () => {
      voice = null;
      window.TTS?.stopSequence();
      turns.querySelector('[data-turn-who]').textContent = (child ? '孩子说' : '家长说') + ' · ' + (index + 1) + ' / ' + cards.length;
      turns.querySelector('[data-turn-zh]').textContent = cards[index].querySelector('.phrase-zh').textContent;
      answer.textContent = cards[index].querySelector('[data-say]').dataset.say;
      hint.textContent = '试着用英语说出来，再听原句。';
      next.textContent = index + 1 === cards.length ? '再来一轮' : '下一句 · ' + (child ? '家长说' : '孩子说');
      showAnswer(false);
    };
    toggle.addEventListener('click', () => {
      const start = turns.hidden;
      turns.hidden = !start;
      browse.hidden = start;
      toggle.textContent = start ? '退出轮流说' : '轮流说';
      toggle.setAttribute('aria-expanded', String(start));
      reset();
    });
    reveal.addEventListener('click', () => showAnswer(answer.hidden));
    turns.querySelector('[data-turn-listen]').addEventListener('click', () => {
      const request = {};
      voice = request;
      const unavailable = () => {
        if (request === voice) hint.textContent = '暂时不能朗读，点「看英文」一起读。';
      };
      hint.textContent = '听完再说一次。';
      if (!window.TTS?.speak(answer.textContent, {onerror: unavailable})) unavailable();
    });
    turns.querySelector('[data-turn-swap]').addEventListener('click', () => {
      child = !child;
      reset();
    });
    next.addEventListener('click', () => {
      index = (index + 1) % cards.length;
      // 再来一轮时，第一句也换人说。
      if (index || cards.length % 2) child = !child;
      reset();
    });
  }

  function markTopic() {
    document.querySelectorAll('[data-topic]').forEach(link => {
      if (link.dataset.topic === activeChip.dataset.chip) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
  }

  // 检索中停用原题。慢响应和旧题的异步上报都不能改写新题。
  function load(url, panel, delay = 0) {
    clearTimeout(timer);
    controller?.abort();
    controller = new AbortController();
    const {signal} = controller;
    results.inert = true;
    results.setAttribute('aria-busy', 'true');
    error.hidden = true;
    window.TTS?.stopSequence();
    timer = setTimeout(async () => {
      try {
        const response = await fetch(url, {signal, headers: {'X-Phrase-Panel': panel}});
        if (!response.ok) throw new Error();
        const html = await response.text();
        if (signal.aborted) return;
        const fragment = document.createElement('template');
        fragment.innerHTML = html;
        if (panel === 'practice') {
          const practice = fragment.content.querySelector('details#practice');
          if (!practice) throw new Error();
          results.querySelector('#practice').replaceWith(practice);
        } else {
          const scope = fragment.content.querySelector('.phrase-scope');
          if (!scope) throw new Error();
          results.replaceChildren(fragment.content);
          document.querySelector('[data-phrases-visible]').textContent = scope.dataset.count;
          bindTurns();
        }
        bindRound();
        history.replaceState(history.state, '', url);
        results.inert = false;
        if (panel === 'practice') results.querySelector('.phrase-prompt').focus();
      } catch {
        if (signal.aborted) return;
        error.hidden = false;
        error.querySelector('[data-retry]').href = url;
      } finally {
        if (!signal.aborted) results.removeAttribute('aria-busy');
      }
    }, delay);
  }

  function applyFilter(delay = 0) {
    const url = new URL(location.href);
    for (const key of ['pattern', 'scenario', 'q', 'q_seed', 'step']) url.searchParams.delete(key);
    url.searchParams.set(activeChip.closest('[data-chip-row]').dataset.chipRow, activeChip.dataset.chip);
    if (search.value.trim()) url.searchParams.set('q', search.value.trim());
    load(url, 'results', delay);
  }

  document.querySelectorAll('[data-chip-row]').forEach(row => {
    row.addEventListener('click', event => {
      const chip = event.target.closest('[data-chip]');
      if (!chip) return;
      activeChip.setAttribute('aria-pressed', 'false');
      activeChip = chip === activeChip ? row.querySelector('[data-chip="all"]') : chip;
      activeChip.setAttribute('aria-pressed', 'true');
      markTopic();
      applyFilter();
      document.querySelector('.phrase-workspace[data-sl-mode="compact"][data-sl-open="true"] .sl-toggle')?.click();
      if (results.getBoundingClientRect().top < 0) results.scrollIntoView({block: 'start'});
    });
  });
  search.addEventListener('input', () => applyFilter(180));
  results.addEventListener('click', event => {
    const link = event.target.closest('.phrase-actions a');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    load(link.href, 'practice');
  });

  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.isComposing || event.repeat || results.inert ||
        event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    if (event.target.closest('input, textarea, select, [contenteditable], .sl-sidebar, .site-masthead, dialog')) return;
    const exit = results.querySelector('[data-turn-toggle][aria-expanded="true"]');
    if (exit && event.key === 'Escape') {
      exit.click();
      exit.focus();
      return;
    }
    const practice = results.querySelector('details#practice[open]');
    if (exit || !practice || event.target.closest('a, summary, button:not([data-phrases-option])')) return;
    if (event.key === 'Enter' && event.target.closest('[data-phrases-option]')) return;
    const bounds = practice.getBoundingClientRect();
    if (bounds.bottom <= 0 || bounds.top >= innerHeight) return;
    const action = event.key === 'Enter' ? practice.querySelector('.done .phrase-actions a')
      : practice.querySelectorAll('[data-phrases-option]:enabled')[Number(event.key) - 1];
    if (action) {
      event.preventDefault();
      action.click();
    }
  });
  markTopic();
  bindRound();
  bindTurns();
})();
