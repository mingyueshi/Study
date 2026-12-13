/* 三本翻页观察日记。图像按选择重绘，不播放自动动画。 */
'use strict';
(() => {
  const scenes = window.SciFamilyData?.scenes;
  if (!scenes) return;
  const label = (x,y,value,color='#254760') => `<text x="${x}" y="${y}" text-anchor="middle" fill="${color}" font-size="19" font-weight="750">${value}</text>`;

  function water(t) {
    function jar(x, closed) {
      const y = closed ? 109 : [109,130,172][t];
      return `<g transform="translate(${x},0)">
        <ellipse cx="10" cy="219" rx="99" ry="10" fill="#d7b991" opacity=".6"/>
        <path d="M-69 62V201Q-69 217-53 217H53Q69 217 69 201V62" stroke="#346778" fill="#f8ffff" fill-opacity=".88" stroke-width="3"/>
        <path d="M-65 ${y}h130V201Q65 213 53 213H-53Q-65 213-65 201Z" fill="url(#sc-water)"/>
        <ellipse cy="${y}" rx="65" ry="6" fill="#7ad9ec" stroke="#138aa7" stroke-width="2"/>
        <path d="M-83 109H83" stroke="#9f491a" stroke-width="3" stroke-dasharray="7 5"/>
        <path d="M-52 81V191" stroke="white" opacity=".66" stroke-width="8" stroke-linecap="round"/>
        <path d="M47 132h15m-10 14h10m-15 14h15m-10 14h10m-15 14h15" stroke="#1b6781" stroke-width="2"/>
        <ellipse cy="62" rx="69" ry="7" fill="#dff7fb" stroke="#346778" stroke-width="3"/>
        ${closed ? `<rect x="-76" y="48" width="152" height="20" rx="6" fill="#11796e"/>
          <path d="M-61 54H59" stroke="#72c6ad" stroke-width="4" stroke-linecap="round"/>
          ${t ? '<path d="M-23 76q-10 14 0 14t0-14M12 72q-7 10 0 10t0-10M38 81q-6 10 0 10t0-10" fill="#79cfe8"/>' : ''}` : ''}
        ${label(0,250,closed?'盖紧':'敞口')}
      </g>`;
    }
    return `<defs>
      <linearGradient id="sc-water" x2="0" y2="1"><stop stop-color="#65d0e5"/><stop offset="1" stop-color="#35a3d8"/></linearGradient>
      <linearGradient id="sc-sky" x2="0" y2="1"><stop stop-color="#d5eff9"/><stop offset="1" stop-color="#fff9de"/></linearGradient>
      </defs>
      <rect width="620" height="264" fill="url(#sc-sky)"/>
      <circle cx="526" cy="48" r="34" fill="#ffda7d"/>
      <path d="M0 134Q96 47 192 131T394 137T620 97V215H0" fill="#c5e6ce"/>
      <path d="M0 166Q93 110 241 160T455 160Q538 121 620 134V208H0" fill="#96cfbb"/>
      <path d="M0 0V184H620V0M310 0V68" fill="none" stroke="white" stroke-width="16"/>
      <rect y="192" width="620" height="72" fill="#ffe5be"/>
      ${jar(148,false)}${jar(472,true)}
      ${label(310,99,'起点','#904020')}
      <path d="M240 109h140" stroke="#9f491a" stroke-width="2" stroke-dasharray="6 5"/>`;
  }

  function seed(t) {
    return `<rect width="620" height="264" fill="#e6f6f6"/>
      <circle cx="541" cy="57" r="32" fill="#ffdc79"/>
      <path d="M0 109Q100 61 268 114T620 87V192H0" fill="#b8e4c4"/>
      <path d="M0 135H272V264H0Z" fill="#ba8156"/>
      <path d="M0 143Q55 120 145 142T272 141V264H0" fill="#8c583d"/>
      <path d="M272 135H620V264H272" fill="#47647a"/>
      <path d="M285 185H610" stroke="#fdd778" stroke-width="6" stroke-dasharray="34 15"/>
      ${[36,68,166,210,239].map((x,i)=>`<ellipse cx="${x}" cy="${165+i%2*39}" rx="8" ry="5" fill="#b6825b"/>`).join('')}
      ${t ? `<path d="M131 147q-10 18 -1 ${t===1?34:68}${t===2?'m-4-32l-25 16m26-31l21 26m-20-4l-10 18':''}" stroke="#fff2ba" stroke-width="4" fill="none"/>` : ''}
      <ellipse cx="131" cy="145" rx="20" ry="13" fill="#dbaa47" stroke="#67471f" stroke-width="3" transform="rotate(-23 131 145)"/>
      ${t===2 ? `<path d="M128 142Q146 116 136 69" stroke="#318051" stroke-width="8" fill="none"/>
        <path d="M139 93Q127 43 64 58Q82 112 139 93M137 80Q142 20 204 30Q191 83 137 80" fill="#319366"/>
        <path d="M88 69L138 93M137 80L180 47" stroke="#94dc91" stroke-width="3"/>` : ''}
      <g transform="translate(${[299,379,473][t]},66)">
        <path d="M6 45L19 12Q22 6 30 6H68L90 33H110Q122 33 122 46V65H0V52Z" fill="#dc5538"/>
        <path d="M19 33L28 13H44V33ZM51 13H65L81 33H51Z" fill="#ffecbf"/>
        <rect x="108" y="39" width="14" height="10" rx="4" fill="#ffdf83"/>
        ${[24,94].map(x=>`<circle cx="${x}" cy="63" r="16" fill="#273446"/><circle cx="${x}" cy="63" r="7" fill="#fdf7df"/>`).join('')}
      </g>
      ${label(135,247,'豆子','#fff')+label(447,247,'玩具车','#fff')}`;
  }

  function light(t) {
    const lamp = t===2;
    return `<rect width="620" height="264" fill="#192f52"/>
      <circle cx="53" cy="46" r="27" fill="#ffe39a"/><circle cx="64" cy="35" r="25" fill="#192f52"/>
      <path d="M0 152h33v-36h26v20h42V77h26v57h36v39h120v56H0" fill="#2e4972"/>
      <path d="M0 204H620V264H0" fill="#af7856"/>
      <path d="M27 82h4m54-24h5m85-9h5m114 1h4M50 135h3m65-39h2" stroke="#ffe394" stroke-width="5"/>
      <ellipse cx="184" cy="224" rx="151" ry="28" fill="#f1bb78"/>
      ${lamp ? `<path d="M89 123V97a39 39 0 0 1 78 0v25" fill="none" stroke="#81d3bf" stroke-width="8"/>
        <rect x="85" y="117" width="86" height="84" rx="12" fill="#fff3af"/>
        <path d="M78 119h101m-101 80h101" stroke="#29ab97" stroke-width="20"/>` :
        `<path d="M99 205L65 101L181 51" stroke="#8edacb" fill="none" stroke-width="16" stroke-linejoin="round"/>
        <path d="M54 203H137" stroke="#44b2a6" stroke-width="16" stroke-linecap="round"/>
        <path d="M152 91L98 222H367L242 91Z" fill="#ffe598" opacity=".45"/>
        <circle cx="199" cy="90" r="19" fill="#fff7b6"/>
        <path d="M148 93L166 46H217L248 93Z" fill="${t?'#42b7ad':'#e6724d'}"/>`}
      <path d="M196 221L211 175L267 183L315 175L338 221L267 231Z" fill="#fffae2"/>
      <path d="M267 183V231M219 189l35 5m-39 8l37 5m29-13l28-5m-26 19l32-6" stroke="#998161" stroke-width="4"/>
      <rect x="360" y="34" width="235" height="142" rx="16" fill="#f1f7fb"/>
      ${label(477,74,lamp?'随身携带':'开一小时')}
      ${lamp ? '<path d="M430 90h86v20h-86zM518 95h6v10h-6z" fill="#1c9780"/><path d="M457 90v20m30-20v20" stroke="#fff" stroke-width="3"/>' :
        `<rect x="388" y="91" width="180" height="17" rx="6" fill="#cad9e4"/>
      <rect x="388" y="91" width="${t===1?27:180}" height="17" rx="6" fill="${t?'#1c9780':'#d76539'}"/>`}
      ${label(477,147,['60 瓦时','9 瓦时','电池供电'][t])}`;
  }

  const drawings = {'su1-1':water, 'su6-1':seed, 'su8-1':light};
  function page(id,t) {
    const info = scenes[id];
    return `<svg data-reading-preserve viewBox="0 0 620 264" role="img" aria-label="${info.title} · ${info.labels[t]}">${drawings[id](t)}</svg>
      <p class="sf-note">${info.notes[t]}</p>`;
  }
  function html(id) {
    const info = scenes[id];
    if (!info) return '';
    return `<section class="sf-scene" data-scene="${id}" aria-label="${info.title}">
      <h4>${info.title}</h4><p>${info.prompt}</p>
      <div class="sf-switch">${info.labels.map((v,t)=>`<button type="button" data-scene-step="${t}" aria-pressed="${t===0}">${v}</button>`).join('')}</div>
      <div aria-live="polite" data-scene-page>${page(id,0)}</div>
      <details class="sf-more"><summary>观察提示与资料</summary><p>${info.model}</p>
        <a href="${info.source.url}" target="_blank" rel="noopener noreferrer">${info.source.title}（英文，需联网）↗</a></details>
    </section>`;
  }
  function mount(box) {
    box.querySelectorAll('[data-scene]').forEach(root => {
      root.addEventListener('click', event => {
        const b = event.target.closest('[data-scene-step]');
        if (!b) return;
        root.querySelectorAll('[data-scene-step]').forEach(el => el.setAttribute('aria-pressed',String(el===b)));
        root.querySelector('[data-scene-page]').innerHTML = page(root.dataset.scene, Number(b.dataset.sceneStep));
      });
    });
  }
  window.SciScenes = {html, mount};
})();
