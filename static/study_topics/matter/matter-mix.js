/* 虚拟混合实验台：选材、预测、观察、两杯对照。 */
'use strict';
(() => {
  const data = typeof MATTER_MIX !== 'undefined' ? MATTER_MIX :
    typeof module !== 'undefined' ? require('./matter-mix-data.js') : null;
  if (!data) return;
  const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const reagent = id => data.reagents.find(item => item.id === id);
  const pairKey = (a, b) => [a, b].sort().join('+');
  const pairOf = (a, b) => data.pairs[pairKey(a, b)] || data.fallback;
  const keys = Object.keys(data.pairs);
  const solid = id => ['salt','sugar','nail'].includes(id);
  const pairName = ({a,b}) => reagent(a).name + ' ＋ ' + reagent(b).name;
  const keyOf = item => pairKey(item.a,item.b);
  const count = list => new Set(list.map(keyOf)).size;
  const tasks = data.tasks;
  const records = new Map();

  // 与原数组兼容。保留最近 40 条历史，并为其余每种配对保留一条，45 组都能计入。
  function history(list) {
    if (!Array.isArray(list)) return [];
    const seen = new Set();
    return list.filter(item => item && reagent(item.a) && reagent(item.b) && item.a !== item.b &&
      typeof item.text === 'string').filter((item,i) => {
        const key = keyOf(item);
        if (i >= 40 && seen.has(key)) return false;
        seen.add(key);
        return true;
      });
  }
  let draft = null;
  function read() {
    if (draft) return {list:draft, saved:false};
    try {
      return {list:history(JSON.parse(localStorage.getItem(data.storeKey) || '[]')), saved:true};
    } catch { return {list:[], saved:false}; }
  }
  function write(rec,list) {
    rec.list = history(list);
    try {
      localStorage.setItem(data.storeKey, JSON.stringify(rec.list));
      draft = null;
      rec.saved = true;
    } catch {
      draft = rec.list;
      rec.saved = false;
    }
  }

  // 图中的颜色用于区分材料。固体不画成液流，油中未溶的颗粒在底部。
  function sample(a,b) {
    const ids = [a,b].sort();
    const pair = pairOf(a,b);
    const fluids = ids.filter(id => !solid(id));
    const oil = ids.includes('oil');
    const colors = {'color-red':'#ed637a', 'color-blue':'#47bcae','color-none':ids.includes('water') ? '#b996d2' : '#9963c0',
      neutral:'#d8dfd1', emulsify:'#e6dcbb'};
    const top = oil ? 'oil' : fluids.find(id => id !== 'water') || fluids[0];
    const reference = typeof window !== 'undefined' && window.MatterFamilyData?.samples;
    const shade = ids.includes('cabbage') && ['color-red','color-blue'].includes(pair.kind)
      ? reference?.[ids.find(id=>id!=='cabbage')]?.color : '';
    const liquid = shade || colors[pair.kind] || (top ? reagent(top).color : '');
    return {
      liquid, nail:ids.includes('nail'), layer:oil && fluids.length === 2 && pair.kind === 'layer',
      bottom:oil && fluids.length===2 ? reagent(fluids.find(id => id !== 'oil')).color : '',
      grains:!fluids.length || (oil && fluids.length === 1 && !ids.includes('nail')),
      gas:pair.kind === 'gas', flakes:pair.kind === 'neutral', drops:pair.kind === 'emulsify',
    };
  }

  const text = (x,y,label,size=17) => `<text x="${x}" y="${y}" fill="#214855" font-size="${size}" font-weight="700" text-anchor="middle">${esc(label)}</text>`;
  const nail = (x,y) => `<g transform="translate(${x} ${y})"><path d="M-25 -4H18L29 0 18 4H-25Z" fill="#8596a7" stroke="#445865" stroke-width="1.5"/><rect x="-30" y="-9" width="7" height="18" rx="2" fill="#495967"/></g>`;
  function grains(x,y,n=10) {
    return Array.from({length:n},(_,i) => `<rect x="${x+i*9}" y="${y-7-(i%3===1 ? 3 : 0)}" width="7" height="7" rx="1" fill="#fff8de" stroke="#776c4d" transform="rotate(${i%2?20:-15} ${x+i*9} ${y})"/>`).join('');
  }
  function fluid(y,color) {
    return `<path d="M86 ${y}H234V169Q234 180 221 180H99Q86 180 86 169Z" fill="${color}"/>
      <ellipse cx="160" cy="${y}" rx="74" ry="7" fill="${color}" stroke="#264c5f" stroke-opacity=".28" stroke-width="1.5"/>`;
  }
  function fillCup(a,b) {
    const s = sample(a,b);
    let drawing = '';
    if (s.liquid) drawing = fluid(82,s.liquid);
    if (s.layer) drawing += fluid(118,s.bottom);
    if (s.grains) drawing += grains(100,178,s.nail?6:14);
    if (s.nail) drawing += nail(s.grains?194:160,169);
    for (let i=0; i<18; i++) {
      const x = 105 + (i*41)%117, y = 100 + (i*29)%68;
      if (s.flakes) drawing += `<path d="M${x} ${y}l6 -4 4 5 -6 3Z" fill="#fff" stroke="#a5a99d" stroke-width="1"/>`;
      if (s.drops) drawing += `<circle class="mx-drop" cx="${x}" cy="${y}" r="${3+i%5}" fill="#f5c456" stroke="#bb8333" stroke-width="1.5"/>`;
      if (s.gas) drawing += `<circle class="mx-bubble" cx="${x}" cy="${y-15}" r="${3+i%6}" fill="white" fill-opacity=".8" stroke="#629798" stroke-width="1.8"/>`;
    }
    return drawing;
  }
  function bottle(id, x) {
    const item = reagent(id);
    const inside = !item ? text(0,125,'?',40) :
      id === 'nail' ? nail(0,139) : solid(id) ? grains(-31,150,8) + grains(-24,137,6) :
        `<path d="M-38 104Q-20 100 0 104T38 104V143Q38 153 29 153H-29Q-38 153-38 143Z" fill="${item.color}"/>`;
    return `<g transform="translate(${x},0)">
      <path d="M-15 47V70Q-42 74-42 94V144Q-42 157-29 157H29Q42 157 42 144V94Q42 74 15 70V47Z" fill="#fff" stroke="#396274" stroke-width="3"/>
      ${inside}<rect x="-21" y="38" width="42" height="15" rx="4" fill="${item?'#228276':'#869ea4'}"/>
      <path d="M-31 89V135" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".6"/>
      ${text(0,193,item ? item.name : '待选')}
    </g>`;
  }
  function stageSVG({a,b,phase}) {
    const ready = phase==='done', pouring = phase==='pouring';
    const frame = `<ellipse cx="160" cy="187" rx="108" ry="11" fill="#9ebbb7" opacity=".36"/>
      <path d="M66 38H240V171Q240 186 222 186H98Q80 186 80 171V54Z" fill="#fff" stroke="#336172" stroke-width="4" stroke-linejoin="round"/>`;
    let scene, label;
    if (!ready && !pouring) {
      label = [a,b].map(id => reagent(id)?.name || '待选').join(' 加 ');
      scene = bottle(a,85) + bottle(b,235) + text(160,116,'＋',26);
    } else {
      label = ready ? pairOf(a,b).text : '两种材料正在混合';
      const inlet = (id,x) => {
        const shape = id === 'nail' ? nail(x,25) : solid(id) ? grains(x-20,28,5) :
          `<path d="M${x} 0V173" stroke="${reagent(id).color}" stroke-width="14" stroke-linecap="round"/>`;
        return `<g class="${solid(id) ? 'mx-fall' : 'mx-add'}">${shape}</g>`;
      };
      const liquid = [a,b].find(id=>!solid(id));
      const rise = liquid ? `<g class="mx-rise">${fluid(82,reagent(liquid).color)}</g>` : '';
      scene = frame + (ready ? fillCup(a,b) : inlet(a,125) + inlet(b,195) + rise) +
        '<path d="M97 60V151" stroke="#e5f2f3" stroke-width="7" stroke-linecap="round" opacity=".6"/>' +
        '<path d="M210 60h20m-12 18h12m-20 18h20m-12 18h12m-20 18h20m-12 18h12" stroke="#375666" stroke-width="2.5"/>';
    }
    return `<svg viewBox="0 0 320 216" data-reading-preserve role="img" aria-label="${esc(label)}">
      <rect width="320" height="216" fill="#e9f6f4"/><path d="M0 155H320V216H0Z" fill="#d1e8e5"/>${scene}</svg>`;
  }

  if (typeof module !== 'undefined') module.exports = {pairKey,pairOf,history,count,sample,stageSVG};
  if (typeof document === 'undefined') return;
  const media = window.matchMedia('(prefers-reduced-motion: reduce)');
  const canPlay = () => !media.matches && (!window.StudyEffects || window.StudyEffects.motion==='full');
  const button = (key,label,value='') => `<button type="button" data-mix-${key}="${esc(value)}">${esc(label)}</button>`;
  function html() {
    const materials = data.reagents.map(r => `<button type="button" class="mt-reagent" data-mix-pick="${r.id}" aria-pressed="false">
      <span aria-hidden="true">${r.emoji}</span>${esc(r.name)}</button>`).join('');
    return `<section class="mt-mix" data-matter-mix aria-label="桌面混合实验模拟器">
      <p class="mt-mix-safety">${esc(data.safety)}</p>
      <div class="mx-line mx-tasks" role="group" aria-label="选择一项亲子任务">
        ${button('task','自由选材','free')}${tasks.map(t=>button('task',t.name,t.base)).join('')}
      </div>
      <p data-mix-question></p>
      <div class="mt-mix-palette" role="group" aria-label="选择两种材料">${materials}</div>
      <div class="mt-mix-slots">
        <b data-mix-slot="a"></b><span>＋</span><b data-mix-slot="b"></b>
        ${button('reset','重新选')}${button('new','试试没见过的组合')}
      </div>
      <div class="mx-desk">
        <div class="mt-mix-stage"></div>
        <div class="mx-controls">
          <p class="mt-mix-status" role="status"></p>
          <div data-mix-guess>
            <div class="mx-line" role="group" aria-label="猜一猜主要现象">
              ${Object.entries(data.predictions).map(([k,t])=>button('predict',t,k)).join('')}
            </div>
            ${button('start','开始混合')}
          </div>
          <div class="mt-mix-observe" data-mix-observe hidden>
            <p data-mix-feedback></p><p class="mt-mix-text"></p>
            <details><summary>为什么会这样？</summary><p class="mt-mix-why"></p></details>
            <div class="mx-line">${button('next','换第二杯') }${button('keep','留下这杯做对照')}${button('again','重新挑战')}</div>
          </div>
        </div>
      </div>
      <p class="mx-note">杯中颜色帮助辨认材料。气泡和颗粒放大了，变化过程也加快了。</p>
      <section data-mix-compare hidden aria-label="两杯对照">
        <div class="mx-line"><strong>两杯对照</strong>${button('drop','收起留样')}</div>
        <div data-mix-samples></div>
        <p data-mix-prompt></p>
        <details data-mix-conclusion><summary>对照发现</summary><p></p></details>
      </section>
      <details class="mx-help"><summary>材料说明和模型依据</summary>
        <p>${esc(data.model)}</p>
        <ul>${data.reagents.map(r=>`<li>${r.name} · ${r.type}。${r.note}</li>`).join('')}</ul>
        <p>延伸阅读（英文，需联网）</p>
        ${data.sources.map(s=>`<a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.label)} ↗</a>`).join('')}
      </details>
      <div class="mt-mix-records">
        <div class="mx-line"><h4>观察记录表</h4><b class="mt-rec-count"></b>${button('wipe','清空记录')}</div>
        <p data-mix-storage role="status"></p>
        <div data-mix-confirm hidden>
          <p>确定清空本浏览器的混合观察记录？这一步不能撤销。</p>
          ${button('cancel','保留记录')}${button('clear','确认清空')}
        </div>
        <div data-mix-records></div>
      </div>
    </section>`;
  }

  const at = (rec,selector) => rec.root.querySelector(selector);
  const get = (rec,k) => at(rec,'[data-mix-'+k+']');
  function drawRecords(rec) {
    const n = count(rec.list);
    at(rec,'.mt-rec-count').textContent = `已观察 ${n} / ${keys.length} 组配对`;
    get(rec,'storage').textContent = rec.saved
      ? '仅在本浏览器保存。保留最近 40 次和其他配对最近一次的观察。'
      : '本浏览器无法保存，记录暂存在当前页面。刷新前请记下发现。';
    get(rec,'new').disabled = n===keys.length;
    get(rec,'new').textContent = n===keys.length ? '已集齐 45 组' : '试试没见过的组合';
    get(rec,'wipe').disabled = !rec.list.length;
    const items = rec.list.map((item,i) => {
      const pair = pairOf(item.a,item.b);
      const previous = item.text !== pair.text ?
        `<details><summary>原记录</summary><p>${esc(item.text)}</p></details>` : '';
      return `<tr><th scope="row">${pairName(item)}</th><td>${esc(pair.text)} <span class="mt-rec-kind" data-kind="${pair.kind}">${esc(data.kinds[pair.kind])}</span>${previous}</td>
        <td>${button('review','再试',String(i))}</td></tr>`;
    });
    get(rec,'records').innerHTML = items.length ? `<table class="mt-rec-table">
      <thead><tr><th>材料</th><th>模型中的现象</th><th>重做</th></tr></thead><tbody>${items.join('')}</tbody></table>` :
      '<p>完成一次混合，观察到的现象就会记在这里。重复配对只算一组。</p>';
  }

  function compare(rec) {
    const first = rec.kept;
    get(rec,'compare').hidden = !first;
    if (!first) return;
    const both = rec.phase==='done';
    const glass = (label,item) => `<div><b>${label} · ${pairName(item)}</b>${stageSVG({...item,phase:'done'})}
      <p>${esc(pairOf(item.a,item.b).text)}</p></div>`;
    get(rec,'samples').innerHTML = glass('第一杯',first) + (both ? glass('第二杯',rec) : '<p>等第二杯完成，再把它们并排看。</p>');
    get(rec,'drop').hidden = Boolean(rec.task);
    get(rec,'prompt').textContent = !both ? '' : rec.task?.prompt || '用手指找一找，两杯有哪些材料相同？你们看到的现象一样吗？';
    const details = get(rec,'conclusion');
    details.hidden = !both;
    details.open = false;
    if (!both) return;
    const same = [rec.a,rec.b].filter(id => id===first.a || id===first.b);
    details.querySelector('p').textContent = rec.task?.explanation ||
      (same.length===1 ? `两杯都有${reagent(same[0]).name}。试着说说换掉了哪种材料，观察到什么差别。再想想，还有哪些条件需要保持相同？` :
      same.length===2 ? '两杯选的是同一组。再做一次时，试着只换掉一种材料。' :
        '两杯的材料都变了，无法只根据这一对结果判断是哪一种材料起作用。试着保留一种材料再比一比。');
  }

  function draw(rec) {
    const {root,a,b,phase,task,prediction} = rec;
    const pouring = phase==='pouring', done = phase==='done';
    root.querySelectorAll('[data-mix-task]').forEach(btn=>{
      btn.setAttribute('aria-pressed',String(btn.dataset.mixTask===(task?.base || 'free')));
    });
    get(rec,'question').textContent = task ? (rec.kept?'第二杯 · ':'第一杯 · ') + task.question :
      rec.kept ? '第一杯已经留下。换一种材料，再猜一猜。' : '家长和孩子各选一种材料，或选上面的一项任务，比较两杯。';
    at(rec,'.mt-mix-palette').hidden = Boolean(task);
    root.querySelectorAll('[data-mix-pick]').forEach(btn=>{
      btn.setAttribute('aria-pressed',String(btn.dataset.mixPick===a || btn.dataset.mixPick===b));
      btn.disabled = pouring;
    });
    const slot = id => id ? reagent(id).emoji + ' ' + reagent(id).name : '待选';
    at(rec,'[data-mix-slot="a"]').textContent = slot(a);
    at(rec,'[data-mix-slot="b"]').textContent = slot(b);
    at(rec,'.mt-mix-stage').innerHTML = stageSVG(rec);
    get(rec,'guess').hidden = pouring || done;
    get(rec,'start').disabled = !b;
    get(rec,'start').textContent = prediction || !b ? '开始混合' : '直接混合';
    root.querySelectorAll('[data-mix-predict]').forEach(btn=>{
      btn.disabled = !b;
      btn.setAttribute('aria-pressed', String(btn.dataset.mixPredict===prediction));
    });
    at(rec,'.mt-mix-status').textContent = pouring ? '正在模拟混合…' :
      done ? '我看到了什么？' :
      b ? '孩子猜主要现象，家长说依据。也可以直接混合。' :
      a ? '再选一种不同的材料。' : '你们猜会看到什么？';
    const observe = get(rec,'observe');
    observe.hidden = !done;
    observe.querySelector('details').open = false;
    if (done) {
      const pair = pairOf(a,b);
      get(rec,'feedback').textContent = !prediction ? '先说看到什么，再揭开原因。' :
        prediction===pair.prediction ? `猜中了！你预测的是「${data.predictions[prediction]}」。` :
        `你猜「${data.predictions[prediction]}」，这里主要看到「${data.predictions[pair.prediction]}」。`;
      at(rec,'.mt-mix-text').textContent = pair.text;
      at(rec,'.mt-mix-why').textContent = pair.why;
      get(rec,'next').hidden = !task || Boolean(rec.kept);
      get(rec,'keep').hidden = Boolean(task);
      get(rec,'again').hidden = !task || !rec.kept;
    }
    compare(rec);
  }

  function stop(rec) {
    if (rec.timer != null) window.clearTimeout(rec.timer);
    rec.timer = null;
    rec.generation++;
  }

  function select(rec,a=null,b=null,task=null,kept=null) {
    stop(rec);
    Object.assign(rec,{a,b,task,kept,prediction:null,phase:'select'});
    draw(rec);
  }

  const sampleOf = rec => ({a:rec.a,b:rec.b});
  function mix(rec) {
    if (!rec.b || rec.phase!=='select') return;
    const generation = ++rec.generation;
    const finish = () => {
      if (rec.generation!==generation || !rec.root.isConnected) return;
      rec.phase='done';
      rec.timer=null;
      write(rec,[{...sampleOf(rec),text:pairOf(rec.a,rec.b).text,at:Date.now()}, ...read().list]);
      draw(rec);
      if (canPlay()) at(rec,'.mt-mix-stage svg').classList.add('mx-reveal');
      drawRecords(rec);
      if (rec.root.contains(document.activeElement) || document.activeElement===document.body) {
        get(rec,'observe').querySelector('summary').focus({preventScroll:true});
      }
    };
    if (!canPlay()) return finish();
    rec.phase='pouring';
    draw(rec);
    rec.timer = window.setTimeout(finish,850);
  }

  function predict(rec,btn) {
    rec.prediction = btn.dataset.mixPredict===rec.prediction ? null : btn.dataset.mixPredict;
    draw(rec);
  }
  function handle(rec,btn) {
    const d = btn.dataset;
    get(rec,'confirm').hidden = true;
    if (d.mixPick) {
      const id = d.mixPick;
      if (rec.phase==='pouring') return;
      if (rec.phase==='done' || !rec.a) select(rec,id,null,null,rec.kept);
      else if (id===rec.a) select(rec,rec.b,null,null,rec.kept);
      else select(rec,rec.a,rec.b===id ? null : id,null,rec.kept);
    } else if (d.mixTask || 'mixAgain' in d) {
      const task = d.mixTask ? tasks.find(t=>t.base===d.mixTask) : rec.task;
      if (task) select(rec,task.base,task.partners[0],task);
      else select(rec);
    } else if (d.mixPredict) predict(rec,btn);
    else if ('mixStart' in d) mix(rec);
    else if ('mixNext' in d) {
      select(rec,rec.task.base,rec.task.partners[1],rec.task,sampleOf(rec));
      at(rec,'[data-mix-predict]').focus();
    } else if ('mixKeep' in d) {
      select(rec,rec.a,null,null,sampleOf(rec));
      at(rec,'[data-mix-pick]').focus();
    } else if ('mixDrop' in d) {
      rec.kept = null;
      draw(rec);
      get(rec,'reset').focus();
    } else if ('mixReset' in d) select(rec);
    else if ('mixNew' in d) {
      const seen = new Set(rec.list.map(keyOf));
      const unseen = keys.filter(key=>!seen.has(key));
      if (unseen.length) select(rec,...unseen[Math.floor(Math.random()*unseen.length)].split('+'));
    } else if ('mixReview' in d) {
      const item = rec.list[Number(d.mixReview)];
      if (item) {
        select(rec,item.a,item.b);
        at(rec,'[data-mix-predict]').focus();
      }
    } else if ('mixWipe' in d) {
      get(rec,'confirm').hidden = false;
      get(rec,'cancel').focus();
    } else if ('mixCancel' in d) get(rec,'wipe').focus();
    else if ('mixClear' in d) {
      select(rec);
      write(rec,[]);
      drawRecords(rec);
      get(rec,'reset').focus();
    }
  }

  function mount(fig) {
    const root = fig.matches?.('[data-matter-mix]') ? fig : fig.querySelector('[data-matter-mix]');
    if (!root || records.has(root)) return;
    const rec = {root,generation:0,timer:null,...read()};
    records.set(root,rec);
    rec.click = event => {
      const btn = event.target.closest('button');
      if (btn && !btn.disabled && root.contains(btn)) handle(rec,btn);
    };
    root.addEventListener('click',rec.click);
    const viewport = at(rec,'.mx-desk');
    if (window.StudyEffects?.watch) rec.unwatch = window.StudyEffects.watch(viewport,()=>pause(root));
    else if (typeof IntersectionObserver==='function') {
      const observer = new IntersectionObserver(entries => { if (entries.some(e=>!e.isIntersecting)) pause(root); });
      observer.observe(viewport);
      rec.unwatch = () => observer.disconnect();
    }
    select(rec);
    drawRecords(rec);
  }
  function pause(fig) {
    for (const [root,rec] of records) {
      if (fig && fig!==root && !fig.contains(root)) continue;
      if (rec.phase==='pouring') {
        stop(rec);
        rec.phase='select';
        draw(rec);
        at(rec,'.mt-mix-status').textContent = '演示已暂停。可以再次混合，尚未写入记录。';
      }
    }
  }
  function remove(root,rec) {
    stop(rec);
    rec.unwatch?.();
    root.removeEventListener('click',rec.click);
    records.delete(root);
  }
  const dispose = () => { for (const [root,rec] of records) remove(root,rec); };
  const prune = () => { for (const [root,rec] of records) if (!root.isConnected) remove(root,rec); };
  const changed = () => { if (!canPlay()) pause(); };
  document.addEventListener('study:effects-change',changed);
  media.addEventListener?.('change',changed);
  document.addEventListener('visibilitychange',()=>{ if (document.hidden) pause(); });
  window.addEventListener('pagehide',()=>pause());
  window.MatterMix = {html,mount,pause,dispose,prune,pairOf,records:()=>read().list};
})();
