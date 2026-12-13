/* 免疫与疫苗。画面由当前课的选择决定，没有自动播放和跨页存储。 */
'use strict';
(() => {
  const common = typeof module!=='undefined';
  const data = common ? require('./microbe-defense-data.js') : window.MicrobeDefenseData;
  if(!data) return;
  const {lessons,sources,layers,cells,roles,story,claims,people}=data;
  const pages={
    'mm4-1':{key:'layer',options:layers},
    'mm4-2':{key:'cell',options:cells,questions:roles},
    'mm4-3':{key:'step',options:story},
    'mm4-4':{key:'evidence',options:{read:'卡上能读出',infer:'证据还不够'},questions:claims},
    'mm4-5':{key:'person',options:people},
  };
  const initial=()=>({choice:'',seen:[],index:0,answer:''});
  function update(id,s,key,value){
    const page=pages[id];
    if(key==='reset') return initial();
    const q=page.questions?.[s.index];
    if(key==='next' && q && s.answer===q.answer){
      return s.index+1<page.questions.length?{...s,index:s.index+1,answer:''}:initial();
    }
    if(page.key!==key||!Object.keys(page.options).includes(value)) return s;
    if(q) return s.answer===q.answer ? s : {...s,answer:value};
    return {...s,choice:value,seen:Array.from(new Set([...s.seen,value]))};
  }

  const svg=(name,art,w=440,h=240)=>`<svg viewBox="0 0 ${w} ${h}" data-reading-preserve ${name?`role="img" aria-label="${name}"`:'aria-hidden="true"'}>${art}</svg>`;
  const repeat=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('');
  const at=(x,y,scale,drawing)=>`<g transform="translate(${x} ${y}) scale(${scale})">${drawing}</g>`;
  const star=`<path d="M0-25L8-9 24-7 12 5 15 22 0 14-15 22-12 5-24-7-8-9Z" fill="#ffbd53" stroke="#ad5223" stroke-width="3.5" stroke-linejoin="round"/>`;
  const antibody=angle=>`<path transform="rotate(${angle})" d="M0 18V-1L-13-17M0-1L13-17" fill="none" stroke-linecap="round" stroke-width="8" stroke="#8050ac"/>`;
  const field=`<rect width="440" height="240" fill="#e4f4f8"/><path d="M0 154Q78 209 222 152T440 161V240H0Z" fill="#d4ecf6"/>
    <g fill="none" stroke="#beddeb" stroke-width="2">${repeat(16,i=>`<circle cx="${i*73%440}" cy="${i*61%240}" r="${i%4*3+5}"/>`)}</g>`;
  const flecks=`<g fill="#fff" opacity=".73"><circle cx="-24" cy="-21" r="5"/><circle cx="-13" cy="-30" r="3"/>
    <circle cx="26" cy="11" r="4"/><circle cx="-24" cy="18" r="3"/></g>`;
  const lymph=(memory=false)=>`<circle r="45" fill="#87e0d6" stroke="#1b766f" stroke-width="3"/>
    <path d="M-30 1C-30-35 10-40 25-15C6-12 6 8 21 16C0 40-30 27-30 1" fill="#527ac0"/>
    <circle cx="23" cy="0" r="8" fill="#3db7a7"/>${flecks}
    ${memory?'<circle cx="33" cy="-28" r="22" fill="#254674"/><path d="M32-44Q16-40 18-25T49-22Q27-23 32-44" fill="#ffe38e"/>':''}`;
  const eater=`<path d="M-48-8Q-61-32-39-30C-10-26-31-59-1-53C15-50 6-29 36-41Q51-44 39-31Q24-13 47-7Q57-5 51 6Q37 21 42 33Q43 48 16 39C1 37 0 63-16 50Q-24 30-41 35Q-58 30-43 11Z" fill="#92dbf1" stroke="#26699b" stroke-width="3"/>
    <path d="M-28-15C-12-35 17-21 6-9C-14-5-4 14-16 17Q-34 13-28-15" fill="#6570bd"/>
    <circle cx="22" cy="12" r="16" fill="#eef9ff" stroke="#4585a4" stroke-width="2"/>
    <path d="M16 6l10 2-3 9-9-3Z" fill="#d78d42"/><circle cx="11" cy="-24" r="5" fill="#4f91ba"/>${flecks}`;
  const plasma=`<ellipse rx="40" ry="49" fill="#e2c2f7" stroke="#8861ab" stroke-width="3"/>
    <circle cx="-8" cy="16" r="23" fill="#865fae"/><g fill="none" stroke="#9e6ec7" stroke-width="4" stroke-linecap="round">
    <path d="M-23-17Q15-38 24-7M-16-10Q16-24 23 0M-14-29Q7-40 19-28"/></g>${flecks}`;
  const cellPics={eater,helper:lymph(),plasma:plasma+at(39,-34,.58,antibody(29))+at(44,11,.47,antibody(48))};
  function layerArt(key) {
    const wall=repeat(4,j=>repeat(7,i=>{
      const x=i*81-(j%2?36:79),y=j*35+96;
      return `<rect x="${x}" y="${y}" width="78" height="32" rx="14" fill="${['#f7c077','#ed956c','#e87c73','#d56774'][j]}"/>
        <ellipse cx="${x+39}" cy="${y+16}" rx="10" ry="6" fill="#97394d" opacity="${j===0?0:.38}"/>`;
    }));
    const germs=repeat(5,i=>at(47+85*i,41+22*(i%2),.7,`<g transform="rotate(${i*57})"><rect x="-30" y="-14" rx="14" width="60" height="28" fill="#7fc6ad" stroke="#16755d" stroke-width="4"/><path d="M-18 0Q-11-8-6 0T6 0T18 0" stroke="#24685c" fill="none" stroke-width="3"/></g>`));
    const picture={
      barrier:germs+'<path d="M0 90H440" stroke="#a7503e" stroke-width="5"/>'+wall,
      patrol:at(198,123,1.95,eater)+at(334,74,1,'<path d="M-14-9L15-14L7 14L-11 7Z" fill="#d78d42"/>')+
        '<circle cx="360" cy="146" r="14" fill="#eabc63"/><path d="M299 30L321 35L358 18" stroke="#67a8c4" fill="none" stroke-width="4" stroke-linecap="round"/>',
      memory:at(128,122,1.55,lymph(true))+at(327,110,1.2,star)+at(281,149,1.2,antibody(45))+at(373,62,.92,antibody(219)),
    };
    return svg(layers[key].alt,field+picture[key]);
  }
  function book(key) {
    const spread=[
      at(104,119,1.35,star)+at(224,153,1.03,lymph())+at(338,76,1.08,lymph()),
      at(92,84,.96,lymph())+at(223,143,1.25,lymph(true))+at(343,86,.93,lymph(true)),
      at(88,83,1.04,lymph(true))+at(201,160,1.02,plasma)+at(356,98,1.35,star)+
        at(294,141,1,antibody(50))+at(344,164,.88,antibody(9))+at(296,62,.95,antibody(121))+at(243,63,.77,antibody(50)),
    ];
    return svg(story[key].alt,field+spread[key]);
  }
  function thermometer(){
    return svg('虚构记录，15 时，体温 38.3 摄氏度',field+`
      <rect x="40" y="43" width="360" height="159" rx="24" fill="#abcfe6"/>
      <rect x="40" y="35" width="360" height="160" rx="24" fill="#fff" stroke="#386987" stroke-width="4"/>
      <path d="M100 70a13 13 0 0 0-26 0v67a22 22 0 1 0 26 0Z" fill="#f9fbfd" stroke="#3b6582" stroke-width="4"/>
      <path d="M87 86V151" stroke="#e26d6a" stroke-width="11" stroke-linecap="round"/><circle cx="87" cy="154" r="15" fill="#e26d6a"/>
      <rect x="139" y="91" width="231" height="79" rx="11" fill="#d8f3e5"/>
      <g text-anchor="middle" fill="#1b564b" font-weight="750"><text x="254" y="78" font-size="26">记录时间　15 时</text>
      <text x="254" y="149" font-size="48">38.3 ℃</text></g>`);
  }
  function portrait(id){
    const [hair,skin,coat,bg]={
      lin:['#443d59','#f5bf89','#399988','#dbf7e7'],an:['#49364a','#eda77d','#8a70c2','#eee7ff'],qiao:['#48384e','#f8d3aa','#dd8441','#fff0cc'],
    }[id];
    const glasses=id==='qiao',tails=id==='an';
    return svg('',`<rect width="140" height="155" rx="14" fill="${bg}"/>
      <circle cx="118" cy="31" r="13" fill="#fff" opacity=".72"/><circle cx="22" cy="119" r="12" fill="#fff" opacity=".8"/>
      ${tails?`<path fill="${hair}" d="M31 39Q2 31 7 65L1 80Q24 82 35 61M109 39Q138 31 133 65L139 80Q116 82 105 61"/>`:''}
      <path d="M28 155Q31 108 70 108T112 155Z" fill="${tails?'#fff':coat}"/>
      ${tails?`<path d="M46 118V154H94V118M47 137H94V152H47Z" stroke="${coat}" stroke-width="10" fill="none"/>`:
      glasses?'<path d="M53 114L70 140L87 114" fill="#fff"/>':'<path d="M37 129H103M33 144H107" stroke="#d1f9ee" stroke-width="6"/>'}
      <rect x="59" y="94" width="22" height="27" rx="10" fill="${skin}"/>
      <ellipse cx="70" cy="60" rx="47" ry="49" fill="${hair}"/>
      <g fill="${skin}"><circle cx="28" cy="76" r="9"/><circle cx="112" cy="76" r="9"/>
        <path d="M29 64Q66 54 80 34Q94 53 111 60V78C111 125 29 125 29 78Z"/></g>
      <g fill="#352f44"><circle cx="51" cy="72" r="4"/><circle cx="89" cy="72" r="4"/></g>
      ${glasses?'<g fill="none" stroke="#274967" stroke-width="4"><circle cx="51" cy="72" r="14"/><circle cx="89" cy="72" r="14"/><path d="M65 72H75"/></g>':''}
      <path d="M61 91Q70 99 79 91" stroke="#993f41" stroke-width="3.5" stroke-linecap="round" fill="none"/>
      <path d="M30 43Q36 26 53 23" stroke="#fff" opacity=".23" stroke-linecap="round" stroke-width="6"/>`,140,155);
  }
  function picture(key,s){
    if(key==='layer')return layerArt(s.choice||'barrier');
    if(key==='step')return book(s.choice||'0');
    if(key==='evidence')return thermometer();
    return '';
  }
  function choices(key,options){
    return Object.entries(options).map(([k,label])=>{
      const icon=key==='person'?portrait(k):key==='cell'?svg('',`<rect width="140" height="140" rx="14" fill="#edf6fb"/>${at(70,70,1.08,cellPics[k])}`,140,140):'';
      return `<button type="button" data-md-${key}="${k}">${icon}${label.label||label}</button>`;
    }).join('');
  }
  function view(id,s){
    const {key,options,questions}=pages[id];
    if(questions){
      const q=questions[s.index];
      const right=s.answer===q.answer;
      const progress=`第 ${s.index+1} / ${questions.length} 题`;
      return {selected:s.answer,progress,question:q.question,right,
        note:right?'找到了！'+q.why:s.answer?'再想想。'+q.hint:'先说理由，再做选择。猜错了可以再试。',
        next:s.index+1===questions.length?'再来一轮':'下一题'};
    }
    const selected=s.choice || (key==='person'?'':Object.keys(options)[0]);
    const active=options[selected];
    const progress=key==='step'?`第 ${Number(selected)+1} / 3 页`:
      `已看 ${new Set(key==='layer'?['barrier',...s.seen]:s.seen).size} / 3`;
    return {selected,progress,note:active?(key==='person'?active.label+'说「'+active.note+'」':active.note):'先听谁的故事？请选择一位朋友。'};
  }
  function identities(){
    return `<details class="md-compare"><summary>对照两张身份卡</summary><div>
      <p>${svg('',at(60,60,1,plasma),120,120)}<b>浆细胞</b>一种细胞，能制造抗体。</p>
      <p>${svg('',at(60,60,2.2,antibody(0)),120,120)}<b>抗体</b>一种蛋白质，能结合特定目标。</p>
    </div></details>`;
  }
  function html(id){
    const l=lessons[id];
    if(!l) return '';
    const {key,options,questions}=pages[id];
    const state=initial(),first=view(id,state),art=picture(key,state);
    return `<section class="md-lab" data-defense="${id}" aria-label="${l.title}">
      <div class="md-top"><strong>${l.title}</strong><button type="button" data-md-reset>重来</button></div>
      <p>${l.task}</p>
      <div class="md-body md-${key}">
        ${art?`<div data-md-art>${art}</div>`:''}
        <div class="md-panel">
          <div class="md-line"><b data-md-progress>${first.progress}</b>
          ${questions?'<button type="button" data-md-next disabled>下一题</button>':''}</div>
          ${questions?`<p data-md-question>${first.question}</p>`:''}
          <div class="md-options" role="group" aria-label="${l.title}">${choices(key,options)}</div>
        </div>
      </div>
      <p data-md-note role="status">${first.note}</p>
      ${key==='cell'?identities():''}
      <details><summary>图示说明与资料</summary><p>${l.limit}</p>
        ${l.refs.map(ref=>{const src=sources[ref];return `<a href="${src.url}" target="_blank" rel="noopener noreferrer">${src.name}（${src.zh?'中文':'英文'}，需联网）↗</a>`;}).join('')}
      </details>
    </section>`;
  }

  function mount(box){
    box.querySelectorAll('[data-defense]').forEach(root=>{
      if(root.dataset.mdMounted) return;
      root.dataset.mdMounted='1';
      const id=root.dataset.defense;
      const {key,questions}=pages[id];
      const one=s=>root.querySelector(s);
      const buttons=[...root.querySelectorAll('.md-options button')];
      let state=initial();
      function show(redraw){
        const v=view(id,state);
        if(redraw && (key==='step'||key==='layer')) one('[data-md-art]').innerHTML=picture(key,state);
        one('[data-md-progress]').textContent=v.progress;
        one('[data-md-note]').textContent=v.note;
        if(questions){
          one('[data-md-question]').textContent=v.question;
          one('[data-md-next]').disabled=!v.right;
          one('[data-md-next]').textContent=v.next;
        }
        buttons.forEach(b=>{
          const selected=b.getAttribute('data-md-'+key)===v.selected;
          b.setAttribute('aria-pressed',String(selected));
          if(questions) b.setAttribute('aria-disabled',String(v.right));
          b.classList.toggle('md-retry',Boolean(selected && questions && !v.right));
        });
      }
      root.addEventListener('click',event=>{
        const b=event.target.closest('button');
        if(!b||b.disabled||b.getAttribute('aria-disabled')==='true')return;
        const action=b.hasAttribute('data-md-reset')?'reset':b.hasAttribute('data-md-next')?'next':key;
        state=update(id,state,action,b.getAttribute('data-md-'+key));
        show(true);
        if(action==='next') buttons[0].focus({preventScroll:true});
        else if(action==='reset' && key==='cell') one('.md-compare').open=false;
        else if(questions && state.answer===questions[state.index].answer) one('[data-md-next]').focus({preventScroll:true});
      });
      show(false);
    });
  }
  if(typeof window!=='undefined') window.MicrobeDefense={html,mount};
  if(common) module.exports={html,initial,update,view,picture};
})();
