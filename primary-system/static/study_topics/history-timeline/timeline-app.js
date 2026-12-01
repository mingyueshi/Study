/* 王朝总览与重大事件叠加，复用完整双轨的年代定位和事件档案。 */
(() => {
  'use strict';
  const root = document.querySelector('.timeline-topic');
  const $ = id => document.getElementById(id);
  const {esc, makeContext, eraHref, eventHref, dynastyHref, trackName, mediaFor, sourceHTML, bindAnchors} = window.TLShared;
  const {ordinal, calendar, formatYear, normalize, parseTarget, yearRange, inRange, pairInRange,
    nearest, bandsAt, bandInRange, overviewRows, timelineView} = window.TLNavigation;
  const eras = window.TIMELINE_ERAS, events = window.TIMELINE_EVENTS, pairs = window.TIMELINE_PAIRS;
  const bands = window.DYNASTY_BANDS;
  const regions = window.TIMELINE_REGIONS, influences = window.TIMELINE_INFLUENCES;
  const flow = $('timeline-flow'), axis = $('timeline-axis');
  if (!eras?.length || !events?.length) {
    $('timeline-overview-empty').textContent = '数据文件尚未完整加载。请确认已保存整个目录，再重新打开页面。';
    $('timeline-overview-empty').hidden = false;
    return;
  }
  const ctx = makeContext(eras, events, pairs);
  const search = $('event-search'), mediaOnly = $('media-only'), sidebar = $('timeline-tools');
  const region = $('timeline-region'), influenceSelect = $('influence-select'), causes = $('timeline-causes');
  const localTools = sidebar.querySelector('.timeline-local-tools'), filterTools = $('timeline-filters');
  const results = $('timeline-results'), slider = $('year-slider'), ribbon = $('dynasty-ribbon');
  const pairView = $('timeline-pairs'), overview = $('timeline-overview');
  const overlay = $('timeline-overlay'), overlayTrack = $('timeline-overlay-track');
  const standalone = !root.closest('.study-timeline');
  const narrow = matchMedia('(width < 900px)');
  const minYear = Math.min(...events.map(ev => ev.sort)), maxYear = Math.max(...events.map(ev => ev.sort));
  const inBounds = year => Number.isInteger(year) && year !== 0 && year >= minYear && year <= maxYear;
  const viewStart = view => view === 'dynasties' ? bands[0].startYear : minYear;
  let mode = 'dynasties', lastEventMode = 'all', radius = 'all', focusYear = minYear, band = null, readingYear = minYear;
  let frame = 0, activeBandKey = null, currentEraLink = null;
  $('stat-pairs').textContent = pairs.length;
  $('stat-influences').textContent = influences.length;
  region.insertAdjacentHTML('beforeend', Object.entries(regions).map(([id, label]) =>
    `<option value="${esc(id)}">${esc(label)}</option>`).join(''));
  influenceSelect.innerHTML = influences.map(chain =>
    `<option value="${esc(chain.id)}">${esc(chain.title)}</option>`).join('');
  $('spotlights').innerHTML = window.TIMELINE_SPOTLIGHTS.map(id => ctx.spotlightHTML(ctx.pairMap.get(id))).join('');
  $('era-nav').innerHTML = eras.map(era =>
    `<a class="tl-era-chip" href="#era-${esc(era.id)}" style="--era-accent:${esc(era.accent)}"><span aria-hidden="true">${era.no}</span>${esc(era.name)}</a>`).join('');
  $('dynasty-nav').innerHTML = bands.map(item =>
    `<a href="#dynasty-${esc(item.id)}">${esc(item.name)}</a>`).join('');
  $('dynasty-strip').innerHTML = bands.map(item =>
    `<button class="tl-dynasty-chip" type="button" data-band="${esc(item.id)}" style="--era-accent:${esc(ctx.eraMap.get(item.era).accent)}" aria-haspopup="dialog" aria-controls="timeline-map" title="${esc(item.span)}，查看疆域图">
      <b>${esc(item.name)}</b><small>${esc(item.span)}</small>
    </button>`).join('');

  function axisHTML(item) {
    if (item.kind === 'event') {
      const ev = item.event;
      const spansYears = /—|世纪/.test(ev.year);
      const axisYear = spansYears ? formatYear(ev.sort).replace(/^公元前/, '前') : ev.year;
      return `<li class="timeline-axis-entry timeline-axis-event ${esc(ev.track)}" id="major-${esc(ev.id)}" data-year="${item.year}" data-tl-anchor tabindex="-1" hidden>
        <span class="timeline-axis-year">${esc(axisYear)}${spansYears ? '<small>代表年代</small>' : ''}</span>
        <div class="timeline-axis-card">
          <span class="timeline-axis-track">${esc(trackName[ev.track])}</span>
          <a class="timeline-axis-event-title" href="${eventHref(ev)}">${esc(ev.title)} <span aria-hidden="true">→</span></a>
          ${spansYears ? `<span class="timeline-axis-event-span">${esc(ev.year)}</span>` : ''}
        </div></li>`;
    }
    const dynasty = item.band, start = dynasty.span.split('—', 1)[0];
    const overlapping = item.overlaps.map(prior => prior.name).join('、');
    const accent = ctx.eraMap.get(dynasty.era).accent;
    return `<li class="timeline-axis-entry timeline-axis-dynasty" id="dynasty-${esc(dynasty.id)}" data-year="${item.year}" style="--axis-accent:${esc(accent)}" data-tl-anchor tabindex="-1">
      <span class="timeline-axis-year">${esc(start)} 年</span>
      <div class="timeline-axis-card">
        <div class="timeline-axis-summary">
          <div class="timeline-axis-dynasty-title"><strong>${esc(dynasty.name)}</strong><span>${esc(dynasty.span)} 年</span></div>
          ${item.transition || overlapping ? `<p class="timeline-axis-transition">${item.transition ? esc(item.transition.label) : ''}${item.transition && overlapping ? ' · ' : ''}${overlapping ? `与${esc(overlapping)}的年代重叠` : ''}</p>` : ''}
        </div>
        <div class="timeline-axis-links">
          <button type="button" data-band="${esc(dynasty.id)}" aria-label="查看${esc(dynasty.name)}的疆域图" aria-haspopup="dialog" aria-controls="timeline-map">疆域图</button>
          <a href="${dynastyHref(dynasty)}" aria-label="${esc(dynasty.name)}的更替故事">更替故事 <span aria-hidden="true">→</span></a>
        </div>
      </div></li>`;
  }
  const overviewItems = overviewRows(bands, window.DYNASTY_TRANSITIONS, events, window.TIMELINE_MAJOR_EVENTS);
  axis.innerHTML = overviewItems.map(axisHTML).join('');
  const axisEntries = [...axis.children].map((node, index) => ({...overviewItems[index], node}));
  flow.innerHTML = eras.map(era => `<section class="tl-era" id="era-${esc(era.id)}" style="--era-accent:${esc(era.accent)}" data-tl-anchor tabindex="-1">
    <header class="tl-era-head"><div class="tl-era-title">
      <span class="tl-era-no" aria-hidden="true">${era.no}</span>
      <div><h2>${esc(era.name)}</h2><p class="tl-era-span">${esc(era.span)}</p></div>
      <a class="tl-era-link" href="${eraHref(era)}">进入时代站 →</a>
    </div><p class="tl-era-compare">${esc(era.compare)}</p></header>
    ${ctx.rowsHTML(era, {compact: true, eventExtras})}
  </section>`).join('');

  function pairHTML(pair) {
    const china = ctx.eventMap.get(pair.china), world = ctx.eventMap.get(pair.world);
    return `<article class="timeline-pair" id="pair-${esc(pair.id)}" data-pair="${esc(pair.id)}" data-year="${china.sort}" data-tl-anchor tabindex="-1">
      <header><span class="tl-pair-badge">同期对比 ${ctx.pairNo(pair)}</span><h3>${esc(pair.label)}</h3></header>
      <div class="timeline-pair-cards">${[china, world].map(ev => `<section class="timeline-pair-card ${ev.track}">
        <p class="timeline-pair-date">${ev.track === 'china' ? '中国史' : '世界史'} · ${esc(ev.year)}</p>
        <h4><a href="${eventHref(ev)}">${esc(ev.icon || '•')} ${esc(ev.title)} →</a></h4>
        <p>${esc(ev.text)}</p>
        <a class="timeline-pair-locate" href="#card-${esc(ev.id)}">在时间轴上找位置 ↗</a>
        ${eventExtras(ev)}
      </section>`).join('')}</div>
    </article>`;
  }
  $('timeline-pair-groups').innerHTML = eras.map(era => `<section class="timeline-pair-era" id="pair-era-${esc(era.id)}" data-tl-anchor tabindex="-1">
    <h2>${esc(era.name)} <small>${esc(era.span)}</small></h2>
    ${pairs.filter(pair => ctx.eventMap.get(pair.china).era === era.id)
      .sort((a, b) => Math.min(ctx.eventMap.get(a.china).sort, ctx.eventMap.get(a.world).sort) - Math.min(ctx.eventMap.get(b.china).sort, ctx.eventMap.get(b.world).sort))
      .map(pairHTML).join('')}
  </section>`).join('');
  const buttons = [...root.querySelectorAll('.tl-filters button')];
  const viewButtons = [...root.querySelectorAll('[data-axis-view]')];
  const eraLinks = [...$('era-nav').children];
  const dynastyLinks = [...$('dynasty-nav').children];
  const zoomButtons = [...root.querySelectorAll('[data-zoom]')];
  const sections = [...flow.querySelectorAll('.tl-era')], rows = [...flow.querySelectorAll('.tl-date-row')];
  const cards = [...flow.querySelectorAll('.tl-card')];
  const pairCards = [...pairView.querySelectorAll('.timeline-pair')];
  const pairSections = [...pairView.querySelectorAll('.timeline-pair-era')];
  const bandButtons = [...$('dynasty-strip').querySelectorAll('[data-band]')];
  const searchIndex = new Map(events.map(ev => [ev.id, normalize([ev.title, ev.tag, ev.year, ev.text, regions[ev.region]].join(' '))]));
  slider.min = ordinal(minYear); slider.max = ordinal(maxYear);

  function readURL() {
    const params = new URLSearchParams(location.search);
    mode = timelineView(params, location.hash);
    const track = params.get('overlay');
    overlay.checked = ['all', 'china', 'world'].includes(track);
    overlayTrack.value = overlay.checked ? track : 'all';
    region.value = mode !== 'china' && Object.hasOwn(regions, params.get('region')) ? params.get('region') : '';
    radius = ['100', '500'].includes(params.get('zoom')) ? params.get('zoom') : 'all';
    const year = Number(params.get('year'));
    focusYear = inBounds(year) ? year : viewStart(mode);
    band = bands.find(item => item.id === params.get('dynasty')) || null;
    if (band) focusYear = band.startYear;
    showInfluence(params.get('chain'));
  }
  function saveURL() {
    const url = new URL(location.href);
    for (const [key, value] of [['view', mode], ['overlay', overlay.checked ? overlayTrack.value : null],
      ['year', focusYear === viewStart(mode) && !band ? null : focusYear],
      ['zoom', radius === 'all' ? null : radius], ['dynasty', band?.id || null], ['region', region.value || null]]) {
      if (value === null) url.searchParams.delete(key); else url.searchParams.set(key, value);
    }
    const anchor = $(url.hash.slice(1));
    // 筛选隐藏当前卡片时解除定位，刷新可保留新的视角和年代窗口。
    if (anchor?.matches('[data-tl-anchor]') && anchor.closest('[hidden]')) url.hash = '';
    history.replaceState(history.state, '', url);
  }
  function eventExtras(ev) {
    const people = window.HistoryPeople.peopleForEvent(ev.id);
    const chains = influences.filter(chain => chain.steps.includes(ev.id));
    return chains.map(chain => `<a class="timeline-influence-link" href="#timeline-causes" data-influence="${esc(chain.id)}">${esc(chain.title)} ↗</a>`).join('')
      + (people.length ? `<details class="timeline-people"><summary>人物名片 · ${people.map(person => esc(person.name)).join('、')}</summary>
        ${people.map(window.HistoryPeople.compactCardHTML).join('')}</details>` : '');
  }
  function showInfluence(id, save = false) {
    const chain = influences.find(item => item.id === id) || influences[0];
    influenceSelect.value = chain.id;
    const steps = chain.steps.map(id => ctx.eventMap.get(id));
    const labels = {response: '推动后续行动', transfer: '传播与承接', condition: '提供条件'};
    const arrow = `<svg viewBox="0 0 32 20" aria-hidden="true"><path d="M2 10H28M21 3L28 10L21 17"/></svg>`;
    $('influence-graph').innerHTML = `<ol class="timeline-influence-nodes" aria-label="按影响方向排列的事件">${steps.map((ev, i) =>
      `<li class="${ev.track}">
        ${i ? `<span class="timeline-influence-arrow ${chain.links[i - 1].kind}">${arrow}</span>` : ''}
        <a href="#card-${esc(ev.id)}"><small>${esc(ev.year)} · ${window.TLShared.trackName[ev.track]}</small><b>${esc(ev.title)} ↗</b></a>
      </li>`).join('')}</ol>
      <ol class="timeline-influence-notes" aria-label="各段影响的解释与出处">${chain.links.map((link, i) =>
        `<li><b>${esc(steps[i].title)} → ${esc(steps[i + 1].title)}</b>
          <p><span>${labels[link.kind]}</span> ${esc(link.note)}</p>
          <details><summary>查看出处</summary>${sourceHTML(link.source)}</details>
        </li>`).join('')}</ol>`;
    if (save) {
      const url = new URL(location.href);
      url.searchParams.set('chain', chain.id);
      history.replaceState(history.state, '', url);
    }
  }
  influenceSelect.addEventListener('change', () => showInfluence(influenceSelect.value, true));
  root.addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('[data-influence]');
    if (link) showInfluence(link.dataset.influence, true);
  });

  const mapDialog = $('timeline-map'), stage = $('timeline-map-stage');
  const {fullView, regionPath, project, yearText, landHTML, riversHTML} = window.TerritoryRender;
  const maps = window.TERRITORY_MAPS, geo = window.TERRITORY_GEO;
  let mapBand = null;
  function renderMap(map) {
    $('timeline-map-title').textContent = map.title;
    $('timeline-map-link').href = window.TerritoryLinks.mapHref(map.id);
    $('timeline-map-body').innerHTML = `<p class="timeline-map-period">${esc(map.period)} · 示意年份 ${yearText(map.year)}</p>
      <svg class="timeline-map-preview" viewBox="0 0 ${fullView.w} ${fullView.h}" role="img" aria-label="${esc(map.title)}示意图">
        ${landHTML()}${riversHTML()}
        ${map.regions.map(id => {
          const {name, color} = geo.regions[id];
          return `<path class="timeline-map-region${id === 'xia' ? ' approximate' : ''}" d="${regionPath(id)}" fill="${esc(color)}" stroke="${esc(color)}" fill-rule="evenodd"><title>${esc(name)}</title></path>`;
        }).join('')}
        ${map.capitals.map(capital => {
          const [x, y] = project(capital.point);
          return `<text class="timeline-map-capital" x="${x}" y="${y}">★<title>${esc(capital.name)}</title></text>`;
        }).join('')}
      </svg>
      <ul class="timeline-map-key" aria-label="疆域与都城图例">${map.regions.map(id => `<li>
        <span style="--region-color:${esc(geo.regions[id].color)}" aria-hidden="true"></span>${esc(geo.regions[id].name)}</li>`).join('')}
        <li>★ ${map.capitals.map(capital => esc(capital.name)).join('、')}</li>
      </ul>
      <p class="timeline-map-note">${esc(map.note)}</p>
      <p class="timeline-map-credit">轮廓 <a href="${esc(geo.meta.source)}" target="_blank" rel="noopener noreferrer">Cliopatria（需联网）</a> ·
        底图 <a href="${esc(geo.meta.baseSource)}" target="_blank" rel="noopener noreferrer">Natural Earth（需联网）</a></p>`;
  }
  function openMap(selected) {
    mapBand = selected;
    const stages = maps.filter(map => map.dynasty === selected.id);
    stage.innerHTML = stages.map(map => `<option value="${esc(map.id)}">${esc(map.title)} · ${yearText(map.year)}</option>`).join('');
    $('timeline-map-stages').hidden = stages.length < 2;
    renderMap(stages[0]);
    mapDialog.showModal();
    mapDialog.scrollTop = 0;
  }
  stage.addEventListener('change', () => renderMap(maps.find(map => map.id === stage.value)));
  $('timeline-map-events').addEventListener('click', () => {
    mapDialog.close();
    $('year-jump').value = mapBand.name;
    mode = 'all';
    chooseTarget({year: mapBand.startYear, band: mapBand});
  });
  function openTools() {
    localTools.open = true;
    (mode === 'dynasties' ? $('timeline-eras') : filterTools).open = true;
    if (root.dataset.slMode === 'compact' && root.dataset.slOpen !== 'true') root.querySelector('.sl-header .sl-toggle:not(.sl-collapse)')?.click();
    if (root.dataset.slMode === 'wide' && root.dataset.slCollapsed === 'true') root.querySelector('.sl-header .sl-collapse')?.click();
  }
  function closeCompactTools() {
    if (standalone && narrow.matches) localTools.open = false;
    if (root.dataset.slMode === 'compact' && root.dataset.slOpen === 'true') root.querySelector('.sl-header .sl-toggle:not(.sl-collapse)')?.click();
  }
  function measureRibbon() {
    root.style.setProperty('--tl-anchor-offset', Math.ceil(ribbon.getBoundingClientRect().height) + 24 + 'px');
  }
  function settleAnchor() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.hasAttribute('data-tl-anchor') || !root.contains(target) || sidebar.contains(target) || target.closest('[hidden]')) return;
    measureRibbon();
    target.scrollIntoView({block: 'start', behavior: 'instant'});
    queuePosition();
  }
  function syncPosition() {
    frame = 0;
    const isOverview = mode === 'dynasties';
    const list = (isOverview ? [...axis.children] : mode === 'pair' ? pairCards : rows).filter(item => !item.closest('[hidden]'));
    // 跳过吸顶色带下面仅剩一小截的上一张卡片，跟随实际阅读区域。
    const line = Math.max(0, ribbon.getBoundingClientRect().bottom) + 64;
    const current = list.find(item => item.getBoundingClientRect().bottom > line) || list.at(-1);
    if (current) readingYear = Number(current.dataset.year);
    const active = current ? bandsAt(bands, readingYear) : [];
    const anchor = isOverview ? active.at(-1) && `dynasty-${active.at(-1).id}` : current?.closest('.tl-era, .timeline-pair-era')?.id;
    const eraLink = (isOverview ? dynastyLinks : eraLinks).find(link => link.hash === '#' + anchor);
    if (eraLink !== currentEraLink) {
      currentEraLink?.removeAttribute('aria-current');
      eraLink?.setAttribute('aria-current', 'location');
      currentEraLink = eraLink;
    }
    if (isOverview) return;
    if (!current) { $('dynasty-current').textContent = '当前筛选没有大事'; bandButtons.forEach(button => button.removeAttribute('aria-current')); activeBandKey = null; return; }
    $('dynasty-current').textContent = `${formatYear(readingYear)} · ${active.length ? active.map(item => item.name).join('、') : readingYear < bands[0].startYear ? '早于夏朝' : readingYear > bands.at(-1).endYear ? '近现代' : '朝代交接之间'}`;
    const key = active.map(item => item.id).join(',');
    if (key === activeBandKey) return;
    activeBandKey = key;
    bandButtons.forEach(button => {
      if (active.some(item => item.id === button.dataset.band)) button.setAttribute('aria-current', 'true');
      else button.removeAttribute('aria-current');
    });
    const first = bandButtons.find(button => button.hasAttribute('aria-current'));
    if (first) {
      const strip = $('dynasty-strip'), box = first.getBoundingClientRect(), parent = strip.getBoundingClientRect();
      if (box.left < parent.left || box.right > parent.right) strip.scrollTo({left: strip.scrollLeft + box.left - parent.left - 8, behavior: 'instant'});
    }
  }
  function queuePosition() { if (!frame) frame = requestAnimationFrame(syncPosition); }

  function filterEvents(range) {
    const query = normalize(search.value);
    let count = 0, pairCount = 0;
    for (const card of cards) {
      const ev = ctx.eventMap.get(card.dataset.event);
      card.hidden = !inRange(ev, range) || !(mode === 'all' || mode === 'pair' || mode === ev.track)
        || !searchIndex.get(ev.id).includes(query) || (region.value && ev.region !== region.value) || (mediaOnly.checked && !mediaFor(ev).length);
      count += Number(!card.hidden);
    }
    for (const row of rows) row.hidden = !row.querySelector('.tl-card:not([hidden])');
    sections.forEach(section => { section.hidden = !section.querySelector('.tl-date-row:not([hidden])'); });
    for (const card of pairCards) {
      const pair = ctx.pairMap.get(card.dataset.pair), china = ctx.eventMap.get(pair.china), world = ctx.eventMap.get(pair.world);
      card.hidden = !pairInRange(china, world, range)
        || ![searchIndex.get(china.id), searchIndex.get(world.id), normalize(pair.label)].some(text => text.includes(query))
        || (region.value && world.region !== region.value)
        || (mediaOnly.checked && !mediaFor(china).length && !mediaFor(world).length);
      pairCount += Number(!card.hidden);
    }
    pairSections.forEach(section => { section.hidden = !section.querySelector('.timeline-pair:not([hidden])'); });
    eraLinks.forEach((link, i) => {
      link.hidden = (mode === 'pair' ? pairSections : sections)[i].hidden;
      link.href = '#' + (mode === 'pair' ? 'pair-era-' : 'era-') + eras[i].id;
    });
    $('event-count').textContent = mode === 'pair' ? `显示 ${pairCount} / ${pairs.length} 组中外对比` : `显示 ${count} / ${events.length} 件大事`;
    $('no-events').hidden = (mode === 'pair' ? pairCount : count) > 0;
  }

  function filterOverview(range) {
    let dynastyCount = 0, eventCount = 0;
    for (const entry of axisEntries) {
      if (entry.kind === 'dynasty') {
        entry.node.hidden = !bandInRange(entry.band, range);
        dynastyCount += Number(!entry.node.hidden);
      } else {
        entry.node.hidden = !overlay.checked || !inRange(entry.event, range)
          || (overlayTrack.value !== 'all' && entry.event.track !== overlayTrack.value);
        eventCount += Number(!entry.node.hidden);
      }
    }
    $('timeline-overview-empty').hidden = dynastyCount + eventCount > 0;
    $('event-count').textContent = `${dynastyCount} 个王朝时期${overlay.checked ? ` · ${eventCount} 件重大事件` : ''}`;
  }

  function filter(save = true) {
    const isOverview = mode === 'dynasties';
    const range = yearRange(focusYear, radius, band);
    results.textContent = isOverview ? '王朝更替' : mode === 'pair' ? '同期对比' : '沿时间读大事';
    $('timeline-tools-link').textContent = isOverview ? '按年代定位 ↗' : '筛选与定位 ↗';
    for (const node of [ribbon, filterTools, causes, $('timeline-causes-link'), $('timeline-spotlights'), $('timeline-era-nav')]) {
      node.hidden = isOverview;
    }
    overview.hidden = !isOverview;
    $('timeline-overlay-controls').hidden = !isOverview;
    overlayTrack.hidden = !overlay.checked;
    $('timeline-dynasty-nav').hidden = !isOverview;
    flow.hidden = isOverview || mode === 'pair';
    pairView.hidden = mode !== 'pair';
    flow.dataset.mode = mode;
    if (isOverview) {
      $('no-events').hidden = true;
      filterOverview(range);
    } else {
      lastEventMode = mode;
      filterEvents(range);
    }
    viewButtons.forEach(button => button.setAttribute('aria-pressed', String(isOverview === (button.dataset.axisView === 'dynasties'))));
    buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
    zoomButtons.forEach(button => button.setAttribute('aria-pressed', String(!band && button.dataset.zoom === radius)));
    slider.value = ordinal(focusYear); slider.setAttribute('aria-valuetext', formatYear(focusYear));
    $('year-slider-label').textContent = formatYear(focusYear);
    $('time-window-status').textContent = range ? `${band ? band.name + ' · ' : ''}${formatYear(range[0])}—${formatYear(range[1])}`
      : isOverview ? '' : `全历史 · ${formatYear(minYear)}—${formatYear(maxYear)}`;
    $('time-window-status').parentElement.hidden = isOverview && !range;
    $('reset-time').hidden = !range;
    if (save) saveURL();
    queuePosition();
  }
  function clearEventFilters() { search.value = ''; mediaOnly.checked = false; region.value = ''; }
  function resetFilters() { clearEventFilters(); mode = 'all'; radius = 'all'; band = null; filter(); }
  function showFilteredResults() { filter(); if (!narrow.matches && root.dataset.slMode !== 'compact') results.scrollIntoView({block: 'start', behavior: 'instant'}); }
  function moveTo(target, year, focus) {
    readingYear = year;
    closeCompactTools(); measureRibbon();
    const url = new URL(location.href); url.hash = target.id; history.replaceState(history.state, '', url);
    if (focus) target.focus({preventScroll: true});
    target.scrollIntoView({block: 'start', behavior: 'instant'});
    requestAnimationFrame(settleAnchor);
    queuePosition();
  }
  function locateOverview(year, focus) {
    const visible = axisEntries.filter(entry => !entry.node.hidden);
    const active = bandsAt(bands, year);
    const target = band || active.at(-1);
    const exactEvent = !band && visible.find(entry => entry.event?.sort === year);
    const entry = exactEvent || (target && visible.find(entry => entry.band === target))
      || nearest(visible.map(item => ({...item, sort: item.year})), year);
    if (!entry) { $('year-jump-status').textContent = '这个年代窗口没有可定位的条目。'; return; }
    moveTo(entry.node, year, focus);
    const label = entry.event?.title || entry.band.name;
    const near = !exactEvent && !active.length;
    $('year-jump-status').textContent = `已定位到${formatYear(year)}${near ? '附近' : ''} · ${label}。${active.length > 1 ? `${active.map(item => item.name).join('、')}在这年的纪年重叠。` : ''}`;
  }
  function locate(year, focus = true) {
    if (mode === 'dynasties') { locateOverview(year, focus); return; }
    const visible = mode === 'pair'
      ? pairCards.filter(card => !card.hidden).flatMap(card => { const pair = ctx.pairMap.get(card.dataset.pair); return [ctx.eventMap.get(pair.china), ctx.eventMap.get(pair.world)]; })
      : cards.filter(card => !card.hidden).map(card => ctx.eventMap.get(card.dataset.event));
    const item = (band && mode !== 'world' ? nearest(visible.filter(ev => ev.track === 'china'), year) : null) || nearest(visible, year);
    if (!item) { $('year-jump-status').textContent = '这一时期没有符合条件的已收录大事，可查看全部年代或切换视角。'; return; }
    const target = mode === 'pair' ? $('pair-' + ctx.pairOfEvent.get(item.id).id) : $('card-' + item.id);
    moveTo(target, item.sort, focus);
    $('year-jump-status').textContent = band ? `已选择${band.name}：${band.span}，从「${item.title}」附近开始读。`
      : `已定位到${formatYear(year)}${item.sort === year ? '' : '附近'}：${item.title}（${item.year}）。长时段按代表年代定位。`;
  }
  function chooseTarget(target) {
    $('year-jump').removeAttribute('aria-invalid');
    focusYear = target.year; band = target.band; clearEventFilters();
    filter(); locate(focusYear);
  }
  $('year-jump-form').addEventListener('submit', event => {
    event.preventDefault();
    const target = parseTarget($('year-jump').value, bands);
    if (!target || !inBounds(target.year)) {
      $('year-jump-status').textContent = `请输入${formatYear(minYear)}至${formatYear(maxYear)}之间的年份或朝代，例如「公元前 221 年」「唐朝」。没有公元 0 年。`;
      $('year-jump').setAttribute('aria-invalid', 'true'); return;
    }
    chooseTarget(target);
  });
  slider.addEventListener('input', () => { focusYear = calendar(Number(slider.value)); band = null; filter(); });
  slider.addEventListener('change', () => locate(focusYear, false));
  zoomButtons.forEach(button => button.addEventListener('click', () => {
    focusYear = readingYear; band = null; radius = button.dataset.zoom; filter(); locate(focusYear);
  }));
  root.addEventListener('click', event => {
    const button = event.target.closest('[data-band]');
    const selected = button && bands.find(item => item.id === button.dataset.band);
    if (selected) openMap(selected);
  });
  $('reset-time').addEventListener('click', () => { band = null; radius = 'all'; filter(); });
  search.addEventListener('input', showFilteredResults);
  region.addEventListener('change', () => {
    if (region.value && mode === 'china') mode = 'world';
    showFilteredResults();
  });
  mediaOnly.addEventListener('change', showFilteredResults);
  $('reset-filters').addEventListener('click', () => {
    resetFilters(); openTools();
    search.focus();
  });
  buttons.forEach(button => button.addEventListener('click', () => {
    mode = button.dataset.mode;
    if (mode === 'china') region.value = '';
    showFilteredResults();
  }));
  viewButtons.forEach(button => button.addEventListener('click', () => {
    const atDefaultYear = !band && radius === 'all' && focusYear === viewStart(mode);
    mode = button.dataset.axisView === 'dynasties' ? 'dynasties' : lastEventMode;
    if (atDefaultYear) focusYear = viewStart(mode);
    filter();
  }));
  overlay.addEventListener('change', () => filter());
  overlayTrack.addEventListener('change', () => filter());
  if (standalone) {
    const syncLocalTools = () => { localTools.open = !narrow.matches || location.hash === '#timeline-tools'; };
    syncLocalTools();
    narrow.addEventListener('change', syncLocalTools);
  }
  window.addEventListener('scroll', queuePosition, {passive: true});
  window.addEventListener('resize', queuePosition);
  window.addEventListener('popstate', () => { readURL(); filter(false); });
  new ResizeObserver(() => { measureRibbon(); queuePosition(); }).observe(ribbon);
  readURL(); filter(false); measureRibbon();
  bindAnchors(root, target => {
    if (target === sidebar) { openTools(); return; }
    closeCompactTools();
    if (axis.contains(target)) {
      mode = 'dynasties';
      const entry = axisEntries.find(item => item.node === target);
      if (entry?.kind === 'event') {
        overlay.checked = true;
        if (overlayTrack.value !== 'all' && overlayTrack.value !== entry.event.track) overlayTrack.value = 'all';
      }
      filter(false);
      if (target.hidden) { radius = 'all'; band = null; filter(false); }
      saveURL();
      requestAnimationFrame(settleAnchor);
      return;
    }
    if (target === causes) {
      if (mode === 'dynasties') { mode = lastEventMode; filter(false); }
      causes.open = true;
    }
    // 优先保留年代窗口和筛选，只有遮住书签目标时才放宽条件。
    const inPairView = pairView.contains(target);
    if ((inPairView && mode !== 'pair') || (flow.contains(target) && ['dynasties', 'pair'].includes(mode))) {
      mode = inPairView ? 'pair' : 'all';
      filter(false);
    }
    if (target.closest('[hidden]')) {
      mode = inPairView ? 'pair' : 'all';
      clearEventFilters();
      filter(false);
    }
    if (target.closest('[hidden]')) {
      radius = 'all'; band = null;
      filter(false);
    }
    saveURL();
    requestAnimationFrame(settleAnchor);
  });
  // 统一侧栏在初始化时会重排页面；完成后再对齐一次已有书签。
  window.addEventListener('load', () => requestAnimationFrame(settleAnchor), {once: true});
  const params = new URLSearchParams(location.search);
  if (!location.hash && (params.has('year') || params.has('dynasty'))) locate(focusYear, false);
})();
