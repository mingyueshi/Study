/* 微生物课程图示入口。水滴、证据卡与食品画册使用本地插画。 */
'use strict';
const MicrobeFigures=(()=>{
  const node=typeof module!=='undefined';
  const course=node?require('./microbes-data.js'):window.MICROBES;
  const data=node?require('./microbe-atlas-data.js'):window.MicrobeAtlasData;
  const art=node?require('./microbe-art.js'):window.MicrobeArt;
  const lessons=new Map(course.units.flatMap(u=>u.points.map(p=>[p.fig,p])));
  const covers=new Map(course.units.map(u=>[u.banner,u]));
  const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const letters=['A','B','C','D'];
  const icon=(id,frame=0)=>`<svg data-reading-preserve aria-hidden="true" viewBox="-80 -66 160 132">${art.draw(id,frame)}</svg>`;
  const poses=[
    [[26,30,335],[70,28,357],[30,74,5],[73,74,15]],
    [[32,27,350],[73,35,8],[28,71,0],[70,76,8]],
    [[36,34,377],[70,27,15],[23,73,-5],[64,72,-13]],
  ];
  function pondHTML() {
    const residents=data.pond.map((p,i)=>`<button type="button" data-resident="${p.id}" aria-label="${letters[i]}，${p.clue}" aria-pressed="false">
      <span data-ma-creature>${icon(p.id)}</span><b>${letters[i]}</b></button>`).join('');
    return `<div class="ma-desk">
      <div class="ma-pool" role="group" aria-label="水滴里的四个位置">
        <svg data-reading-preserve viewBox="0 0 500 340" aria-hidden="true">
          <path d="M0 0H500V66Q358 9 236 47T0 48Z" fill="#fff" opacity=".35"/>
          <path d="M-6 350Q11 228 100 225Q90 285 15 349ZM465 348Q420 242 509 180V348Z" fill="#27a582" opacity=".36"/>
          <path d="M6 350Q28 282 89 240M482 348Q446 309 501 234" stroke="#218282" opacity=".45" stroke-width="3" fill="none"/>
          ${Array.from({length:35},(_,i)=>`<circle cx="${(i*137+61)%500}" cy="${(i*53+8)%340}" r="${i%8+2}" stroke="#fff" stroke-width="2" fill="#fff" fill-opacity=".22" opacity=".64"/>`).join('')}
        </svg>${residents}
      </div>
      <div class="ma-panel">
        <div class="ma-profile" aria-live="polite"><strong data-ma-name>先找到一位小住客</strong>
          <p data-ma-clue>可以从像鞋底的那位开始。再找一个边缘弯弯、会变形的伙伴。</p></div>
        <div class="ma-controls"><button type="button" data-ma-frame>下一帧 · 1 / 3</button>
        <button type="button" data-ma-names aria-pressed="false">显示名字</button></div>
        <p data-ma-found role="status"></p>
      </div>
    </div>`;
  }
  function mountPond(root) {
    const pick=sel=>root.querySelector(sel);
    const pool=pick('.ma-pool'), buttons=[...root.querySelectorAll('[data-resident]')];
    let frame=0, active=-1, names=false;
    const found=new Set();
    function show() {
      buttons.forEach((btn,i)=>{
        const item=data.pond[i], [x,y,angle]=poses[frame][i];
        btn.style.setProperty('--x',x+'%');
        btn.style.setProperty('--y',y+'%');
        btn.style.setProperty('--tilt',angle+'deg');
        btn.setAttribute('aria-pressed',String(active===i));
        btn.querySelector('[data-ma-creature]').innerHTML=icon(item.id,frame);
        btn.querySelector('b').textContent=(names?item.name:letters[i])+(found.has(i)?' ✓':'');
        btn.setAttribute('aria-label',(names?item.name:letters[i]+'，'+item.clue)+(found.has(i)?'，已发现':''));
      });
      const current=data.pond[active];
      pick('[data-ma-name]').textContent=current?letters[active]+' · '+current.name:'先找到一位小住客';
      pick('[data-ma-clue]').textContent=current?current.detail:'可以从像鞋底的那位开始。再找一个边缘弯弯、会变形的伙伴。';
      pick('[data-ma-frame]').textContent=(frame===2?'回到第一帧':'下一帧')+' · '+(frame+1)+' / 3';
      pick('[data-ma-names]').textContent=names?'藏起名字':'显示名字';
      pick('[data-ma-names]').setAttribute('aria-pressed',String(names));
      pick('[data-ma-found]').textContent=found.size===4?'四位都找到了！藏起名字，换家长指一指。':'已发现 '+found.size+' / 4';
      pool.classList.toggle('ma-revealed',names);
    }
    root.addEventListener('click',e=>{
      const btn=e.target.closest('button');
      if(!btn) return;
      if(btn.hasAttribute('data-resident')) {active=buttons.indexOf(btn);found.add(active);}
      else if(btn.hasAttribute('data-ma-names')) names=!names;
      else if(btn.hasAttribute('data-ma-frame')) frame=(frame+1)%3;
      else if(btn.hasAttribute('data-ma-reset')) {frame=0;active=-1;names=false;found.clear();}
      else return;
      show();
    });
    show();
  }

  // 选项固定，线索按另一种次序出现。下一张、重玩和重置只作用于本卡。
  function deck(id) {
    const {families,foods,claims,judgments,market}=data;
    switch(id) {
      case 'mm1-2':return {rows:families,choices:families,order:[2,0,3,1]};
      case 'mm1-3':return {rows:judgments,labels:['相似之处','不同之处']};
      case 'mm1-4':return {rows:claims,labels:['找到了反例','这条不算']};
      case 'mm3-1':return {rows:foods,choices:foods,order:[1,3,2,0]};
      case 'mm3-4':return {rows:market,labels:['是','否']};
      default:return null;
    }
  }
  function cardAt(id,index) {
    const {rows,choices,order,labels}=deck(id);
    const row=rows[index];
    const options=choices?order.map(i=>({key:choices[i].id,name:choices[i].name})):labels.map((name,i)=>({key:String(i),name}));
    return {row,options,answer:choices?row.id:String(row.answer),count:rows.length};
  }
  function gallery(id) {
    const {options}=cardAt(id,0), mosaic=id==='mm3-1';
    return `<div class="ma-desk ma-deck">
      <div class="ma-display">
        <div class="ma-poster" data-ma-poster></div>
        <div class="ma-caption"><small data-ma-index></small><strong data-ma-question></strong></div>
      </div>
      <div class="ma-panel"><div class="ma-controls ${mosaic?'ma-tiles':''}">
        ${options.map(o=>`<button type="button" data-ma-choice="${o.key}" aria-pressed="false">${mosaic?icon(o.key):''}${o.name}</button>`).join('')}
      </div>
      <button type="button" data-ma-next disabled>下一张 →</button></div>
    </div><p class="ma-note" role="status"></p>`;
  }
  function mountDeck(root,id) {
    const poster=root.querySelector('[data-ma-poster]');
    const note=root.querySelector('.ma-note');
    const buttons=[...root.querySelectorAll('[data-ma-choice]')];
    const next=root.querySelector('[data-ma-next]');
    let index=0, solved=false;
    function show(chosen) {
      const {row,answer,count}=cardAt(id,index);
      solved=chosen===answer;
      root.querySelector('[data-ma-index]').textContent='线索 '+(index+1)+' / '+count;
      root.querySelector('[data-ma-question]').textContent=row.clue||row.label;
      poster.innerHTML=id==='mm3-1'&&!solved?
        '<svg data-reading-preserve viewBox="0 0 120 126" aria-hidden="true"><path d="M46 9H77L108 41V116H14V41Z" fill="#ffde9e" stroke="#aa6637" stroke-width="4"/><circle cx="61" cy="29" r="7" fill="white"/><text x="60" y="98" font-size="62" text-anchor="middle" fill="#88451d" font-weight="800">?</text></svg>':icon(row.id,index%3);
      buttons.forEach(b=>{
        b.setAttribute('aria-pressed',String(b.dataset.maChoice===chosen));
        b.setAttribute('aria-disabled',String(solved));
      });
      next.disabled=!solved;
      next.textContent=index===count-1?'再玩一轮':'下一张 →';
      note.textContent=solved?((index===count-1?'本轮完成！':'找对了！')+(row.detail||row.reason)):
        chosen?('再想一想。'+({
          'mm1-2':'对照细胞和细胞核两条线索。',
          'mm1-3':'把同一句话换成描述细胞生物，还成立吗？',
          'mm1-4':'先确认说的是细菌，再看它有没有带来帮助。',
          'mm3-1':'把原料和成品的特点一起考虑。',
          'mm3-4':row.reason,
        })[id]):'轮流选一选，说说你用上了哪条线索。';
    }
    root.addEventListener('click',e=>{
      const btn=e.target.closest('button');
      if(!btn) return;
      if(btn.hasAttribute('data-ma-choice')&&!solved) show(btn.dataset.maChoice);
      if(btn===next&&solved) { index=(index+1)%deck(id).rows.length;show();buttons[0].focus({preventScroll:true}); }
      if(btn.hasAttribute('data-ma-reset')) {index=0;show();}
    });
    show();
  }
  function atlasHTML(id) {
    const lab=data?.labs[id];
    if(!lab||!art) return '';
    const food=['mm3-2','mm3-3'].includes(id);
    const body=food?(node?'':window.MicrobeFood?.html(id)):id==='mm1-1'?pondHTML():gallery(id);
    if(!body) return '';
    const [title,url]=data.refs[lab.ref];
    return `<section class="ma-lab" data-atlas="${id}" aria-label="${lab.title}">
      <div class="ma-heading"><h4>${lab.title}</h4>${food?'':'<button type="button" data-ma-reset>重来</button>'}</div>
      <p>${lab.task}</p>${body}
      <details><summary>看图说明与资料</summary><p>${lab.limit}</p>
      <a href="${url}" target="_blank" rel="noopener noreferrer">${title}（英文，需联网）↗</a></details>
    </section>`;
  }
  function figHTML(id,cap) {
    if(covers.has(id)) return `<p class="mf-intro">${escape(covers.get(id).intro)}</p>`;
    const p=lessons.get(id);
    if(!p) return '';
    const body=atlasHTML(p.id);
    if(body) return body;
    if(!node) {
      const activity=window.MicrobeOptics?.html(p.id)||window.MicrobeDefense?.html(p.id)||window.MicrobeHabits?.html(p.id);
      if(activity) return activity;
      if(id==='microbe-scale-lab' && window.MicrobeScale) {
        return `<figure class="fig" data-fig="${id}">${window.MicrobeScale.render()}</figure>`;
      }
    }
    // 配套脚本未加载时保留课文和观察问题，避免误用旧版实验说明。
    return `<figure class="fig" data-fig="${id}"><p>${escape(p.overview)}</p><figcaption>${escape(cap||p.example.q)}</figcaption></figure>`;
  }
  function mount(box) {
    box.querySelectorAll('[data-atlas]').forEach(root=>{
      const id=root.dataset.atlas;
      if(id==='mm1-1') mountPond(root);
      else if(deck(id)) mountDeck(root,id);
    });
    for(const mod of [window.MicrobeFood,window.MicrobeOptics,window.MicrobeDefense,window.MicrobeHabits,window.MicrobeScale]) mod?.mount?.(box);
  }
  return {figHTML,mount,cardAt,FIG_IDS:[...covers.keys(),...lessons.keys()],has:id=>covers.has(id)||lessons.has(id)};
})();
if(typeof module!=='undefined') module.exports=MicrobeFigures;
if(typeof window!=='undefined') window.MicrobeFigures=MicrobeFigures;
