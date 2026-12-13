/* 看图挑工具、分辨亮点和换算长度。三张卡的参数互不影响。 */
'use strict';
(() => {
  const node=typeof module!=='undefined';
  const data=node?require('./microbe-optics-data.js'):window.MicrobeOpticsData;
  const scale=node?require('./microbe-scale-data.js'):window.MICROBE_SCALE;
  const player=node?require('./microbe-scale.js'):window.MicrobeScale;
  if(!data || !scale || !player?.picture) return;
  const {lessons,missions,tools,units}=data;
  const {levels,sources}=scale;
  const initial=()=>({index:0,tool:'',zoom:1,detail:'low',target:'hair',unit:'um'});
  const convert=(nm,unit)=>(nm/units[unit].nm).toFixed(7).replace(/\.?0+$/,'');
  function update(s,k,v) {
    if(k==='action') {
      if(v==='reset') return initial();
      if(v==='next') return {...s,index:(s.index+1)%missions.length,tool:''};
    }
    return {...s,[k]:k==='zoom'?Number(v):v};
  }
  const icon={
    eye:'<path d="M4 24Q23-3 44 24Q23 51 4 24Z" fill="#fff"/><circle cx="24" cy="24" r="10" fill="#64d0c3"/><circle cx="24" cy="24" r="4" fill="#254258"/>',
    light:'<path d="M16 14C-1 20 10 40 20 40H35V35H24C7 35 11 19 18 19" fill="#79cccf"/><path d="M7 42h34v-4H7Zm10-12h23m-8-9 3 4" fill="#fff"/><path d="m13 11 8-7 15 15-8 7Z" fill="#f8b875"/>',
    electron:'<path d="M14 3h10v9H14ZM11 13h16v9H11Zm3 10h10v7H14ZM5 31h28v11H5Z" fill="#70c6d9"/><path d="M29 18h15v12H29Z" fill="white"/><path d="M37 30v9h-4M11 36h3m3 0h3"/>',
  };
  function options(group,items) {
    return `<div class="mop-options">${Object.entries(items).map(([v,t])=>`<button type="button" data-op-${group}="${v}">${group==='tool'?`<svg width="36" height="36" viewBox="0 0 48 48" stroke="#26475b" stroke-width="2.5" stroke-linejoin="round" aria-hidden="true" data-reading-preserve>${icon[v]}</svg>`:''}${t}</button>`).join('')}</div>`;
  }
  const controls={
    'mm2-1':()=>`<b data-op-task></b>${options('tool',tools)}<button type="button" data-op-action="next">下一张</button>`,
    'mm2-2':()=>`<b>屏幕放大倍数</b>${options('zoom',{1:'1 倍',2:'2 倍',4:'4 倍'})}<b>换原图</b>${options('detail',{low:'细节少',high:'细节多'})}`,
    'mm2-3':()=>`<b>挑一段长度</b>${options('target',Object.fromEntries(levels.map(l=>[l.id,l.name])))}<b>切换单位</b>${options('unit',Object.fromEntries(Object.entries(units).map(([id,u])=>[id,u.name])))}`,
  };
  function toolsView(s) {
    const mission=missions[s.index];
    const l=levels.find(l=>l.id===mission.target);
    const text=!s.tool?'先说你想分清的细节是什么，再选工具。':
      s.tool===mission.answer?'找对了！'+mission.reason:
        Object.keys(tools).indexOf(s.tool)>Object.keys(tools).indexOf(mission.answer)?
          '还有更简单的选择。只考虑题目里要分清的轮廓，再选一次。':'要分清这个轮廓，还需要分辨更小的细节。再选一次。';
    return {art:player.picture(l,false),caption:l.name+' · '+l.sizeLabel,task:mission.task,text};
  }
  function dotsView(s) {
    const high=s.detail==='high', span=64*s.zoom, pixel=span/(high?20:5);
    // 同一对亮点。低分辨图在水平方向合成一个光斑，再缩放只改变像素块的大小。
    const pattern=high?[
      '0001100000011000','0012210000122100','0123321001233210','0123321001233210','0012210000122100','0001100000011000',
    ]:['01110','12221','01110'];
    const colors=['','#3b86a6','#86e1db','#fff5a5'];
    const blocks=pattern.map((row,j)=>[...row].map((v,i)=>v==='0'?'':`<rect x="${i*pixel}" y="${j*pixel}" width="${pixel+.1}" height="${pixel+.1}" fill="${colors[v]}"/>`).join('')).join('');
    const caption=(high?'细节多':'细节少')+' · 放大 '+s.zoom+' 倍';
    const desc=high?'两颗亮点之间有暗缝':'亮光连成一片';
    const art=`<svg viewBox="0 0 360 220" role="img" aria-label="${caption}，${desc}" data-reading-preserve>
      <rect width="360" height="220" rx="12" fill="#193854"/>
      <path d="M20 47V20H47M313 20H340V47M20 173V200H47M313 200H340V173" fill="none" stroke="#80b9d9" stroke-width="4"/>
      <g transform="translate(${180-pixel*pattern[0].length/2} ${110-pixel*pattern.length/2})">${blocks}</g></svg>`;
    return {art,caption,text:high?'这张原图记录了两颗亮点之间的缝。保持放大倍数不变，换回细节少的原图比一比。':
      s.zoom===1?'图上有一团光。你能确定它来自几个亮点吗？':'亮光变大了，中间依然连在一起。这张图没记录到的细节，放大也补不回来。'};
  }
  function unitView(s) {
    const l=levels.find(l=>l.id===s.target);
    const value=convert(l.nm,s.unit)+' '+units[s.unit].name;
    return {
      art:player.picture(l,false)+'<div class="mop-line"></div>',caption:value,
      text:`${l.name} · 这段长度约为 ${value}。1 毫米等于 1000 微米，1 微米等于 1000 纳米。${s.unit==='nm'?'用更小的单位，数字就变大了。':''}`,
    };
  }
  const view={'mm2-1':toolsView,'mm2-2':dotsView,'mm2-3':unitView};
  function html(id) {
    const l=lessons[id];
    if(!l) return '';
    const src=sources[l.source];
    return `<section class="mop" data-optics="${id}" aria-label="${l.title}">
      <div class="mop-head"><strong>${l.title}</strong><button type="button" data-op-action="reset">重来</button></div>
      <p>${l.prompt}</p>
      <div class="mop-board"><div><div data-op-figure></div><div class="mop-caption"></div></div>
        <div class="mop-controls">${controls[id]()}</div></div>
      <p data-op-note role="status"></p>
      <details><summary>示意图怎么读</summary><p>${l.limit}</p>
        <a href="${src.url}" target="_blank" rel="noopener noreferrer">${src.name}（英文，需联网）↗</a></details>
    </section>`;
  }
  function mount(cards) {
    cards.querySelectorAll('[data-optics]').forEach(el=>{
      if(el.dataset.opReady) return;
      el.dataset.opReady='true';
      const id=el.dataset.optics;
      const buttons=Array.from(el.querySelectorAll('button'));
      let s=initial();
      function show() {
        const {art,caption,text,task}=view[id](s);
        el.querySelector('[data-op-figure]').innerHTML=art;
        el.querySelector('.mop-caption').textContent=caption;
        el.querySelector('[data-op-note]').textContent=text;
        if(task) el.querySelector('[data-op-task]').textContent=`第 ${s.index+1} / ${missions.length} 张 · ${task}`;
        buttons.forEach(b=>{
          if(b.dataset.opAction==='next') b.textContent=s.index===missions.length-1?'再来一轮':'下一张';
          for(const k of Object.keys(s)){
            const val=b.getAttribute('data-op-'+k);
            if(val!==null) b.setAttribute('aria-pressed',String(String(s[k])===val));
          }
        });
      }
      el.addEventListener('click',e=>{
        const b=e.target.closest('button');
        if(!b) return;
        for(const k of ['action',...Object.keys(s)]){
          const v=b.getAttribute('data-op-'+k);
          if(v!==null) { s=update(s,k,v); show(); break; }
        }
      });
      show();
    });
  }
  if(node) module.exports={html,initial,update,convert,view};
  else window.MicrobeOptics={html,mount};
})();
