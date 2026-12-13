/* ============================================================
   乐学堂 · 物质实验室 —— 界面逻辑
   实验室切换 / 知识点卡（要点·想一想·易错·口诀）/ 物质速查 / 混合实验台
   搜索 / 已掌握标记 / 打印
   ============================================================ */
'use strict';

MATTER.units.forEach(unit => {
  unit.points = unit.points.map(window.StudyTopicConnections.lesson);
});

const MATTER_STORE_KEY = 'matterbook_v1';

/* ---------- 学习档案 ---------- */
let mtState = { last: 'mu1', learned: {} };
try {
  const raw = localStorage.getItem(MATTER_STORE_KEY);
  const saved = raw && JSON.parse(raw);
  if (saved?.learned && typeof saved.learned === 'object' && !Array.isArray(saved.learned)) mtState = saved;
} catch (e) { /* 仅用内存状态 */ }
function mtSave() { try { localStorage.setItem(MATTER_STORE_KEY, JSON.stringify(mtState)); } catch (e) {} }

/* ---------- 索引与视图状态 ---------- */
const MUNIT_BY_ID = {};
MATTER.units.forEach(u => { MUNIT_BY_ID[u.id] = u; });
const MTOTAL_POINTS = MATTER.units.reduce((n, u) => n + u.points.length, 0);
const MExtra_VIEWS = [
  { id: 'facts', name: '物质速查', emoji: '🗂️', color: '#8b65c9', count: MATTER.facts.reduce((n, f) => n + f.items.length, 0) },
  { id: 'lab', name: '混合实验台', emoji: '🧪', color: '#d97745', count: 45 },
];

let curView = MUNIT_BY_ID[mtState.last] ? mtState.last : 'mu1';
let query = '';
let searchOrigin = '';

function munitById(id) { return MUNIT_BY_ID[id]; }
function pointKey(u, p) { return u.id + '-' + p.id; }
function totalLearned() { return MATTER.units.reduce((n, u) => n + u.points.filter(p => mtState.learned[pointKey(u, p)]).length, 0); }

