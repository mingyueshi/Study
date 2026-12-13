/* ============================================================
   乐学堂 · 微生物（看不见的世界）—— 界面逻辑
   微生物室切换 / 知识点卡（要点·想一想·易错·口诀）/ 微生物速查
   搜索 / 已掌握标记 / 打印
   ============================================================ */
'use strict';

MICROBES.units.forEach(unit => {
  unit.points = unit.points.map(window.StudyTopicConnections.lesson);
});

const MICROBE_STORE_KEY = 'microbebook_v1';

/* ---------- 学习档案 ---------- */
let mbState = { last: 'mm1', learned: {} };
let temporaryMarks = false;
try {
  const raw = localStorage.getItem(MICROBE_STORE_KEY);
  const saved = raw && JSON.parse(raw);
  if (saved?.learned && typeof saved.learned === 'object' && !Array.isArray(saved.learned)) mbState = saved;
} catch { temporaryMarks = true; }
function mbSave() {
  if (temporaryMarks) return;
  try { localStorage.setItem(MICROBE_STORE_KEY, JSON.stringify(mbState)); }
  catch { temporaryMarks = true; }
}

/* ---------- 索引与视图状态 ---------- */
const MBUNIT_BY_ID = {};
MICROBES.units.forEach(u => { MBUNIT_BY_ID[u.id] = u; });
const MBTOTAL_POINTS = MICROBES.units.reduce((n, u) => n + u.points.length, 0);
const family = window.MicrobeFamily;
const factCount = MICROBES.facts.reduce((n, f) => n + f.items.length, 0);
const MBExtra_VIEWS = [
  { id: 'notes', name: '观察手册', emoji: '📒', color: '#b2773e', get count() { return family?.count() || 0; } },
  { id: 'facts', name: '微生物速查', emoji: '🗂️', color: '#157d73', count: factCount },
];

let curView = MBUNIT_BY_ID[mbState.last] ? mbState.last : 'mm1';
let query = '';
let searchOrigin = '';

function mbunitById(id) { return MBUNIT_BY_ID[id]; }
function pointKey(u, p) { return u.id + '-' + p.id; }
function totalLearned() { return MICROBES.units.reduce((n, u) => n + u.points.filter(p => mbState.learned[pointKey(u, p)]).length, 0); }

/* ---------- 工具 ---------- */
function esc(s) {
  return String(s).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
}

