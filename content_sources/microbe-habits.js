/* 健康习惯室。所有画面随选择改变，不自动播放。 */
'use strict';
(() => {
  const data=typeof module!=='undefined'?require('./microbe-habits-data.js'):window.MicrobeHabitsData;
  if(!data) return;
  const {lessons,sources,scenes,review,storeKey,rows,options,zones}=data;
  const esc=value=>String(value).replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
  const svg=(label,view,inner)=>`<svg data-reading-preserve viewBox="0 0 ${view}" role="img" aria-label="${label}">${inner}</svg>`;
  const star=(x,y,color='#973665',r=1)=>`<path transform="translate(${x} ${y}) scale(${r})" fill="${color}" stroke="#fff" stroke-linejoin="round" stroke-width="1.5" d="M0-13 4-5 13-4 7 3 8 12 0 8-9 12-7 3-13-4-4-5Z"/>`;
  const hand=(back=false)=>`<g ${back?'transform="translate(210 0) scale(-1 1)"':''}>
    <path d="M70 239V209Q52 197 40 171L15 128C7 110 25 102 36 114L58 140 50 59C47 40 69 37 73 54L81 105 80 31C79 11 104 10 105 28L109 102 115 43C117 24 140 27 139 46L137 110 148 77C152 60 174 65 171 83L163 146Q162 180 145 207V239Z" fill="#ffd3ab" stroke="#995c48" stroke-width="3.5" stroke-linejoin="round"/>
    ${back?`<g fill="#ffefdf" stroke="#c58a71" stroke-width="2">
      <rect x="55" y="50" width="14" height="18" rx="6" transform="rotate(-9 62 59)"/>
      <rect x="86" y="23" width="14" height="18" rx="6"/>
      <rect x="120" y="36" width="14" height="18" rx="6"/>
      <rect x="152" y="72" width="14" height="18" rx="6" transform="rotate(12 160 81)"/></g>`:
      `<path d="M58 141Q88 144 86 181M94 120Q117 114 140 124M97 141Q120 136 138 149M86 205Q106 208 125 205" fill="none" stroke="#da997b" stroke-width="3" stroke-linecap="round"/>`}
  </g>`;
  const glints=[[80,130],[129,127],[104,164],[67,86],[93,56],[126,73],[155,94],[40,143],[74,171],[140,167],[104,112],[104,197]];
  function palm(count,label){
    return svg(label,'188 252',hand()+glints.slice(0,count).map(([x,y])=>star(x,y,'#a12661',.85)).join(''));
  }
  const bread=`<g transform="rotate(-8 90 95)" stroke-linejoin="round">
    <path d="M42 153V91C-1 44 66 15 101 33 154 27 187 67 147 96V153Z" fill="#eda34a" stroke="#8e512c" stroke-width="5"/>
    <path d="M54 140V83C24 60 62 28 99 46 139 39 159 66 135 86V140Z" fill="#ffdf9a"/>
    <g fill="#cc8940"><circle cx="68" cy="71" r="7"/><circle cx="112" cy="61" r="4"/><circle cx="122" cy="88" r="8"/><ellipse cx="88" cy="105" rx="7" ry="10"/><circle cx="70" cy="125" r="4"/><circle cx="114" cy="120" r="6"/></g></g>`;
  function picture(visual){
    const art={
      sneeze:`<path d="M20 190Q40 124 92 124Q144 124 162 190" fill="#278c89"/>
        <path d="M37 91Q10 17 85 17T143 95" fill="#37456b"/>
        <circle cx="38" cy="96" r="12" fill="#ffc099"/><circle cx="142" cy="96" r="12" fill="#ffc099"/>
        <path d="M37 96V63Q63 63 76 41Q96 69 142 62V100A53 45 0 0 1 37 96" fill="#ffcd9f"/>
        <path d="M57 79l13 6-13 4M120 79l-13 6 13 4" stroke="#433948" stroke-width="5" stroke-linejoin="round" fill="none"/>
        <ellipse cx="90" cy="116" rx="9" ry="13" fill="#963b50"/><ellipse cx="90" cy="96" rx="9" ry="5" fill="#f09877"/>
        <path d="M152 47l15-8M151 60l21 1M33 41l-9-15" fill="none" stroke="#ce6724" stroke-width="6" stroke-linecap="round"/>
        <g transform="translate(110 141) rotate(-8)" stroke-width="4" stroke-linejoin="round">
          <rect x="0" y="12" width="50" height="13" rx="4" fill="#fff" stroke="#774c90"/>
          <rect x="5" y="0" width="50" height="12" rx="4" fill="#fff" stroke="#3973a4"/>
          <path d="M36 2v15l5-4 5 4V2" fill="#f39c42"/>
        </g>`,
      tissue:`<path d="M22 103L54 80 162 82 136 105Z" fill="#d69a36"/><path d="M22 103H136V159H22Z" fill="#f6c453"/><path d="M136 103L162 82V136L136 159Z" fill="#ce7937"/>
        <ellipse cx="94" cy="93" rx="38" ry="6" fill="#94602f"/><path d="M71 93Q59 58 41 47L87 20 100 43 137 32Q117 61 118 93Z" fill="#fff" stroke="#7494ba" stroke-width="4" stroke-linejoin="round"/>
        <path d="M98 44L91 79" stroke="#c9d9eb" stroke-width="5"/>${star(78,131,'#288880',1.2)}`,
      snack:bread+`<path d="M134 108Q135 86 123 80" fill="none" stroke="#835026" stroke-width="5"/>
        <path d="M136 97Q132 79 159 80Q158 97 136 97" fill="#26775a"/>
        <path d="M135 109C184 84 177 172 137 163 94 173 92 86 135 109Z" fill="#ef6461"/>
        <path d="M113 125L119 118" stroke="#fff0c3" stroke-width="5" stroke-linecap="round"/>`,
      bread,
      drop:`<path d="M90 21C83 45 35 88 35 113a55 52 0 0 0 110 0C145 86 94 43 90 21Z" fill="#61bce4" stroke="#346a95" stroke-width="5"/>
        <path d="M56 102Q49 128 74 142" fill="none" stroke="white" stroke-width="10" stroke-linecap="round"/>${star(128,62,'#ffd783',1.2)}`,
      scale:`<g transform="rotate(-39 90 90)"><rect x="7" y="55" width="166" height="72" fill="#ffce6a" stroke="#795229" stroke-width="4" rx="8"/>
        ${Array.from({length:13},(_,i)=>`<path d="M${18+i*12} 57v${i%3?17:34}" stroke="#795229" stroke-width="4"/>`).join('')}</g>`,
      defense:`<path d="M90 16Q119 38 153 38Q157 135 90 166Q22 138 27 38Q63 36 90 16Z" fill="#379b83" stroke="#296b66" stroke-width="5"/>${star(90,87,'#ffd265',2.5)}`,
      hands:`<g transform="translate(12 6) scale(.68)">${hand()}${star(96,146,'#a12661',1.35)}${star(125,80)}${star(58,89)}</g>`,
    };
    return svg('故事插画','180 180',`<rect width="180" height="180" rx="28" fill="#e0f3f5"/><circle cx="90" cy="90" r="74" fill="white" opacity=".7"/>${art[visual]}`);
  }

  function story(quiz){
    return `<div class="mh-story">
      <div data-mh-picture></div>
      <div><div class="mh-strip" data-mh-stamps></div>
        <b data-mh-title></b><p data-mh-task></p>
        <div class="mh-line">${[0,1].map(i=>`<button type="button" data-mh-choice="${i}"></button>`).join('')}</div>
        <p class="mh-note" role="status" data-mh-feedback></p>
        <button type="button" data-mh-next>${quiz?'下一题':'下一幕'}</button></div>
    </div>`;
  }

  function mountStory(root,quiz){
    const deck=quiz?review:scenes;
    const el=k=>root.querySelector('[data-mh-'+k+']');
    const choices=root.querySelectorAll('[data-mh-choice]');
    let current=0, pick=null;
    function show(){
      const q=deck[current], ok=pick===q.answer, complete=ok && current===deck.length-1;
      const n=current+Number(ok);
      el('picture').innerHTML=picture(q.visual);
      el('stamps').innerHTML=deck.map((entry,i)=>`<span class="${i<n?'mh-earned':''}" aria-hidden="true">${i<n?'✓':i+1}</span>`).join('')+`<b>${n} / ${deck.length}</b>`;
      el('title').textContent=(quiz?(current%2?'家长答':'孩子答')+' · ':'')+q.name;
      el('task').textContent=q.task;
      choices.forEach((b,i)=>{
        b.textContent=q.options[i];
        b.setAttribute('aria-pressed',String(i===pick));
        b.setAttribute('aria-disabled',String(ok));
      });
      el('feedback').textContent=pick===null?'先选一句，再说理由。':ok?
        (complete?'全部完成！':'答对了！')+q.explain+(complete && quiz?' 把最喜欢的一题讲给家人听吧。':''):'再想一想。'+q.hint;
      el('next').textContent=complete?'再来一轮':quiz?'下一题':'下一幕';
      el('next').disabled=!ok;
    }
    root.addEventListener('click',event=>{
      const b=event.target.closest('button');
      if(!b || b.getAttribute('aria-disabled')==='true')return;
      if(b.hasAttribute('data-mh-choice'))pick=Number(b.dataset.mhChoice);
      else if(b.hasAttribute('data-mh-next') || b.hasAttribute('data-mh-reset')){
        current=b.hasAttribute('data-mh-next')?(current+1)%deck.length:0;
        pick=null;
      }else return;
      show();
      if(pick===null) choices[0].focus({preventScroll:true});
    });
    show();
  }

  const areas=[[105,155],[102,145],[81,106],[114,65],[39,133],[94,33],[106,222]];
  function bodyMap(){
    return `<div class="mh-map"><div class="mh-pair">
      ${[false,true].map(back=>{
        const label=back?'手背一面':'掌心一面';
        const marks=zones.map(({key},i)=>{
          if(back!==[1,3].includes(i))return '';
          const [x,y]=areas[i];
          return `<g transform="translate(${x} ${y})" data-mh-mark="${key}">
            <circle r="18" stroke="white" stroke-width="3"/><text y="7" text-anchor="middle" fill="white" font-weight="bold" font-size="20">${key}</text></g>`;
        }).join('');
        return `<div>${svg(label,'210 253',hand(back)+marks)}<b>${label}</b></div>`;
      }).join('')}</div><div>
        <div class="mh-line">${zones.map(({key,label})=>`<button type="button" data-mh-zone="${key}" aria-pressed="false">${key} · ${label}</button>`).join('')}</div>
        <p class="mh-note" data-mh-feedback role="status">已找到 0 / 7 处。试试先点「内」。</p>
      </div></div>
      <p>流水湿手，抹上肥皂。两手合起来揉搓至少 20 秒，再用流水冲净、擦干。</p>`;
  }
  function mountMap(root){
    const found=new Set();
    root.addEventListener('click',event=>{
      const target=event.target.closest('[data-mh-zone],[data-mh-mark],[data-mh-reset]');
      if(!target)return;
      const key=target.dataset.mhZone || target.dataset.mhMark;
      const zone=zones.find(z=>z.key===key);
      if(zone) found.add(key);
      else found.clear();
      root.querySelectorAll('[data-mh-zone]').forEach(b=>b.setAttribute('aria-pressed',String(found.has(b.dataset.mhZone))));
      root.querySelectorAll('[data-mh-mark]').forEach(g=>g.classList.toggle('mh-done',found.has(g.dataset.mhMark)));
      const left=zones.filter(z=>!found.has(z.key)).map(z=>z.label);
      root.querySelector('[data-mh-feedback]').textContent=`已找到 ${found.size} / 7 处。`+
        (zone?zone.action+(left.length?' 还差'+left.join('、')+'。':' 七处找齐了，轮到家长复述！'):'请重新找一遍。');
    });
  }
  // 原记录的 guess / seen 是另一种观察，保留它们，绝不据此点亮新图。
  const validOpt=id=>Object.hasOwn(options,id)?id:'';
  const cleanText=t=>typeof t==='string'?t:'';
  function cleanRecord(input){
    const old=input && typeof input==='object'?input:{};
    const note=cleanText(old.note);
    const guess=validOpt(old.guess);
    const starGuess=validOpt(old.starGuess);
    return {guess,seen:!!guess && old.seen===true,note,reason:cleanText(old.reason),
      originalNote:Object.hasOwn(old,'originalNote')?cleanText(old.originalNote):note,
      starGuess,starSeen:!!starGuess && old.starSeen===true};
  }
  function notebook(){
    let draft={},temporary=false;
    function read(){
      if(!temporary) try{
        const raw=JSON.parse(localStorage.getItem(storeKey)||'{}');
        if(!raw || typeof raw!=='object' || Array.isArray(raw)) throw Error('invalid');
        draft=raw;
      }catch{temporary=true;}
      return Object.fromEntries(rows.map(({id})=>[id,cleanRecord(draft[id])]));
    }
    function update(id,action,value){
      const state=read();
      if(!Object.hasOwn(state,id))return state;
      const r=state[id];
      if(action==='guess' && validOpt(value)){
        r.starGuess=value;
        r.starSeen=false;
      }else if(action==='reveal' && r.starGuess)r.starSeen=true;
      else if(action==='observe')r.note=cleanText(value);
      else if(action==='reason')r.reason=cleanText(value);
      else return state;
      draft[id]=r;
      if(!temporary) try{localStorage.setItem(storeKey,JSON.stringify(draft));}catch{temporary=true;}
      return state;
    }
    return {read,update,get temporary(){return temporary;}};
  }
  const book=notebook();
  const counts={many:glints.length,middle:6,few:2};
  function outcome(row,record){
    return !record.starSeen?'请先猜，再揭晓。':
      (record.starGuess===row.answer?'和你猜的一样！':'再比比三只手。')+row.result;
  }
  function washSummary(state){
    const done=rows.filter(r=>state[r.id].starSeen).length;
    const written=rows.filter(r=>state[r.id].note.trim() && state[r.id].reason.trim()).length;
    return `已揭晓 ${done} / 3 组 · 两栏都写了 ${written} 组。`+(book.temporary?
      '浏览器存储不可用，记录只在本页保留，刷新会丢失。':'记录只保存在本浏览器。');
  }
  function overview(state){
    if(!rows.every(r=>state[r.id].starSeen))return '';
    return rows.map(r=>`<div>${palm(counts[r.answer],r.result)}<b>${r.name}</b></div>`).join('');
  }
  function washColumn(row,state){
    const {id,name,answer}=row;
    const r=state[id];
    const field=(key,title,value,placeholder)=>`<label>${title}
      <textarea data-mb-act="${key}" data-row="${id}" rows="2" placeholder="${placeholder}" aria-label="${name} · ${title}">${esc(value)}</textarea>
      <span class="mh-written" data-mh-print="${key}">${esc(value)}</span></label>`;
    const legacyLabels={many:'很多',middle:'中等',few:'较少'};
    const legacy=r.guess || r.originalNote?`<details class="mh-older"><summary>查看原版记录</summary>
      <p>${r.guess?'原版猜想「'+legacyLabels[r.guess]+'」，'+(r.seen?'已':'未')+'看原版参考结果。':''}旧猜想与亮片图分开保存。</p>
      ${r.originalNote?`<p class="mh-saved">原笔记　${esc(r.originalNote)}</p>`:''}</details>`:'';
    return `<section data-handwash-row="${id}" aria-label="${name}" class="mh-column">
      <b>${name}</b><div class="mh-palm" data-mh-palm>${r.starSeen?palm(counts[answer],row.result):palm(glints.length,'起点，手上布满亮片')}</div>
      <strong data-mh-phase>${r.starSeen?'结果':'起点'}</strong>
      <div class="mh-line" role="group" aria-label="${name}还剩多少亮片">${Object.entries(options).map(([opt,label])=>
        `<button type="button" data-mb-act="guess" data-row="${id}" data-opt="${opt}" aria-pressed="${r.starGuess===opt}">${label}</button>`).join('')}</div>
      <button type="button" class="mh-reveal" data-mb-act="reveal" data-row="${id}" ${r.starGuess?'':'disabled'}>${r.starSeen?'回看起点':'揭晓结果'}</button>
      <p class="mh-observation" data-mh-result role="status">${outcome(row,r)}</p>
      ${field('observe','我看见',r.note,'手上有什么变化？')}
      ${field('reason','我想是因为',r.reason,'试着解释一下。')}
      ${legacy}
    </section>`;
  }
  function comparison(){
    const state=book.read();
    return `<div data-mb-handwash>
      <p>图中的两种洗法都用流水，揉搓时间同为 20 秒，动作相同。请猜每只手最后剩下的亮片有多少。</p>
      <div class="mh-grid">${rows.map(r=>washColumn(r,state)).join('')}</div>
      <p data-mh-storage role="status">${washSummary(state)}</p>
      <div class="mh-overview" aria-label="三组结果并排看">${overview(state)}</div>
      <div class="mh-note"><b>家长挑战 · 想知道肥皂有什么不同，该比哪两组？</b>
        <div class="mh-line">
          <button type="button" data-mh-pair="different">原样和皂洗</button>
          <button type="button" data-mh-pair="same">清水和皂洗</button>
        </div>
        <p data-mh-feedback role="status">请孩子检查两组的其他条件。</p>
      </div>
      <p>图中只比较虚拟亮片。星星的多少不能换算成除菌率。</p>
    </div>`;
  }
  const startView=(panel,row,start)=>{
    panel.querySelector('[data-mh-palm]').innerHTML=start?palm(glints.length,'起点，手上布满亮片'):palm(counts[row.answer],row.result);
    panel.querySelector('[data-mh-phase]').textContent=start?'起点':'结果';
    panel.querySelector('[data-mb-act="reveal"]').textContent=start?'揭晓结果':'回看起点';
  };
  function mountWash(root){
    const status=state=>root.querySelector('[data-mh-storage]').textContent=washSummary(state);
    root.addEventListener('input',event=>{
      const el=event.target;
      if(!el.matches('textarea[data-mb-act]'))return;
      const {row,mbAct}=el.dataset;
      const state=book.update(row,mbAct,el.value);
      el.closest('[data-handwash-row]').querySelector(`[data-mh-print="${mbAct}"]`).textContent=el.value;
      status(state);
    });
    root.addEventListener('click',event=>{
      const button=event.target.closest('button');
      if(!button || button.disabled)return;
      if(button.dataset.mhPair){
        root.querySelectorAll('[data-mh-pair]').forEach(el=>el.setAttribute('aria-pressed',String(el===button)));
        root.querySelector('[data-mh-feedback]').textContent=button.dataset.mhPair==='same'?
          '找对了。两组的起点、动作和时间相同，主要差别是有没有用肥皂。':
          '再想想。保持原样的一组连水也没用，变化不止一个。';
        return;
      }
      const {row:id,mbAct,opt}=button.dataset;
      const row=rows.find(r=>r.id===id);
      if(!row)return;
      const panel=button.closest('[data-handwash-row]');
      const result=panel.querySelector('[data-mh-result]');
      if(mbAct==='reveal' && panel.querySelector('[data-mh-phase]').textContent==='结果'){
        startView(panel,row,true);
        result.textContent='正在回看起点，已揭晓的记录仍在。';
        return;
      }
      const state=book.update(id,mbAct,opt);
      const current=state[id];
      panel.querySelectorAll('[data-opt]').forEach(el=>el.setAttribute('aria-pressed',String(current.starGuess===el.dataset.opt)));
      panel.querySelector('[data-mb-act="reveal"]').disabled=!current.starGuess;
      startView(panel,row,!current.starSeen);
      result.textContent=outcome(row,current);
      status(state);
      root.querySelector('.mh-overview').innerHTML=overview(state);
    });
  }

  function html(id){
    if(!Object.hasOwn(lessons,id)) return '';
    const info=lessons[id];
    const content=id==='mm5-2'?comparison():id==='mm5-3'?bodyMap():story(id==='mm5-4');
    return `<section class="mh" data-habits="${id}" aria-label="${info.title}">
      <div class="mh-line mh-top"><h4>${info.title}</h4>${id==='mm5-2'?'':'<button type="button" data-mh-reset>重来</button>'}</div>
      <p>${info.intro}</p>${content}
      <details class="mh-more"><summary>示意说明和资料</summary>
      <p>${info.limit}</p>${info.refs.map(k=>`<a href="${sources[k].url}" rel="noopener noreferrer" target="_blank">${sources[k].name} · 需联网 ↗</a>`).join('')}</details>
    </section>`;
  }
  function mount(cards){
    cards.querySelectorAll('[data-habits]').forEach(root=>{
      if(root.dataset.mhMounted)return;
      root.dataset.mhMounted='true';
      const id=root.dataset.habits;
      if(id==='mm5-2') mountWash(root);
      else if(id==='mm5-3') mountMap(root);
      else mountStory(root,id==='mm5-4');
    });
  }
  if(typeof window!=='undefined')window.MicrobeHabits={html,mount};
  if(typeof module!=='undefined')module.exports={html,mount,notebook,cleanRecord,washColumn,picture,outcome,overview};
})();
