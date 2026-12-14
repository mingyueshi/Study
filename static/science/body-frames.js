/* 两幅定格图提取同一动画的局部线索。只在点击“回原图看”时改变播放器。 */
(() => {
  'use strict';
  const node = typeof module !== 'undefined';
  const player = node ? require('./body-process.js') : window.BodyProcess;
  const cards = node ? require('./body-frames-data.js') : window.BodyFrameCards;
  const ink = '#244f56', red = '#b43e40', blue = '#276f9a', gold = '#b97813', green = '#207963';
  const line = (d, stroke, width = 3, fill = 'none') =>
    `<path d="${d}" stroke="${stroke}" stroke-width="${width}" fill="${fill}"/>`;
  const circle = (x,y,r,fill,stroke='none',width=2) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  function arrow(x,y,x2,y2,color) {
    const angle = 180 / Math.PI * Math.atan2(y2-y,x2-x);
    return line(`M${x} ${y}L${x2} ${y2}`,color,5)+
      `<path transform="translate(${x2} ${y2}) rotate(${angle})" d="M-11 -9L3 0L-11 9Z" fill="${color}"/>`;
  }
  const trace = (d,outer,inner,w) => line(d,outer,w+5)+line(d,inner,w);
  function alveolus() {
    return line('M65 15V38C19 59 19 129 78 136Q137 138 141 93Q151 61 101 36V15','#738f48',4,'#dcf1ae')+
      line('M66 47Q43 65 47 90','#fafee3',8)+
      trace('M204 21C249 38 247 140 195 151','#a24147','#eda097',33)+
      circle(223,43,9,red)+circle(232,103,9,red)+circle(213,134,9,red)+
      arrow(80,69,225,69,red)+arrow(206,106,81,106,blue);
  }
  function lungs({phase,fraction}) {
    if (phase==='exchange') return alveolus();
    const inhale = phase==='inhale';
    const extent = player.smooth(inhale?fraction:1-fraction);
    const top = 117+27*extent;
    return line('M122 8L73 30Q38 53 48 158H252Q265 56 225 30L178 8','#d9b491',2.5,'#fff4dc')+
      trace('M150 11V61M111 92L150 52L189 92','#b28443','#efc784',11)+
      [1,-1].map(side=>`<g transform="translate(150 38) scale(${side*(.87+.18*extent)} ${.84+.23*extent})">
        ${line('M10 16C10-20 90 15 80 83Q75 106 18 83Q6 80 10 16Z','#2a7867',3,'#82cfb8')}
        ${line('M10 27L46 52L49 75M41 48L61 44M33 43L29 62','#edfcd0',5)}</g>`).join('')+
      line(`M72 153Q150 ${2*top-153} 228 153`,'#a45835',8)+
      '<path d="M61 153H239" stroke="#745237" stroke-width="2" stroke-dasharray="5 6"/>'+
      (inhale?arrow(150,10,150,48,green):arrow(150,48,150,10,green));
  }
  function digestion({phase}) {
    if (phase==='esophagus') {
      return line('M118 8V31C118 53 135 40 126 62Q110 88 118 111V160H182V111Q193 76 174 62C163 40 182 53 182 31V8','#a0644e',4,'#f3bd9d')+
        line('M132 8V25Q132 41 143 46M168 8V25Q168 41 157 46','#fff0ce',9)+
        circle(150,83,20,'#ffda66','#8a4a22',3)+circle(143,78,5,'#fff5bf')+circle(156,91,4,'#bd7226')+
        arrow(63,47,121,47,red)+arrow(238,47,179,47,red)+arrow(150,112,150,145,ink);
    }
    if (phase==='stomach') {
      return line('M99 9Q104 68 143 37C211-4 275 79 202 128C163 154 100 108 87 155L58 149Q70 111 97 102Q122 95 95 68Q72 45 73 9','#a46038',4,'#f1bb86')+
        line('M105 75Q139 36 212 61C241 154 129 128 104 112Q121 94 105 75','#d58847',2,'#f9d56d')+
        [[130,93],[155,101],[175,78],[188,96],[143,68],[202,74]].map(([x,y])=>circle(x,y,5,'#ffe9a3','#a45c30')).join('')+
        line('M135 80C152 44 232 56 200 99',ink,4)+arrow(200,99,174,110,ink);
    }
    const small = phase==='intestine';
    return trace(small?'M119 21H73Q38 21 38 42T73 63H124Q158 63 158 85T124 107H76Q38 107 38 128T76 149H116':
      'M42 141V54Q42 31 66 31H121Q148 31 148 58V141','#ab6b49','#f5bd92',small?20:35)+
      (small?'':'<path d="M42 141V54Q42 31 66 31H121Q148 31 148 58V141" fill="none" stroke="#cc885c" stroke-width="17" stroke-dasharray="4 13"/>')+
      arrow(178,65,254,65,small?green:blue)+
      (small?[186,214,242].map((x,i)=>circle(x,101+(i%2)*9,9,'#77bd74',green)).join(''):
        [175,211,247].map(x=>`<path transform="translate(${x} 82)" d="M0 0Q-21 31 0 34Q21 31 0 0Z" fill="#74c4e3" stroke="${blue}" stroke-width="2"/>`).join(''));
  }
  function heart({phase}) {
    const fill=phase==='fill', bottom=fill?152:134;
    return line('M78 34C112 5 134 23 150 37Q201 3 223 40Q264 114 151 164Q52 129 78 34Z','#a95954',3,'#ffcec2')+
      [0,1].map(i=>{
        const x=i?188:112, color=i?red:blue, tint=i?'#f2897e':'#87c5e7';
        return circle(x,52,24,tint,color,3)+
          line(`M${x-27} 84h54v14Q${x+27} ${bottom-14} ${x+(i?-24:24)} ${bottom}Q${x-27} ${bottom-27} ${x-27} 84Z`,color,3,tint)+
          (fill?arrow(x,55,x,108,ink):arrow(x,103,i?247:52,39,color));
      }).join('');
  }
  function circuit({phase}) {
    const lungs=phase==='oxygenate', before=lungs?blue:red, after=lungs?red:blue;
    return (lungs?
      line('M123 12V29C52 48 89 112 152 96C219 108 238 54 178 30V12','#749247',3,'#daefad')+line('M113 44Q96 56 103 68','#fcffde',7):
      [90,150,210].map((x,i)=>circle(x,47+i%2*12,29,'#e0c6ef','#785f8f')+circle(x-8,40+i%2*12,10,'#936bac')).join(''))+
      line('M39 132H261','#864b4b',48)+line('M39 132H150',before,41)+line('M150 132H261',after,41)+
      circle(67,132,12,'#fff',before)+circle(230,132,12,'#fff',after)+
      arrow(83,132,114,132,'#fff')+arrow(172,132,203,132,'#fff')+
      arrow(149,lungs?57:127,149,lungs?127:57,'#264d42')+circle(149,lungs?52:130,7,'#f7d866',ink);
  }
  function arm({phase, fraction}) {
    const angle = player.armAngleAt({phase:{id:phase},fraction});
    const bend = phase==='bend', w=11+angle*.11;
    const rad=angle*Math.PI/180, insertX=112+21*Math.sin(rad), insertY=99+21*Math.cos(rad);
    return trace('M112 21V99','#cfa773','#f5daa7',31)+
      line('M94 32L111 16M99 96L104 106','#607e9f',4)+
      line('M94 32Q62 64 99 96Q112 60 94 32Z',blue,3,'#94bcd5')+
      `<g transform="rotate(${-angle} 112 99)">${trace('M112 99V152','#cfa773','#f5daa7',27)}
        ${line('M106 112V146M118 112V146','#aa835e',4)}</g>`+
      line(`M132 30L116 15M135 ${110-angle*.21}L${insertX} ${insertY}`,'#a57055',4)+
      line(`M132 30Q${132+w} 65 135 ${110-angle*.21}Q${132-w} 65 132 30Z`,red,3,'#ee8e76')+
      circle(112,99,10,'#fff4d1','#956942',3)+
      line('M183 149Q207 117 185 60',ink,4)+
      (bend?arrow(192,85,185,60,ink):arrow(194,126,183,149,ink));
  }
  function nerves({phase,fraction}) {
    const sense = phase==='sense', processed=phase==='process';
    const grip = phase==='respond'&&fraction>.7;
    return line('M56 154V98Q55 80 42 74C9 28 61-3 99 23L120 63L105 65V81H89V100L157 123L216 110L222 134L155 151L104 139L103 159','#a78364',2,'#fbe3b9')+
      (processed?circle(72,47,43,'#fff0a4',gold,4):'')+
      line('M42 47Q28 30 58 25Q76 8 91 27Q111 30 95 55Q80 69 65 56Q46 67 42 47Z','#994a51',3,'#eeaaa1')+
      line('M53 34Q72 34 69 49M75 25Q97 28 81 44','#be716b',3)+
      circle(242,101,29,'#88d4cc',green,3)+line('M217 89Q242 100 245 129',green,2)+
      line(grip?'M216 121Q244 141 263 113M217 116Q242 122 257 105':'M216 121L257 132M216 115L257 127','#b28052',6)+
      line('M73 50V105L157 137L212 121',processed?'#b98160':sense?gold:blue,5)+
      (processed?circle(73,50,7,'#fff',gold):sense?arrow(73,90,73,54,gold):arrow(170,133,207,122,blue))+
      (grip?circle(212,121,8,'#fff',blue,4):'');
  }
  function eye({phase}) {
    const signal=phase==='vision';
    return trace('M183 88L267 113','#ad7441','#eab469',17)+
      circle(133,84,69,'#fffdf1','#be946c',4)+
      line('M137 24C216 24 216 145 137 145','#d06c54',8)+
      line('M80 45Q37 84 80 122Z','#519f95',3,'#99d6c7')+
      '<ellipse cx="89" cy="83" rx="10" ry="30" stroke="#789f53" stroke-width="3" fill="#d3e8ae"/>'+
      line('M17 56L89 68L192 84L89 100L17 112',signal?'#d8c8a5':gold,4)+
      (signal?arrow(198,90,264,111,blue)+circle(234,101,7,'#fff',blue):
        circle(147,77,6,'#fdd75e',gold)+circle(147,90,6,'#fdd75e',gold));
  }
  function ear({phase}) {
    const signal=phase==='hearing';
    return line('M12 40Q55 48 40 87H98L107 119H43Q38 158 14 144','#ad765b',4,'#ffdfad')+
      line('M94 70L105 127','#a8604c',8)+
      line('M103 91L124 52L146 74L167 69','#996547',8)+
      trace('M168 69C193 29 243 69 214 108C178 151 129 77 180 71Q207 69 194 93T172 92','#975836','#edb778',11)+
      line('M216 114L280 78',blue,8)+
      (signal?arrow(224,109,274,81,blue)+circle(248,95,7,'#fff',blue):
        line('M76 76Q67 90 79 108M64 74Q53 92 68 113',gold,4)+
        circle(146,74,9,'#ffe58b',gold,3)+arrow(120,39,161,43,gold));
  }
  const illustrations={breath:lungs, food:digestion, pump:heart, circuit, arm, signal:nerves, eye, ear};
  function picture(shot) {
    return `<svg viewBox="0 0 300 174" aria-hidden="true" data-reading-preserve stroke-linecap="round" stroke-linejoin="round">
      <rect width="300" height="174" rx="8" fill="#f2f8ed"/>${illustrations[shot.mode](shot)}</svg>`;
  }
  if (node) { module.exports={picture}; return; }
  if (!player || !cards) return;
  const box = document.querySelector('[data-body-process] [data-body-activity]');
  if (!box || !cards[box.dataset.bodyActivity]) return;
  const rounds = cards[box.dataset.bodyActivity];
  const stage = box.closest('[data-body-process]').querySelector('.body-process-stage');
  const back = document.createElement('button');
  back.type = 'button';
  back.dataset.bfmReturn = '';
  back.hidden = true;
  stage.prepend(back);
  const letters=['A','B'];
  let index=0, solved=false, origin;
  function render() {
    solved=false;
    const round = rounds[index];
    back.hidden=true;
    box.innerHTML = `<section class="bfm-panel" aria-labelledby="bfm-heading">
      <div class="bfm-top"><span>定格侦探 · ${index+1} / ${rounds.length}</span><button type="button" data-bfm-reset>重来</button></div>
      <h3 id="bfm-heading" tabindex="-1">${round.question}</h3>
      <p>${index?'家长选图，孩子来问理由。':'孩子点图作答，家长帮忙找线索。'}两图都是局部示意。</p>
      <div class="bfm-pair">${round.shots.map((s,i)=>`<div>
        <button type="button" data-bfm-choice="${i}" aria-pressed="false" aria-label="图 ${letters[i]}，${s.alt}">
          ${picture(s)}<span>${letters[i]}<b data-bfm-label></b></span></button>
        <button type="button" data-bfm-seek="${i}">回原图看 ${letters[i]} ↑</button></div>`).join('')}</div>
      <div class="bfm-end"><p role="status" data-bfm-note>拿不准？回到原图，看看这一刻前后发生了什么。</p>
        <button type="button" data-bfm-next disabled>${index===0?'下一题 →':'再玩一次'}</button></div>
    </section>`;
  }
  function vote(choice) {
    if (solved) return;
    const round=rounds[index];
    solved=choice===round.answer;
    box.querySelectorAll('[data-bfm-choice]').forEach((btn,i)=>{
      btn.setAttribute('aria-pressed',String(i===choice));
      btn.setAttribute('aria-disabled',String(solved));
      if (solved) btn.querySelector('[data-bfm-label]').textContent=' · '+round.shots[i].label;
    });
    box.querySelector('[data-bfm-note]').textContent=solved?
      (index?'两题都找到了！':'找对了！')+round.why:'再看一眼。'+round.hint;
    box.querySelector('[data-bfm-next]').disabled=!solved;
  }
  function focusHere(target, where) {
    target.focus({preventScroll:true});
    where.scrollIntoView({block:'start',behavior:'instant'});
  }
  back.addEventListener('click',()=>{back.hidden=true;focusHere(origin,box);});
  box.addEventListener('click',event=>{
    const button=event.target.closest('button');
    if (!button) return;
    const d=button.dataset;
    if ('bfmChoice' in d) vote(Number(d.bfmChoice));
    if ('bfmSeek' in d && player.freeze(rounds[index].shots[d.bfmSeek])) {
      origin=button;
      back.hidden=false;
      back.textContent=`返回定格题 · 图 ${letters[d.bfmSeek]} ↓`;
      focusHere(back,stage);
    }
    if ('bfmReset' in d || ('bfmNext' in d && solved)) {
      index='bfmReset' in d ? 0 : (index+1)%rounds.length;
      render();
      focusHere(box.querySelector('h3'),box);
    }
  });
  render();
})();