/* ---------- 工具 ---------- */
function esc(s) {
  return String(s).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

/* ---------- 侧栏目录 ---------- */
function chipsHTML() {
  const unitChips = MATTER.units.map(u => {
    const learned = u.points.filter(p => mtState.learned[pointKey(u, p)]).length;
    const done = learned === u.points.length;
    const shortName = u.no.replace('第', '').replace('实验室', '') + ' ' + u.name;
    const active = u.id === curView && !query;
    return '<button type="button" class="chip' + (active ? ' on' : '') + '"' + (active ? ' aria-current="true"' : '') + ' style="--c:' + u.color + '" data-act="unit" data-id="' + u.id + '">' +
      '<span class="chip-emoji">' + u.emoji + '</span><span class="chip-name">' + esc(shortName) + '</span>' +
      '<span class="chip-num' + (done ? ' full' : '') + '">' + learned + '/' + u.points.length + '</span></button>';
  });
  const extraChips = MExtra_VIEWS.map(v =>
    '<button class="chip' + (v.id === curView && !query ? ' on' : '') + '" style="--c:' + v.color + '" data-act="unit" data-id="' + v.id + '">' +
    '<span class="chip-emoji">' + v.emoji + '</span><span class="chip-name">' + esc(v.name) + '</span>' +
    '<span class="chip-num">' + v.count + '</span></button>');
  return unitChips.join('') + extraChips.join('');
}

function renderChips() {
  const html = chipsHTML();
  document.querySelectorAll('#chips').forEach(nav => { nav.innerHTML = html; });
}

function renderStats() {
  const text = '已掌握 ' + totalLearned() + ' / ' + MTOTAL_POINTS + ' 个知识点';
  document.querySelectorAll('#stats').forEach(el => { el.textContent = text; });
}

/* ---------- 知识点卡 ---------- */
function msec(label, inner) {
  return '<div class="ksec"><span class="seclabel">' + label + '</span>' + inner + '</div>';
}

function pointCard(u, p) {
  const key = pointKey(u, p);
  const learned = !!mtState.learned[key];
  const parts = [];

  parts.push('<article id="lesson-' + esc(p.id) + '" class="kcard' + (learned ? ' learned' : '') + '" style="--c:' + u.color + '">');
  parts.push('<div class="khead"><h3 class="ktitle">' + esc(p.title) + '</h3>' +
    '<button class="learn-btn' + (learned ? ' on' : '') + '" data-act="learn" data-unit="' + u.id + '" data-id="' + esc(p.id) + '" title="标记已掌握" aria-pressed="' + learned + '" aria-label="已掌握 ' + esc(p.title) + '">' + (learned ? '✓' : '') + '</button>');
  const family = window.MatterFamily;
  const lab = window.MatterPhase?.html(p.id) || window.MatterElements?.html(p.id) || window.MatterBench?.html(p.id);
  const player = p.fig?.startsWith('process-');
  if (family) {
    parts.push('<button class="mt-focus" type="button" data-mt-focus aria-pressed="false">只看这课</button>');
  }
  parts.push('</div>');
  if (family) parts.push(family.guess(p.id));
  if (lab) parts.push(lab);
  if (p.fig && (!lab || player) && window.MatterFigures) {
    const figure = MatterFigures.figHTML(p.fig);
    parts.push(lab ? '<details class="mt-details mt-player"><summary>再看一遍分段演示</summary>' + figure + '</details>' : figure);
  }
  if (family) parts.push(family.discuss(p.id));
  if (p.example) {
    const hint = window.MatterFamilyData?.rounds[p.id]?.hint;
    parts.push('<section class="mt-extra"><p class="mex-q"><b>再想一想</b> ' + esc(p.example.q) + '</p>' +
      (hint ? '<details class="mt-details"><summary>给我一个提示</summary><p>' + esc(hint) + '</p></details>' : '') +
      '<details class="mt-details"><summary>看解题思路和答案</summary><p class="mex-steps">' + esc(p.example.steps) +
      '</p><p class="mex-a">' + esc(p.example.a) + '</p></details></section>');
  }
  parts.push('<details class="mt-details mt-review"><summary>家长讲解 · 要点和易错处</summary><p class="k-overview">' + esc(p.overview) + '</p>');
  if (p.items && p.items.length) {
    parts.push(msec('纲', '<ul class="klist">' + p.items.map(m =>
      '<li class="kli">' + esc(m) + '</li>').join('') + '</ul>'));
  }
  if (p.mistakes && p.mistakes.length) {
    parts.push(msec('错', '<ul class="klist mis">' + p.mistakes.map(m =>
      '<li class="kli">⚠️ ' + esc(m) + '</li>').join('') + '</ul>'));
  }
  if (p.recall) {
    parts.push('<div class="krecite">💡 口诀：' + esc(p.recall) + '</div>');
  }
  parts.push('</details>');
  if (family) parts.push(family.trail(p.id));
  parts.push(window.StudyTopicConnections.references(p.id, '接着学'));
  parts.push('</article>');
  return parts.join('');
}

function renderUnit(u) {
  return `<section class="mt-unit" style="--c:${u.color}">
    <div><h1>${u.emoji} ${esc(u.no)} · ${esc(u.name)}</h1>
    <details class="mt-details"><summary>本室目标</summary><p>${esc(u.intro)}</p>
    <div class="goal-tags">${u.goals.map(g=>'<span>'+esc(g)+'</span>').join('')}</div></details></div>
    <nav aria-label="本室课程">${u.points.map((p,i)=>`<a href="#lesson-${p.id}">${i+1}. ${esc(p.title)}</a>`).join('')}</nav>
  </section>` +
    u.points.map(p => pointCard(u, p)).join('');
}

/* ---------- 物质速查 ---------- */
function factCard(f) {
  return '<article class="formula-card" style="--c:#8b65c9">' +
    '<div class="phead"><h3>' + esc(f.title) + '</h3></div>' +
    '<div class="frows">' + f.items.map(it =>
      '<div class="frow"><b>' + esc(it[0]) + '</b><span>' + esc(it[1]) + '</span></div>').join('') + '</div>' +
    '<p class="pnote">' + esc(f.note) + '</p></article>';
}

function renderFacts() {
  return '<div class="unit-head" style="--c:#8b65c9">' +
    '<span class="unit-emoji">🗂️</span><div><h1>物质速查</h1>' +
    '<p>' + MATTER.facts.length + ' 组 · 点一行读一行</p></div></div>' +
    MATTER.facts.map(factCard).join('');
}

/* ---------- 混合实验台 ---------- */
function renderLab() {
  return '<div class="unit-head" id="mix" style="--c:#d97745">' +
    '<span class="unit-emoji">🧪</span><div><h1>混合实验台</h1>' +
    '<p>在屏幕上选两种材料，先猜再看。也可以做两杯，轮流说说看到了什么。</p></div></div>' +
    (window.MatterMix?.html?.() || '<div class="empty">实验台正在准备……</div>');
}

/* ---------- 搜索 ---------- */
function searchResults(q) {
  const ql = q.toLowerCase();
  const pointHits = [];
  MATTER.units.forEach(u => u.points.forEach(p => {
    const extra = window.MatterFamilyData;
    const hay = [extra?.rounds[p.id]?.question, extra?.rounds[p.id]?.swap, extra?.models[p.id]?.title, extra?.models[p.id]?.task, p.title, p.overview, (p.items || []).join(''), p.recall || '',
      p.example ? p.example.q + p.example.a + p.example.steps : '', (p.mistakes || []).join('')].join(' ').toLowerCase();
    if (hay.includes(ql)) pointHits.push({ u, p });
  }));
  const factHits = MATTER.facts.map(f => ({
    title: f.title, note: f.note,
    items: f.items.filter(it => (it[0] + ' ' + it[1]).toLowerCase().includes(ql)),
  })).filter(f => f.items.length);

  const out = [];
  if (pointHits.length) {
    out.push('<div class="search-head">🔎 找到 ' + pointHits.length + ' 个知识点</div>');
    MATTER.units.forEach(u => {
      const hits = pointHits.filter(h => h.u === u);
      if (hits.length) out.push(hits.map(h => pointCard(u, h.p)).join(''));
    });
  }
  if (factHits.length) {
    out.push('<div class="search-head">🗂️ 匹配的速查</div>' + factHits.map(f =>
      '<article class="formula-card" style="--c:#8b65c9"><div class="phead"><h3>' + esc(f.title) + '</h3></div>' +
      '<div class="frows">' + f.items.map(it =>
        '<div class="frow"><b>' + esc(it[0]) + '</b><span>' + esc(it[1]) + '</span></div>').join('') + '</div></article>').join(''));
  }
  if (!out.length) out.push('<div class="empty">🧪 没有找到「' + esc(q) + '」，换个词试试～</div>');
  return out.join('');
}

/* ---------- 渲染 ---------- */
const lessonModules = [window.MatterFamily, window.MatterPhase, window.MatterElements, window.MatterBench];

function renderMain() {
  lessonModules.forEach(mod=>mod?.dispose?.());
  window.SciProcess?.dispose();
  window.MatterMix?.dispose();
  const box = document.getElementById('cards');
  if (query) {
    box.innerHTML = searchResults(query);
    return;
  }
  if (curView === 'facts') { box.innerHTML = renderFacts(); return; }
  if (curView === 'lab') { box.innerHTML = renderLab(); return; }
  const u = munitById(curView);
  box.innerHTML = u ? renderUnit(u) : '';
}

function render() {
  renderMain();
  lessonModules.forEach(mod=>mod?.mount?.(document.getElementById('cards')));
  renderChips();
  renderStats();
}

/* ---------- 交互 ---------- */
function selectView(id) {
  if (id === 'lab') {
    if (location.hash === '#mix') openLessonFromHash();
    else location.hash = 'mix';
    return;
  }
  curView = id;
  if (MUNIT_BY_ID[id]) mtState.last = id;
  mtSave();
  query = '';
  const search = document.getElementById('search');
  if (search) search.value = '';
  if (location.hash.startsWith('#lesson-') || location.hash === '#mix') history.replaceState(history.state, '', location.pathname + location.search);
  render();
  window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
}

function toggleLearn(unitId, pointId) {
  const key = unitId + '-' + pointId;
  const learned = !mtState.learned[key];
  if (learned) mtState.learned[key] = true;
  else delete mtState.learned[key];
  mtSave();
  const card = document.getElementById('lesson-' + pointId);
  if (card) {
    const button = card.querySelector('.learn-btn');
    card.classList.toggle('learned', learned);
    button.classList.toggle('on', learned);
    button.setAttribute('aria-pressed', String(learned));
    button.textContent = learned ? '✓' : '';
  }
  renderChips();
  renderStats();
}

document.addEventListener('click', e => {
  const el = e.target.closest('[data-act]');
  if (!el) return;
  const act = el.dataset.act;
  try {
    if (act === 'learn') { e.preventDefault(); toggleLearn(el.dataset.unit, el.dataset.id); }
    else if (act === 'unit') { e.preventDefault(); selectView(el.dataset.id); }
    else if (act === 'print') { e.preventDefault(); window.print(); }
  } catch (err) {
    console.error('[物质实验室] 操作出错:', err);
  }
});

document.addEventListener('input', e => {
  if (e.target && e.target.id === 'search') {
    query = e.target.value.trim();
    searchOrigin = location.hash;
    render();
  }
});

/* 供自动化测试使用 */
window.MatterExplore = {
  get state() { return mtState; },
  get view() { return curView; },
  get query() { return query; },
  data: MATTER,
  units: MATTER.units,
  render, selectView, toggleLearn, searchResults,
};

function openLessonFromHash() {
  const anchor = window.location.hash.slice(1);
  if (anchor === 'mix') {
    if (curView !== 'lab' || query || !document.getElementById('mix')) {
      curView = 'lab';
      query = '';
      document.getElementById('search').value = '';
      render();
    }
    document.getElementById('mix').scrollIntoView();
    return true;
  }
  if (!anchor.startsWith('lesson-')) return false;
  const id = anchor.slice('lesson-'.length);
  const unit = MATTER.units.find(item => item.points.some(point => point.id === id));
  if (!unit) return false;
  const current = unit.id === curView && !query && document.getElementById(anchor);
  if (current) {
    if (!current.classList.contains('mt-only')) window.MatterFamily?.focusLesson(null);
    current.scrollIntoView();
    return true;
  }
  curView = unit.id;
  query = '';
  document.getElementById('search').value = '';
  render();
  document.getElementById(anchor).scrollIntoView();
  return true;
}

window.MatterFamily?.welcome();
document.addEventListener('click',event=>{
  const link = event.target.closest('a[href^="#lesson-"],a[href="#mix"]');
  if (link && link.hash === location.hash && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    openLessonFromHash();
  }
});
window.addEventListener('hashchange',event=>{
  // 浏览器先更新地址，稍后才派发事件。这期间开始的搜索优先于旧跳转。
  if (event.newURL !== location.href || (query && searchOrigin === location.hash)) return;
  if (!openLessonFromHash() && !location.hash && curView==='lab') selectView(mtState.last);
});
if (!openLessonFromHash()) render();
