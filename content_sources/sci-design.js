/* 三个桌面实验共用手动控制，时间轴以半秒为格。任何读数都从起点计算，可反复倒回。 */
(function () {
  'use strict';
  const commonJS = typeof module !== 'undefined' && module.exports;
  const data = commonJS ? require('./sci-design-data.js') : window.SciDesignData;
  if (!data) return;

  const initial = d => Object.fromEntries(Object.entries(d.groups).map(([key, g]) => [key, g.initial]));
  const selected = (d, state, key) => d.groups[key].options.find(o => o.id === state[key]);
  const scene = (label, drawing) => `<svg data-reading-preserve role="img" aria-label="${label}"
    viewBox="0 0 720 280" xmlns="http://www.w3.org/2000/svg">${drawing}</svg>`;
  const reading = (name, value) => `<span><b>${name}</b>${value}</span>`;
  const round = n => Number(n.toFixed(3));

  // 球停下后不能继续套用减速式，否则会倒着滚。
  function roll(speed, loss, time) {
    const t = loss ? Math.min(time, speed / loss) : time;
    return { speed: speed - loss * t, distance: speed * t - loss * t * t / 2 };
  }
  function pitch(d, s, t) {
    const kick = selected(d, s, 'kick'), track = selected(d, s, 'track');
    const upper = roll(kick.speed, d.deceleration, t), lower = roll(kick.speed, track.deceleration, t);
    const scale = 36, start = 90;
    const lane = (ball, y) => {
      const x = start + scale * ball.distance;
      return `<g transform="translate(0 ${y})">
        <path d="M${start} 0H${x}" stroke="#fff8c2" stroke-width="5" stroke-linecap="round" stroke-dasharray="6 10"/>
        <g transform="translate(${x} 0)">
          <ellipse cy="21" rx="26" ry="5" fill="#194035" opacity=".26"/>
          <use href="#sd-football" transform="rotate(${round(180 * scale * ball.distance / (Math.PI * 21))})"/>
          ${ball.speed ? `<path d="M27 0h${ball.speed * 5}m-5 -5l5 5 -5 5" stroke="#113f48" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>` : ''}
        </g>
      </g>`;
    };
    const ground = s.track === 'ideal'
      ? '<rect y="161" width="720" height="76" fill="#92cfde"/><path d="M106 219h106l15 -6h-96M385 182h150l-27 5H360M620 211h96l-36 4h-68" fill="#d8f7ff"/>'
      : '<rect y="161" width="720" height="76" fill="url(#sd-blades)"/>';
    const tick = Array.from({ length: 17 }, (_, i) => `<g transform="translate(${start + i * scale})">
      <path d="M0 237v${i % 4 ? 5 : 10}" stroke="#32766b" stroke-width="2"/>
      ${i % 4 ? '' : `<text x="0" y="271" text-anchor="middle" fill="#21584d" font-size="23" font-weight="700">${i}米</text>`}
    </g>`).join('');
    const label = s.track === 'ideal' ? '无阻力' : track.label;
    const svg = scene(`${t} 秒，上方短草地滚了 ${upper.distance} 米，下方${label}滚了 ${lower.distance} 米`, `
      <defs>
        <linearGradient id="sd-pitch" x2="0" y2="1"><stop stop-color="#a3dbf0"/><stop offset="1" stop-color="#fff1b4"/></linearGradient>
        <pattern id="sd-blades" width="54" height="31" patternUnits="userSpaceOnUse">
          <rect width="54" height="31" fill="#63b587"/>
          <path d="M3 6l9 10 4 -13 2 12 10 -5 -8 10H10Z M35 22l7 4 5 -9 -1 13h-7Z" fill="#388f69" opacity=".65"/>
        </pattern>
        <pattern id="sd-mow" width="140" height="76" patternUnits="userSpaceOnUse">
          <rect width="140" height="76" fill="#a9d679"/><path d="M0 0h70l-20 76h-70M140 0v76h-20" fill="#93cd74"/>
        </pattern>
        <g id="sd-football" stroke="#203946" stroke-linejoin="round">
          <circle r="21" fill="#fff" stroke-width="2.5"/>
          <path d="M-19 7Q8 19 17 -11A20 20 0 0 1 -19 7" fill="#d7e7ed" stroke="none"/>
          <path d="M0 -8L8 -2 5 7H-5L-8 -2Z M-6 -19L0 -16 6 -19Q0 -22 -6 -19 M-20 -6L-15 -2 -14 -10 -17 -11Z M20 -6L15 -2 14 -10 17 -11Z M9 18L10 13 17 11 14 15Z M-9 18L-10 13 -17 11 -14 15Z" fill="#203946"/>
          <path d="M0 -8V-17M-8 -2L-15 -5M8 -2L15 -5M5 7L11 14M-5 7L-11 14" stroke-width="1.5"/>
        </g>
      </defs>
      <rect width="720" height="84" fill="url(#sd-pitch)"/>
      <circle cx="615" cy="36" r="21" fill="#fff2bd"/>
      <path d="M145 37Q149 21 165 26C181 -3 214 6 222 25Q247 20 250 37ZM415 27q10 -16 19 -8 11 -23 30 -4 18 -3 24 12" fill="#fff" opacity=".85"/>
      <path d="M0 48Q64 35 126 64T290 53T430 61Q500 64 546 46T720 54V88H0" fill="#83bc99"/>
      <path d="M0 49Q40 71 70 67T216 74Q264 37 335 65T522 70Q627 70 720 45V88H0" fill="#4c9e83"/>
      <path d="M0 78H720M0 68H720" stroke="white" stroke-width="3"/>
      <path d="M0 74H720" stroke="#fff" stroke-width="18" stroke-dasharray="5 38"/>
      <rect y="84" width="720" height="76" fill="url(#sd-mow)"/>${ground}
      <rect y="237" width="720" height="43" fill="#edf8e9"/>
      <path d="M0 84H720M0 160H720M0 236H720M90 84V237" stroke="#ffffed" stroke-width="3"/>
      <path d="M90 84V19" stroke="#295568" stroke-width="4"/><path d="M92 19l47 12 -47 13" fill="#e55b36"/>
      <g fill="#21584d" font-size="22" font-weight="700" text-anchor="middle">
        <rect x="6" y="105" width="60" height="34" rx="17" fill="#f7ffe3"/><text x="36" y="130">短草</text>
        <rect x="6" y="181" width="60" height="34" rx="17" fill="#f7ffe3"/><text x="36" y="206">${s.track === 'ideal' ? '理想' : '长草'}</text>
      </g>
      ${lane(upper, 119)}${lane(lower, 195)}${tick}`);
    const stats = (name, b) => reading(name, `${b.distance} 米 · ${b.speed ? b.speed + ' 米/秒' : '停下了'}`);
    const note = !t ? 'start' : !track.deceleration ? 'ideal' : lower.speed ? 'rolling' : 'stopped';
    return { svg, readout: stats('短草地', upper) + stats(label, lower), note: d.feedback[note] };
  }

  // 原点始终取出发时两船并排的地方。切换观察者只平移画面，不改变时刻和两船间距。
  function riverModel(raftSpeed, boatSpeed, onRaft, t) {
    const camera = onRaft ? raftSpeed : 0;
    const relative = speed => ({ speed: speed - camera, displacement: t === 0 ? 0 : (speed - camera) * t });
    return { shore: relative(0), raft: relative(raftSpeed), boat: relative(boatSpeed) };
  }
  function river(d, s, t) {
    const speed = selected(d, s, 'boat').speed;
    const { shore, raft, boat } = riverModel(d.raftSpeed, speed, s.view === 'raft', t);
    const origin = 208, scale = 28;
    const sailX = origin + boat.displacement * scale, raftX = origin + raft.displacement * scale;
    const delta = boat.displacement - raft.displacement;
    const gap = delta === 0 ? '两船并排' : `帆船${delta > 0 ? '领先' : '落后'} ${Math.abs(delta)} 米`;
    const svg = scene(`${selected(d, s, 'view').label}，第 ${t} 秒，${gap}。看岸边的红亭和两船的位置。`, `
      <defs>
        <linearGradient id="sd-mist" x2="0" y2="1"><stop stop-color="#f9e1c0"/><stop offset="1" stop-color="#fffae8"/></linearGradient>
        <linearGradient id="sd-water" x2="0" y2="1"><stop stop-color="#bce0d5"/><stop offset=".5" stop-color="#77c7c5"/><stop offset="1" stop-color="#429da8"/></linearGradient>
        <g id="sd-pine">
          <path d="M0 0Q8 -13 0 -31M3 -14l-12 -9M4 -10l12 -10" stroke="#46594b" fill="none" stroke-width="4"/>
          <path d="M-25 -21q5 -12 18 -10 -9 -5 4 -11 17 -7 24 8 -3 5 -15 5 24 -1 22 12l-17 1 -6 -7Q-6 -17 -25 -21" fill="#206152"/>
          <path d="M-24 -22q3 -10 17 -9l9 6M-7 -36q13 -16 26 -1" fill="#64976c"/>
        </g>
      </defs>
      <rect width="720" height="103" fill="url(#sd-mist)"/>
      <rect y="96" width="720" height="184" fill="url(#sd-water)"/>
      <g data-design-object="shore" transform="translate(${shore.displacement * scale} 0)">
        <circle cx="370" cy="39" r="26" fill="#f2a469"/>
        <path d="M0 48L55 23 84 36 162 16 183 31 203 28 298 58 402 45 430 56 545 27 612 45 743 6 809 27 820 21 924 57 1000 32 1050 52V97H0" fill="#a2c4b6"/>
        <path d="M0 68C90 32 120 17 166 47Q199 69 223 39T286 32L376 83Q467 49 507 65C555 83 611 7 654 12Q675 21 687 50L718 36Q753 14 820 68Q863 40 909 47T1050 36V98H0" fill="#69a59a"/>
        <path d="M0 49Q52 16 102 64Q155 39 218 71L292 58 350 81 437 76Q468 62 494 75T606 57Q660 20 696 65L740 59Q799 84 840 58T966 66L1050 45V99H0" fill="#377d73"/>
        <path d="M0 83Q69 71 159 84T288 82Q358 100 432 83T595 78Q707 101 784 81T1000 79L1050 70V97H0" fill="#abc27b"/>
        <use href="#sd-pine" x="55" y="85"/><use href="#sd-pine" x="287" y="91"/>
        <use href="#sd-pine" x="584" y="82"/><use href="#sd-pine" x="617" y="90"/>
        <use href="#sd-pine" x="786" y="83"/><use href="#sd-pine" x="942" y="81"/>
        <path d="M408 95Q465 80 529 85T632 95L590 101H436Z" fill="#285c54"/>
        <path d="M474 86H556M480 79H550" stroke="#fff1c6" stroke-width="7"/>
        <path d="M486 80V52M500 80V52M530 80V52M544 80V52M486 72H544" stroke="#b33e26" stroke-width="6"/>
        <path d="M473 46Q495 48 515 21Q535 48 557 46L546 55H486Z" fill="#ba442a"/>
        <path d="M466 41Q487 53 515 18Q543 53 564 41L557 49H473Z" fill="#173f4b"/>
        <path d="M487 50H543" stroke="#ffb64d" stroke-width="4"/>
        <circle cx="515" cy="17" r="4" fill="#953926"/>
        <path d="M435 106h132M157 101h140M766 106h180M954 137h38M0 116h40M303 130h75M523 153h77M876 250h93M36 218h68M352 264h81M700 205h100M239 205h34" fill="none" stroke="#f0fff1" stroke-width="3" opacity=".63" stroke-linecap="round"/>
      </g>
      <path d="M${sailX} 175V186H${raftX}V270" stroke="#183e58" stroke-width="2.5" stroke-dasharray="5 5" fill="none" opacity=".64"/>
      <g data-design-object="boat" transform="translate(${sailX} 168)">
        <ellipse rx="56" ry="5" fill="#377d78" opacity=".5"/>
        <path d="M0 -7V-64" stroke="#834430" stroke-width="4"/>
        <path d="M2 -63l23 5 -23 6" fill="#cd452a"/>
        <path d="M-4 -57Q-31 -41 -38 -18L-4 -15Z" fill="#fff9dc" stroke="#ba8446" stroke-width="1.5"/>
        <path d="M4 -48L34 -20 4 -16Z" fill="#ffd171" stroke="#ba8446" stroke-width="1.5"/>
        <path d="M-47 -12Q-6 -8 51 -15L36 -1H-32Z" fill="#834430"/>
        <path d="M-47 -12Q-6 -8 51 -15" fill="none" stroke="#f49941" stroke-width="5"/>
        <path d="M-50 1h45M18 3h50" stroke="#ecfff4" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g data-design-object="raft" transform="translate(${raftX} 251)">
        <ellipse cy="3" rx="77" ry="7" fill="#2a7583" opacity=".64"/>
        <path d="M-50 4L-19 -15H37L62 -2Z" fill="#a87d3d"/>
        <path d="M-60 -13H61M-66 -6H64M-71 1H68" stroke="#eac46b" stroke-width="6" stroke-linecap="round"/>
        <path d="M-42 -16l-9 21M38 -16l9 21" stroke="#63452c" stroke-width="6"/>
        <path d="M-19 -26L-27 -15M-13 -26L-7 -16" stroke="#1e5057" stroke-width="9" stroke-linecap="round"/>
        <path d="M-30 -23L-27 -42Q-20 -47 -12 -42L-5 -25Z" fill="#ea6036"/>
        <circle cx="-20" cy="-48" r="10" fill="#f8cb92"/>
        <circle cx="-15" cy="-48" r="1.6" fill="#2a4354"/>
        <path d="M-40 -49L-24 -62Q-13 -61 -1 -53Q-21 -48 -40 -49" fill="#f5ce62" stroke="#81572a" stroke-width="2"/>
        <path d="M7 -52L-42 16" stroke="#69462d" stroke-width="4" stroke-linecap="round"/>
        <path d="M-21 -38l10 7 10 -8" fill="none" stroke="#fbac68" stroke-width="7" stroke-linecap="round"/>
        <path d="M-85 8h34M12 10h57M-60 17h29" fill="none" stroke="#dcf6ea" stroke-width="3" stroke-linecap="round"/>
      </g>`);
    const velocity = (name, obj) => reading(name, obj.speed ? `${obj.speed > 0 ? '向右' : '向左'} ${Math.abs(obj.speed)} 米/秒` : '静止');
    return {
      svg,
      readout: velocity('红亭和青山', shore) + velocity('竹排', raft) + velocity('帆船', boat),
      note: t ? `此刻${gap}。${d.feedback[s.view]}${d.feedback[s.boat]}` : d.feedback.start
    };
  }

  function windowChoice(d, state) {
    const task = selected(d, state, 'task'), pane = selected(d, state, 'pane'), frame = selected(d, state, 'frame');
    return { task, pane, frame, paneOK: pane.properties.includes(task.pane), frameOK: frame.properties.includes(task.frame) };
  }
  function room(d, s) {
    const { task, pane, frame, paneOK, frameOK } = windowChoice(d, s);
    const [light, mid, dark] = {
      wood: ['#f5c47a', '#c5864d', '#8d4d33'], pvc: ['#fff', '#f9faf2', '#abbcb8'],
      aluminum: ['#cee3e8', '#7595a8', '#3a5367']
    }[s.frame];
    const woodgrain = s.frame !== 'wood' ? '' : `<path stroke="#955332" stroke-width="2" fill="none" opacity=".65"
      d="M150 14Q263 21 339 13T562 16M155 19l42 3 57 -2M149 33q-4 65 1 75t-2 107M570 74l2 77 -4 62M163 232Q223 226 288 232T532 233M357 34q-4 112 1 130t2 58M363 40l1 81 -4 26"/>`;
    const outdoors = `<g ${s.pane === 'frost' ? 'filter="url(#sd-frost)"' : ''}>
      <rect x="125" width="470" height="250" fill="url(#sd-sky)"/>
      <circle cx="468" cy="76" r="31" fill="#fff7bd"/>
      <path d="M140 144Q201 99 260 131T402 129Q473 74 585 122V238H140Z" fill="#80bb9e"/>
      <path d="M142 185Q206 128 290 160T421 155Q527 114 586 147V242H142Z" fill="#45968a"/>
      <path d="M142 217Q244 182 316 210T445 194Q519 144 586 172V242H142Z" fill="#266f69"/>
      <path d="M588 24Q486 58 425 133M563 39L498 105M525 60L486 44" stroke="#734835" stroke-width="6" fill="none"/>
      <g fill="#518749">
        <ellipse cx="478" cy="50" rx="28" ry="10" transform="rotate(23 478 50)"/>
        <ellipse cx="436" cy="105" rx="26" ry="10" transform="rotate(-70 436 105)"/>
        <ellipse cx="440" cy="127" rx="28" ry="11" transform="rotate(-18 440 127)"/>
        <ellipse cx="517" cy="89" rx="22" ry="12" transform="rotate(40 517 89)"/>
        <ellipse cx="492" cy="111" rx="12" ry="22" transform="rotate(30 492 111)"/>
      </g>
      <path d="M135 194Q205 182 252 163T337 156" stroke="#744430" stroke-width="10" fill="none" stroke-linecap="round"/>
      <path d="M180 182L163 128M228 174L275 193M246 140l3 23M265 137l5 20" stroke="#774327" stroke-width="4" fill="none"/>
      <g fill="#97b941"><ellipse cx="180" cy="141" rx="24" ry="10" transform="rotate(-45 180 141)"/>
        <ellipse cx="292" cy="194" rx="27" ry="11" transform="rotate(-12 292 194)"/></g>
      <path d="M236 112L185 114 214 128Q237 137 245 127Z" fill="#224f60"/>
      <path d="M202 118L226 128" stroke="#92c5bc" stroke-width="3"/>
      <path d="M205 96Q230 106 246 88C253 50 303 58 300 93Q294 140 264 149Q230 157 205 96" fill="#315a6a"/>
      <path d="M246 120Q268 106 263 88Q279 77 300 89Q300 139 266 149Q245 157 230 135Z" fill="#ef7433"/>
      <path d="M235 141Q251 143 267 135T295 112Q278 167 235 141Z" fill="#ffdda0"/>
      <path d="M206 98Q257 86 265 109Q264 136 227 122Z" fill="#408b91"/>
      <path d="M215 101l29 10M220 110l22 8" stroke="#b5e8dc" stroke-width="3" stroke-linecap="round"/>
      <path d="M298 84l19 6 -18 5Z" fill="#f19727"/>
      <circle cx="281" cy="82" r="7" fill="#172c39" stroke="#fff7d6" stroke-width="2"/><circle cx="283" cy="80" r="2" fill="white"/>
    </g>`;
    const panel = `<rect x="142" y="12" width="430" height="220" fill="#243459"/>
      <path d="M158 42H563M158 209H563" stroke="#515f7b" stroke-width="2" stroke-dasharray="4 4"/>
      ${s.task === 'stars' ? `<path d="M198 84L244 116 273 72 315 109M399 174L459 101 519 144" stroke="#99bbda" fill="none" stroke-width="2"/>
        <g fill="#ffdd8d"><circle cx="198" cy="84" r="5"/><circle cx="244" cy="116" r="5"/>
        <circle cx="273" cy="72" r="6"/><circle cx="315" cy="109" r="4"/>
        <circle cx="399" cy="174" r="5"/><circle cx="459" cy="101" r="6"/><circle cx="519" cy="144" r="5"/></g>` : ''}`;
    const svg = scene(`${task.label}，${pane.label}搭配${frame.label}窗框。${pane.note}`, `
      <defs>
        <linearGradient id="sd-sky" x2="0" y2="1"><stop stop-color="#8acee6"/><stop offset=".7" stop-color="#fffbcd"/></linearGradient>
        <filter id="sd-frost"><feGaussianBlur stdDeviation="12"/></filter>
        <clipPath id="sd-view"><rect x="157" y="23" width="406" height="206"/></clipPath>
      </defs>
      <rect width="720" height="280" fill="${s.pane === 'panel' ? '#b8b6be' : '#f8e6c6'}"/>
      <path d="M0 212L140 11V250H0M720 46L589 226V250H720" fill="#986040" opacity=".11"/>
      <rect x="138" y="6" width="444" height="242" rx="4" fill="${mid}" stroke="${dark}" stroke-width="3"/>
      <rect x="141" y="9" width="438" height="233" rx="3" fill="none" stroke="${light}" stroke-width="4"/>
      <g clip-path="url(#sd-view)">
        ${s.pane === 'panel' ? panel : outdoors}
        ${s.pane === 'frost' ? '<rect x="144" y="9" width="435" height="230" fill="white" opacity=".37"/>' : ''}
        ${s.pane === 'panel' ? '' : '<path d="M158 93l65 -70h39L158 143M158 151L276 23h9L158 163M393 230L563 58V92L430 230" fill="white" opacity=".24"/>'}
      </g>
      <path d="M157 229V23H563V229ZM360 23V229" stroke="${dark}" fill="none" stroke-width="4"/>
      <path d="M360 20V230" stroke="${mid}" stroke-width="16"/>
      <path d="M353 23V227M159 228H561" stroke="${light}" stroke-width="3"/>${woodgrain}
      <path d="M0 244H720V280H0Z" fill="#bb754d"/><path d="M0 244H720" stroke="#ffe4b6" stroke-width="5"/>
      <path d="M0 259H720M48 272H134M484 271h72" stroke="#995634" stroke-width="3"/>
      <ellipse cx="86" cy="250" rx="60" ry="6" fill="#814737" opacity=".6"/>
      <path d="M82 217Q59 183 47 114M82 217L119 126M78 213L79 139" fill="none" stroke="#326c5a" stroke-width="5"/>
      <path d="M58 156Q10 128 32 79Q79 114 58 156M78 162Q40 108 91 71Q112 132 78 162M70 196Q18 208 12 157Q53 149 70 196" fill="#348664"/>
      <path d="M95 181Q90 110 136 99Q149 135 95 181M91 203Q99 157 155 168Q149 217 91 203" fill="#77a74c"/>
      <path d="M39 192H125L113 245Q82 253 51 245Z" fill="#c75c35"/>
      <rect x="33" y="186" width="98" height="15" rx="4" fill="#ec8950"/>
      <path d="M48 215l11 12 12 -12 11 12 13 -12 10 12 11 -12" stroke="#ffce84" stroke-width="4" fill="none"/>
      <g stroke-width="5" stroke-linejoin="round">
        <path d="M598 225H705V245H598Z" fill="#fff2d6" stroke="#275569"/>
        <path d="M612 205H708V224H612Z" fill="#ffeab8" stroke="#d57338"/>
        <path d="M592 185H691V203H592Z" fill="#fff6dc" stroke="#418d7e"/>
      </g>
      <path d="M641 215V237L648 231 655 237V215" fill="#bd472e"/>`);
    const check = (ok, need) => `<span data-met="${ok}"><b>${ok ? '✓ 已满足' : '再试试'}</b>${need}</span>`;
    return {
      svg, readout: check(paneOK, task.needPane) + check(frameOK, task.needFrame),
      note: `${pane.note}${frame.note}${paneOK && frameOK ? d.success : (paneOK || frameOK ? d.retry : d.bothMissing)}`
    };
  }

  const render = { 'su3-1': pitch, 'su3-4': river, 'su8-3': room };
  function controls(d) {
    const groups = Object.entries(d.groups).map(([key, g]) => `
      <div class="sd-options" role="group" aria-label="${g.label}"><b>${g.label}</b>
      ${g.options.map(o => `<button type="button" data-design-key="${key}" data-design-choice="${o.id}" aria-pressed="${g.initial === o.id}">${o.label}</button>`).join('')}
      </div>`).join('');
    if (!d.seconds) return groups;
    return `<div class="sd-clock">
      <label><b data-design-elapsed>0 秒</b>
      <input data-design-time type="range" min="0" max="${d.seconds}" step="0.5" value="0" aria-label="实验时间" aria-valuetext="0 秒"></label>
      <button type="button" data-design-step="-1" disabled>退 1 秒</button>
      <button type="button" data-design-step="1">进 1 秒</button>
    </div>${groups}`;
  }
  function html(id) {
    if (!Object.hasOwn(render, id) || !data[id]) return '';
    const d = data[id], result = render[id](d, initial(d), 0);
    return `<section class="sci-design" data-design="${id}" aria-label="${d.title}">
      <div class="sd-heading"><strong>${d.title}</strong><button type="button" data-design-reset>重新开始</button></div>
      <p>${d.prompt}</p>
      <div class="sd-workbench">
        <div>
          <div data-design-scene>${result.svg}</div>
          <div role="status" data-design-readout>${result.readout}</div>
        </div>
        <div class="sd-settings">${controls(d)}</div>
      </div>
      <p data-design-note>${result.note}</p>
      <details><summary>看懂这幅示意图</summary>
        ${d.model}<div>延伸阅读（需联网） · ${d.sources.map(source =>
          `<a rel="noopener noreferrer" target="_blank" href="${source.url}">${source.label}</a>`).join('、')}</div>
      </details>
    </section>`;
  }

  // 事件只绑定本卡片，替换卡片时随节点释放；更新读数不替换控件，保留焦点和拖动。
  const mounted = new WeakSet();
  function mount(cards) {
    cards.querySelectorAll('.sci-design[data-design]').forEach(root => {
      if (mounted.has(root)) return;
      mounted.add(root);
      const id = root.dataset.design, d = data[id], slider = root.querySelector('[data-design-time]');
      let s = initial(d), t = 0;
      function update() {
        const result = render[id](d, s, t);
        root.querySelector('[data-design-scene]').innerHTML = result.svg;
        root.querySelector('[data-design-readout]').innerHTML = result.readout;
        root.querySelector('[data-design-note]').textContent = result.note;
        root.querySelectorAll('[data-design-key]').forEach(b => {
          b.setAttribute('aria-pressed', s[b.dataset.designKey] === b.dataset.designChoice);
        });
        if (slider) {
          slider.value = t;
          slider.setAttribute('aria-valuetext', t + ' 秒');
          root.querySelector('[data-design-elapsed]').textContent = t + ' 秒';
          root.querySelector('[data-design-step="-1"]').disabled = t === 0;
          root.querySelector('[data-design-step="1"]').disabled = t === d.seconds;
        }
      }
      if (slider) slider.addEventListener('input', () => { t = slider.valueAsNumber; update(); });
      root.addEventListener('click', event => {
        const b = event.target.closest('button');
        if (!b) return;
        if (b.hasAttribute('data-design-reset')) { s = initial(d); t = 0; }
        else if (b.dataset.designStep) t = Math.max(0, Math.min(d.seconds, t + Number(b.dataset.designStep)));
        else if (b.dataset.designKey) s[b.dataset.designKey] = b.dataset.designChoice;
        else return;
        update();
      });
    });
  }
  if (commonJS) module.exports = { html, mount, roll, riverModel, windowChoice, render };
  else window.SciDesign = { html, mount };
})();
