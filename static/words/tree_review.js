/* 复习只使用当前账号的页面数据。游客和已登录账号之间不搬运答题记录。 */
'use strict';

function createTreeReview(root, questions, byId, mistakes, start) {
  const get = key => root.querySelector('[data-' + key + ']');
  const plan = TreeReviewPlan;
  const owner = root.dataset.owner;
  const guest = owner === 'guest';
  const localKey = 'words_tree_review_v1:guest';
  const skills = JSON.parse(document.getElementById('tree-skill-data').textContent);
  const intervals = JSON.parse(document.getElementById('tree-review-intervals').textContent);
  const analysis = get('analysis');
  const transferLog = get('transfer-log');
  const rule = get('rule');
  const daily = get('daily');
  const status = get('save-state');
  const savingNote = get('saving');
  let history = JSON.parse(document.getElementById('tree-history-data').textContent);
  let groups, progress, today, inDaily = false, available = true, blocked = false;
  const pending = [];
  let saving = false;

  function readLocal() {
    if (!guest || !available) return;
    try {
      const rows = JSON.parse(localStorage.getItem(localKey) || '[]');
      history = Array.isArray(rows) ? plan.recent(rows, byId, plan.today()) : [];
    } catch (error) {
      if (error instanceof SyntaxError) history = [];
      else available = false;
    }
  }

  function restoreMistakes(set) {
    if (guest) return;
    // 没有新记录的题继续使用原来的本机错题；已作答的按账号最近一次结果恢复。
    const seen = new Set();
    for (const item of history) {
      if (seen.has(item.question_id)) continue;
      seen.add(item.question_id);
      if (item.outcome === 'miss') set.add(item.question_id);
      else set.delete(item.question_id);
    }
  }

  const el = (tag, text = '', cls = '') => {
    const node = document.createElement(tag);
    node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };

  function startPractice(list, title, origin) {
    analysis.open = transferLog.open = false;
    start(list, {title, origin});
  }

  function transferText(row) {
    return row.corrected ? '原题已改对 · 换词后独立答对 ' + row.solo + ' / ' + row.pair.length : '先改对原题，再换词练习';
  }

  function renderTransfers() {
    const list = get('transfer-rows');
    list.replaceChildren();
    for (const row of progress.rows) {
      const q = byId.get(row.origin);
      const title = row.pair[0].group_title;
      const card = el('article', '', 'review-skill');
      card.dataset.origin = q.id;
      card.append(el('strong', q.word + ' · ' + title), el('p', transferText(row)));
      if (row.corrected) {
        const labels = {solo: '独立答对', help: '提示答对', miss: '答错'};
        const results = row.results.map((result, i) =>
          result ? row.pair[i].word + ' ' + labels[result] : '第 ' + (i + 1) + ' 题待练');
        card.append(el('p', results.join(' · '), 'review-counts'));
      }
      const train = el('button', row.corrected ? '换词再练' : '重练原题', 'tree-tool');
      train.type = 'button';
      train.onclick = () => row.corrected ? startPractice(row.pair, title, row.origin) : startPractice([q], '重练原题');
      card.append(train);
      list.append(card);
    }
  }

  // 解析仅在两题都尝试过后对照。当前轮还没做的另一题也不能被提前展示。
  function followUp(q, remaining, origin) {
    const status = get('transfer-status');
    const contrast = get('contrast');
    status.hidden = contrast.hidden = true;
    if (q.kind === 'transfer') {
      const pair = progress.groups.get(q.group);
      const other = pair.find(item => item !== q);
      // 多道原题可以共用一组题，进入加练时以选中的那一条纠错记录为准。
      const row = progress.rows.find(r => r.pair === pair && r.corrected && (!origin || r.origin === origin));
      if (row) {
        status.textContent = byId.get(row.origin).word + ' · ' + transferText(row);
        status.hidden = false;
      }
      if (remaining.includes(other)) return;
      if (!progress.latest.has(other.id) || (row && row.results.includes(null))) {
        return {label: '试试同组另一题', list: [other], title: q.group_title, origin: row?.origin};
      }
      contrast.textContent = q.contrast;
      contrast.hidden = false;
      return;
    }
    const row = progress.rows.find(r => r.origin === q.id);
    if (!row) return;
    status.textContent = transferText(row);
    status.hidden = false;
    return row.corrected
      ? {label: '换词再试 · 2 题', list: row.pair, title: row.pair[0].group_title, origin: q.id}
      : {label: '重练原题', list: [q], title: '重练原题'};
  }

  function renderGroups() {
    const list = get('groups');
    list.replaceChildren();
    if (!groups.length) {
      list.append(el('p', '答完第一题，这里就会显示你的练习情况。'));
      return;
    }
    for (const group of groups) {
      const [title, clue] = skills[group.key];
      const card = el('article', '', 'review-skill');
      card.dataset.skill = group.key;
      const head = el('div', '', 'review-skill-head');
      head.append(el('strong', title), el('span', '最近 ' + group.total + ' 次'));
      const bar = el('div', '', 'review-bar');
      bar.setAttribute('aria-hidden', 'true');
      const counts = el('p', '', 'review-counts');
      for (const [name, value] of [['独立答对', group.solo], ['提示答对', group.help], ['答错', group.miss]]) {
        const part = el('span');
        part.style.flex = String(value);
        bar.append(part);
        counts.append(el('span', name + ' ' + value));
      }
      card.append(head, bar, counts);
      if (group.examples.length) {
        card.append(el('p', clue));
        const links = el('div', '', 'review-links');
        const practice = el('button', '练这一组', 'tree-tool');
        practice.type = 'button';
        practice.onclick = () => {
          const related = questions.filter(q => q.skill === group.key && !group.examples.includes(q));
          startPractice(plan.draw([...group.examples, ...related], 5), title);
        };
        links.append(practice);
        for (const q of group.examples.slice(0, 3)) {
          const link = el('a', '讲解 · ' + q.word + ' ↗');
          link.href = q.url;
          link.target = '_blank';
          link.rel = 'noopener';
          links.append(link);
        }
        card.append(links);
      }
      list.append(card);
    }
  }

  function refresh() {
    const day = plan.today();
    progress = plan.transfers(history, questions);
    today = plan.daily(history, questions, mistakes(), day, progress);
    const fixed = progress.rows.filter(row => row.corrected).length;
    get('transfer-count').textContent = progress.rows.length
      ? '原题已改对 ' + fixed + ' / ' + progress.rows.length + ' 道 · 查看换词记录' : '自选 ' + progress.groups.size + ' 组规律';
    if (transferLog.open) renderTransfers();
    groups = plan.summary(history, byId);
    get('daily-progress').textContent = today.done + ' / ' + today.target + ' 题';
    daily.disabled = inDaily || !today.list.length;
    daily.textContent = !today.list.length ? '今日已完成' : inDaily ? '正在复习' : today.done ? '继续复习' : '开始复习';
    get('daily-note').textContent = !today.list.length
      ? '今天的复习完成了。还想练习，可以从侧栏选题。'
      : today.due ? '有 ' + today.due + ' 题待复习，先看看之前答错或用过提示的题。'
      : today.next ? '下次复习在 ' + today.next + ' 天后。今天可以练一组巩固题。'
      : '从不同题型开始，答过的题会按间隔再出现。';
    const weak = groups.filter(group => group.examples.length).length;
    get('skill-count').textContent = weak ? weak + ' 项可以加强' : groups.length ? '最近都是独立答对' : '作答后查看';
    if (analysis.open) renderGroups();
  }

  // 串行发送，重试时沿用事件 ID。不能确认保存时保留本页队列供手动重试。
  const post = body => fetch(root.dataset.saveUrl, {
    method: 'POST', credentials: 'same-origin', keepalive: true,
    headers: {'Content-Type': 'application/json', 'X-CSRFToken': root.querySelector('[name=csrfmiddlewaretoken]').value},
    body: JSON.stringify(body),
  });
  const errorText = response => response.json().then(
    data => typeof data.error === 'string' ? data.error : '', () => '');
  async function send() {
    if (saving || blocked || !pending.length) return;
    saving = true;
    get('retry-save').hidden = true;
    savingNote.hidden = false;
    let notice = '';
    try {
      while (pending.length) {
        const {body, item} = pending[0];
        const response = await post(body);
        if ([401, 403, 409].includes(response.status)) {
          // 账号、登录或页面状态已变，余下的作答同样不会被接受，本页不再发送。
          blocked = true;
          pending.length = 0;
          status.textContent = await errorText(response) || '登录或提交状态已改变，未保存本页后续进度。请核对账号并刷新页面。';
          return;
        }
        if ([400, 404, 413].includes(response.status)) {
          // 这一条不会被接受，例如题号已下线。说明后丢弃，其余作答继续保存。
          pending.shift();
          notice = await errorText(response) || '有一道题的记录未能保存，其余作答照常保存。';
          continue;
        }
        if (!response.ok) throw Error();
        const saved = await response.json();
        if (saved.question_id !== body.question_id || saved.outcome !== item.outcome) throw Error();
        Object.assign(item, saved);
        pending.shift();
      }
      status.textContent = notice;
      refresh();
    } catch {
      status.textContent = '有 ' + pending.length + ' 次作答还没保存到账号，请在离开本页前重试。';
      get('retry-save').hidden = false;
    } finally {
      saving = false;
      savingNote.hidden = true;
    }
  }

  // 离开或切到后台时把在途作答并行发出。事件标识不变，页面若还在，之后的顺序发送只是重复确认。
  let flushedAt = 0;
  function flush() {
    const now = Date.now();
    // 导航离开时 pagehide 和 visibilitychange 会接连触发，一秒内只发一次。
    if (blocked || !pending.length || now - flushedAt < 1000) return;
    flushedAt = now;
    for (const {body} of pending) post(body).catch(() => {});
  }
  window.addEventListener('pagehide', flush);

  function record(q, answer, correct, hinted, dailySize, hintSource) {
    readLocal();
    const item = {question_id: q.id, day: plan.today(), daily_size: dailySize,
      outcome: correct ? hinted ? 'help' : 'solo' : 'miss'};
    const previous = history.find(record => record.question_id === q.id);
    Object.assign(item, plan.advance(previous, item.day, item.outcome, intervals));
    history = plan.recent([item, ...history], byId, item.day);
    if (guest) {
      if (available) {
        try { localStorage.setItem(localKey, JSON.stringify(history)); }
        catch { available = false; }
      }
      if (!available) status.textContent = '浏览器无法保存复习记录，当前页面仍可练习。';
    } else {
      const event = Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('');
      pending.push({body: {owner, event_id: event, question_id: q.id, answer, hinted,
        hint_source: hinted ? hintSource : '', daily_size: dailySize}, item});
      send();
    }
    const [name, clue] = skills[q.skill];
    const tip = get('review-tip');
    // 短文的同族词会连续设空，通用例词可能包含下一空的答案。
    tip.textContent = correct && !hinted ? '独立答对 · ' + name :
      root.dataset.planTitle || q.passage || q.kind === 'transfer' || q.kind === 'recall' || q.kind === 'usage'
        ? name + ' · 明天再练。' : name + ' · ' + clue + ' 明天再练。';
    refresh();
  }

  get('retry-save').onclick = () => send();
  window.addEventListener('online', () => send());
  analysis.ontoggle = () => { if (analysis.open) renderGroups(); };
  transferLog.ontoggle = () => { if (transferLog.open) renderTransfers(); };
  get('start-rule').onclick = () => {
    const pair = progress.groups.get(rule.value);
    startPractice(pair, pair[0].group_title);
  };
  daily.onclick = () => {
    refresh();
    if (!today.list.length || inDaily) return;
    analysis.open = transferLog.open = false;
    start(today.list, {title: '今日复习', target: today.target});
  };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) flush();
    else refresh();
  });
  readLocal();
  history = plan.recent(history, byId, plan.today());
  for (const [key, pair] of plan.transfers([], questions).groups) {
    rule.add(new Option(pair[0].group_title, key));
  }
  return {
    record, restoreMistakes, followUp,
    round(active) {
      inDaily = active;
      refresh();
    },
    changed(key) {
      if (guest && (key === localKey || key === null)) readLocal();
      refresh();
    },
  };
}
