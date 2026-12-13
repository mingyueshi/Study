/* 光的直线传播。卡片各自保留本次猜想和对照，不写入学习记录。 */
'use strict';

(() => {
  const data = typeof SCI_OPTICS !== 'undefined' ? SCI_OPTICS
    : typeof module !== 'undefined' ? require('./sci-optics-data.js') : null;
  if (!data) return;
  const {pinhole, shadow} = data;
  const defaults = kind => kind === 'pinhole' ? {
    lift: pinhole.lift.initial, object: pinhole.object.initial, screen: pinhole.screen.initial,
    guess: '', shown: false,
  } : {angle: shadow.angle.initial, side: -1};
  const limit = (v, range) => Number.isFinite(v)
    ? Math.min(range.max, Math.max(range.min, Math.round(v))) : range.initial;

  // 所有坐标同用一把尺。物点至孔心的向量再延长 屏距 / 物距 倍得到像点。
  const hole = {x: 300, y: 158};
  const cm = 10;
  function pinholeModel(state) {
    const lift = limit(state.lift, pinhole.lift);
    const object = limit(state.object, pinhole.object);
    const screen = limit(state.screen, pinhole.screen);
    const scale = screen / object;
    const x1 = hole.x - cm * object, x2 = hole.x + cm * screen;
    const ray = h => ({x1, y1: hole.y - cm * h, x2, y2: hole.y + cm * h * scale});
    const tip = ray(lift + pinhole.height / 2), tail = ray(lift - pinhole.height / 2);
    const answer = tip.y2 === hole.y ? 'level' : tip.y2 < hole.y ? 'above' : 'below';
    return {lift, object, screen, tip, tail, answer, height: pinhole.height * scale};
  }

  const rod = {x: 300, y: 150}, meter = 86, orbit = 116;
  function shadowModel(state) {
    const angle = limit(state.angle, shadow.angle), side = state.side === 1 ? 1 : -1;
    const rad = angle * Math.PI / 180;
    const length = 1 / Math.tan(rad);
    const sun = {x: rod.x + side * orbit * Math.cos(rad), y: rod.y - orbit * Math.sin(rad)};
    const end = {x: rod.x - side * meter * length, y: rod.y + meter};
    return {angle, side, length, sun, end};
  }

  const fmt = n => String(Number(n.toFixed(2)));
  const label = (x, y, value, color = '#255267', size = 21) =>
    `<text x="${x}" y="${y}" fill="${color}" text-anchor="middle" font-size="${size}" font-weight="700">${value}</text>`;
  const svg = (title, content) => `<svg data-opt-drawing data-reading-preserve viewBox="0 0 600 332" role="img" aria-label="${title}">${content}</svg>`;
  const orange = '#c4470a', blue = '#1760aa';

  function beam(ray, key, color) {
    const {x1, y1, x2, y2} = ray;
    const angle = Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI;
    return `<line data-opt-ray="${key}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="2.8"/>
      <path d="M-8 -5L6 0L-8 5Z" transform="translate(${(x2 + hole.x) / 2} ${(y2 + hole.y) / 2}) rotate(${angle})" fill="${color}"/>`;
  }
  function arrow(m, image) {
    const x = image ? m.tip.x2 : m.tip.x1;
    const y = image ? m.tip.y2 : m.tip.y1;
    const height = (image ? m.tail.y2 : m.tail.y1) - y;
    const dir = Math.sign(height);
    const width = Math.min(15, Math.abs(height) * .32);
    return `<g data-opt-arrow="${image ? 'image' : 'object'}" transform="translate(${x} ${y}) scale(1 ${dir})">
      <path d="M0 0L${width} ${width * 1.33}H4V${Math.abs(height)}H-4V${width * 1.33}H${-width}Z" fill="#116858"/>
      <circle r="6" fill="${orange}" stroke="#fff" stroke-width="1.8"/>
      <rect x="-6" y="${Math.abs(height) - 6}" width="12" height="12" rx="1.5" fill="${blue}" stroke="#fff" stroke-width="1.8"/>
    </g>`;
  }
  function ruler(a, b, name, distance) {
    return `<path d="M${a} 288v12m0 -6H${b}m0 -6v12" stroke="#507986" stroke-width="2"/>
      ${label((a + b) / 2, 321, name + ' ' + distance + ' cm', '#245062', 18)}`;
  }
  function pinholeScene(m, state) {
    const {x1, x2} = m.tip;
    const prior = state.shown && state.saved;
    const alt = `箭头中心${offset(m.lift)}，物距 ${m.object} 厘米，屏距 ${m.screen} 厘米。` +
      (state.shown ? `两条光线交于小孔，橙点成像位置为${pinhole.guesses[m.answer]}，像高约 ${fmt(m.height)} 厘米。` : '请猜橙点的像在哪里。');
    return svg(alt, `
      <rect width="600" height="332" fill="#f1f9f7"/>
      <rect x="300" y="35" width="${x2 - hole.x}" height="246" fill="#e1eef7"/>
      <path d="M300 36V150M300 166V280" stroke="#284758" stroke-width="14"/>
      <circle data-opt-hole cx="${hole.x}" cy="${hole.y}" r="8" fill="#fff"/>
      <path data-opt-screen d="M${x2} 36V280" stroke="#99b9cd" stroke-width="12"/>
      <path d="M${x2} 36V280" stroke="#fff" stroke-width="8"/>
      <path d="M14 ${hole.y}H585" stroke="#6f929a" stroke-width="1.8" stroke-dasharray="6 6"/>
      ${label(x1, 25, '物体')}${label(hole.x, 25, '小孔板')}${label(x2 - 15, 25, '光屏')}
      ${label(x2 + 34, hole.y + 6, '中线', '#3f657a', 18)}
      ${prior ? `<path data-opt-prior d="M${prior.tip.x2} ${prior.tip.y2}V${prior.tail.y2}" stroke="#7453a0" stroke-width="22" stroke-opacity=".22" stroke-dasharray="4 3"/>
        <circle data-opt-prior cx="${prior.tip.x2}" cy="${prior.tip.y2}" r="10" fill="none" stroke="#7453a0" stroke-dasharray="4 3" stroke-width="2"/>` : ''}
      <g data-opt-paths ${state.shown ? '' : 'display="none"'}>
        ${beam(m.tip, 'tip', orange)}${beam(m.tail, 'tail', blue)}
        ${arrow(m, true)}
        ${label(x2 + 34, 25, '倒像', '#176458', 19)}
      </g>
      ${arrow(m, false)}
      <rect data-opt-drag="arrow" x="${x1 - 30}" y="${m.tip.y1 - 12}" width="60" height="${cm * pinhole.height + 24}" fill="transparent"/>
      ${ruler(x1, hole.x, '物距', m.object)}${ruler(hole.x, x2, '屏距', m.screen)}`);
  }

  function shadowScene(m, state) {
    const {angle, sun, side, end, length} = m;
    const prior = state.saved;
    const arc = `M${rod.x + side * 49} ${rod.y}A49 49 0 0 ${side < 0 ? 1 : 0} ${rod.x + (sun.x - rod.x) * 49 / orbit} ${rod.y + (sun.y - rod.y) * 49 / orbit}`;
    const sunRays = Array.from({length: 12}, (_, i) =>
      `<path d="M0 -22V-27" transform="rotate(${i * 30})"/>`).join('');
    const marks = Array.from({length: 25}, (_, i) => `M${rod.x + (i - 12) * meter / 4} 267v${i % 4 ? 6 : 14}`).join('');
    const numbers = Array.from({length: 7}, (_, i) => label(rod.x + (i - 3) * meter, 307, Math.abs(i - 3) + ' m', '#315864', 19)).join('');
    const alt = `太阳在${side < 0 ? '左' : '右'}上方，高度角 ${angle} 度。1 米高的杆子向${side < 0 ? '右' : '左'}投下约 ${fmt(length)} 米长的影子。`;
    return svg(alt, `
      <rect width="600" height="332" fill="#e5f5ff"/>
      <path d="M20 68q0 -14 18 -14a22 22 0 0 1 41 -4q25 -2 25 18Z M460 90q0 -16 21 -16a29 29 0 0 1 55 -2q24 -5 24 18Z" fill="white"/>
      <path d="M0 174Q68 114 185 195T400 190T600 154V236H0Z" fill="#beded7"/>
      <path d="M0 202Q112 175 211 221T416 217T600 202V236H0Z" fill="#9eccae"/>
      <path d="M0 235H600V332H0Z" fill="#f6f8df"/>
      <path d="M0 236H600" stroke="#7aac84" stroke-width="5"/>
      <path d="M42 267H558${marks}" stroke="#678f89" stroke-width="2"/>${numbers}
      <path d="M191 110A116 116 0 0 1 409 110" fill="none" stroke="#82adc2" stroke-width="2" stroke-dasharray="4 6"/>
      <path d="M${sun.x} ${sun.y}L${end.x} ${end.y}" stroke="#995311" stroke-width="3"/>
      <path d="M${rod.x + side * 116} 150H300" stroke="#688196" stroke-width="2" stroke-dasharray="6 5"/>
      <path d="${arc}" stroke="#995311" stroke-width="2" fill="none"/>
      ${label(rod.x + side * 151, 155, angle + '°', '#704208', 23)}
      <rect x="294" y="150" width="12" height="${meter}" fill="#305667"/>
      <path d="M294 159h12M294 177h12M294 195h12M294 213h12" stroke="#ffffff" stroke-width="5"/>
      ${label(rod.x + side * 40, 201, '1 米')}
      <path d="M300 236H${end.x}" stroke="#3e455f" stroke-width="10"/>
      <circle cx="${end.x}" cy="236" r="6" fill="#32384f"/>
      ${prior ? `<path data-opt-prior d="M300 252H${prior.end.x}" stroke="#7550a4" stroke-width="5" stroke-dasharray="7 5"/>` : ''}
      ${label(rod.x - side * 171, 47, '影长 ' + fmt(length) + ' 米', '#23495d', 23)}
      <g transform="translate(${sun.x} ${sun.y})" data-opt-drag="sun">
        <circle r="34" fill="transparent"/>
        <g stroke="#da7b00" stroke-width="4" stroke-linecap="round">${sunRays}</g>
        <circle r="16" fill="#ffcd3e" stroke="#d77907" stroke-width="3"/>
        <path d="M-9 -3Q-6 -10 0 -10" stroke="#fff8bf" stroke-width="4" fill="none" stroke-linecap="round"/>
      </g>`);
  }

  const offset = v => v === 0 ? '与孔同高' : `${v > 0 ? '高' : '低'} ${Math.abs(v)} 厘米`;
  const reading = (key, value) => key === 'lift' ? offset(value) : key === 'angle' ? value + '°' : value + ' 厘米';
  function comment(kind, m, state) {
    const prior = state.saved;
    if (kind === 'shadow') {
      const status = `影子在杆子${m.side < 0 ? '右' : '左'}边，长约 ${fmt(m.length)} 米。`;
      if (!prior) return status + ' 沿着擦过杆顶的光线找影尖。';
      const change = m.angle === prior.angle ? '影长没变' : m.angle > prior.angle ? '太阳升高了，影子缩短了' : '太阳降低了，影子变长了';
      return status + ` 紫虚线标出上次的影子（${prior.angle}°，约 ${fmt(prior.length)} 米）。${change}${prior.side !== m.side ? '，方向换了' : ''}。`;
    }
    if (!state.shown) return state.guess ? '选好了！请说说理由，再看光路。' : '可以上下拖动箭头。对照虚线，先选一个位置。';
    const picked = state.guess ? state.guess === m.answer ? '猜中了！' : '再沿橙色光线走一遍。' : '';
    const status = `${picked}橙点的像在${m.answer === 'level' ? '中线上' : pinhole.guesses[m.answer]}，像高约 ${fmt(m.height)} 厘米。`;
    if (!prior) return status + ' 蓝方块的像在橙点的上面。';
    const changed = ['lift', 'object', 'screen'].filter(k => m[k] !== prior[k]);
    const tip = changed.length > 1 ? '一次只改一个条件，原因更好找。' :
      !changed.length ? '动一动滑杆，比比看。' :
      changed[0] === 'lift' ? `箭头向${m.lift > prior.lift ? '上' : '下'}移，像就向${m.lift > prior.lift ? '下' : '上'}移，大小没变。` :
        `只改变了${pinhole[changed[0]].label}，像变${m.height > prior.height ? '大' : '小'}了。`;
    return status + ` 紫虚线是上次的像，像高约 ${fmt(prior.height)} 厘米。${tip}`;
  }
  const button = (action, text) => `<button type="button" data-opt-action="${action}">${text}</button>`;
  function panel(kind) {
    const pin = kind === 'pinhole', item = data[kind];
    const keys = pin ? ['lift', 'object', 'screen'] : ['angle'];
    return `<section data-opt-panel="${kind}" aria-label="${item.title}" ${pin ? '' : 'hidden'}>
      <div class="opt-prompt">${item.prompt}</div>
      <div class="opt-layout">
        <div class="opt-stage" data-opt-stage></div>
        <div class="opt-tools">
          ${pin ? `<div class="opt-guesses" role="group" aria-label="猜橙点的像在哪里">
            ${Object.entries(pinhole.guesses).map(([k, v]) => `<button type="button" data-opt-guess="${k}" aria-pressed="false">${v}</button>`).join('')}
            ${button('reveal', '看光路')}</div>` : ''}
          <div class="opt-sliders">
            ${keys.map(k => `<label><span>${item[k].label}</span><span class="opt-value" data-opt-value="${k}"></span>
              <input data-opt-input="${k}" aria-label="${item[k].label}" type="range" min="${item[k].min}" max="${item[k].max}" value="${item[k].initial}"></label>`).join('')}
          </div>
          <div class="opt-actions">
            ${pin ? '' : button('flip', '太阳换边')}${button('save', '留下对照')}${button('reset', '重来')}
          </div>
        </div>
      </div>
      <div class="opt-result" role="status" data-opt-result></div>
      <div class="opt-challenge">${item.challenge}</div>
      <details><summary>背后的原理</summary>
        <div>${item.model}</div>
        <a href="${item.source.url}" target="_blank" rel="noopener noreferrer">${item.source.title}（需联网）</a>
      </details>
    </section>`;
  }
  function html(id) {
    if (id !== 'su4-1') return '';
    return `<div class="sci-optics" data-optics>
      <div class="opt-tabs" role="group" aria-label="切换光学实验">
        <button type="button" data-opt-tab="pinhole" aria-pressed="true">${pinhole.title}</button>
        <button type="button" data-opt-tab="shadow" aria-pressed="false">${shadow.title}</button>
      </div>
      ${panel('pinhole')}${panel('shadow')}</div>`;
  }

  function setup(panel) {
    const kind = panel.dataset.optPanel, pin = kind === 'pinhole';
    const stage = panel.querySelector('[data-opt-stage]');
    const fields = panel.querySelectorAll('[data-opt-input]');
    const action = name => panel.querySelector(`[data-opt-action="${name}"]`);
    const model = pin ? pinholeModel : shadowModel;
    let state = defaults(kind);
    function draw() {
      const m = model(state);
      stage.innerHTML = pin ? pinholeScene(m, state) : shadowScene(m, state);
      for (const field of fields) {
        const key = field.dataset.optInput;
        const value = reading(key, m[key]);
        field.value = m[key];
        field.setAttribute('aria-valuetext', value);
        panel.querySelector(`[data-opt-value="${key}"]`).textContent = value;
      }
      if (pin) {
        for (const b of panel.querySelectorAll('[data-opt-guess]')) {
          b.setAttribute('aria-pressed', state.guess === b.dataset.optGuess);
          b.disabled = state.shown;
        }
        action('reveal').disabled = !state.shown && !state.guess;
        action('reveal').textContent = state.shown ? '再猜一次' : '看光路';
        action('save').disabled = !state.shown;
      }
      action('save').textContent = state.saved ? '更新对照' : '留下对照';
      panel.querySelector('[data-opt-result]').textContent = comment(kind, m, state);
    }
    function change(values) {
      if (pin && Object.keys(values).some(k => values[k] !== state[k])) state.guess = '';
      Object.assign(state, values);
      draw();
    }
    panel.addEventListener('input', e => {
      const key = e.target.dataset.optInput;
      if (key) change({[key]: limit(e.target.valueAsNumber, data[kind][key])});
    });
    panel.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (!b || b.disabled) return;
      if (b.dataset.optGuess) state.guess = b.dataset.optGuess;
      switch (b.dataset.optAction) {
        case 'reveal':
          state.shown = !state.shown;
          if (!state.shown) state.guess = '';
          break;
        case 'flip': state.side *= -1; break;
        case 'save': state.saved = model(state); break;
        case 'reset': state = defaults(kind); break;
      }
      draw();
      if (b.dataset.optAction === 'reveal' && !state.shown) {
        panel.querySelector('[data-opt-guess]').focus({preventScroll: true});
      }
    });

    // 由不参与重绘的舞台接管指针。触屏从图标以外起手仍可滚动页面。
    let drag = null;
    const point = e => {
      const matrix = stage.querySelector('svg').getScreenCTM();
      return new DOMPoint(e.clientX, e.clientY).matrixTransform(matrix.inverse());
    };
    stage.addEventListener('pointerdown', e => {
      if (!e.target.closest('[data-opt-drag]') || e.button !== 0 || drag) return;
      drag = {id: e.pointerId, y: point(e).y, lift: state.lift};
      stage.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    stage.addEventListener('pointermove', e => {
      if (drag?.id !== e.pointerId) return;
      const p = point(e);
      if (pin) change({lift: limit(drag.lift + (drag.y - p.y) / cm, pinhole.lift)});
      else {
        const angle = Math.atan2(rod.y - p.y, Math.abs(p.x - rod.x)) * 180 / Math.PI;
        change({angle: limit(angle, shadow.angle), side: p.x < rod.x ? -1 : 1});
      }
    });
    stage.addEventListener('lostpointercapture', () => { drag = null; });
    draw();
  }
  function mount(cards) {
    for (const root of cards.querySelectorAll('[data-optics]')) {
      if (root.dataset.ready) continue;
      const panels = root.querySelectorAll('[data-opt-panel]');
      const tabs = root.querySelectorAll('[data-opt-tab]');
      for (const panel of panels) setup(panel);
      for (const tab of tabs) tab.addEventListener('click', () => {
        for (const button of tabs) button.setAttribute('aria-pressed', tab === button);
        for (const panel of panels) panel.hidden = panel.dataset.optPanel !== tab.dataset.optTab;
      });
      root.dataset.ready = '1';
    }
  }
  if (typeof window !== 'undefined') window.SciOptics = {html, mount};
  if (typeof module !== 'undefined') module.exports = {
    html, pinholeModel, shadowModel, pinholeScene, shadowScene, comment,
  };
})();
