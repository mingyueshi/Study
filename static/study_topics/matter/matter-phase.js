/* 亲子三态实验。逐步改变模型，不依赖定时器、在线素材或持久化。 */
'use strict';
(() => {
  const commonJS = typeof module !== 'undefined';
  const data = commonJS ? require('./matter-phase-data.js') : window.MatterPhaseData;
  if (!data) return;
  const {states,routes,lessons,places,clues,sources} = data;
  const stateKeys = Object.keys(states);
  const routeOf = s => routes.find(r => r.from === s.from && r.to === s.to);
  const button = (attr,v,label) => `<button type="button" data-ph-${attr}="${v}">${label}</button>`;
  const action = (v,label) => button('action',v,label);
  const row = (name,items) => `<div class="mph-row" role="group" aria-label="${name}">${items.join('')}</div>`;
  const copy = (text,y,x=150,color='#163e55',size=20) => `<text x="${x}" y="${y}" fill="${color}" font-size="${size}" font-weight="750" text-anchor="middle">${text}</text>`;
  const svg = (title,width,height,body) => `<svg data-reading-preserve role="img" aria-label="${title}" viewBox="0 0 ${width} ${height}">${body}</svg>`;
  const repeat = (n,fn) => Array.from({length:n},(_,i)=>fn(i)).join('');
  const drop = (x,y,k=1) => `<g transform="translate(${x} ${y}) scale(${k})"><path d="M0 -16C-2 -10 -19 9 0 11C19 9 2 -10 0 -16Z" fill="#8cebff" stroke="#197caa" stroke-width="2"/>
    <path d="M-4 0l2 -4" stroke="#fff" stroke-width="3" stroke-linecap="round"/></g>`;
  const cube = (x,y,k=1) => `<g transform="translate(${x} ${y}) scale(${k})" stroke="#3988b1" stroke-width="2" stroke-linejoin="round">
    <path d="M0 0L26 -12L54 0L28 13Z" fill="#ebfbff"/>
    <path d="M0 0L28 13V43L0 30Z" fill="#99dfff"/>
    <path d="M28 13L54 0V31L28 43Z" fill="#6ebddf"/>
    <path d="M6 9L19 16M6 15L13 19" stroke="#efffff" stroke-width="3"/></g>`;
  const air = (x,y) => `<path d="M${x} ${y}q-14 -12 0 -24t0 -24m-8 12l8 -12 5 13" stroke="#307a9a" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
  const sky = high => high
    ? `<rect width="300" height="260" fill="#daedf9"/><circle cx="60" cy="56" r="30" fill="#ffca64"/>
       <path d="M0 153L100 52L153 110L203 23L300 138V260H0Z" fill="#92b7d1"/>
       <path d="M67 85L100 52L138 93L111 83L100 90L93 78ZM166 87L203 23L256 86L224 70L209 83L195 66Z" fill="#fff"/>
       <path d="M0 201Q80 124 174 146T300 135V260H0" fill="#6b9aaf"/>`
    : `<rect width="300" height="260" fill="#d1f1f7"/><circle cx="239" cy="66" r="32" fill="#ffcf73"/>
       <path d="M0 126H300V260H0" fill="#68c4da"/><path d="M0 170Q90 148 150 160T300 172V260H0" fill="#2c9aba"/>
       <path d="M21 145H75M260 186H296M8 197H52" stroke="#cef7ff" stroke-width="4"/>
       <path d="M20 109H74L62 119H29Z" fill="#315673"/><path d="M49 64V104H21Z" fill="#fff"/><path d="M54 78V104H72Z" fill="#df7d4f"/>`;

  function moleculeView(key,tick) {
    const vapor = [[25,45],[141,33],[211,42],[265,77],[66,75],[154,86],[37,147],[93,125],[228,128],[152,152],[255,173],[98,177]];
    const molecule = i => {
      // 同一批分子在四个时刻的位置快照。橙色标记便于跟踪一个分子。
      // 用局部换位表现液体中的分子可以相互移过，避免整排同时平移。
      const path = [[0,1,5,4],[2,3,7,6],[8,9],[10,11]].find(group=>group.includes(i));
      const position = key === 'water' ? path[(path.indexOf(i)+tick)%path.length] : i;
      const col = position%4, band = Math.floor(position/4);
      let x,y;
      if (key === 'ice') {
        x = 81 + col*42 + band%2*17 + [0,2,-2,1][(tick+i)%4];
        y = 90 + band*40 + [0,-2,1,2][(tick+i)%4];
      } else if (key === 'water') {
        x = 84 + col*39 + band%2*15 + Math.round(5*Math.sin(position*3));
        y = 116 + band*31 + Math.round(4*Math.cos(position*5));
      } else [x,y] = vapor[(i+tick*5)%12];
      return `<g data-ph-molecule transform="translate(${x} ${y})">
        ${key === 'ice' ? '<circle r="16" fill="none" stroke="#3283a5" stroke-dasharray="3 3"/>' : ''}
        <circle r="11" fill="${i===5?'#ce501c':'#1775a3'}"/>${i===5 ?
        '<path d="M-4 -4H4V4H-4Z" fill="#fff"/>' : '<circle cx="-3.5" cy="-4" r="3.5" fill="#96dff7"/>'}</g>`;
    };
    let background = '<rect width="300" height="210" fill="#e1f3fb"/>';
    if (key === 'ice') background += '<rect x="49" y="57" width="204" height="140" rx="12" fill="#c0e6f5" stroke="#55a6c7" stroke-width="3"/><path d="M55 85L84 62M61 97L100 64" stroke="white" stroke-width="6"/>';
    if (key === 'water') background += '<path d="M45 77Q102 93 150 82T255 79V183Q255 198 234 198H66Q45 198 45 183Z" fill="#82cfe9"/><path d="M45 32V184Q45 198 66 198H234Q255 198 255 184V32" stroke="#47778e" stroke-width="5" fill="none"/>';
    if (key === 'vapor') background += '<path d="M7 196H293" stroke="#7fc4da" stroke-width="4" stroke-dasharray="6 7"/>';
    return `<div class="mph-state"><b>${states[key].label}</b>${svg(states[key].detail,300,210,background+repeat(12,molecule))}<span>${states[key].detail}</span></div>`;
  }
  function transitions(s) {
    const r = routeOf(s);
    return {
      visual:`<div class="mph-travel">${moleculeView(s.from,s.tick)}<div class="mph-arrow">
        <b>${r.name}</b><span aria-hidden="true">⟶</span><b>${r.heat}</b>
      </div>${moleculeView(s.to,s.tick)}</div><div class="mph-measure">第 ${s.tick+1} / 4 帧 · 跟踪带方块的分子</div>`,
      note:`${states[s.from].label} → ${states[s.to].label}，${r.name}时${r.heat}。${r.example} 本轮已看 ${s.seen.size} / 6 条路。`,
    };
  }
  function iceCup(s) {
    const n = s.liquid;
    const caption = n === 4 ? '冰刚好化完' : n === 0 ? '水刚好冻完' : '冰和水同时存在';
    const color = s.heat === 'cool' ? '#116796' : '#a94a1a';
    const energy = !s.heat ? '' : repeat(3,i=>`<path transform="translate(${135+55*i} 213) scale(1 ${s.heat==='warm' ? 1 : -1})"
      d="M0 16V-16M-7-8L0-16L7-8" fill="none" stroke="${color}" stroke-width="5" stroke-linecap="round"/>`);
    const pic = `<rect width="480" height="260" fill="#e0f2f7"/>
      <path d="M51 36H328M60 36V149Q60 180 90 180H289Q319 180 319 149V36" stroke="#376481" stroke-width="5" fill="#faffff" stroke-linecap="round"/>
      ${n ? '<path d="M64 98Q111 90 166 98T315 98V149Q315 176 289 176H90Q64 176 64 149Z" fill="#68cbe3"/>' : ''}
      ${repeat(4-n,i=>cube(74+i*59,n ? 99+i%2*4 : 124,1.02))}
      <g transform="translate(388 52)">
        <rect x="-12" y="0" width="24" height="131" rx="12" fill="#fff" stroke="#275272" stroke-width="4"/>
        <path d="M0 66V145" stroke="#2879bf" stroke-width="10"/>
        <circle cy="139" r="20" fill="#2879bf" stroke="#275272" stroke-width="4"/>
        ${repeat(9,i=>`<path d="M18 ${18+i*12}h${i===4?24:11}" stroke="#275272" stroke-width="3"/>`)}
      </g>
      ${copy('0 ℃',40,399,'#175a83',26)}${energy}
      ${copy(!s.heat ? '观察开始' : s.heat === 'warm' ? '热量进来' : '热量出去',248,189,color,22)}`;
    return {
      visual:svg(`冰 ${4-n} 份，水 ${n} 份，温度 0 ℃`,480,260,pic)+
        `<div class="mph-measure">冰 ${4-n} 份　水 ${n} 份　温度 0 ℃</div>`,
      note:s.heat ? `${s.heat==='warm'?'一份冰吸热熔化了':'一份水放热凝固了'}。${caption}，温度计仍指着 0 ℃。换个方向试试看。` : '现在冰和水各有两份。先猜一猜，只让一份冰化成水，温度计会动吗？',
    };
  }
  function boiling(temperature,place) {
    const actual = Math.min(temperature,place.boil);
    return {actual, active:actual===place.boil};
  }
  function twins(s) {
    const cups = places.map((place,i)=>{
      const {actual,active} = boiling(s.temperature,place);
      const bubbles = active ? repeat(15,j=>`<circle data-ph-bubble cx="${84+(j%5)*29+(j%2)*5}" cy="${150+Math.floor(j/5)*27+(j*5)%11}" r="${4+j%5}" fill="#ecfbff" stroke="#1374a4" stroke-width="1.6"/>`) : '';
      const reading = `${actual} ℃ · ${active?'正在沸腾':'表面蒸发'}`;
      const art = sky(i)+`<rect y="225" width="300" height="40" fill="#e7c195"/>
        <path d="M60 71V207Q60 228 80 228H220Q240 228 240 207V71" stroke="#264b66" stroke-width="5" fill="#fff" fill-opacity=".8"/>
        <path d="M64 135Q97 128 145 135T236 135V207Q236 224 220 224H80Q64 224 64 207Z" fill="#6cd5ee"/>
        ${bubbles}${repeat(1+Math.floor((actual-20)/25),j=>air(92+36*j,123-12*(j%2)))}
        <path d="M70 240H230" stroke="#d16a38" stroke-width="9" stroke-linecap="round"/>`;
      return `<div class="mph-state"><b>${place.name} <span>· ${place.pressure}</span></b>${svg(place.name+reading,300,260,art)}<span>${actual} ℃ <span>· ${active?'正在沸腾':'表面蒸发'}</span></span></div>`;
    });
    const [low,high] = places;
    const note = s.temperature<high.boil ? '两杯都还没开，水面仍能蒸发。箭头表示水分子离开水面。' :
      s.temperature===low.boil ? '两杯都沸腾了。高原杯里还有液态水，继续供热，水温仍在约 90 ℃。' :
      '高原气压低，水在约 90 ℃ 就能沸腾。海边这杯还没到约 100 ℃ 的沸点。';
    return {visual:`<div class="mph-twins">${cups.join('')}</div>`,note};
  }
  const flake = (x,y,r) => `<g transform="translate(${x} ${y}) scale(${r})" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round">
    ${repeat(6,i=>`<path transform="rotate(${60*i})" d="M0 0V-17M-6 -13L0 -8L6 -13"/>`)}</g>`;
  const tree = (x,y,k) => `<g transform="translate(${x} ${y}) scale(${k})">
    <rect x="-6" y="-24" width="12" height="28" rx="3" fill="#77492a"/>
    <path d="M0 -110L-38 -49H-23L-51 -14H51L23 -49H38Z" fill="#246d67"/>
    <path d="M0 -111L-21 -76L-5 -84L3 -75L8 -81L21 -76Z" fill="#fff"/></g>`;
  function illustration(scene) {
    const world = '<rect width="440" height="236" fill="#c6e7f3"/><circle cx="320" cy="69" r="37" fill="#fff0ab"/><path d="M0 136L121 34L170 98L232 55L440 155V236H0" fill="#77acbf"/><path d="M75 72L121 34L159 84L122 65L111 73L103 62Z" fill="#fff"/><path d="M0 130Q62 98 234 128T440 130V236H0" fill="#e4f7fc"/>';
    if (scene==='frost') return `<rect width="440" height="236" fill="#2a5566"/>
      ${repeat(14,i=>`<circle cx="${24+37*i%420}" cy="${27+63*i%210}" r="${6+i*4%20}" fill="#bdffea" opacity=".12"/>`)}
      <path d="M15 232Q121 -47 395 39Q279 262 15 232" fill="#3a986c" stroke="#b7ddcd" stroke-width="6"/>
      <path d="M0 236Q108 147 391 41M87 182L107 104M159 138L191 61M152 145L243 168M231 106L317 114" stroke="#addf9e" stroke-width="4.5" fill="none"/>
      ${[[66,178,1.5],[105,119,1.7],[130,91,.8],[165,75,1.3],[206,58,1.6],[250,43,.8],[293,35,1.25],[335,30,.78],[172,148,.86],[324,100,1.4],[135,198,1.1]].map(args=>flake(...args)).join('')}`;
    if (scene==='bottle') return `<rect width="440" height="236" fill="#ffe4ae"/>
      <path d="M0 180L440 142V236H0" fill="#a26a50"/>
      <ellipse cx="241" cy="211" rx="123" ry="13" fill="#71472d" opacity=".42"/>
      <path d="M179 39H252V65Q290 85 290 106V190Q290 211 270 211H161Q141 211 141 190V106Q141 85 179 65Z" fill="#e9fcff" stroke="#326980" stroke-width="5"/>
      <path d="M145 114H286V187Q286 206 265 206H164Q145 206 145 188Z" fill="#54b3d9"/>
      <rect x="168" y="11" width="94" height="34" rx="7" fill="#036b68"/>
      ${repeat(8,i=>`<path d="M${178+i*11} 18v19" stroke="#6fd0a8" stroke-width="3"/>`)}
      ${cube(166,103,.74)+cube(218,111,.89)}
      ${[[142,125,1],[151,166,.82],[288,147,.92],[286,182,1.2],[273,110,.6],[214,175,.7],[167,90,.57]].map(args=>drop(...args)).join('')}`;
    if (scene==='pond') return world+tree(57,156,1.03)+tree(369,134,.8)+tree(409,163,1.24)+
      '<path d="M22 190Q37 147 213 145Q375 142 408 188Q376 231 176 224Q51 216 22 190" fill="#7ebedc" stroke="#417f9a" stroke-width="3"/><path d="M87 193L142 180M144 194L246 167M234 199L289 183M304 186L337 176" stroke="white" stroke-width="7" stroke-linecap="round"/>';
    if (scene==='melt') return world+tree(342,181,1.15)+tree(393,158,.85)+
      '<path d="M0 0H270V49H0" fill="#925a48"/><path d="M0 0H278Q299 50 231 34T123 25Q47 20 0 33Z" fill="#fff"/><path d="M0 52H267" stroke="#4f3330" stroke-width="10"/>'+
      [109,63,90,48].map((h,i)=>`<path d="M${27+61*i} 58h43l-22 ${h}Z" fill="#86d9f6" stroke="#296c94" stroke-width="3"/>`).join('')+drop(48,198,1.1)+drop(170,171,.8)+drop(170,213,1);
    if (scene==='dry') return `<rect width="440" height="236" fill="#d2f3fb"/><circle cx="361" cy="70" r="42" fill="#ffcc59"/>
      <path d="M0 193Q132 113 263 195T440 144V236H0" fill="#87c897"/>
      <path d="M0 24Q202 79 440 16" fill="none" stroke="#584229" stroke-width="5"/>
      <path d="M143 49Q266 50 261 46L264 141Q172 131 145 142Z" fill="#922e42"/>
      <path d="M143 49Q216 55 247 47Q227 138 268 183Q237 204 163 200Q129 149 143 49Z" fill="#d9554b"/>
      <path d="M145 135Q193 140 247 127M151 171Q204 179 253 161" stroke="#ffda8b" stroke-width="12" fill="none"/>
      <path d="M164 34V74M219 35V75" stroke="#865422" stroke-width="9"/>
      <path d="M32 95H96Q120 95 112 81Q106 72 93 83M48 117H103M307 147H386Q402 147 392 160Q384 169 375 159" fill="none" stroke="#40899b" stroke-width="5" stroke-linecap="round"/>`;
    return world + tree(53,184,1.33)+tree(121,162,.73)+tree(402,179,1.1)+
      '<path d="M85 208Q186 126 356 189Q245 185 196 213Z" fill="#a3d2e6"/>'+
      air(186,155)+air(236,137)+air(288,159);
  }
  function mystery(s) {
    const clue = clues[s.index];
    const solved = s.solved.has(s.index);
    return {
      visual:svg(clue.question,440,236,illustration(clue.scene))+`<p class="mph-clue">第 ${s.index+1} 幅 · ${clue.question}</p>`,
      note:!s.guess ? '选一个变化名称，和家长说说你看中了哪条线索。' :
        solved ? `${clue.answer}！${clue.why} 本轮已破案 ${s.solved.size} / ${clues.length}。${s.solved.size===clues.length?'六幅画都找到了证据，试着把变化倒过来讲。':''}` :
          `你选了${s.guess}，再想一想。${clue.hint}`,
    };
  }
  const panels = {'mu1-1':transitions,'mu1-2':iceCup,'mu1-3':twins,'mu1-4':mystery};
  function initial() {
    return {from:'ice',to:'water',tick:0,seen:new Set(['熔化']),liquid:2,heat:'',temperature:70,index:0,guess:'',solved:new Set()};
  }
  function update(s,attr,value) {
    if (attr==='from' || attr==='to') {
      const other = attr==='from' ? 'to':'from';
      if (value===s[other]) s[other]=s[attr];
      s[attr]=value;
    } else if (attr==='temperature') s.temperature=Math.min(100,Math.max(20,Number(value)));
    else if (attr==='guess' && !s.solved.has(s.index)) {
      s.guess=value;
      if (s.guess===clues[s.index].answer) s.solved.add(s.index);
    } else if (attr==='action') {
      if (value==='tick') s.tick=(s.tick+1)%4;
      if (value==='reverse') [s.from,s.to]=[s.to,s.from];
      if (value==='warm' && s.liquid<4) { s.liquid++; s.heat=value; }
      if (value==='cool' && s.liquid>0) { s.liquid--; s.heat=value; }
      if (value==='next' && s.solved.has(s.index)) {
        do { s.index=(s.index+1)%clues.length; } while(s.solved.size<clues.length && s.solved.has(s.index));
        s.guess=s.solved.has(s.index)?clues[s.index].answer:'';
      }
      if (value==='reset') Object.assign(s,initial());
    }
    s.seen.add(routeOf(s).name);
    return s;
  }
  function controls(id) {
    if (id==='mu1-1') return ['from','to'].map((attr,i)=>{
      const name = i?'终点':'起点';
      return `<b>${name}</b>`+row(name,stateKeys.map(k=>button(attr,k,states[k].label)));
    }).join('')+row('观察方向和分子',[action('reverse','反过来'),action('tick','看下一帧')]);
    if (id==='mu1-2') return row('调节热量',[action('warm','给它一份热量'),action('cool','取走一份热量')]);
    if (id==='mu1-3') return `<label>目标温度　<output data-ph-target></output>
        <input data-ph-input="temperature" type="range" min="20" max="100" value="70" step="1" aria-label="目标温度"></label>`+
        row('快速对比',[20,90,100].map(t=>button('temperature',t,t+' ℃')));
    return row('选变化名称',routes.map(r=>button('guess',r.name,r.name)))+action('next','下一幅');
  }
  function html(id) {
    if (!Object.hasOwn(panels,id)) return '';
    const info=lessons[id], first=panels[id](initial());
    return `<section class="matter-phase" data-phase="${id}" aria-label="${info.title}">
      <div class="mph-title"><strong>${info.title}</strong>${action('reset','重来')}</div>
      <p>${info.task}</p>
      <div class="mph-board"><div class="mph-visual" data-ph-visual>${first.visual}</div>
        <div class="mph-controls">${controls(id)}</div>
      </div>
      <p data-ph-note role="status">${first.note}</p>
      <details><summary>模型说明与资料</summary>${info.model}
        <div>延伸阅读（需联网） · ${info.refs.map(key=>`<a href="${sources[key][1].replaceAll('&','&amp;')}" rel="noopener noreferrer" target="_blank">${sources[key][0]}</a>`).join('、')}</div>
      </details>
    </section>`;
  }
  const mounted = new WeakSet();
  function mount(cards) {
    cards.querySelectorAll('[data-phase].matter-phase').forEach(root=>{
      if (mounted.has(root)) return;
      mounted.add(root);
      const id=root.dataset.phase;
      const state=initial();
      const one=selector=>root.querySelector(selector);
      const buttons=[...root.querySelectorAll('button')];
      function draw() {
        const {visual,note}=panels[id](state);
        one('[data-ph-visual]').innerHTML=visual;
        one('[data-ph-note]').textContent=note;
        for (const b of buttons) {
          const {phAction,phFrom,phTo,phGuess,phTemperature}=b.dataset;
          if (phAction==='warm') b.disabled=state.liquid===4;
          if (phAction==='cool') b.disabled=state.liquid===0;
          if (phAction==='next') {
            b.disabled=!state.solved.has(state.index);
            b.textContent=state.solved.size===clues.length?'回看下一幅':'下一幅';
          }
          if (phFrom||phTo||phGuess||phTemperature) {
            const selected=phFrom===state.from || phTo===state.to || phGuess===state.guess || Number(phTemperature)===state.temperature;
            b.setAttribute('aria-pressed',String(selected));
          }
          if (phGuess) b.setAttribute('aria-disabled', String(state.solved.has(state.index)));
        }
        if (id==='mu1-3') {
          one('[data-ph-input]').value=state.temperature;
          one('[data-ph-target]').textContent=state.temperature+' ℃';
        }
      }
      root.addEventListener('click',event=>{
        const b=event.target.closest('button');
        if (!b || b.disabled || b.getAttribute('aria-disabled')==='true') return;
        for (const attr of ['action','from','to','guess','temperature']) {
          if (b.hasAttribute('data-ph-'+attr)) update(state,attr,b.getAttribute('data-ph-'+attr));
        }
        draw();
        if (b.dataset.phAction==='next' && state.solved.size<clues.length) {
          one('[data-ph-guess]').focus({preventScroll:true});
        }
      });
      root.addEventListener('input',event=>{
        const attr=event.target.dataset.phInput;
        if (attr==='temperature') {
          update(state,attr,event.target.valueAsNumber);
          draw();
        }
      });
      draw();
    });
  }
  if (commonJS) module.exports={html,panels,routeOf,boiling,initial,update};
  else window.MatterPhase={html,mount};
})();
