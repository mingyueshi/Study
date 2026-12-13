/* 亲子轮答保留在当前卡片，掌握标记和观察记录仍由各自的模块负责。 */
'use strict';
(() => {
  const data = window.MatterFamilyData;
  if (!data) return;
  const {rounds, trails} = data;
  const lessons = new Map(MATTER.units.flatMap(u=>u.points.map(p=>[p.id,p.title])));
  const badges = [
    '<path fill="#fff" d="M4 13 16 6l13 7v15l-13 7-12-7z"/><path fill="#72d3db" d="m16 20 13-7v15l-13 7z"/><path d="m4 13 12 7v15M24 6h10m-5-5v10"/>',
    '<path fill="#c7a7fd" d="M19 5C17 11 7 17 7 24a12 12 0 0 0 24 0C31 17 22 11 19 5Z"/><path stroke="#fff" d="M13 23q0 5 4 6"/><circle cx="31" cy="8" r="4" fill="#ffcc70"/>',
    '<circle cx="14" cy="24" r="11" fill="#ffcf79"/><circle cx="27" cy="9" r="6" fill="#fff"/><circle cx="33" cy="25" r="3" fill="#ffcf79"/><path d="M9 23q0-4 4-4" stroke="#fff"/>',
  ];
  const link = (id,text)=>`<a href="#lesson-${id}">${text}</a>`;
  function welcome() {
    const nav = document.querySelector('[data-mt-trails]');
    if (!nav) return;
    nav.innerHTML=trails.map(({name,goal,steps},i)=>`<a href="#lesson-${steps[0]}" data-trail="${i}">
      <svg aria-hidden="true" data-reading-preserve viewBox="0 0 40 40" stroke="#334567" stroke-width="2.3" stroke-linecap="round" fill="none">${badges[i]}</svg>
      <span><b>${name} →</b><small>${goal}</small></span></a>`).join('');
  }
  function trail(id) {
    const t=trails.find(t=>t.steps.includes(id));
    if(!t) return '';
    const i=t.steps.indexOf(id), next=t.steps[i+1];
    return `<nav class="mt-continue" aria-label="亲子路线"><b>${t.name} · ${i+1} / 3</b>
      ${next ? link(next,'下一站 · '+lessons.get(next)+' →') : '<a href="#mix">再去混合实验台 →</a>'}
      <a href="#mt-start">换条路线</a></nav>`;
  }
  function guess(id) {
    const r=rounds[id];
    if(!r) return '';
    return `<section class="mt-round" data-round="${id}" aria-label="亲子猜想">
      <p class="mt-question"><b>先猜一猜</b>${r.question}</p>
      <div class="mt-vote">
        <span role="status" data-mt-role>孩子先选</span>
        ${r.options.map((label,i)=>`<button type="button" data-vote="${i}">${label}</button>`).join('')}
        <button type="button" data-revote hidden>重新猜</button>
      </div>
    </section>`;
  }
  function discuss(id) {
    const r=rounds[id];
    return r ? `<div class="mt-discuss">
      <details class="mt-details" data-verdict>
        <summary>直接看证据（跳过猜想）</summary>
        <p data-votes></p><p><b>${r.options[r.answer]}。</b>${r.evidence}</p>
      </details>
      <p class="mt-swap"><b>换你当老师</b> ${r.swap}</p>
    </div>`:'';
  }
  function question(box) {
    const card = box.closest('.kcard');
    const readout = box.querySelector('[data-mt-role]');
    const choices = [...box.querySelectorAll('[data-vote]')];
    const reset = box.querySelector('[data-revote]');
    const verdict = card.querySelector('[data-verdict]');
    const r=rounds[box.dataset.round];
    const votes=[];
    const label=verdict.querySelector('summary');
    const record=verdict.querySelector('[data-votes]');
    function finish(skipped) {
      choices.forEach(el=>el.hidden=true);
      reset.hidden=false;
      label.textContent=votes.length?'对照猜想，看看证据':'查看证据';
      record.textContent=votes.map((v,i)=>(i?'家长选了':'孩子选了')+'「'+r.options[v]+'」').join('，');
      readout.textContent=skipped?'已跳过本轮，可以重新猜。':
        (votes[0]===votes[1]?'你们想法相同！':'你们的猜想不同！')+'一起试试，在图下看证据。';
    }
    label.addEventListener('click',()=>{
      if (!verdict.open && votes.length<2) finish(true);
    });
    box.addEventListener('click', event=>{
      const choice=event.target.closest('[data-vote]');
      if (choice && votes.length<2) votes.push(Number(choice.dataset.vote));
      else if (event.target.closest('[data-revote]')) votes.length=0;
      else return;
      verdict.open=false;
      if (votes.length===2) {
        finish(false);
        reset.focus({preventScroll:true});
        return;
      }
      choices.forEach(el=>el.hidden=false);
      reset.hidden=!votes.length;
      record.textContent='';
      label.textContent=votes.length?'跳过家长轮，直接看证据':'直接看证据（跳过猜想）';
      readout.textContent=votes.length?'已藏好，轮到家长选':'孩子先选';
      if (!votes.length) choices[0].focus({preventScroll:true});
    });
  }
  function focusLesson(card) {
    const box=document.getElementById('cards');
    const target=card?.classList.contains('mt-only') ? null : card;
    for (const el of box.querySelectorAll('.kcard')) {
      const on=el===target;
      el.classList.toggle('mt-only',on);
      const button=el.querySelector('[data-mt-focus]');
      if (!button) continue;
      button.setAttribute('aria-pressed',String(on));
      button.textContent=on?'显示全部':'只看这课';
    }
    card?.scrollIntoView({block:'start'});
  }
  function mount(box) {
    box.querySelectorAll('[data-round]').forEach(question);
    for(const btn of box.querySelectorAll('[data-mt-focus]')) btn.addEventListener('click',()=>focusLesson(btn.closest('.kcard')));
  }
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape') {
      const current=document.querySelector('#cards .mt-only');
      if(current) focusLesson(current);
    }
  });
  let closed=[];
  window.addEventListener('beforeprint',()=>{
    if (closed.length) return;
    closed=[...document.querySelectorAll('#cards .mt-details:not([open])')];
    closed.forEach(el=>el.open=true);
  });
  window.addEventListener('afterprint',()=>{closed.forEach(el=>el.open=false); closed=[];});
  window.MatterFamily={guess,discuss,trail,mount,welcome,focusLesson};
})();
