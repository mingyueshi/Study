/* 只更新图与反馈，不替换控件，拖动、键盘与屏幕阅读器可连续操作。 */
'use strict';
(() => {
  const common = typeof module!=='undefined';
  const {labs,scenes,roles,air,night,stages}=common?require('./body-rhythm-data.js'):window.BodyRhythmData;
  const times=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
  const svg=(w,h,alt,art)=>`<svg data-reading-preserve viewBox="0 0 ${w} ${h}" role="img" aria-label="${alt}" stroke-linejoin="round" stroke-linecap="round">${art}</svg>`;
  const tag=(x,y,t,color='#184654',size=19)=>`<text x="${x}" y="${y}" text-anchor="middle" font-weight="700" font-size="${size}" fill="${color}">${t}</text>`;
  const dot=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  const particle=(x,y,s=1)=>`<g transform="translate(${x} ${y}) scale(${s})">
    <path d="M0-21 6-8 21-6 10 5 13 20 0 13-13 20-10 5-21-6-6-8Z" fill="#ffb441" stroke="#a64d24" stroke-width="3"/>
    <path d="M-9-3-3-4 0-10" stroke="#ffeba1" stroke-width="3" fill="none"/></g>`;
  const pattern=()=>times(21,i=>dot((i*53+47)%448,(i*43+7)%240,i%4+2,'#fff'));
  function wall(solved) {
    let art=`<rect width="448" height="240" fill="#cfefec"/>${pattern()}
      <path d="M0 99H448V240H0Z" fill="#ffe1c3"/>
      <path d="M0 100H448" stroke="#b95c31" stroke-width="8"/>`;
    ['#ed994f','#e77958','#ce6263','#b35173'].forEach((color,i)=>{
      art+=times(7,j=>{
        const x=j*83-(i%2?44:17);
        return `<rect x="${x}" y="${108+i*34}" width="79" height="31" rx="14" fill="${color}"/>
          ${i>0?`<ellipse cx="${x+40}" cy="${123+i*34}" rx="13" ry="8" fill="#723355" opacity=".5"/>`:''}`;
      });
    });
    return art+times(3,i=>particle(91+133*i,solved?43:30+(i%2)*18))+
      (solved?times(3,i=>`<path d="M${91+133*i} 69v17m-8-6 8 6 8-6" fill="none" stroke="#c7561d" stroke-width="5"/>`):'');
  }
  function engulf(solved) {
    const vessel=solved?'M91 102Q87 57 136 49T210 33Q290 4 332 77T318 184Q295 218 220 211T137 214Q51 178 91 102Z':
      'M91 102Q87 57 136 49T210 33Q281 7 302 50Q311 65 282 66Q218 67 230 122Q234 156 309 145Q360 142 316 181Q287 222 221 211T137 214Q51 178 91 102Z';
    const x=solved?270:299;
    return `<rect width="448" height="240" fill="#f8e4d8"/>${pattern()}
      <path d="${vessel}" fill="#b9aeef" stroke="#5a5195" stroke-width="5"/>
      <path d="M122 153Q86 112 135 91Q192 83 171 121T198 154Q225 175 192 188T122 153Z" fill="#6c52a3" stroke="#53418b" stroke-width="4"/>
      ${times(8,i=>dot(125+i*19,64+(i%4)*5,i%3+3,'#8470bd'))}
      ${solved?dot(x,104,39,'#eae5fa'):''}${particle(x,104,1.15)}`;
  }
  function remember(solved) {
    const cell=x=>`<g>${dot(x,141,51,'#3d799c')}${dot(x,141,46,'#87d4e7')}${dot(x-11,143,29,'#45649a')}
      ${dot(x-19,133,8,'#829ad3')}${particle(x+27,134,.53)}</g>`;
    return `<rect width="448" height="240" fill="#daf1fa"/>${pattern()}
      <path d="M224 12V225" stroke="#96b4c2" stroke-dasharray="3 9" stroke-width="3"/>
      <path d="M179 140H264m-10-11 10 11-10 11" stroke="#23607c" fill="none" stroke-width="5"/>
      ${[108,340].map(x=>particle(x,48)+cell(x)).join('')}
      ${solved?'<path d="M340 74v9m-46-35h11m70 0h11m-12-28-6 7m-56-1-7-7" stroke="#b0501a" stroke-width="5"/>':''}
      ${tag(108,221,'第一次')+tag(340,221,'再次遇见')}`;
  }
  function immunity({index,choice}) {
    const scene=scenes[index], solved=choice===scene.answer;
    const last=index===scenes.length-1;
    const note=solved?(last?'配对完成！':'配对成功！')+scene.detail:
      choice?'再看一眼。'+scene.hint:'读一读线索，再看看画面。';
    const alt=solved?scene.detail:scene.alt;
    const art={wall, eat:engulf, memory:remember}[scene.answer](solved);
    return {figure:svg(448,240,alt,art),note,solved,question:`第 ${index+1} 幅 · ${scene.question}`};
  }

  // 两边都画同样的表皮、真皮和汗腺，游标改变时只改变剩余水量、离开的热量示意。
  function crossSection(kind,step,x) {
    const {label,remaining}=air[kind],n=remaining[step],start=remaining[0];
    const drops=times(start,i=>{
      const cx=19+i*34;
      if([5,0,3,1,4,2].indexOf(i)>=n) return `<g transform="translate(${cx} 91)">
        <path d="M0 0c-8-12 9-16 0-29m-6 8 6-8 8 5" fill="none" stroke="#bc4a21" stroke-width="3.5"/></g>`;
      return `<g transform="translate(${cx} 93)"><path d="M0-24C-4-18-11-12-11-6A11 8 0 0 0 11-6Q11-14 0-24Z" fill="#50c4ee" stroke="#146388" stroke-width="2.5"/><path d="M-5-6l1-4" stroke="white" stroke-width="3"/></g>`;
    });
    const duct='M86 99 Q75 110 86 115T86 131L86 153C46 159 45 193 86 194S123 162 102 164S70 190 60 178 80 135 115 162 92 200 80 180 107 174 118 184';
    return `<g transform="translate(${x} 0)">
      <rect width="208" height="222" rx="16" fill="${kind==='dry'?'#feefd1':'#d2eff6'}"/>
      ${tag(104,25,label,'#244a57',21)}
      ${tag(104,51,`剩 ${n} 滴`,'#195876',20)}
      <path d="M0 98H208V209Q208 222 195 222H13Q0 222 0 209Z" fill="#f7ae84"/>
      <path d="M0 98H208V122Q190 111 174 122T139 122T104 122T69 122T34 122T0 122Z" fill="#df7861"/>
      <path d="M2 98H206" stroke="#a95433" stroke-width="4"/>
      ${times(14,i=>dot(12+(i*34)%193,139+(i*23)%74,4,'#ffd7b1'))}
      ${['#8c5262','#ffdad4','#7fcdda'].map((color,i)=>`<path d="${duct}" stroke="${color}" stroke-width="${10-i*3}" fill="none"/>`).join('')}
      <path d="M109 155L129 146h9" stroke="#823e30" stroke-width="2" fill="none"/>
      ${tag(166,152,'汗腺','#6b3026',20)}${drops}</g>`;
  }
  function skin({step,humidity}) {
    const left=air.dry.remaining[step],right=air[humidity].remaining[step];
    const note=step===0?'蓝滴代表汗。两边刚开始时一样多，试试往后走。':
      left===right?'空气一样干燥，图中两边蒸发得一样快。把右边改成较潮湿再看。':
      '左边汗滴剩得少，蒸发得更多。水蒸发时会吸收热，橙色箭头表示带走的热。空气潮湿时，汗水较难蒸发。';
    const alt=`左边较干燥，剩 ${left} 滴汗。右边${air[humidity].label}，剩 ${right} 滴汗。两侧均有通往表面的汗腺。`;
    return {figure:svg(428,222,alt,crossSection('dry',step,0)+crossSection(humidity,step,220)),note,
      question:step===0?'起点 · 两边各 6 滴':`第 ${step} 格 · 左 ${left} 滴，右 ${right} 滴`};
  }


  function countStage(id) {
    const half=night.length/2;
    const count=list=>list.filter(key=>key===id).length;
    return [count(night.slice(0,half)),count(night.slice(half))];
  }
  function sleep({position,focus}) {
    const key=night[position-1],stage=stages[key],half=night.length/2;
    const part=position>half?'后半夜':'前半夜';
    const question=`第 ${position} 格 · ${part} · ${stage.label}`;
    const row={rem:98,light:146,deep:194};
    const color={rem:'#ffd473',light:'#6ce0c9',deep:'#bcafff'};
    const path=night.map((s,i)=>`${i?'V':'M90 ' }${row[s]}h11`).join('');
    const moon=90+(position-.5)*11;
    const art=`<rect width="466" height="262" rx="22" fill="#1e3056"/>
      ${times(28,i=>dot((i*43+35)%454,9+i*11%53,i%3+1,i%2?'#637eb1':'#fdedd3'))}
      <path d="M0 67Q40 24 89 59T192 60Q213 44 231 55Q296 21 334 53T466 55V74H0Z" fill="#334e81"/>
      <path d="M0 74Q58 38 115 69T243 63T358 69T466 66V81H0Z" fill="#274369"/>
      <path d="M266 84V219" stroke="#91acc6" stroke-dasharray="5 4" stroke-width="2"/>
      ${Object.keys(stages).map(k=>tag(44,row[k]+6,stages[k].label,color[k],19)+`<path d="M90 ${row[k]}h352" stroke="#495b7f" stroke-width="1.5"/>`).join('')}
      <path d="${path}" fill="none" stroke="#8297b5" stroke-width="3"/>
      ${night.map((s,i)=>`<rect x="${90+i*11}" y="${row[s]-10}" width="10" height="20" rx="3" fill="${color[s]}" opacity="${focus && s!==focus ? 0.32 : 1}"/>`).join('')}
      <path d="M${moon} 51V213" stroke="#fff" stroke-width="2.5" stroke-dasharray="4 4"/>
      <circle cx="${moon}" cy="${row[key]}" r="12" stroke="white" stroke-width="3" fill="#1e3056"/>
      ${dot(moon,row[key],6,color[key])}
      <path d="M${moon} 49a20 20 0 1 1 8-38q-16 27 11 25A20 20 0 0 1 ${moon} 49Z" fill="#ffe4a0"/>
      ${tag(177,245,'前半夜','#f3f1f4',21)+tag(356,245,'后半夜','#f3f1f4',21)}`;
    let note=stage.detail;
    if(focus){
      const [early,late]=countStage(focus);
      note=`图中${focus==='deep'?'深睡':'快速眼动睡眠'}在前半夜占 ${early} 格，后半夜占 ${late} 格。点亮另一排比一比。`;
    }
    return {figure:svg(466,262,question+'。横向表示时间，上中下三排是快速眼动、浅睡和深睡。',art),question,note};
  }
  function initial(id) {
    switch (id) {
      case 'immunity':return {index:0,choice:''};
      case 'skin':return {step:0,humidity:'humid'};
      case 'sleep':return {position:1,focus:''};
    }
  }
  const charts={immunity,skin,sleep};
  function update(id,state,action,value) {
    if (action==='reset') return initial(id);
    if (id==='immunity') {
      const solved=state.choice===scenes[state.index].answer;
      if(action==='role' && !solved && Object.hasOwn(roles,value)) return {...state,choice:value};
      if(action==='next' && solved) return {index:(state.index+1)%scenes.length,choice:''};
    }
    if (id==='skin') {
      if(action==='air' && Object.hasOwn(air,value)) return {...state,humidity:value};
      if(action==='step') return {...state,step:(state.step+1)%4};
      if(action==='heat' && Number.isInteger(+value) && +value>=0 && +value<=3) return {...state,step:+value};
    }
    if (id==='sleep') {
      if(action==='find' && ['deep','rem'].includes(value)) return {...state,focus:state.focus===value?'':value};
      if(action==='move' && ['-1','1'].includes(value)) return update(id,state,'night',state.position+Number(value));
      if(action==='night' && Number.isInteger(+value) && +value>0 && +value<=night.length) return {...state,position:+value};
    }
    return state;
  }
  const button=(action,value,label)=>`<button type="button" data-brh-${action}="${value}">${label}</button>`;
  const slider=(key,label,min,max)=>`<label>${label}<input data-brh-${key} type="range" min="${min}" max="${max}" step="1" value="${min}"></label>`;
  function controls(id) {
    if(id==='immunity')return `<div class="brh-buttons">${['eat','memory','wall'].map(k=>button('role',k,roles[k])).join('')}</div>${button('next','','下一幅 →')}`;
    if(id==='skin')return `${slider('heat','一起往后看',0,3)}
      <div class="brh-buttons">${button('step','','往后走一格')}</div>
      <b>右边的空气</b><div class="brh-buttons">${Object.keys(air).map(k=>button('air',k,air[k].label)).join('')}</div>`;
    return `${slider('night','移动月亮',1,night.length)}
      <div class="brh-buttons">${button('move','-1','← 前一格')+button('move','1','后一格 →')}</div>
      <div class="brh-buttons">${button('find','deep','找深睡')+button('find','rem','找快速眼动')}</div>`;
  }
  function html(id){
    if(!Object.hasOwn(labs,id))return '';
    const lab=labs[id];
    return `<section class="brh-lab" aria-label="${lab.title}">
      <div class="brh-heading"><h2>${lab.title}</h2>${button('reset','','重来')}</div>
      <p>${lab.prompt}</p>
      <div class="brh-work">
        <div data-brh-figure></div>
        <div class="brh-console"><strong data-brh-question></strong>${controls(id)}</div>
      </div>
      <p data-brh-feedback role="status"></p>
      <details><summary>怎么看这幅图</summary><p>${lab.limit}</p>
      <a target="_blank" rel="noopener noreferrer" href="${lab.url}">${lab.source}（英文，需联网）↗</a></details>
    </section>`;
  }
  function mount(root) {
    const id=root.dataset.bodyActivity;
    if(!Object.hasOwn(labs,id))return;
    root.innerHTML=html(id);
    let state=initial(id);
    const get=k=>root.querySelector('[data-brh-'+k+']');
    function paint() {
      const {figure,note,question,solved}=charts[id](state);
      get('figure').innerHTML=figure;
      get('feedback').textContent=note;
      get('question').textContent=question;
      for(const b of root.querySelectorAll('button')) {
        const {brhRole,brhAir,brhFind,brhMove}=b.dataset;
        if(brhMove)b.setAttribute('aria-disabled',String(state.position===(brhMove==='1'?night.length:1)));
        if(brhRole || brhAir || brhFind) {
          b.setAttribute('aria-pressed',String((brhRole||brhAir||brhFind)===(state.choice||state.humidity||state.focus)));
          if(brhRole)b.setAttribute('aria-disabled',String(solved));
        }
      }
      if(id==='immunity') {
        get('next').disabled=!solved;
        get('next').textContent=state.index===scenes.length-1?'再来一轮':'下一幅 →';
      } else {
        const slider=get(id==='skin'?'heat':'night');
        slider.value=state.step??state.position;
        slider.setAttribute('aria-valuetext',question);
        if(id==='skin')get('step').textContent=state.step===3?'退回起点':'往后走一格';
      }
    }
    function handle(event) {
      const el=event.target.closest(event.type==='click'?'button':'input');
      if(!el)return;
      const action=['role','next','air','step','heat','move','night','find','reset'].find(k=>el.hasAttribute('data-brh-'+k));
      if(!action)return;
      state=update(id,state,action,event.type==='click'?el.getAttribute('data-brh-'+action):el.value);
      paint();
      if(action==='next')get('role').focus({preventScroll:true});
    }
    root.addEventListener('click',handle);
    root.addEventListener('input',handle);
    paint();
  }
  if(common)module.exports={initial,update,charts,html,countStage};
  else document.querySelectorAll('[data-body-activity]').forEach(mount);
})();
