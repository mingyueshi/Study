/* 观察台。每个活动独立存放本次状态，示意图和读数从同一模型生成。 */
'use strict';
(() => {
  const data = typeof module !== 'undefined' ? require('./matter-family-data.js') : window.MatterFamilyData;
  if (!data) return;
  const {samples,materials,models,mysteries} = data;
  const list = n => Array.from({length:n},(_,i)=>i);
  const temps = [20,40,60];
  function solution(material, temperature, amount) {
    const limit = materials[material].limits[temps.indexOf(temperature)];
    const dissolved = Math.min(amount,limit);
    return {limit, dissolved, rest:amount-dissolved};
  }
  function balance(a,b) {
    const pairs = Math.min(a,b);
    return {pairs,acid:a-pairs,base:b-pairs};
  }
  const weight = step => ({scale:100-2*step,escaped:2*step});
  const separation = ['water','filter','evaporate'];
  const lab = {
    'mu2-1':{stage:0},'mu2-2':{material:'salt',temperature:20,amount:40},'mu2-3':{water:false,salt:false,sand:false,show:false},
    'mu2-4':{step:0,error:''},'mu3-1':{sample:0,guess:''},'mu3-2':{sample:'vinegar'},'mu3-4':{acid:3,base:1},
    'mu4-1':{case:0,clue:false,guess:''},'mu4-2':{step:0},'mu4-3':{stage:0,coat:false},'mu4-4':{scene:0},
  };
  const result = (art,note) => ({art,note});
  const svg = (title,inside,h=240) => `<svg viewBox="0 0 600 ${h}" data-reading-preserve role="img" aria-label="${title}">
    <rect width="600" height="${h}" rx="18" fill="#f0f8fa"/>${inside}</svg>`;
  const text = (x,y,value,fill='#28445a',size=20) => `<text x="${x}" y="${y}" text-anchor="middle" fill="${fill}" font-weight="700" font-size="${size}">${value}</text>`;
  // 二维低差异序列让颗粒分散在水里，重绘时保持相同位置。
  const dots = (count,seed,fill,r=4,height=78) => list(count).map(i=>{
    const x=Math.round(((i+seed)*0.754877666 % 1)*110-55);
    const y=Math.round(((i+seed)*0.569840296 % 1)*height+56);
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  }).join('');
  // 杯内以 (0,0) 为杯口中心，深 150。不同材料的标记不代表粒子形状或真实比例。
  function cup(x,y,fill,inside='',label='') {
    return `<g transform="translate(${x},${y})">
      <ellipse cx="0" cy="154" rx="83" ry="7" fill="#204a6120"/>
      <path d="M-70 0H-80L-70 13V135Q-70 150-55 150H55Q70 150 70 135V0" fill="#fff" stroke="#35647a" stroke-width="4" stroke-linejoin="round"/>
      <path d="M-66 44H66V135Q66 146 55 146H-55Q-66 146-66 135Z" fill="${fill}"/>
      ${fill==='#fff'?'':`<ellipse cy="44" rx="66" ry="5" fill="${fill}" stroke="#2d526555" stroke-width="2"/>`}
      ${inside}
      <path d="M-56 22V122" stroke="#fff" stroke-width="6" opacity=".5" stroke-linecap="round"/>
      <path d="M46 30h16m-11 20h11m-16 20h16m-11 20h11m-16 20h16" stroke="#1e455970" stroke-width="2"/>
      ${label?text(0,183,label):''}</g>`;
  }
  const water = '#9ddbed';
  const sediment = (color='#ad7545',height=22) => `<path d="M-66 ${146-height}q25 -6 66 0t66 0V135Q66 146 55 146H-55Q-66 146-66 135Z" fill="${color}"/>`;
  const button = (k,v,label) => `<button type="button" data-bench-key="${k}" data-val="${v}">${label}</button>`;
  const keys = (k,items) => `<div class="mb-choices">${Object.entries(items).map(([v,label])=>button(k,v,label)).join('')}</div>`;
  const slider = (k,label,min,max,initial) => `<label class="mb-slider">${label} <output data-show="${k}">${initial}</output>
    <input type="range" data-range="${k}" min="${min}" max="${max}" value="${initial}" step="1" aria-label="${label}"></label>`;
  const group = (label,inner) => `<div class="mb-group"><b>${label}</b>${inner}</div>`;
  const options = ['酸性','中性','碱性'];
  const stages = ['刚加入','搅一搅','静置后'];
  const controls = {
    'mu2-1':()=>keys('stage',stages),
    'mu2-2':()=>group('加入哪一种？',keys('material',{salt:'食盐',sugar:'蔗糖'}))+
      group('水温',keys('temperature',{20:'20 ℃',40:'40 ℃',60:'60 ℃'})) + slider('amount','加入量（克）',0,300,40),
    'mu2-3':()=>keys('pass',{water:'水',sand:'大沙粒',salt:'溶解的盐'})+button('action','filter','查看去向'),
    'mu2-4':()=>keys('sort',{filter:'用滤纸过滤',evaporate:'让水蒸发',water:'加水溶解'}),
    'mu3-1':()=>keys('guess',options)+button('action','next','下一杯'),
    'mu3-2':()=>keys('sample',Object.fromEntries(Object.entries(samples).slice(0,5).map(([k,s])=>[k,s.name]))),
    'mu3-4':()=>slider('acid','酸能提供的份数',1,6,3)+slider('base','碱能提供的份数',1,6,1),
    'mu4-1':()=>button('action','clue','看证据')+keys('guess',['物理变化','化学变化'])+button('action','next','下一张'),
    'mu4-2':()=>keys('step',['刚开始','冒泡中','气体逸出','气泡停止']),
    'mu4-4':()=>keys('scene',['起初','记录一','记录二','记录三']),
    'mu4-3':()=>keys('stage',['刚放好','过了几天','再过几天'])+button('coat','yes','给盐水组加保护层'),
  };

  function mixtures({stage}) {
    const start = stage===0;
    const art = cup(103,26,water,start?sediment('#fff'):dots(18,3,'#23789a',3),'盐和水') +
      cup(300,26,water,stage===1?dots(31,12,'#a26836'):sediment(),'沙和水') +
      cup(497,26,water,stage===1?dots(18,19,'#f0ac2d',7):'<path d="M-66 43H66V73H-66Z" fill="#f9c85e"/><ellipse cy="43" rx="66" ry="5" fill="#ffdf85"/>','油和水');
    return result(art,[
      '刚开始，盐粒和沙粒都落到杯底。把它们搅散，之后还会一样吗？',
      '图里的蓝点代表已溶解的盐。沙粒和油滴也暂时散开了，先别急着下结论。',
      '盐分布在整杯水中，沙粒沉底，油浮在上面。请指出分层的界线。',
    ][stage]);
  }
  function capacity(s) {
    const {limit,dissolved,rest} = solution(s.material,s.temperature,s.amount);
    const depth=rest?Math.min(62,9+rest/4):0;
    const bar = (y,n,color,label)=>text(407,y,label+' '+n+' 克',color) +
      `<rect x="260" y="${y+10}" width="294" height="14" rx="7" fill="#dce9f0"/><rect x="260" y="${y+10}" width="${294*n/300}" height="14" rx="6" fill="${color}"/>`;
    return result(cup(121,28,water,dots(Math.ceil(dissolved/limit*21),12,'#32799a',3,78-depth)+(rest?sediment('#ffe6a4',depth):''),'100 克水')+
      bar(42,s.amount,'#36506e','加入')+bar(107,dissolved,'#137764','已溶解')+bar(172,rest,'#a95521','剩在杯底'),
      `${s.temperature} ℃ 下，100 克水约能溶解 ${limit} 克${materials[s.material].name}。${rest ? '溶液已饱和，杯底还剩 '+rest+' 克。' : dissolved===limit?'刚好达到饱和，杯底没有多余固体。':'还没有达到饱和，约能再溶 '+Number((limit-dissolved).toFixed(1))+' 克。'}`);
  }

  function filter(s) {
    const selected = [s.water?'水':'',s.salt?'溶解的盐':'',s.sand?'大沙粒':''].filter(Boolean).join('、');
    const art = cup(110,31,water,dots(13,29,'#267ea3',3)+dots(10,3,'#91603c',6),'含盐的泥沙水')+
      `<path d="M208 95l50-42m-19-1 20 0-3 21" fill="none" stroke="#426277" stroke-width="5"/>
      <g transform="translate(350,115) scale(.65)">${cup(0,0,s.show?water:'#fff',s.show?dots(13,29,'#267ea3',4):'')}</g>
      <path d="M276 16H424L360 85V125H340V85Z" fill="#fff" stroke="#3a6d7b" stroke-width="4"/>
      <path d="M292 23h116L350 83Z" fill="#f7e8c3" stroke="#aa763e" stroke-width="3" stroke-dasharray="6 4"/>
      <path d="M395 37h48M408 179h35" stroke="#537e8f" stroke-width="2"/>`+
      text(513,43,'普通滤纸')+text(513,74,s.show?'大沙粒留下':'谁会留下？')+
      (s.show ? `<g fill="#935b31">${list(4).map(i=>list(4-i).map(j=>`<circle cx="${329+i*7+j*14}" cy="${32+i*12}" r="5"/>`).join('')).join('')}</g>
      <path d="M350 127q-10 13 0 15 10-2 0-15" fill="#2689bb"/>` : '')+
      text(513,185,s.show?'盐水通过':'滤液');
    return result(art,s.show?`你选了${selected}。${s.water&&s.salt&&!s.sand?'两种都找到了！':'再沿图追一次蓝点和棕色大颗粒。'}水和溶解的盐能一起通过。大沙粒被拦住，滤液不能喝。`:'蓝点代表溶解的盐，棕色颗粒代表大沙粒。可多选，再对照结果。');
  }
  function recover(s) {
    const labels = ['沙和盐','沙和盐水','滤出的盐水'];
    const pan = `<circle cx="62" cy="56" r="24" fill="#ffbf4e"/>
      <path d="M27 56H19M62 21V13M97 56H105M36 30l-6-6M88 30l6-6" fill="none" stroke="#e78d28" stroke-width="5" stroke-linecap="round"/>
      <path d="M20 160L56 96H187L220 160V177H20Z" fill="#bb9070"/>
      <path d="M31 153L60 102H182L207 153Z" fill="#76cdd5"/>
      <g class="mb-rise" fill="none" stroke="#3f8197" stroke-width="4" stroke-linecap="round">
        <path d="M129 84q11-15 0-24t0-24M160 84q11-15 0-24t0-24"/>
      </g>`+[[70,132],[113,124],[160,122],[135,148],[185,144],[95,150]].map(([x,y])=>
        `<g transform="translate(${x},${y})" stroke="#618fa6" stroke-width="2" stroke-linejoin="round">
          <path d="M-13-6L2-13 14-7V7L0 13-13 6Z" fill="white"/><path d="M0 0L14-7V7L0 13Z" fill="#c5ddee"/><path d="M-13-6L0 0"/></g>`).join('')+
      text(119,210,'盐田 · 盐晶体');
    const art = (s.step===3 ? pan : cup(118,25,s.step===0?'#fff':water,
      (s.step<2?sediment():'')+(s.step===0?`<g transform="translate(0 70)">${dots(13,16,'#fff5e6',5,12)}</g>`:dots(14,7,'#26849e',3,62)),labels[s.step]))+
      ['溶解','过滤','蒸发结晶'].map((name,i)=>{
        const done=s.step>i;
        return `<rect x="257" y="${24+i*68}" width="294" height="52" rx="14" fill="${done?'#157965':'#dfeaf0'}"/>`+
          text(404,57+i*68,done?'✓ '+name:'第 '+(i+1)+' 步  ？',done?'#fff':'#466173');
      }).join('');
    return result(art,s.error || ['把两种固体分开，先想想盐和沙谁能溶在水里。','盐已经溶进水了。现在怎样让沙留下，盐跟着水走？','沙留在滤纸上。下一步怎样从滤液里取回盐？','成功取回晶体！你能指出沙、水和盐各去了哪里吗？'][s.step]);
  }

  const archive = ['soap','lemon','water','soda','vinegar'];
  function acidClass(s) {
    const sample=samples[archive[s.sample]], correct=sample.ph<7?0:sample.ph>7?2:1;
    return result(cup(148,23,s.guess?sample.color:water,'',s.guess?sample.name:'样品 '+(s.sample+1))+
      `<rect x="266" y="30" width="291" height="161" rx="18" fill="#fff" stroke="#c9deeb" stroke-width="2"/>`+
      text(410,72,'约 25 ℃ · 检测线索')+text(410,124,'pH ≈ '+sample.ph,'#146859',36)+text(410,166,'中性参考值为 7'),
      !s.guess?'选择偏酸、中性或偏碱。揭晓后再看紫甘蓝汁的示意色。':
        `${Number(s.guess)===correct?'猜对了！':'再看看它在 7 的哪一侧。'}这是${sample.name}，这份样品呈${sample.text}。紫甘蓝汁显${sample.shade}。`);
  }
  function indicator({sample:id}) {
    const s=samples[id], litmus=s.ph<5?['红色','#e66c75']:s.ph>8?['蓝色','#477bbe']:['紫色','#9660ae'];
    return result(cup(154,24,s.color,'','紫甘蓝汁')+cup(446,24,litmus[1],'','石蕊试液')+
      text(300,110,s.name,'#28445a',19),`${s.name} · 紫甘蓝汁显${s.shade}，石蕊显${litmus[0]}。这里只能看出大致范围。`);
  }
  function neutralize(s) {
    const b=balance(s.acid,s.base);
    const tokens=(n,color,shape='circle')=>list(n).map(i=>{
      const x=(i%3-1)*33,y=77+Math.floor(i/3)*36;
      return shape==='circle'?`<circle cx="${x}" cy="${y}" r="11" fill="${color}"/>`:
        `<rect x="${x-10}" y="${y-10}" width="20" height="20" rx="4" fill="${color}"/>`;
    }).join('');
    return result(cup(105,24,'#fbe0e5',tokens(s.acid,'#d04e74'),'酸性溶液')+
      cup(495,24,'#dceafb',tokens(s.base,'#2673ba','block'),'碱性溶液')+
      text(300,45,'配成 '+b.pairs+' 对')+list(b.pairs).map(i=>`<g transform="translate(300,${69+i*23})">
        <circle cx="-12" r="9" fill="#d04e74"/><path d="M-2 0h8" stroke="#52677c" stroke-width="3"/><rect x="5" y="-8" width="16" height="16" rx="2" fill="#2673ba"/></g>`).join('')+
      text(300,221,b.acid?'剩 '+b.acid+' 份酸':b.base?'剩 '+b.base+' 份碱':'刚好配完',b.acid?'#ad345c':b.base?'#2262a1':'#136c5d'),
      (b.acid?`酸剩 ${b.acid} 份，仍偏酸。`:b.base?`碱剩 ${b.base} 份，仍偏碱。`:'刚好配完。在本模型里，溶液接近中性。')+'两杯体积一直相同，变的是每杯能参加反应的量。');
  }
  function detective(s) {
    const c=mysteries[s.case];
    // 两次起泡故意画成同一个样子，必须打开证据才能辨别。
    const details={
      bubbles:`<g class="mb-rise" fill="#fff" stroke="#3c91a2" stroke-width="3">
        <circle cx="-13" cy="14" r="12"/><circle cx="15" cy="-1" r="9"/><circle cx="-7" cy="-22" r="6"/></g>`,
      iron:`<g transform="rotate(30)"><path d="M-8-29h16v51L0 38-8 22Z" fill="#98a8b7"/><path d="M-17-34H17V-25H-17Z" fill="#5e6e77"/>
        <g fill="#b75b32"><circle cy="-15" r="7"/><circle cx="4" r="6"/><circle cy="22" r="5"/></g></g>`,
      salt:`<path d="M-36-6q17-11 34 0t38 0M-22 14h44" fill="none" stroke="#5bafbf" stroke-width="5" stroke-linecap="round"/>`,
      ice:`<ellipse cy="9" rx="39" ry="19" fill="#67bcd4"/><path d="M-20 7l11-4M-3 14l22-7" stroke="#fff" stroke-width="4" stroke-linecap="round"/>`,
    };
    return result(`<rect x="28" y="28" width="544" height="180" rx="20" fill="#fff" stroke="#a9ced1" stroke-width="3"/>
      <circle cx="108" cy="101" r="54" stroke="#20756e" fill="#d1f3ec" stroke-width="10"/>
      <path d="M147 140l34 35" stroke="#355864" stroke-width="15" stroke-linecap="round"/>
      <g transform="translate(108 101)">${details[c.scene]}</g>`+
      text(367,77,'现场记录  '+(s.case+1)+' / '+mysteries.length)+text(367,130,c.title,'#254362',22)+
      text(367,174,s.clue?'证据已找到':'请先看证据','#106859'),
      s.clue?c.clue+(s.guess?(Number(s.guess)===c.answer?' 判断正确。':' 再想想有没有新物质。')+c.why:''):'只读现象，先别急着分类。点「看证据」再作答。');
  }
  function gas(s) {
    const {scale,escaped} = weight(s.step);
    return result(`<rect x="39" y="159" width="258" height="63" rx="14" fill="#325671"/><rect x="77" y="172" width="182" height="37" rx="7" fill="#d3f3da"/>`+
      text(168,199,scale+' 格','#145943',24)+`<g transform="translate(91,43) scale(.75)">${cup(103,0,'#b4e4ed',s.step>0&&s.step<3?dots(16,2,'#fff',7):'')}</g>`+
      list(escaped).map(i=>`<circle class="mb-rise" cx="${119+i*20}" cy="${42-(i%3)*13}" r="9" fill="#fff" stroke="#3d869d" stroke-width="2"/>`).join('')+
      text(435,65,'杯子和杯中物  '+scale+' 格')+text(435,114,'逸出气体  '+escaped+' 格')+
      text(435,173,'合计 100 格','#146859',28),
      ['图中是敞口杯，只做屏幕观察。此时全部质量都在秤上。','反应产生的二氧化碳开始离开杯子。气体也有质量。','杯中还在起泡，已经离开的气体不再压着秤。','秤上的 94 格加逸出的 6 格仍是 100 格。气泡停止也不能证明溶液恰好中性。'][s.step]);
  }
  function rust(s) {
    const art=['干燥空气','有空气的水','有空气的盐水'].map((name,i)=>{
      const covered=s.coat&&i===2;
      const n=covered?0:[0,5,12][i]*s.stage;
      const nail=`<g transform="rotate(9 0 80)"><path d="M-10 10H10V115L0 135L-10 115Z" fill="#a6b5bb" stroke="${covered?'#19816a':'#536779'}" stroke-width="${covered?6:2}"/>
        <rect x="-24" y="4" width="48" height="14" rx="4" fill="#607887"/>
        ${list(n).map(j=>`<circle cx="${(j*11)%16-8}" cy="${32+(j*31)%82}" r="${4+(j%3)}" fill="${j%2?'#a44319':'#c76429'}"/>`).join('')}</g>`;
      return cup(105+i*195,25,i?water:'#fff',nail,covered?'盐水 · 有涂层':name);
    }).join('');
    return result(art,!s.stage?(s.coat?'第三枚铁钉有保护层。看看几天后，哪里会出现锈斑？':'三枚铁钉起初表面相同。看看几天后锈点在哪里长出来。'):s.coat?'完整的涂层把铁和周围的水隔开了。试试去掉保护层，再看同一时刻。':'干燥组几乎没有锈斑，接触水的两组出现红棕色斑点。盐水组在这个模型中生锈更快。');
  }
  function flame({scene}) {
    const labels=['燃料','氧气','温度'];
    const records=['三项条件都满足，图中的火焰能够维持。看看另外三份记录有什么不同。','可燃物用完了。即使周围仍有氧气，燃烧也不能继续。','氧气浓度降到不足以维持燃烧，火焰熄灭。这不表示氧气全部耗尽。','温度降到不能维持燃烧。三份记录的结果都相同，只看结果不能确定原因。'];
    const art=`<rect x="26" y="18" width="210" height="204" rx="22" fill="#284365"/>
      <ellipse cx="131" cy="197" rx="68" ry="9" fill="#172e49"/>
      <path d="M80 180h102l-16 18H96Z" fill="#91cddd"/>
      ${scene===1?'':`<rect x="102" y="111" width="58" height="73" rx="7" fill="#ffe6cd"/>
      <path d="M148 111v73h9q4 0 4-7v-60q0-6-5-6Z" fill="#ecc5a1"/>
      <path d="M131 111v-15" stroke="#1b2c44" stroke-width="5"/>`}
      ${scene?'':`<circle cx="131" cy="72" r="48" fill="#ffd367" opacity=".13"/>
      <path d="M131 99C81 93 129 55 124 29C153 46 175 97 131 99" fill="#ffac44"/>
      <path d="M131 99C112 95 128 77 131 65C146 81 145 98 131 99" fill="#fff9b3"/>`}
      <path d="M405 51L288 165H523Z" fill="none" stroke="#94bdc6" stroke-width="6" stroke-linejoin="round"/>`+
      [[405,51],[305,165],[505,165]].map(([x,y],i)=>{
        const missing=scene===i+1;
        return `<rect x="${x-67}" y="${y-24}" width="134" height="48" rx="15" fill="${missing?'#a04727':'#176c63'}"/>`+
          text(x,y+7,(missing?'× ':'✓ ')+labels[i],'white',22);
      }).join('')+text(405,122,scene?'熄灭':'燃烧');
    return result(art,records[scene]);
  }
  const draw = {'mu2-1':mixtures,'mu2-2':capacity,'mu2-3':filter,'mu2-4':recover,'mu3-1':acidClass,'mu3-2':indicator,
    'mu3-4':neutralize,'mu4-1':detective,'mu4-2':gas,'mu4-3':rust,'mu4-4':flame};

  function update(id,s,k,v) {
    if (k==='action' && v==='reset') return {...lab[id]};
    if (k==='pass') { s[v]=!s[v]; s.show=false; }
    else if (k==='sort') {
      if (separation[s.step]===v) { s.step++; s.error=''; }
      else s.error= v==='filter'?(s.step===0?'盐还没有溶解，普通滤纸不能把这两种干颗粒分开。':'大沙粒已经分开了。再过滤一次，溶解的盐还是会跟着水走。'):
        v==='water'?'盐已经在水里了，再加水只会把盐水稀释。':
        s.step===0?'还没有水可以蒸发。':'水蒸发后，沙还会混在盐里。先想办法把沙分开。';
    } else if (k==='coat') s.coat=!s.coat;
    else if (k==='action') {
      if (v==='filter') s.show=true;
      if (v==='clue') s.clue=true;
      if (v==='next') return id==='mu3-1'?{...lab[id],sample:(s.sample+1)%archive.length}:{...lab[id],case:(s.case+1)%mysteries.length};
    } else if (Object.hasOwn(s,k)) s[k]=typeof s[k]==='number'?Number(v):v;
    return s;
  }
  function html(id) {
    const m=models[id];
    if (!m) return '';
    return `<section class="mb" data-matter-bench="${id}" aria-label="${m.title}">
      <div class="mb-head"><h4>${m.title}</h4>${button('action','reset','重来')}</div>
      <p>${m.task}</p><div class="mb-desk"><div class="mb-figure">
        <button type="button" data-mb-zoom aria-pressed="false">放大图示</button>
        <div data-mb-art></div></div><div class="mb-inputs">${controls[id]()}</div></div>
      <p class="mb-reading" role="status"></p>
      <details><summary>示意图怎么读</summary><p>${m.limit}</p><a href="${m.source.url}" target="_blank" rel="noopener noreferrer">${m.source.name}（英文，需联网）↗</a></details>
    </section>`;
  }
  function mount(box) {
    box.querySelectorAll('[data-matter-bench]').forEach(root=>{
      const id=root.dataset.matterBench;
      let s = {...lab[id]};
      function show() {
        const {art,note}=draw[id](s);
        root.querySelector('[data-mb-art]').innerHTML=svg(models[id].title,art);
        root.querySelector('.mb-reading').textContent=note;
        for(const el of root.querySelectorAll('[data-bench-key]')) {
          const {benchKey:k,val:v}=el.dataset;
          if(k!=='sort'&&k!=='action') el.setAttribute('aria-pressed',String(k==='pass'?s[v]:k==='coat'?s.coat:String(s[k])===v));
          if(k==='coat') el.textContent=s.coat?'去掉盐水组保护层':'给盐水组加保护层';
          el.disabled=(v==='filter'&&k==='action'&&!s.water&&!s.salt&&!s.sand)||(k==='sort'&&s.step===3)||
            (k==='guess'&&s.clue===false)||(v==='clue'&&s.clue);
        }
        for (const input of root.querySelectorAll('[data-range]')) {
          const k=input.dataset.range;
          input.value=s[k]; root.querySelector(`[data-show="${k}"]`).textContent=s[k];
        }
      }
      const zoom=root.querySelector('[data-mb-zoom]');
      const frame=root.querySelector('[data-mb-art]');
      zoom.addEventListener('click',()=>{
        const enlarged=frame.classList.toggle('mb-enlarged');
        zoom.setAttribute('aria-pressed',String(enlarged));
        zoom.textContent=enlarged?'缩回原图 · 可左右滑动':'放大图示';
        if (enlarged) frame.tabIndex=0;
        else frame.removeAttribute('tabindex');
      });
      root.addEventListener('click',event=>{
        const b=event.target.closest('[data-bench-key]');
        if (!b || b.disabled) return;
        s=update(id,s,b.dataset.benchKey,b.dataset.val); show();
      });
      root.addEventListener('input',event=>{
        const k=event.target.dataset.range;
        if (k) { s=update(id,s,k,event.target.value); show(); }
      });
      show();
    });
  }
  if (typeof window!=='undefined') window.MatterBench={html,mount};
  if (typeof module!=='undefined') module.exports={html,solution,balance,weight,lab,update,draw};
})();
