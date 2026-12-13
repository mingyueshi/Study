/* 轮答只在当前卡片内保留。手册按课保存两栏文字，不与旧洗手记录混写。 */
'use strict';
const MicrobeFamily=(()=>{
  const course=typeof module!=='undefined'?require('./microbes-data.js'):window.MICROBES;
  const points=new Map(course.units.flatMap(u=>u.points.map(p=>[p.id,p])));
  const key='microbe_notebook_v1';
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function clean(saved) {
    const result={};
    for (const id of points.keys()) {
      const item=saved?.[id];
      if (!item) continue;
      const field=k=>typeof item[k]==='string'?item[k].slice(0,400):'';
      const seen=field('seen'),thought=field('thought');
      if (seen.trim()||thought.trim()) result[id]={seen,thought};
    }
    return result;
  }
  function notebook(store) {
    let rows={},temporary=false;
    function read(){
      if(!temporary) {
        try { rows=clean(JSON.parse(store().getItem(key)||'{}')); }
        catch {temporary=true;}
      }
      return rows;
    }
    function write(id,seen,thought){
      if(!points.has(id)) return;
      rows=clean({...read(),[id]:{seen,thought}});
      if(!temporary) {
        try { store().setItem(key,JSON.stringify(rows)); }
        catch { temporary=true; }
      }
    }
    return {read,write,get temporary(){return temporary;}};
  }
  const notes=notebook(()=>window.localStorage);
  const count=()=>Object.keys(notes.read()).length;
  function refresh() {
    const n=count();
    document.querySelectorAll('[data-mf-notes]').forEach(el=>el.textContent='观察手册'+(n?' · '+n:''));
    document.querySelectorAll('#chips [data-id="notes"] .chip-num').forEach(el=>el.textContent=n);
  }
  const link=(id,name)=>`<a href="#lesson-${id}">${esc(name)}</a>`;
  function welcome() {
    const nav=document.querySelector('[data-mf-trails]');
    if (!nav) return;
    const badges=['<path d="M20 3Q6 19 6 25a14 14 0 0 0 28 0Q34 19 20 3Z" fill="#68c6ed"/><path d="M12 24q0 7 7 8" stroke="white"/>',
      '<path d="M7 22C-4 11 8 5 19 5S44 11 33 22V34H7Z" fill="#ffbe64"/><path d="M12 17c3-8 16-8 17 0v12H12Z" stroke="none" fill="#fff0c7"/><path d="M17 20h1M24 24h1"/>',
      '<path d="M20 4Q10 11 5 10Q4 30 20 37Q36 30 35 10Q30 11 20 4Z" fill="#66c9a6"/><path d="M13 20l5 5 10-11" stroke="white"/>'];
    nav.innerHTML=course.trails.map((t,i)=>`<a href="#lesson-${t.steps[0]}" data-mf-trail="${i}">
      <svg data-reading-preserve viewBox="0 0 40 42" fill="none" stroke="#244a55" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${badges[i]}</svg>
      <span><b>${esc(t.name)} →</b><small>${esc(t.goal)}</small></span></a>`).join('');
    refresh();
  }
  function trail(id) {
    const t=course.trails.find(r=>r.steps.includes(id));
    if(!t) return '';
    const i=t.steps.indexOf(id),next=t.steps[i+1];
    return `<nav class="mf-route" aria-label="亲子路线"><b>${t.name} · ${i+1} / 3</b>
      ${next?link(next,'下一站 · '+points.get(next).title+' →'):link('mm5-4','挑战五室接力赛 →')}
      <a href="#microbe-start">换条路线</a></nav>`;
  }
  function guess(p) {
    return `<section class="mf-guess" data-mf-guess="${p.id}" aria-label="亲子轮答">
      <p><b>先猜一猜</b> ${esc(p.family.question)}</p>
      <div class="mf-votes"><span role="status" tabindex="-1">孩子先选</span>
      ${p.family.options.map((text,i)=>`<button type="button" data-mf-vote="${i}">${esc(text)}</button>`).join('')}
      <button type="button" data-mf-retry hidden>重新猜</button></div></section>`;
  }
  function result(p) {
    return `<section class="mf-talk">
      <details class="mf-detail" data-mf-reveal>
        <summary>直接看证据（跳过猜想）</summary>
        <p data-mf-picks></p><p><b>${esc(p.family.options[p.family.answer])}。</b>${esc(p.family.why)}</p>
      </details><p class="mf-swap"><b>换你当老师</b> ${esc(p.family.swap)}</p>
    </section>`;
  }
  function attachRound(box) {
    const verdict=box.closest('article').querySelector('[data-mf-reveal]');
    const role=box.querySelector('[role="status"]'), reset=box.querySelector('[data-mf-retry]');
    const options=points.get(box.dataset.mfGuess).family.options;
    const buttons=[...box.querySelectorAll('[data-mf-vote]')];
    const picks=verdict.querySelector('[data-mf-picks]'), reveal=verdict.querySelector('summary');
    const votes=[];
    function finish(){
      buttons.forEach(b=>b.hidden=true);
      reset.hidden=false;
      reveal.textContent=votes.length?'对照猜想，看看证据':'查看证据';
      picks.textContent=votes.map((i,j)=>(j?'家长':'孩子')+'选了「'+options[i]+'」').join('，');
      role.textContent=votes.length!==2?'已跳过，点重新猜可以再来。':
        (votes[0]===votes[1]?'想法一致！':'你们猜得不一样！')+'一起观察，再到图下看证据。';
    }
    buttons.forEach((b,i)=>b.addEventListener('click',()=>{
      if(b.hidden) return;
      votes.push(i);
      reset.hidden=false;
      if(votes.length===1) {
        role.textContent='已藏好，轮到家长选';
        role.focus({preventScroll:true});
        reveal.textContent='跳过家长轮，直接看证据';
      } else {finish();reset.focus({preventScroll:true});}
    }));
    reveal.addEventListener('click',()=>{if(!verdict.open&&votes.length<2) finish();});
    reset.addEventListener('click',()=>{
      votes.length=0;
      buttons.forEach(b=>b.hidden=false);
      reset.hidden=true;verdict.open=false;picks.textContent='';
      reveal.textContent='直接看证据（跳过猜想）';role.textContent='孩子先选';
      buttons[0].focus({preventScroll:true});
    });
  }
  const warning='浏览器存储不可用，本页暂存，刷新后会丢失。';
  function entry(id) {
    const row=notes.read()[id];
    const input=(k,label,hint)=>`<label>${label}<textarea data-mf-field="${k}" rows="2" maxlength="400"
      placeholder="${hint}">${esc(row?.[k]||'')}</textarea><span class="mf-writing">${esc(row?.[k]||'')}</span></label>`;
    return `<details class="mf-detail mf-entry" data-mf-entry="${id}"><summary>写进观察手册<span>${row?'已记录':''}</span></summary>
      <div>${input('seen','我看到了','说说形状、数量或变化。')}${input('thought','我觉得 / 我还想问','哪条线索支持你的想法？')}</div>
      <p role="status">${notes.temporary?warning:'自动保存在本浏览器。两栏清空即可移除本条，请勿填写个人信息。'}</p>
    </details>`;
  }
  function page() {
    const rows=notes.read(),n=Object.keys(rows).length;
    return `<section id="microbe-notes" class="mf-book"><h1>我们的观察手册</h1>
      <p>已记录 ${n} / ${points.size} 课。${notes.temporary?warning:'只保存在本浏览器。'}${n?'请孩子读一条观察，家长再问一句“你是怎么知道的？”点标题可以回到原课。':'在每课图下打开“写进观察手册”，说说你发现了什么。'}</p>
      ${[...points.values()].filter(p=>rows[p.id]).map(p=>{
        const row=rows[p.id];
        return `<article><h2>${link(p.id,p.title+' ↗')}</h2>
          <div>${row.seen?'<p><b>我看到了</b>'+esc(row.seen)+'</p>':''}
          ${row.thought?'<p><b>我觉得 / 我还想问</b>'+esc(row.thought)+'</p>':''}</div></article>`;
      }).join('')}
      <nav class="mf-route">${n?'<button type="button" data-act="print">打印手册</button>':link('mm1-1','从一滴水开始 →')}
      <a href="#microbe-start">回到亲子路线</a></nav></section>`;
  }
  function focus(card) {
    const root=document.getElementById('cards');
    root.querySelectorAll('[data-mf-only]').forEach(b=>{
      const el=b.closest('article'), active=card===el;
      el.classList.toggle('mf-alone',active);
      b.setAttribute('aria-pressed',String(active));
      b.textContent=active?'显示全部':'只看这课';
    });
  }
  function mount(box) {
    box.querySelectorAll('[data-mf-guess]').forEach(attachRound);
    box.querySelectorAll('[data-mf-only]').forEach(b=>b.addEventListener('click',()=>{
      const card=b.closest('article');
      focus(card.classList.contains('mf-alone')?null:card);
      card.scrollIntoView();
    }));
    box.querySelectorAll('[data-mf-entry]').forEach(el=>el.addEventListener('input',e=>{
      const input=e.target;
      if(!input.matches('[data-mf-field]')) return;
      input.nextElementSibling.textContent=input.value;
      const id=el.dataset.mfEntry;
      const [seen,thought]=[...el.querySelectorAll('textarea')].map(t=>t.value);
      notes.write(id,seen,thought);
      el.querySelector('summary span').textContent=seen.trim()||thought.trim()?'已记录':'';
      if(notes.temporary) el.querySelector('[role="status"]').textContent=warning;
      refresh();
    }));
    refresh();
  }
  if(typeof window!=='undefined') {
    document.addEventListener('keydown',e=>{
      const card=document.querySelector('#cards .mf-alone');
      if(e.key==='Escape'&&card){focus(null);card.scrollIntoView();}
    });
    let closed=[];
    window.addEventListener('beforeprint',()=>{
      if(closed.length) return;
      closed=[...document.querySelectorAll('#cards .mf-detail:not([open])')];
      closed.forEach(d=>d.open=true);
    });
    window.addEventListener('afterprint',()=>{closed.forEach(d=>d.open=false);closed=[];});
  }
  return {mount,focus,result,guess,trail,entry,page,count,welcome,clean,notebook};
})();
if(typeof window!=='undefined') window.MicrobeFamily=MicrobeFamily;
if(typeof module!=='undefined') module.exports=MicrobeFamily;
