/* 地点链接保留筛选。按实际可点击范围合并相邻地点，地图坐标仍来自原投影。 */
(() => {
  'use strict';
  const search = document.querySelector('#map-search');
  const chips = [...document.querySelectorAll('#map-provinces .chip')];
  const rows = [...document.querySelectorAll('.place-row')];
  const svg = document.querySelector('.china-map');
  const layer = document.querySelector('.map-markers');
  const choices = document.querySelector('.map-choices');
  const params = new URLSearchParams(location.search);
  let province = chips.find(chip => chip.dataset.province === params.get('province'))?.dataset.province || '';
  search.value = params.get('q') || '';

  function draw() {
    const {width, height} = svg.getBoundingClientRect();
    if (!width || !height) return;
    const groups = [];
    const places = rows.filter(row => !row.classList.contains('hidden'));
    // 选中的地点始终作为所在组的定位点。
    places.sort((a, b) => Number(b.hasAttribute('aria-current')) - Number(a.hasAttribute('aria-current')));
    for (const row of places) {
      const x = width * row.dataset.x / svg.viewBox.baseVal.width;
      const y = height * row.dataset.y / svg.viewBox.baseVal.height;
      const nearby = groups.find(group => Math.hypot(group.x - x, group.y - y) < 44);
      if (nearby) nearby.rows.push(row);
      else groups.push({x, y, rows: [row]});
    }
    layer.replaceChildren();
    for (const {x, y, rows: members} of groups) {
      const first = members[0];
      const many = members.length > 1;
      const selected = first.hasAttribute('aria-current');
      const pin = document.createElement(many ? 'button' : 'a');
      pin.className = selected ? 'map-marker on' : 'map-marker';
      pin.style.left = x + 'px';
      pin.style.top = y + 'px';
      pin.title = members.map(row => row.dataset.name).join('、');
      pin.setAttribute('aria-label', many ? '选择地点，' + pin.title : pin.title);
      if (many) {
        pin.type = 'button';
        pin.textContent = members.length;
        pin.setAttribute('aria-haspopup', 'dialog');
        pin.addEventListener('click', () => {
          choices.querySelector('nav').replaceChildren(...members.map(row => row.cloneNode(true)));
          choices.showModal();
        });
      } else {
        pin.href = first.href;
        pin.textContent = first.querySelector('.place-emoji').textContent;
      }
      if (!many || selected) {
        const label = document.createElement('span');
        label.className = 'marker-label';
        label.textContent = first.dataset.name;
        pin.append(label);
      }
      layer.append(pin);
    }
    // 优先保留选中地名，其他文字仅在不盖住按钮和地名时显示。
    const map = svg.getBoundingClientRect();
    const occupied = [...layer.children].map(pin => pin.getBoundingClientRect());
    for (const label of layer.querySelectorAll('.marker-label')) {
      const box = label.getBoundingClientRect();
      if (box.left < map.left || box.right > map.right || occupied.some(r =>
        box.right > r.left && box.left < r.right && box.bottom > r.top && box.top < r.bottom)) {
        label.hidden = true;
      } else occupied.push(box);
    }
  }

  function apply() {
    const query = search.value.trim();
    for (const chip of chips) {
      const active = chip.dataset.province === province;
      chip.classList.toggle('on', active);
      chip.setAttribute('aria-pressed', String(active));
    }
    const filters = new URLSearchParams();
    if (province) filters.set('province', province);
    if (query) filters.set('q', query);
    for (const row of rows) {
      const {name, city, province: region} = row.dataset;
      const match = (!province || region === province) && [name, city, region].some(text => text.includes(query));
      row.classList.toggle('hidden', !match);
      const url = new URL(row.href);
      url.search = filters;
      url.searchParams.set('place', row.dataset.place);
      row.href = url;
    }
    document.querySelector('#map-empty').hidden = rows.some(row => !row.classList.contains('hidden'));
    if (params.has('place')) filters.set('place', params.get('place'));
    const url = new URL(location.href);
    url.search = filters;
    if (url.href !== location.href) history.replaceState(history.state, '', url);
    draw();
  }
  for (const row of rows) row.dataset.place = new URL(row.href).searchParams.get('place');
  search.addEventListener('input', apply);
  for (const chip of chips) chip.addEventListener('click', () => {
    province = chip.dataset.province;
    apply();
  });
  apply();
  svg.querySelector('.map-dots').setAttribute('hidden', '');
  document.querySelectorAll('.map-search, #map-provinces, #map-hint').forEach(el => { el.hidden = false; });
  new ResizeObserver(draw).observe(svg);
  new MutationObserver(draw).observe(document.documentElement, {attributes: true, attributeFilter: ['data-reading-size']});
})();