/* ---------- 侧栏目录 ---------- */
function chipsHTML() {
  const unitChips = MICROBES.units.map(u => {
    const learned = u.points.filter(p => mbState.learned[pointKey(u, p)]).length;
    const done = learned === u.points.length;
    const shortName = u.no.replace('第', '').replace('室', '') + ' ' + u.name;
    const active = u.id === curView && !query;
    return '<button type="button" class="chip' + (active ? ' on' : '') + '"' + (active ? ' aria-current="true"' : '') + ' style="--c:' + u.color + '" data-act="unit" data-id="' + u.id + '">' +
      '<span class="chip-emoji">' + u.emoji + '</span><span class="chip-name">' + esc(shortName) + '</span>' +
      '<span class="chip-num' + (done ? ' full' : '') + '">' + learned + '/' + u.points.length + '</span></button>';
  });
  const extraChips = MBExtra_VIEWS.map(v =>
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
  const text = '已掌握 ' + totalLearned() + ' / ' + MBTOTAL_POINTS + ' 个知识点';
  document.querySelectorAll('#stats').forEach(el => { el.textContent = text; });
  if (temporaryMarks) document.querySelectorAll('.sidebar-note').forEach(el => {
    el.textContent = '学习标记仅在本页保留，刷新后会丢失。';
  });
}

/* ---------- 知识点卡 ---------- */
function msec(label, inner) {
  return '<div class="ksec"><span class="seclabel">' + label + '</span>' + inner + '</div>';
}

function pointCard(u, p) {
  const key = pointKey(u, p);
  const learned = !!mbState.learned[key];
  const parts = [];

  parts.push('<article id="lesson-' + esc(p.id) + '" class="kcard' + (learned ? ' learned' : '') + '" style="--c:' + u.color + '">');
  parts.push('<div class="khead"><h3 class="ktitle">' + esc(p.title) + '</h3>' +
    '<button class="learn-btn' + (learned ? ' on' : '') + '" data-act="learn" data-unit="' + u.id + '" data-id="' + esc(p.id) + '" title="标记已掌握" aria-pressed="' + learned + '" aria-label="已掌握 ' + esc(p.title) + '">' + (learned ? '✓' : '') + '</button>' +
    (family?'<button type="button" class="mf-only" data-mf-only aria-pressed="false">只看这课</button>':'')+'</div>');
  if(family) parts.push(family.guess(p));
  if (p.fig && window.MicrobeFigures) parts.push(MicrobeFigures.figHTML(p.fig));
  if(family) parts.push(family.result(p),family.entry(p.id));
  if (p.example) {
    parts.push(`<section class="mf-example"><p class="mex-q"><b>再想一想</b> ${esc(p.example.q)}</p>
      <details class="mf-detail"><summary>给个提示</summary><p>${esc(p.example.hint)}</p></details>
      <details class="mf-detail"><summary>看思路和答案</summary>
        <p class="mex-steps">${esc(p.example.steps)}</p><p class="mex-a">${esc(p.example.a)}</p></details></section>`);
  }
  parts.push('<details class="mf-detail mf-review"><summary>家长讲解 · 要点和易错处</summary><p class="k-overview">' + esc(p.overview) + '</p>');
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
  if (p.id === 'mm4-1') parts.push(document.getElementById('mf-body-lesson')?.innerHTML || '');
  parts.push('</details>');
  if(family) parts.push(family.trail(p.id));
  parts.push(window.StudyTopicConnections.references(p.id, '接着学'));
  parts.push('</article>');
  return parts.join('');
}

function renderUnit(u) {
  return `<section class="mf-unit">
    <div><h1>${u.emoji} ${esc(u.no)} · ${esc(u.name)}</h1>
      <details class="mf-detail"><summary>本室目标</summary><p>${esc(u.intro)}</p>
      <div class="goal-tags" style="--c:${u.color}">${u.goals.map(g=>'<span>'+esc(g)+'</span>').join('')}</div></details></div>
    <nav aria-label="本室课程">${u.points.map((p,i)=>`<a href="#lesson-${p.id}">${i+1}. ${esc(p.title)}</a>`).join('')}</nav>
    </section>` +
    u.points.map(p => pointCard(u, p)).join('');
}

/* ---------- 微生物速查 ---------- */
function factCard(f) {
  return '<article class="formula-card" style="--c:#157d73">' +
    '<div class="phead"><h3>' + esc(f.title) + '</h3></div>' +
    '<div class="frows">' + f.items.map(it =>
      '<div class="frow"><b>' + esc(it[0]) + '</b><span>' + esc(it[1]) + '</span></div>').join('') + '</div>' +
    '<p class="pnote">' + esc(f.note) + '</p></article>';
}

function renderFacts() {
  return '<div class="unit-head" style="--c:#157d73">' +
    '<span class="unit-emoji">🗂️</span><div><h1>微生物速查</h1>' +
    '<p>' + MICROBES.facts.length + ' 组 · ' + factCount + ' 条。轮流说出关键词和解释。</p></div></div>' +
    MICROBES.facts.map(factCard).join('');
}

/* ---------- 搜索 ---------- */
function searchResults(q) {
  const ql = q.toLowerCase();
  const pointHits = [];
  const activities = [window.MicrobeAtlasData?.labs, window.MicrobeOpticsData?.lessons,
    window.MicrobeDefenseData?.lessons, window.MicrobeHabitsData?.lessons];
  MICROBES.units.forEach(u => u.points.forEach(p => {
    const activity = activities.find(group=>group?.[p.id])?.[p.id];
    const hay = [p.family.question,p.family.swap,p.family.why,p.example.hint,activity?.title,activity?.task,
      activity?.prompt,activity?.intro,p.title, p.overview, (p.items || []).join(''), p.recall || '',
      p.example ? p.example.q + p.example.a + p.example.steps : '', (p.mistakes || []).join('')].join(' ').toLowerCase();
    if (hay.includes(ql)) pointHits.push({ u, p });
  }));
  const factHits = MICROBES.facts.map(f => ({
    title: f.title, note: f.note,
    items: f.items.filter(it => (it[0] + ' ' + it[1]).toLowerCase().includes(ql)),
  })).filter(f => f.items.length);

  const out = [];
  if (pointHits.length) {
    out.push('<div class="search-head">🔎 找到 ' + pointHits.length + ' 个知识点</div>');
    MICROBES.units.forEach(u => {
      const hits = pointHits.filter(h => h.u === u);
      if (hits.length) out.push(hits.map(h => pointCard(u, h.p)).join(''));
    });
  }
  if (factHits.length) {
    out.push('<div class="search-head">🗂️ 匹配的速查</div>' + factHits.map(f =>
      '<article class="formula-card" style="--c:#157d73"><div class="phead"><h3>' + esc(f.title) + '</h3></div>' +
      '<div class="frows">' + f.items.map(it =>
        '<div class="frow"><b>' + esc(it[0]) + '</b><span>' + esc(it[1]) + '</span></div>').join('') + '</div></article>').join(''));
  }
  if (!out.length) out.push('<div class="empty">🔬 没有找到「' + esc(q) + '」，换个词试试～</div>');
  return out.join('');
}

/* ---------- 渲染 ---------- */
function renderMain() {
  window.MicrobeScale?.dispose?.();
  const box = document.getElementById('cards');
  if (query) {
    box.innerHTML = searchResults(query);
    return;
  }
  if (curView === 'notes' && family) { box.innerHTML = family.page(); return; }
  if (curView === 'facts') { box.innerHTML = renderFacts(); return; }
  const u = mbunitById(curView);
  box.innerHTML = u ? renderUnit(u) : '';
}

function render() {
  renderMain();
  const box = document.getElementById('cards');
  window.MicrobeFigures?.mount(box);
  family?.mount(box);
  renderChips();
  renderStats();
}

/* ---------- 交互 ---------- */
function selectView(id) {
  if(id==='notes' && family){
    if(location.hash==='#microbe-notes') openLessonFromHash();
    else location.hash='microbe-notes';
    return;
  }
  curView = id;
  if (MBUNIT_BY_ID[id]) mbState.last = id;
  mbSave();
  query = '';
  const search = document.getElementById('search');
  if (search) search.value = '';
  if (location.hash.startsWith('#lesson-') || location.hash==='#microbe-notes') history.replaceState(history.state, '', location.pathname + location.search);
  render();
  window.scrollTo({ top: 0, behavior: window.StudyEffects?.motion==='full'?'smooth':'instant' });
}

function toggleLearn(unitId, pointId) {
  const key = unitId + '-' + pointId;
  const learned = !mbState.learned[key];
  if (learned) mbState.learned[key] = true;
  else delete mbState.learned[key];
  mbSave();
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
    console.error('[微生物] 操作出错:', err);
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
window.MicrobeExplore = {
  get state() { return mbState; },
  get view() { return curView; },
  get query() { return query; },
  data: MICROBES,
  units: MICROBES.units,
  render, selectView, toggleLearn, searchResults,
};

function openLessonFromHash() {
  const anchor = window.location.hash.slice(1);
  let view;
  if(anchor==='microbe-notes' && family) view='notes';
  else if(anchor.startsWith('lesson-')) {
    const id=anchor.slice(7);
    view=MICROBES.units.find(u=>u.points.some(p=>p.id===id))?.id;
  }
  if(!view) return false;
  if(view!==curView || query || !document.getElementById(anchor)){
    curView=view;
    query='';
    document.getElementById('search').value='';
    render();
  }
  const target=document.getElementById(anchor);
  if(!target.classList.contains('mf-alone')) family?.focus(null);
  target.scrollIntoView();
  return true;
}

family?.welcome();
document.addEventListener('click',e=>{
  if(e.target.closest('[data-mf-notes]')) {selectView('notes');return;}
  const a=e.target.closest('a[href^="#lesson-"]');
  if(a && a.hash===location.hash && !e.metaKey && !e.ctrlKey && !e.altKey && !e.shiftKey) {
    e.preventDefault();
    openLessonFromHash();
  }
});
window.addEventListener('hashchange',event=>{
  // 跳转事件晚于输入到达时，保留刚刚开始的搜索。
  if (event.newURL!==location.href || (query && searchOrigin===location.hash)) return;
  if (!openLessonFromHash() && !location.hash && curView==='notes') selectView(mbunitById(mbState.last)?.id||'mm1');
});
if (!openLessonFromHash()) render();
