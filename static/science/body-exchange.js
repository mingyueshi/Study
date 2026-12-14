/* 三课的画面和说明由同一状态绘制。只在本课操作，不写浏览器存储。 */
'use strict';
(() => {
  const common=typeof module!=='undefined';
  const labs=common?require('./body-exchange-data.js'):window.BodyExchangeData;
  const button=(key,value,text)=>`<button type="button" data-bx-${key}="${value}">${text}</button>`;
  const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const dot=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  const label=(x,y,s,c='#264357',size=20)=>`<text x="${x}" y="${y}" text-anchor="middle" font-size="${size}" font-weight="750" fill="${c}">${s}</text>`;
  const path=(d,stroke,width,fill='none')=>`<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  const at=(x,y,item,scale=1)=>`<g transform="translate(${x} ${y}) scale(${scale})">${item}</g>`;
  const svg=(h,alt,drawing)=>`<svg viewBox="0 0 450 ${h}" role="img" aria-label="${alt}" data-reading-preserve stroke-linejoin="round" stroke-linecap="round">${drawing}</svg>`;
  const hex=path('M0 -12L11 -6V6L0 12L-11 6V-6Z','#9b570d',2,'#ffcb42')+path('M-6 -3L0 -7L4 -5','#fff6bc',2);
  const signal=`<rect x="-14" y="-10" width="28" height="20" rx="4" fill="#5dbef3" stroke="#215684" stroke-width="2"/>`+
    path('M-12-8L0 1L12-8','#215684',2,'#def5ff');
  const muscle=path('M-76 0Q-60-28-6-28Q45-29 76-2Q48 27-6 26Q-55 26-76 0Z','#a4434c',3,'#ec777a')+
    repeat(4,i=>path(`M-55 ${-8+6*i}Q-20 ${-22+14*i} 54 ${-8+5*i}`,'#ffb5a0',3))+
    repeat(6,i=>path(`M${-37+14*i} -14l4 28`,'#c75660',2));
  const pancreas=path('M-31 20Q-57 25-70 16Q-83 5-75-10Q-70-24-59-19Q-50-36-34-25Q-27-31-15-24Q-6-30 6-21Q28-30 38-21Q51-23 58-16Q79-18 77-5Q78 5 54 6Q49 13 30 7Q19 19 3 11Q-5 19-16 13Z','#a6652a',3,'#ffc470')+
    path('M-59 9Q-47-4-15-6L56-7M-52 3L-50-11M-39-3L-34 8M-27-4L-23-14M22-7L18-16M44-8L40-1','#ce803e',3)+
    repeat(8,i=>dot(-57+i*15,-14+18*(i%2),4,'#ffe19f'));
  function signalArt(step,track){
    const sugar=track==='glucose';
    const {glucose,insulin}=step;
    const vessel=path('M22 138H428','#b95e68',89)+path('M22 138H428','#ffe2df',82)+
      path('M20 109H430','#fff8f1',6);
    const arrows=path('M163 64v23m-8-8l8 8 8-8','#23628c',4)+
      path('M286 187v27m-8-8l8 8 8-8','#a05511',4);
    return svg(274,step.label+'，血液中黄色六边形表示葡萄糖，蓝色信封表示胰岛素。'+step[track+'Text'],
      `<rect width="450" height="274" fill="#f5f2fe"/>`+
      at(156,43,pancreas)+label(271,42,'胰腺')+label(295,70,'释放胰岛素','#20618f')+
      at(283,246,muscle,.9)+label(166,249,'肌肉')+label(168,211,'摄取葡萄糖','#925400')+
      vessel+label(45,145,'血液','#983d4b')+arrows+
      `<g opacity="${sugar?1:.45}">${repeat(glucose,i=>at(92+i*37,124,hex,sugar?1.13:.91))}</g>
       <g opacity="${sugar?.45:1}">${repeat(insulin,i=>at(105+i*55,160,signal,sugar?.85:1.03))}</g>`);
  }

  const rbc=`<ellipse rx="15" ry="12" fill="#e84955" stroke="#9c2f47" stroke-width="2"/>
    <ellipse rx="8" ry="5.5" fill="#ae3041"/>`+path('M-9 6q8 6 18 0','#ff8b87',3);
  const drop=path('M0-16C-5-9-13-2-13 5A13 13 0 1 0 13 5C13-2 5-9 0-16Z','#196193',2,'#4ebefa')+
    path('M-7 2Q-10 7-4 11','#e3faff',3);
  const tube=(d,blue)=>path(d,blue?'#5289a6':'#b45866',44)+path(d,blue?'#bde7f7':'#ffc8ca',38);
  const miniArrow=(x,y,angle=0)=>`<g transform="translate(${x} ${y}) rotate(${angle})">${path('M-9 0H9M2-7l7 7-7 7','#29586e',3)}</g>`;
  function routeArt(index,level) {
    const step=labs.urinary.steps[index];
    const branch=step.route[level-1];
    const [x,y]=({stay:[399,76],pass:[265,215],return:[314,76],out:[398,221]})[branch]||[39,76];
    const segments={stay:'M179 76H399',pass:'M125 133V180Q125 215 158 215H265',
      return:'M265 215V76H314',out:'M265 215H367'};
    const traces=step.route.slice(0,level).map(key=>path(segments[key],key==='stay'?'#ca4e60':'#288cbc',8)).join('');
    const active=at(x,y,dot(0,0,24,'#fffcee')+'<circle r="24" stroke="#bc7613" stroke-width="3" fill="none"/>'+(index===0?rbc:drop));
    const alt=step.label+'。'+(level===step.route.length?step.note:level?step.clue:'出发点是肾小球前的血液。');
    return svg(293,alt,
      `<rect width="450" height="293" fill="#eef8fd"/>`+
      label(129,27,'肾小球')+label(362,32,'血液流出','#923740')+label(52,128,'血液','#923740')+
      label(155,270,'肾小管')+label(211,162,'收回','#1a648b')+label(334,186,'输尿管','#1a648b')+label(399,276,'膀胱')+
      tube('M126 107V180Q126 215 158 215H373',true)+
      '<path d="M265 198V101" stroke="#559bbd" stroke-width="9" stroke-dasharray="3 13"/>'+
      tube('M26 76H424',false)+
      path('M69 82Q70 141 125 141Q180 141 182 82','#5289a6',4,'#bde7f7')+
      path('M78 76C68 44 119 34 132 60S174 65 163 92S123 120 113 93S114 48 151 54S162 121 116 115S74 86 87 66S159 66 154 84S105 98 105 69','#b34455',16)+
      path('M78 76C68 44 119 34 132 60S174 65 163 92S123 120 113 93S114 48 151 54S162 121 116 115S74 86 87 66S159 66 154 84S105 98 105 69','#ff8b8b',9)+
      path('M362 202C366 194 382 194 396 196C438 191 440 219 420 236Q410 244 404 246V252H392V246C380 242 366 230 363 226','#996937',3,'#f7ce85')+
      traces+miniArrow(211,76)+miniArrow(125,162,90)+miniArrow(195,215)+miniArrow(265,149,-90)+miniArrow(325,215)+active);
  }
  const plate=`<ellipse cy="9" rx="55" ry="31" fill="#ddeac8" stroke="#93a87d" stroke-width="2"/>
    <ellipse cy="5" rx="54" ry="30" fill="#fffdf7" stroke="#93a87d" stroke-width="2"/>
    <ellipse cy="5" rx="44" ry="23" fill="#f4f0d8"/>`;
  const rice=path('M-44 1Q-45-29-21-30Q-11-43 5-33Q38-35 44 1','#ae8b55',2,'#fffdf2')+
    repeat(13,i=>at(-34+(i*26)%65,-19+7*Math.sin(i*4),`<ellipse rx="5" ry="2.6" fill="#f0dcaa" transform="rotate(${25*i})"/>`))+
    path('M-51 -4Q-48 34 0 37Q48 34 51-4Q0 6-51-4Z','#2e6c89',3,'#6fc2d8')+
    path('M-47 6Q-15 14 45 7M-37 20Q-15 27 34 22','#d8faff',4);
  const cube=path('M-21-10L-4-21L20-12V11L6 20L-21 10Z','#bb8233',2,'#edc06e')+
    path('M-21-10L-4-21L20-12L6-2Z','#bb8233',1.5,'#fff8c7')+path('M-21-10L6-2V20L-21 10Z','#bb8233',1.5,'#ffe29a')+
    dot(-6,6,1.8,'#cf8b46')+dot(-12,1,1,'#cf8b46');
  const leaf=path('M0 25C-49 0-28-24-13-22C-4-40 26-27 22-11Q32 10 0 25Z','#387841',2,'#8ccc5c')+
    path('M0 26Q1-4-4-16M0 9L13-3M0 2L-13-7','#ecffd6',4);
  const foods={rice,tofu:plate+at(0,-15,cube)+at(-23,0,cube,.85)+at(15,6,cube,.92),
    greens:plate+`<g transform="translate(-16 -8) rotate(-50)">${leaf}</g><g transform="translate(15 -10) rotate(46)">${leaf}</g>`+at(0,-11,leaf,.87)};
  const amino=repeat(4,i=>dot(i*17-26,6*Math.sin(i*2),7.5,['#4a7eae','#aa699b','#df8752','#629656'][i]));
  const fiber=repeat(4,i=>path(`M-27 ${i*8-12}q8-8 24-1t28-3`,i%2?'#377e46':'#7eb043',4));
  const symbols={sugar:at(-12,4,hex)+at(10,-4,hex),amino,fiber};
  const usage={
    sugar:path('M4-29L-18 5H-3L-5 27L18-8H4Z','#c17923',2.5,'#ffce47'),
    amino:path('M-26 0Q-22-28 0-22T20-2T-14 17T-6-7T25 16','#bd6a8b',6)+
      repeat(6,i=>dot(i*9-22,12*Math.sin(i*1.7),5,'#765a95')),
    fiber:path('M-25 14V-11Q-25-20-17-20H16Q25-20 25-10V6Q25 15 14 15H4Q-2 15-2 25','#984d35',14)+
      path('M-25 14V-11Q-25-20-17-20H16Q25-20 25-10V6Q25 15 14 15H4Q-2 15-2 25','#ed9975',10)
  };
  function lunchArt(step,done){
    const result=done?step.option+'，'+step.use:'请拼出下一步';
    return svg(197,step.label+'里的'+step.start+'，'+result,
      `<rect width="450" height="197" fill="#fdf6e4"/>`+
      at(72,85,foods[step.id])+label(72,32,step.label)+label(72,157,step.start)+miniArrow(146,87)+miniArrow(298,87)+
      `<rect x="168" y="50" rx="14" width="108" height="74" fill="#fffdf4" stroke="#bd954a" stroke-width="2" stroke-dasharray="6 5"/>`+
      (done?at(222,87,symbols[step.end],1.3)+label(222,157,step.option)+at(370,87,usage[step.end],1.35)+label(370,157,step.use):
        label(222,99,'？','#936724',39)+label(223,157,'怎样变化')+label(370,99,'？','#936724',39)+label(370,157,'去哪儿')));
  }

  function begin(slug) {
    if(slug==='endocrine') return {time:0,track:'glucose',visited:[0],checked:false};
    if(slug==='urinary') return {index:0,level:0,wrong:false};
    return {food:'rice',done:[],wrong:false};
  }
  const add=(set,value)=>set.includes(value)?set:[...set,value];
  function step(slug,s,key,value){
    const steps=labs[slug].steps;
    if(key==='reset') return begin(slug);
    if(slug==='endocrine'){
      if(key==='time' && steps[+value])return {...s,time:+value,visited:add(s.visited,+value),checked:false};
      if(key==='track' && ['glucose','insulin'].includes(value))return {...s,track:value,checked:false};
      if(key==='check')return {...s,checked:true};
    }
    if(slug==='urinary'){
      const path=steps[s.index].route;
      if(key==='next' && s.level===path.length && steps[s.index+1]) return {index:s.index+1,level:0,wrong:false};
      if(key==='pick' && s.level<path.length){
        const ok=value===path[s.level];
        return {...s,level:s.level+Number(ok),wrong:!ok};
      }
    }
    if(slug==='nutrition'){
      if(key==='food' && steps.some(item=>item.id===value))return {...s,food:value,wrong:false};
      if(key==='link' && !s.done.includes(s.food)){
        const ok=value===steps.find(item=>item.id===s.food).end;
        return {...s,done:ok?add(s.done,s.food):s.done,wrong:!ok};
      }
    }
    return s;
  }
  const group=(name,content)=>`<div class="bx-row" role="group" aria-label="${name}">${content}</div>`;
  function controls(slug,steps) {
    switch(slug){
      case 'endocrine':
        return group('选择时刻',steps.map((item,i)=>button('time',i,item.label)).join(''))+
          group('突出显示的符号',button('track','glucose','找葡萄糖')+button('track','insulin','找胰岛素'))+
          button('check','','我猜这一幕两种符号都最多');
      case 'urinary':
        return group('第一次分路',button('pick','pass','滤进小管')+button('pick','stay','留在血液'))+
          group('第二次分路',button('pick','return','回到血液')+button('pick','out','前往膀胱'))+
          button('next','','下一位 →');
      case 'nutrition':
        return group('挑一道菜',steps.map(item=>button('food',item.id,item.label)).join(''))+
          group('选择接下来的变化',[1,2,0].map(i=>button('link',steps[i].end,
            `<svg viewBox="-40 -24 80 48" aria-hidden="true" data-reading-preserve>${symbols[steps[i].end]}</svg>${steps[i].option}`)).join(''));
    }
  }
  function scene(slug,s){
    const steps=labs[slug].steps;
    if(slug==='endocrine'){
      const item=steps[s.time];
      return {art:signalArt(item,s.track),prompt:`${item.label} · 已观察 ${s.visited.length} / 3 幕`,
        note:s.checked?item.feedback:item[s.track+'Text']+item.note};
    }
    if(slug==='urinary'){
      const item=steps[s.index],complete=s.level===item.route.length;
      const prompt=`${s.index+1} / 3 · ${item.label}`;
      const note=complete?(s.index===2?'三条路都走通了！':'走对了！')+item.note:
        s.wrong?'再试一次。'+item.hints[s.level]:s.level?item.clue:'金圈是主角。到了肾小球，它走哪条路？';
      return {art:routeArt(s.index,s.level),prompt,note,complete};
    }
    const item=steps.find(step=>step.id===s.food),complete=s.done.includes(s.food);
    const prompt=`${item.label}里的${item.start} · 拼好 ${s.done.length} / 3 条`;
    const note=complete?(s.done.length===3?'三条路线都拼好了！':'拼对了！')+item.note:
      s.wrong?'再试一次。'+item.hint:`试着接下去。${item.label}里的${item.start}会怎样变化？`;
    return {art:lunchArt(item,complete),prompt,note,complete};
  }
  function mount(root) {
    const slug=root.dataset.bodyActivity, lab=labs[slug];
    if(!lab) return;
    let state=begin(slug);
    root.innerHTML=`<section class="bx-lab" aria-label="${lab.title}">
      <header><h2>${lab.title}</h2>${button('reset','','重来')}</header>
      <p>${lab.task}</p>
      <div class="bx-board">
        <div class="bx-illustration"></div>
        <div class="bx-panel">
          <strong data-bx-prompt></strong>
          ${controls(slug,lab.steps)}
          <p data-bx-note role="status"></p>
        </div>
      </div>
      <p class="bx-limit">${lab.limit}</p>
    </section>`;
    const find=sel=>root.querySelector(sel);
    const pressed=(key,value)=>root.querySelectorAll(`[data-bx-${key}]`).forEach(b=>
      b.setAttribute('aria-pressed',String(b.getAttribute('data-bx-'+key)===String(value))));
    function render(){
      const {art,prompt,note,complete}=scene(slug,state);
      find('.bx-illustration').innerHTML=art;
      find('[data-bx-prompt]').textContent=prompt;
      find('[data-bx-note]').textContent=note;
      if(slug==='endocrine'){
        pressed('time',state.time);
        pressed('track',state.track);
      }else if(slug==='urinary'){
        find('[data-bx-pick=pass]').parentElement.hidden=state.level!==0;
        find('[data-bx-pick=return]').parentElement.hidden=state.level!==1 || complete;
        find('[data-bx-next]').hidden=!complete || state.index===2;
      }else{
        pressed('food',state.food);
        root.querySelectorAll('[data-bx-food]').forEach((b,i)=>{
          b.textContent=lab.steps[i].label+(state.done.includes(b.dataset.bxFood)?' ✓':'');
        });
        root.querySelectorAll('[data-bx-link]').forEach(b=>{
          const correct=lab.steps.find(item=>item.id===state.food).end===b.dataset.bxLink;
          b.setAttribute('aria-pressed',String(complete&&correct));
          b.setAttribute('aria-disabled',String(complete));
        });
      }
    }
    root.addEventListener('click',event=>{
      const btn=event.target.closest('button');
      if(!btn) return;
      const attr=btn.getAttributeNames().find(k=>k.startsWith('data-bx-'));
      if(!attr)return;
      const updated=step(slug,state,attr.slice(8),btn.getAttribute(attr));
      if(state===updated)return;
      state=updated;render();
      if(btn.hasAttribute('data-bx-link') && state.done.includes(state.food)){
        const next=lab.steps.find(item=>!state.done.includes(item.id));
        if(next)find(`[data-bx-food="${next.id}"]`).focus({preventScroll:true});
      }else if(btn.hidden||btn.parentElement.hidden){
        const target=find('.bx-row:not([hidden]) button, [data-bx-next]:not([hidden])')||find('[data-bx-reset]');
        target.focus({preventScroll:true});
      }
    });
    render();
  }
  if(common) module.exports={begin,step,scene};
  else if(labs) document.querySelectorAll('[data-body-activity]').forEach(mount);
})();
