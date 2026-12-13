/* 五级缩放台。物体和下方标尺共用数字基准，比较只按一个方向上的长度。 */
'use strict';
(() => {
  const data = typeof module !== 'undefined' ? require('./microbe-scale-data.js') : window.MICROBE_SCALE;
  if (!data) return;
  const {levels, challenges, storeKey} = data;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const repeat = (n,draw) => Array.from({length:n},(_,i)=>draw(i)).join('');

  function levelRatios(items) {
    const width = l => l.nm || levels.find(v=>v.id===l.id)?.nm;
    return items.slice(1).map((l,i)=>{
      if(!width(items[i]) || !width(l)) throw new Error('缺少级宽基准');
      return Math.round(width(items[i])/width(l));
    });
  }
  function cleanProgress(raw,questions) {
    const clean = {};
    if (!raw || typeof raw !== 'object') return clean;
    questions.forEach(q => {
      const r = raw[q.id];
      if (r && [r.first,r.last].every(n=>Number.isInteger(n) && n>=0 && n<q.options.length)) clean[q.id]={first:r.first,last:r.last};
    });
    return clean;
  }
  const width=216;
  const markWidth=l=>width*l.markNm/l.nm;
  const shapes = {
    hair:()=>`<circle r="108" fill="#694632"/><circle r="99" fill="#bf8555"/>
      ${repeat(26,i=>`<g transform="rotate(${i*360/26})"><path d="M-4-96Q10-82 3-51" stroke="#8e5735" opacity=".5" stroke-width="6" fill="none" stroke-linecap="round"/>
      <ellipse cy="-76" rx="2.5" ry="9" fill="#ffda96" opacity=".65"/></g>`)}
      <circle r="40" fill="#995d3e"/><circle r="29" fill="#6e422c"/><path d="M-22-6q13-21 32-10" fill="none" stroke="#bd8559" stroke-width="8" stroke-linecap="round"/>`,
    cell:()=>`<path d="M-108-11L-69-79 -13-92 63-77 108-22 85 57 31 83-32 94-94 55Z" fill="#a34e54"/>
      <path d="M-102-11L-65-74 -13-86 59-71 102-20 80 52 29 78-31 88-88 52Z" fill="#f9ab88"/>
      <g stroke="#ffe6bd" stroke-width="4" stroke-linecap="round" fill="none" opacity=".85">
      ${repeat(6,i=>`<path transform="translate(${(i%2)*11-6} ${i*20-50})" d="M-62 1Q-27-11 4 0T62 0"/>`)}</g>
      <path d="M-78-32L-58-64 -20-73" fill="none" stroke="#fff5d8" stroke-width="7" stroke-linecap="round"/>`,
    bacteria:()=>`<rect x="-108" y="-53" width="216" height="106" rx="53" fill="#106956"/>
      <rect x="-101" y="-46" width="202" height="92" rx="46" fill="#71d9a9"/>
      <rect x="-92" y="-38" width="184" height="76" rx="38" fill="#40b892"/>
      <g fill="#0e7259">${repeat(16,i=>`<circle cx="${(i*67)%139-69}" cy="${(i*29)%56-28}" r="${2+i%3}"/>`)}</g>
      <path d="M-84-20Q-76-31-57-31H-2" fill="none" stroke="#d8fbde" stroke-width="7" stroke-linecap="round"/>`,
    virus:()=>`<circle r="89" fill="#534991"/>
      ${repeat(16,i=>`<g transform="rotate(${i*22.5})"><path d="M0-84V-102" stroke="#534991" stroke-width="6"/><circle cy="-102" r="6" fill="#8559ad"/></g>`)}
      <circle r="81" fill="#b998dd"/><circle r="70" fill="#9570be"/>
      <path d="M-50-14Q-3-63 27-30T3 28T-17-14T45 0 4 47-59 13" fill="none" stroke="#fce499" stroke-width="7" stroke-linecap="round"/>`,
    molecule:()=>`<circle cy="28" r="70" fill="#c53750"/><circle cy="21" r="61" fill="#ed5e6c"/>
      ${[-70,70].map(x=>`<g transform="translate(${x} -26)"><circle r="38" fill="#568ba5"/><circle r="33" fill="#e7f8ff"/><path d="M-18-13Q-11-23 4-23" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/></g>`).join('')}
      <text x="0" y="46" text-anchor="middle" fill="white" font-size="42" font-weight="900">O</text>
      ${[-70,70].map(x=>`<text x="${x}" y="-15" text-anchor="middle" fill="#35546e" font-size="31" font-weight="800">H</text>`).join('')}`,
  };
  function picture(l,mark=true) {
    const half=markWidth(l)/2;
    return `<svg viewBox="0 0 400 ${mark?344:256}" aria-label="${esc(l.address)}示意图，${esc(l.sizeLabel)}${mark?'，标尺表示'+l.markLabel:''}" role="img" data-reading-preserve>
      <rect width="400" height="344" fill="#e9f6f5"/>
      <circle cx="200" cy="128" r="120" fill="#fff" opacity=".7"/>
      <g transform="translate(200 128)">${shapes[l.id]()}</g>
      ${mark?`<g stroke="#557985" stroke-width="2" stroke-dasharray="5 5"><path d="M92 128V258M308 128V258"/></g>
        <path d="M92 249V263M92 256H308M308 249V263" stroke="#557985" stroke-width="3"/>
        <path d="M${200-half} 276v16m0-8h${half*2}m0-8v16" stroke="#11495c" stroke-width="5" fill="none"/>
        <text x="200" y="324" text-anchor="middle" font-size="25" font-weight="800" fill="#11495c">标尺 ${esc(l.markLabel)}</text>`:''}
    </svg>`;
  }
  function compare(fixed,current) {
    const [large,small]=fixed.nm>current.nm?[fixed,current]:[current,fixed];
    const ratio=large.nm/small.nm;
    const meters=[fixed,current].map(item=>`<div class="mop-strip"><span>${esc(item.name)} · ${item.nm} 纳米</span>
      <div aria-hidden="true"><i style="width:${100*item.nm/large.nm}%"></i></div></div>`).join('');
    const description=ratio===1?'固定好了。再选上方另一站，两条线会按同一把尺来画。':
      `${large.name}的这段长度约是${small.name}的 ${Number(ratio.toPrecision(3))} 倍。${ratio>200?'短线可能细到看不见，请读数字。':''}`;
    return `${meters}<p>${description}</p>`;
  }
  function render() {
    return `<section class="mscale-section" id="scale-address" aria-labelledby="scale-title">
      <h2 id="scale-title">尺度缩放台</h2><p>${esc(data.scaleNote)}</p>
      <div class="mscale-stops" role="group" aria-label="选择缩放级别">${levels.map((l,i)=>`<button type="button" data-level="${i}" aria-pressed="${i===0}">${esc(l.name)}</button>`).join('')}</div>
      <label class="mscale-slider">换一站<input type="range" min="0" max="${levels.length-1}" step="1" value="0" aria-label="缩放级别" data-scale-slider></label>
      <div class="mscale-address"><div class="mscale-stage" data-scale-stage></div><div data-scale-info aria-live="polite"></div></div>
      <button type="button" data-scale-pin aria-pressed="false">固定这一站</button>
      <div data-scale-compare aria-live="polite"></div>
      <details><summary>图里的尺子怎么读</summary>
        <p>浅色横线量的是图中物体的宽度，深色标尺对应线下的数字。每站都用代表值，真实物体大小会有差别。画的是简化外形，颜色仅用于区分。两站对比只看长度，不能当成面积或体积的比例。</p>
        <p>资料来源（英文，需联网）</p>
        ${Object.values(data.sources).map(s=>`<a target="_blank" rel="noopener noreferrer" href="${esc(s.url)}">${esc(s.name)} ↗</a>`).join('')}
      </details>
      </section>
      <section class="mscale-section" id="scale-challenges" aria-labelledby="scale-challenge-title">
        <h2 id="scale-challenge-title">尺度观察挑战</h2>
        <p>孩子先选，家长追问依据。回到课文找线索后可以改选。首次作答和订正分开记。</p>
        <p class="mscale-progress" role="status"></p>
        <div class="mscale-questions">${challenges.map((q,i)=>`<fieldset data-question="${esc(q.id)}"><legend>${i+1}．${esc(q.question)}</legend>
          <div class="mscale-options">${q.options.map((s,n)=>`<button type="button" data-answer="${n}" aria-pressed="false">${esc(s)}</button>`).join('')}</div>
          <p class="mscale-feedback" aria-live="polite"></p><a href="${esc(q.link)}">回到课文找线索 ↑</a></fieldset>`).join('')}</div>
      </section>`;
  }
  if(typeof module!=='undefined') { module.exports={render,levelRatios,cleanProgress,picture,compare,markWidth}; return; }
  const records=new Map();
  let memory=null, current=0, fixed=null;
  function read() {
    if (memory) return memory;
    try { return cleanProgress(JSON.parse(localStorage.getItem(storeKey)),challenges); }
    catch { memory={}; return memory; }
  }
  function mount(fig) {
    const root=fig.matches?.('.fig')?fig:fig.querySelector('.fig[data-fig="microbe-scale-lab"]') || fig;
    if(records.has(root) || !root.querySelector('[data-scale-stage]')) return;
    let progress=read();
    const stage=root.querySelector('[data-scale-stage]');
    const info=root.querySelector('[data-scale-info]');
    const pin=root.querySelector('[data-scale-pin]');
    function compareView() {
      pin.setAttribute('aria-pressed',String(!!fixed));
      pin.textContent=fixed?'取消固定 · '+fixed.name:'固定这一站做比较';
      root.querySelector('[data-scale-compare]').innerHTML=fixed?compare(fixed,levels[current]):'';
    }
    function level(index) {
      if(!levels[index]) return;
      current=index;
      const l=levels[index];
      stage.innerHTML=picture(l);
      info.innerHTML=`<p class="mscale-address-path">第 ${index+1} / ${levels.length} 站</p><h3>${esc(l.address)}</h3>
        <p class="mscale-size">${esc(l.sizeLabel)} · ${esc(l.tool)}</p><p>${esc(l.text)}</p>
        <p class="mscale-compare">${esc(l.compare)}</p><a href="${esc(l.link)}">${esc(l.linkLabel)} →</a>`;
      root.querySelectorAll('[data-level]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.level===index)));
      const slider=root.querySelector('[data-scale-slider]');
      slider.value=index; slider.setAttribute('aria-valuetext',l.name);
      compareView();
    }
    function updateQuestion(q) {
      const field=root.querySelector(`[data-question="${q.id}"]`), r=progress[q.id];
      field.querySelectorAll('[data-answer]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.answer===r?.last)));
      const verdict=r?.last===q.answer ? (r.first===q.answer?'答对了。':'订正成功。') : '再观察一下。';
      field.querySelector('.mscale-feedback').textContent=r?verdict+q.explanation:'';
      field.dataset.result=r?(r.last===q.answer?'correct':'retry'):'';
    }
    function summary() {
      const attempted=challenges.filter(q=>progress[q.id]);
      const first=attempted.filter(q=>progress[q.id].first===q.answer).length;
      const correct=attempted.filter(q=>progress[q.id].last===q.answer).length;
      root.querySelector('.mscale-progress').textContent=`已尝试 ${attempted.length}／${challenges.length} 题 · 首次答对 ${first} 题 · 当前答对 ${correct} 题。${memory?'浏览器暂时不能保存，记录仅在当前页面保留。':'记录仅保存在当前浏览器。'}`;
    }
    function click(e) {
      const stop=e.target.closest('[data-level]');
      if(stop) level(+stop.dataset.level);
      if(e.target.closest('[data-scale-pin]')) { fixed=fixed?null:levels[current]; compareView(); }
      const button=e.target.closest('[data-answer]');
      if(!button) return;
      const q=challenges.find(q=>q.id===button.closest('[data-question]').dataset.question);
      const answer=Number(button.dataset.answer);
      progress=read();
      progress[q.id]={first:progress[q.id]?.first??answer,last:answer};
      if(!memory) {
        try { localStorage.setItem(storeKey,JSON.stringify(progress)); }
        catch { memory=progress; }
      }
      challenges.forEach(updateQuestion); summary();
    }
    function input(e){ if(e.target.matches('[data-scale-slider]')) level(+e.target.value); }
    root.addEventListener('click',click);
    root.addEventListener('input',input);
    level(current);
    challenges.forEach(updateQuestion); summary();
    records.set(root,()=>{
      root.removeEventListener('click',click);
      root.removeEventListener('input',input);
      records.delete(root);
    });
  }
  const dispose=()=>{ for(const remove of records.values()) remove(); };
  const prune=()=>{ for(const [el,remove] of records) if(!el.isConnected) remove(); };
  window.MicrobeScale={render,mount,dispose,prune,picture};
})();
