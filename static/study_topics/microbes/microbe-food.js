/* 成品结构观察。牛奶和凝固型酸奶只比较图示，面包只移动观察平面。 */
'use strict';
(() => {
  const picture=(label,art)=>`<svg viewBox="0 0 420 280" role="img" data-reading-preserve aria-label="${label}">
    <rect width="420" height="280" rx="18" fill="#f2f8fa"/>${art}</svg>`;
  const caption=(x,y,s,color='#24405a',size=19)=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="middle" fill="${color}" font-weight="700">${s}</text>`;
  const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
  const dot=(x,y,r,color)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
  const protein=(x,y,r=8)=>dot(x,y,r+1.5,'#ac5521')+dot(x,y,r,'#ffa850')+dot(x-r*.28,y-r*.3,r*.35,'#ffdda3');
  const drop=(x,y,scale)=>`<g transform="translate(${x} ${y}) scale(${scale})">
    <path d="M0-15Q-12-1-12 5A12 12 0 0 0 12 5Q12-1 0-15" fill="#2488c3" stroke="#11699e" stroke-width="2"/>
    <path d="M-5 2q-3 4 1 8" fill="none" stroke="#c9ecff" stroke-width="3" stroke-linecap="round"/></g>`;
  const milk=`<path d="M26 76H130L117 206Q116 223 78 223T39 206Z" fill="#e7f6fd" stroke="#407f9d" stroke-width="4"/>
    <ellipse cx="78" cy="76" rx="52" ry="10" fill="#f6fcff" stroke="#407f9d" stroke-width="4"/>
    <path d="M34 112L43 206Q43 218 78 218T113 206L122 112Z" fill="#e2e6e9"/>
    <path d="M34 112H102L95 205Q83 215 44 207Z" fill="#fffdf6"/>
    <ellipse cx="78" cy="112" rx="44" ry="9" fill="#fff" stroke="#92bbcd" stroke-width="2"/>
    <path d="M39 88l10 102" stroke="#fff" stroke-width="7" opacity=".8" stroke-linecap="round"/>`;
  const yogurt=`<path d="M92 147l28-81q5-12 15-6t1 18L103 150" fill="#a4b9cb" stroke="#42627d" stroke-width="3"/>
    <path d="M15 144H142Q137 215 98 216H59Q19 209 15 144Z" fill="#6595cc" stroke="#275a82" stroke-width="4"/>
    <path d="M27 160H108Q98 207 56 209Q34 198 27 160Z" fill="#8fc8eb"/>
    <ellipse cx="78.5" cy="144" rx="63.5" ry="17" fill="#f7fcff" stroke="#275a82" stroke-width="4"/>
    <path d="M25 143Q36 121 52 122Q84 120 78 92Q96 95 100 119Q124 123 133 142Q103 164 25 143Z" fill="#fffdfa" stroke="#b7cadf" stroke-width="3"/>
    <path d="M86 109Q85 131 56 132M103 126Q103 142 73 144" fill="none" stroke="#d4e3ef" stroke-width="5" stroke-linecap="round"/>
    <path d="M35 174Q76 191 119 174" fill="none" stroke="#e1f3ff" stroke-width="5" stroke-dasharray="6 7"/>`;
  // 同一批示意标记。蓝色区域表示水相，水滴只为定位，不代表小水珠实际大小。
  function dairy(mode,highlight) {
    const gel=mode==='yogurt';
    const name=gel?'凝固型酸奶':'牛奶';
    const points=Array.from({length:20},(_,i)=>{
      const col=i%5, row=Math.floor(i/5);
      return [181+49*col+(gel?(row%2?4:-3):(i*11+4)%19-9),
        62+48*row+(gel?(col%2?6:-3):(i*13+1)%19-9)];
    });
    const links=gel?points.map(([x,y],i)=>{
      const edge=j=>`<path d="M${x} ${y}L${points[j].join(' ')}"/>`;
      return (i%5===4?'':edge(i+1))+(i<15?edge(i+5):'');
    }).join(''):'';
    const art=caption(77,34,name,'#28577b',18)+caption(280,30,gel?'微粒连成网':'微粒分散着')+
      '<ellipse cx="78" cy="219" rx="60" ry="7" fill="#cde0eb"/>'+(gel?yogurt:milk)+
      `<path d="M110 140L158 62M110 153L158 212" stroke="#5586a8" fill="none" stroke-width="2" stroke-dasharray="5 5"/>
      <rect x="158" y="39" width="244" height="194" rx="24" fill="${highlight?'#88d7fb':'#d6edf7'}" stroke="#568da8" stroke-width="3"/>
      <g opacity="${highlight ? .82 : 1}">
      <g stroke="#d88844" stroke-width="7" fill="none" stroke-linecap="round">${links}</g>
      ${points.map(([x,y])=>protein(x,y)).join('')}</g>
      ${[[207,85],[300,85],[351,134],[254,134],[207,184],[301,184]].map(([x,y])=>drop(x,y,highlight ? .92 : .56)).join('')}`+
      protein(83,256,8)+caption(148,262,'蛋白质微粒','#8d4817')+drop(262,255,.72)+caption(306,262,'水分','#125c8f');
    const note=highlight?(gel?'找到了！蓝色水分还在蛋白质的网眼里。酸奶变稠，里面仍有许多水。':'蓝色区域表示水分，水滴图标用来帮你找位置。牛奶里的蛋白质微粒分散在水中。'):
      gel?'橙色的酪蛋白微粒连成了网。点「突出水分」，找找网眼里还有什么。':'找找分散的橙色小圆点。换成凝固型酸奶的图，它们之间发生了什么变化？';
    return {art:picture(name+'放大示意。'+note,art),note};
  }

  // 固定的球形气室分布在三维空间中。坐标无单位，前后两端 z 分别为 -80、80。
  // 所有视图共用同一批气室，每次只改变截面深度。
  function spaces() {
    const items=[{x:90,y:100,z:0,r:30}];
    let seed=28;
    const random=n=>{
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      return Math.floor(seed/4294967296*n);
    };
    for(let i=0;i<1500 && items.length<82;i++){
      const r=6+random(12),x=12+r+random(156-2*r),y=29+r+random(149-2*r),z=-78+r+random(156-2*r);
      if(y-r<48 && (x-r<33||x+r>147))continue;
      if(items.every(p=>Math.hypot(p.x-x,p.y-y,p.z-z)>p.r+r+3))items.push({x,y,z,r});
    }
    return items;
  }
  const chambers=spaces();
  function sections(depth) {
    return chambers.flatMap(({x,y,z,r},index)=>{
      const square=r*r-(z-depth)**2;
      return square>0?[{x,y,index,r:Math.sqrt(square)}]:[];
    });
  }
  function bread(depth,trace) {
    const plane=101+depth;
    const holes=sections(depth);
    const center=holes.find(h=>h.index===0);
    const section=holes.map(({x,y,r,index})=>`<g transform="translate(${x} ${y})">
      ${dot(0,1,r+.8,'#fff3be')}${dot(0,0,r,'#9c5128')}${dot(0,r*.12,r*.86,'#c97c43')}
      <path d="M${-r*.65} ${r*.35}q${r*.68} ${r*.79} ${r*1.27} 0" stroke="#e9a568" stroke-width="${r*.15}" fill="none"/>
      ${trace && index===0?`<circle r="${r+2}" fill="none" stroke="#116e72" stroke-width="4"/>`:''}
    </g>`).join('');
    const art=caption(100,32,'侧面 · 看位置')+caption(305,32,'切面 · 找气孔')+
      `<ellipse cx="101" cy="214" rx="88" ry="10" fill="#ddd6c7"/>
      <path d="M21 183V121Q12 80 54 76Q76 64 108 76Q141 62 165 83Q193 86 181 129V190Q181 208 159 208H41Q21 208 21 183Z" fill="#ce7734" stroke="#945223" stroke-width="4"/>
      <path d="M24 133Q70 107 180 134V184Q180 198 164 198H43Q24 198 24 184Z" fill="#e9a454"/>
      <path d="M31 110Q50 83 97 89T168 108" stroke="#f2af53" fill="none" stroke-linecap="round" stroke-width="12"/>
      <path d="M53 79Q75 97 68 119M101 78Q123 98 117 117M148 78Q171 96 165 118" stroke="#a45422" stroke-width="6" fill="none" stroke-linecap="round"/>
      ${trace?'<circle cx="101" cy="146" r="30" fill="#d4f7e6" stroke="#146d6a" stroke-width="4"/>':''}
      <path d="M${plane} 66V214" stroke="#fff" stroke-width="8"/>
      <path d="M${plane} 66V214" stroke="#7547a8" stroke-width="4"/>
      <path d="M${plane-11} 48h22l-11 16Z" fill="#7547a8"/>
      <g transform="translate(215 46)">
        <path d="M7 77Q-3 63 9 40C29-1 145-10 170 40Q187 64 173 77V166Q173 187 151 187H30Q7 187 7 166Z" fill="#f3bc65" stroke="#a75c2a" stroke-width="6"/>
        <path d="M11 76Q-1 60 18 36C48 4 129 5 161 38Q180 61 169 76V165Q169 182 150 182H30Q11 182 11 162Z" fill="#ffdf9b"/>
        ${repeat(47,i=>`<path d="M${20+Math.round((i*.7548777%1)*139)} ${50+Math.round((i*.5698403%1)*126)}l3 ${i%5-2}" stroke="#e8ba6b" stroke-width="2" stroke-linecap="round"/>`)}${section}
      </g>`+
      caption(101,261,'位置 '+depth,'#61409a')+caption(305,261,holes.length+' 个孔','#964627');
    const note=trace?(center?'紫线穿过绿圈标出的气室。越接近它的中心，右边绿圈里的孔就越大。':'紫线没有穿过绿圈中气室的内部，所以右边没有绿圈。气室依然在面包里。'):
      `这个切面有 ${holes.length} 个孔。移动紫线，看看哪一处孔多、哪一处孔大。面包里的气室始终没变。`;
    return {art:picture(`面包侧面与切面。位置 ${depth}，可见 ${holes.length} 个孔。`+note,art),note};
  }

  const button=(key,value,label)=>`<button type="button" data-mf-${key}="${value}">${label}</button>`;
  function html(id) {
    if(!['mm3-2','mm3-3'].includes(id))return '';
    const dairyMode=id==='mm3-2';
    const first=dairyMode?dairy('milk',false):bread(0,false);
    const controls=dairyMode?button('mode','milk','牛奶')+button('mode','yogurt','凝固型酸奶')+button('water','','突出水分'):
      button('slice',-40,'偏左')+button('slice',0,'正中')+button('slice',40,'偏右')+
      `<label>移动切面 <output data-mf-position>0</output>
      <input type="range" min="-60" max="60" step="1" value="0" data-mf-depth aria-label="移动面包切面"></label>`+button('trace','','追踪中间的气室');
    return `<div class="ma-desk" data-food="${id}"><div class="ma-art">${first.art}</div>
      <div class="ma-controls">${controls}</div></div><p class="ma-note" role="status">${first.note}</p>`;
  }
  function mount(cards){
    cards.querySelectorAll('[data-food]').forEach(root=>{
      if(root.dataset.mfMounted)return;
      root.dataset.mfMounted='1';
      const milkMode=root.dataset.food==='mm3-2';
      const depth=root.querySelector('[data-mf-depth]');
      let mode='milk',water=false,trace=false;
      function show(){
        const pos=Number(depth?.value);
        const {art,note}=milkMode?dairy(mode,water):bread(pos,trace);
        root.querySelector('.ma-art').innerHTML=art;
        root.nextElementSibling.textContent=note;
        if(depth) root.querySelector('[data-mf-position]').textContent=pos;
        for(const b of root.querySelectorAll('button')){
          const d=b.dataset;
          const pressed='mfMode' in d?d.mfMode===mode:'mfWater' in d?water:'mfTrace' in d?trace:Number(d.mfSlice)===pos;
          b.setAttribute('aria-pressed',String(pressed));
        }
      }
      root.addEventListener('click',event=>{
        const b=event.target.closest('button');
        if(!b)return;
        const d=b.dataset;
        if(d.mfMode)mode=d.mfMode;
        if('mfWater' in d)water=!water;
        if('mfTrace' in d)trace=!trace;
        if('mfSlice' in d)depth.value=d.mfSlice;
        show();
      });
      depth?.addEventListener('input',show);
      show();
    });
  }
  if(typeof window!=='undefined')window.MicrobeFood={html,mount};
  if(typeof module!=='undefined')module.exports={html,chambers,sections,dairy,bread};
})();
