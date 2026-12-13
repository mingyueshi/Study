/* 元素探秘。所有变化由用户操作触发，每张知识卡各自保留一轮状态。 */
'use strict';
(() => {
  const commonJS = typeof module !== 'undefined';
  const data = commonJS ? require('./matter-elements-data.js') : window.MatterElementsData;
  if (!data) return;

  const byNumber = new Map(data.elements.map(([number, symbol, name, period, group, category, phase]) =>
    [number, {number, symbol, name, period, group, category, phase}]));
  const bySymbol = new Map([...byNumber.values()].map(e => [e.symbol, e]));
  const indexURL = () => typeof document !== 'undefined' &&
    document.querySelector('.study-topic-frame')?.dataset.elements || '/science/elements/';
  const detail = e => `<a class="me-link" data-me-link href="${indexURL()}${e.number}/" target="_blank" rel="noopener">查${e.name}的资料卡 ↗</a>`;
  const action = (key, label) => `<button type="button" data-me-action="${key}">${label}</button>`;
  const pager = (current,count) => `<div class="me-pager">第 ${current+1} / ${count} 题 ${action('next',current===count-1?'再来一轮':'下一题')}</div>`;
  const initial = () => ({sample:'water', picked:[], mistake:'', round:0, choice:null, clues:0, solved:false});

  // 球棍模型只承诺连接关系和基本形状。水分子两根键的夹角约为 104.5 度。
  const atomStyle = {
    H: {radius:34, light:'#93e2fd', dark:'#1766ac'},
    O: {radius:48, light:'#ffa89c', dark:'#bb3442'},
    C: {radius:43, light:'#8e9bac', dark:'#293548'},
  };
  function positions(key) {
    if (key === 'water') {
      const half = 52.25 * Math.PI / 180;
      const dx = 131*Math.sin(half), dy = 131*Math.cos(half);
      return [[220-dx,72+dy],[220,72],[220+dx,72+dy]];
    }
    return key === 'carbon' ? [[87,104],[220,104],[353,104]] : [[147,104],[293,104]];
  }
  function buildAtom(s,symbol) {
    const {atoms} = data.molecules[s.sample];
    const available = atoms.filter(a => a === symbol).length;
    const taken = s.picked.filter(a => a === symbol).length;
    if (s.solved) return;
    if (taken >= available) {
      s.mistake = available ? `${bySymbol.get(symbol).name}原子已经够了。再看看还有哪些空位。` :
        `这个模型用不到${bySymbol.get(symbol).name}原子。先看图上的提示，再试一次。`;
      return;
    }
    s.mistake = '';
    s.picked.push(symbol);
    s.solved = s.picked.length === atoms.length;
  }
  function picture(s) {
    const model = data.molecules[s.sample];
    const xy = positions(s.sample);
    const atoms = model.atoms.map((letter,i) => {
      const count = list => list.filter(a=>a===letter).length;
      return count(s.picked) >= count(model.atoms.slice(0,i+1)) ? letter : null;
    });
    const defs = Object.entries(atomStyle).map(([key,c]) => `<radialGradient id="me-atom-${key}" fx="29%" fy="20%" r="75%">
      <stop stop-color="${c.light}"/><stop offset=".8" stop-color="${c.dark}"/></radialGradient>`).join('');
    const bonds = xy.slice(1).map(([x,y],i) => {
      const [a,b] = xy[i];
      const style = atoms[i] && atoms[i+1] ? 'stroke="#5f718f"' : 'stroke="#9aafc1" stroke-dasharray="6 10"';
      return (s.sample === 'water' ? [0] : [-7,7]).map(offset =>
        `<path d="M${a} ${b+offset}L${x} ${y+offset}" stroke-width="6" stroke-linecap="round" ${style}/>`).join('');
    }).join('');
    const balls = xy.map(([x,y],i) => {
      const letter = atoms[i], r = atomStyle[model.atoms[i]].radius;
      const body = letter
        ? `<ellipse cy="${r+9}" rx="${r*.8}" ry="5" fill="#284e74" opacity=".13"/>
           <circle r="${r}" fill="url(#me-atom-${letter})"/>
           <path d="M${-r*.68} 0Q${-r*.58} ${-r*.65} 0 ${-r*.7}" fill="none" stroke="white" opacity=".4" stroke-width="4" stroke-linecap="round"/>`
        : `<circle r="${r}" stroke="#587b98" stroke-width="2" stroke-dasharray="6 5" fill="#fff"/>`;
      return `<g transform="translate(${x} ${y})">${body}
        <text y="10" font-size="31" text-anchor="middle" font-weight="800" fill="${letter?'#fff':'#496e90'}">${letter || '?'}</text></g>`;
    }).join('');
    const alt = atoms.map(a=>a ? bySymbol.get(a).name+'原子' : '空位').join('、');
    return `<svg class="me-diagram" data-reading-preserve role="img" aria-label="${model.label}分子模型，从左到右为${alt}" viewBox="0 0 440 213">
      <defs>${defs}<pattern id="me-grid" width="18" height="18" patternUnits="userSpaceOnUse">
        <circle cx="9" cy="9" r="1.2" fill="#bfd2df"/></pattern></defs>
      <rect width="440" height="213" fill="#eaf5fa" rx="16"/><rect width="440" height="213" fill="url(#me-grid)"/>
      ${bonds}${balls}</svg>`;
  }
  function modelRound(s) {
    const model = data.molecules[s.sample];
    const selector = Object.entries(data.molecules).map(([key,m]) =>
      `<button type="button" data-me-molecule="${key}" aria-pressed="${s.sample===key}">${m.label}</button>`).join('');
    const atomButtons = Object.keys(atomStyle).map(symbol =>
      `<button type="button" data-me-atom="${symbol}" aria-disabled="${s.solved}">
        <b style="background:${atomStyle[symbol].dark}">${symbol}</b> 加${bySymbol.get(symbol).name}</button>`).join('');
    const count = `${s.picked.length} 个原子 · ${new Set(s.picked).size} 种元素`;
    return {
      body: `<div class="me-options">${selector}</div>
        <div class="me-bench">${picture(s)}<div>
          <strong>${model.prompt}</strong>
          <div class="me-options me-atom-buttons">${atomButtons}</div>
          <div class="me-options"><b>${count}</b>${action('undo','撤回一个')}</div>
        </div></div>`,
      feedback: s.solved ? `拼好了！${model.label}　${model.formula}。${model.what}` :
        s.mistake || (s.picked.length ? `已放入 ${s.picked.join('、')}。还差 ${model.atoms.length-s.picked.length} 个原子。` : '任选一种需要的原子，点一下就能放进虚线圈。'),
    };
  }

  function matchRound(s) {
    const task = data.matches[s.round], goal = byNumber.get(task.target);
    const chosen = byNumber.get(s.choice);
    const buttons = task.choices.map(number=>{
      const e = byNumber.get(number);
      return `<button type="button" data-me-symbol="${e.symbol}" aria-pressed="${number===s.choice}" aria-disabled="${s.solved}">${e.symbol}</button>`;
    }).join('');
    return {
      body: `<div class="me-bench">
        <svg class="me-diagram" viewBox="0 0 400 196" role="img" data-reading-preserve aria-label="请给${goal.name}找符号">
          <rect width="400" height="196" fill="#ffefd2" rx="16"/>
          <g fill="#ffd383"><circle cx="78" cy="123" r="52"/><circle cx="308" cy="52" r="24"/></g>
          <g transform="rotate(-7 174 97)">
            <rect x="43" y="30" width="152" height="143" rx="14" fill="#b97b35"/>
            <rect x="43" y="24" width="152" height="143" rx="14" fill="#fff8ed"/>
            <text x="119" y="58" fill="#825521" text-anchor="middle" font-size="20">中文名</text>
            <text x="119" y="135" fill="#4b4030" font-weight="750" text-anchor="middle" font-size="62">${goal.name}</text>
          </g>
          <rect x="208" y="26" width="145" height="143" rx="14" stroke="#3d8175" stroke-width="3"
            stroke-dasharray="${s.solved?'none':'7 5'}" fill="${s.solved?'#d1f0df':'#fff'}"/>
          <text x="281" y="61" fill="#22675e" text-anchor="middle" font-size="20">元素符号</text>
          <text x="281" y="137" fill="#155c54" text-anchor="middle" font-size="60" font-weight="750">${s.solved?goal.symbol:'?'}</text>
        </svg>
        <div><div class="me-symbols">${buttons}</div>${pager(s.round,data.matches.length)}</div>
      </div>`,
      feedback: s.solved ? `配对成功！${goal.number} 号元素是${goal.name}。${task.explain}` :
        chosen ? `${chosen.symbol} 表示${chosen.name}。再给${goal.name}选一张名牌吧。` : `哪个符号代表${goal.name}？留心大小写。`,
    };
  }

  const columns = [1,2,13,14,15,16,17,18];
  function classification(e) {
    if (e.category === '类金属') return 'metalloid';
    return e.category.endsWith('非金属') || e.category === '稀有气体' ? 'nonmetal' : 'metal';
  }
  function tableRound(s) {
    const goal = byNumber.get(data.targets[s.round]);
    const chosen = byNumber.get(s.choice);
    // 左端留周期号，第 2 族后插一条窄缝，表示省去的空列。
    const colOf = g => columns.indexOf(g) + (g>2 ? 3 : 2);
    const headings = columns.map(g=>`<span style="grid-area:1 / ${colOf(g)}">${g}</span>`).join('');
    const periods = [1,2,3].map(p=>`<span class="me-row" style="grid-area:${p+1} / 1">${p}</span>`).join('');
    const cells = [...byNumber.values()].filter(e=>e.number<=18).map(e=>{
      const col = colOf(e.group);
      return `<button type="button" class="me-${classification(e)}" style="grid-area:${e.period+1} / ${col}"
        data-me-cell="${e.number}" aria-disabled="${s.solved}" aria-pressed="${e.number===s.choice}"
        aria-label="${e.number} 号${e.name}，${e.symbol}，第 ${e.period} 周期第 ${e.group} 族">
        <small>${e.number}</small><b>${e.symbol}</b>${e.name}</button>`;
    }).join('');
    const position = e=>`第 ${e.period} 周期、第 ${e.group} 族`;
    let feedback = '从左边的周期数和上面的族号出发，找到它们的交点。';
    if (chosen) {
      const move = chosen.period === goal.period ?
        `行对了，往${chosen.group < goal.group ? '右' : '左'}找一找。` :
        `往${chosen.period < goal.period ? '下' : '上'}找第 ${goal.period} 周期。`;
      feedback = `${s.solved ? '找到了！' : ''}${chosen.name} ${chosen.symbol} 位于${position(chosen)}。` +
        (s.solved ? `这是 ${chosen.number} 号元素，原子核里有 ${chosen.number} 个质子。${detail(chosen)}` : move);
    }
    return {
      body: `<div class="me-head"><strong>找${position(goal)}</strong>${pager(s.round,data.targets.length)}</div>
        <div class="me-tip">只看前 18 种元素，省去第 3～12 族的空列。<span>可左右滑动看全表。</span></div>
        <div class="me-scroll" role="region" tabindex="0" aria-label="周期表，横行是周期，竖列是族，可左右滚动">
          <div class="me-grid"><span class="me-row">族 →</span>${headings}${periods}
            <span class="me-empty">横行看周期 · 竖列看族</span>${cells}</div></div>
        <div class="me-key"><span class="me-metal">金属</span><span class="me-metalloid">类金属</span><span class="me-nonmetal">非金属</span></div>`,
      feedback,
    };
  }

  function detectiveRound(s) {
    const task = data.cases[s.round], goal = byNumber.get(task.target);
    const shown = s.solved ? 2 : s.clues;
    const clues = [...task.clues,`我的原子序数是 ${goal.number}。`].slice(0,shown+1);
    const buttons = task.choices.map(number=>{
      const e = byNumber.get(number);
      return `<button type="button" data-me-detect="${number}" aria-pressed="${number===s.choice}" aria-disabled="${s.solved}">
        <span>${e.number} 号</span><b>${e.symbol}</b>${e.name}</button>`;
    }).join('');
    return {
      body: `<div class="me-envelope">
        <svg data-reading-preserve aria-hidden="true" viewBox="0 0 90 90">
          <path d="M4 23Q4 18 10 18H35L43 28H78Q84 28 84 34V74H4Z" fill="#ec9a36"/>
          <rect x="13" y="12" width="60" height="56" rx="6" fill="#fffdf3" stroke="#704928" stroke-width="2"/>
          <path d="M22 24h43M22 33h28" stroke="#aa8453" stroke-width="4" stroke-linecap="round"/>
          <rect x="4" y="42" width="80" height="34" rx="6" fill="#ffd875"/>
          <path d="M62 59L79 80" stroke="#224446" stroke-width="9" stroke-linecap="round"/>
          <circle cx="52" cy="47" r="17" fill="#a5e2d9" stroke="#224446" stroke-width="4"/>
          <path d="M43 45Q44 39 51 39" stroke="white" stroke-width="4" fill="none" stroke-linecap="round"/>
        </svg><ol>${clues.map(c=>`<li>${c}</li>`).join('')}</ol>
      </div><div class="me-suspects">${buttons}</div>
      <div class="me-head">
        <button type="button" data-me-action="clue" aria-disabled="${shown===2}">${shown===2?'线索已齐':'再看一条线索'}</button>
        ${pager(s.round,data.cases.length)}
      </div>
      <a class="me-link" href="${indexURL()}" target="_blank" rel="noopener">打开查元素周期表 ↗</a>`,
      feedback: s.solved ? `找到了${goal.name} ${goal.symbol}！${task.explain} ${detail(goal)}` :
        s.choice ? `这一份是${byNumber.get(s.choice).name}的资料卡。再对照一条线索，看看谁更合适。` :
        '一条线索可能对应多个候选者。可以先猜，也可以再要一条。',
    };
  }

  const rounds = {'mu5-1':modelRound,'mu5-2':matchRound,'mu5-3':tableRound,'mu5-4':detectiveRound};
  function reduce(id, s, key, value) {
    const next = {...s, picked:s.picked.slice()};
    if (key === 'meAction' && value === 'reset') return initial();
    if (id === 'mu5-1') {
      if (key === 'meMolecule' && value !== s.sample) return {...initial(),sample:value};
      if (key === 'meAtom') buildAtom(next,value);
      if (key === 'meAction' && value === 'undo') {
        next.picked.pop();
        next.solved = false;
        next.mistake = '';
      }
      return next;
    }
    const list = id==='mu5-2' ? data.matches : id==='mu5-3' ? data.targets : data.cases;
    if (key==='meAction' && value==='next') return {...initial(),round:(s.round+1)%list.length};
    if (s.solved) return next;
    if (key==='meAction' && value==='clue') next.clues = Math.min(2,next.clues+1);
    if (['meSymbol','meCell','meDetect'].includes(key)) {
      const target = list[s.round];
      next.choice = key==='meSymbol' ? bySymbol.get(value).number : Number(value);
      next.solved = next.choice === (target.target || target);
    }
    return next;
  }

  function html(id) {
    const lesson = data.lessons[id];
    if (!lesson) return '';
    const source = data.sources[lesson.source];
    const {body,feedback} = rounds[id](initial());
    return `<section class="me-lab" data-me="${id}" aria-label="${lesson.title}">
      <div class="me-head"><strong>${lesson.title}</strong>${action('reset','从头再来')}</div>
      <p>${lesson.prompt}</p>
      <div data-me-work>${body}</div>
      <div class="me-feedback" data-me-feedback role="status">${feedback}</div>
      <p>${lesson.swap}</p>
      <details><summary>模型说明与资料</summary><p>${lesson.model}</p>
        <a class="me-link" href="${source.url}" target="_blank" rel="noopener noreferrer">${source.title}（需联网）↗</a></details>
    </section>`;
  }
  const mounted = new WeakSet();
  function mount(cards) {
    cards.querySelectorAll('[data-me]').forEach(root=>{
      if (mounted.has(root)) return;
      mounted.add(root);
      let state = initial();
      const id = root.dataset.me;
      const work = root.querySelector('[data-me-work]');
      root.addEventListener('click',event=>{
        const button = event.target.closest('button');
        if (!button || !root.contains(button) || button.getAttribute('aria-disabled')==='true') return;
        const attr = [...button.attributes].find(a=>a.name.startsWith('data-me-'));
        if (!attr) return;
        const key = Object.keys(button.dataset).find(k=>k.startsWith('me'));
        state = reduce(id,state,key,attr.value);
        const scroll = root.querySelector('.me-scroll')?.scrollLeft || 0;
        const {body,feedback} = rounds[id](state);
        const active = document.activeElement===button;
        work.innerHTML = body;
        const status = root.querySelector('[data-me-feedback]');
        status.innerHTML = feedback;
        if (scroll && attr.value!=='reset') root.querySelector('.me-scroll').scrollLeft = scroll;
        if (active) root.querySelector(`[${attr.name}="${attr.value}"]`)?.focus({preventScroll:true});
      });
    });
  }
  if (commonJS) module.exports = {positions, initial, rounds, reduce, html};
  else window.MatterElements = {html,mount};
})();
