/* 地球家园 · 三份可比较的观察手册。图、文字和输入值共用同一组记录。 */
'use strict';
(() => {
  const books = typeof SCI_FIELD !== 'undefined' ? SCI_FIELD :
    typeof module !== 'undefined' ? require('./sci-field-data.js') : {};
  const weekdays = ['一', '二', '三', '四', '五', '六', '日'];
  const range = size => Array.from({length: size}, (_, i) => i);
  const fmt = n => n === null ? '—' : Number(n.toFixed(2));
  const measured = value => value !== null;
  const sum = values => values.reduce((total, value) => total + value, 0);
  const clone = rows => rows.map(row => ({...row}));
  const blank = book => book.labels.map(() => Object.fromEntries(Object.keys(book.inputs).map(key => [key, null])));
  const ink = '#23435a', blue = '#156c9a', green = '#0a7464', copper = '#ad4b20';
  const text = (x, y, label, fill = ink, size = 16, anchor = 'middle') =>
    `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${fill}" font-weight="650">${label}</text>`;
  const rect = (x, y, w, h, fill, r = 0) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
  const paper = (height, description, drawing) =>
    `<svg data-reading-preserve viewBox="0 0 392 ${height}" role="img" aria-label="${description}" xmlns="http://www.w3.org/2000/svg">${drawing}</svg>`;
  const cols = (rows, selected, end) => rows.map((_, i) =>
    (i === selected ? rect(i * 56 + 2, 3, 52, end - 3, '#deeff6', 12) : '') +
    text(i * 56 + 28, 26, '周' + weekdays[i], i === selected ? blue : ink)).join('');

  function drip(rows, selected) {
    const values = rows.map(row => row.volume).filter(measured);
    const total = sum(values.map(v => Math.round(v * 10))) / 10;
    const cap = Math.max(10, Math.ceil(Math.max(...values) / 10) * 10);
    const summary = rows.map(({volume}, i) => `第 ${i + 1} 次${volume === null ? '未测' : volume + ' 毫升'}`).join('，');
    const drawing = rows.map(({volume}, i) => {
      const h = 100 * (volume || 0) / cap;
      const water = h ? rect(-35, 178 - h, 70, h, '#7ad4ee') + rect(-35, 178 - h, 70, 1.5, blue) : '';
      const marks = range(10).map(j => rect(-35, 77 + j * 10, j % 5 ? 9 : 15, 1.6, '#477e94')).join('');
      return `<g transform="translate(${66 + i * 130} 0)">
        ${i === selected ? rect(-61, 3, 122, 243, '#e0f2f8', 16) : ''}
        ${text(0, 28, '第 ' + (i + 1) + ' 次')}
        ${volume ? '<path d="M0 37Q-15 56 0 57Q15 56 0 37" fill="#289ccc"/><path d="M-3 51l1 2" stroke="white" stroke-width="2" stroke-linecap="round"/>' : ''}
        <ellipse cy="184" rx="47" ry="5" fill="#cddfe8"/>
        ${rect(-35, 66, 70, 112, '#fff')}${water}${marks}
        <path d="M-43 65H-36V172Q-36 180 -28 180H28Q36 180 36 172V65H43" fill="none" stroke="#477e94" stroke-width="3" stroke-linecap="round"/>
        ${text(31, 84, cap, ink, 13, 'end')}${text(31, 134, cap / 2, ink, 13, 'end')}
        ${text(0, 211, volume === null ? '未测' : volume + ' 毫升', blue, 18)}
        ${text(0, 235, volume === null ? '—' : '约 ' + fmt(volume * 60) + ' 毫升/时', ink, 14)}
      </g>`;
    }).join('');
    const mean = total / values.length;
    const result = values.length ?
      `${values.length} 次平均每分钟接到 ${fmt(mean)} 毫升。滴速不变，按平均水量乘 60，1 小时约接 ${fmt(mean * 60)} 毫升。` +
      (values.length > 1 ? `最多和最少的两次相差 ${fmt(Math.max(...values) - Math.min(...values))} 毫升。` : '再量一次，比比两次的差别。') :
      '先填一次测量值，看看照这个速度，1 小时能接多少水。';
    return {svg: paper(250, '每次接水 1 分钟。' + summary, drawing), result};
  }

  function weather(rows, selected) {
    const temps = rows.map(r => r.temperature).filter(measured);
    const rain = rows.map(r => r.rain).filter(measured);
    const low = Math.min(...temps), high = Math.max(...temps);
    const peak = Math.max(1, ...rain);
    const y = t => high === low ? 111 : 136 - 50 * (t - low) / (high - low);
    const points = rows.map(({temperature: t}, i) =>
      t === null ? '' : (i && measured(rows[i - 1].temperature) ? 'L' : 'M') + (28 + i * 56) + ' ' + y(t)).join('');
    const description = rows.map(({temperature, wind, rain}, i) => `周${weekdays[i]}，气温${temperature === null ? '未测' : temperature + '℃'}，风向${wind || '未测'}，降水${rain === null ? '未测' : rain + '毫米'}`).join('。');
    const drawing = cols(rows, selected, 325) +
      text(10, 54, '气温（℃）', copper, 16, 'start') +
      (points ? `<path d="${points}" fill="none" stroke="#dc7443" stroke-width="3" stroke-linejoin="round"/>` : '') +
      text(10, 165, '降水（毫米）', blue, 16, 'start') +
      text(10, 264, '风向 · 箭头指向风吹去的方向', green, 16, 'start') +
      rows.map(({temperature: t, wind, rain: r}, i) => {
        const x = i * 56 + 28, h = r === null ? 0 : 43 * r / peak;
        const arrow = wind && wind !== '静风' ?
          `<path d="M0 -10V10M-6 4L0 10L6 4" fill="none" stroke="${green}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" transform="translate(${x} 284) rotate(${books['su7-4'].inputs.wind.options.indexOf(wind) * 45})"/>` : '';
        const temp = t === null ? text(x, 110, '—') :
          text(x, y(t) - 11, t, copper) + `<circle cx="${x}" cy="${y(t)}" r="5" fill="#fff" stroke="${copper}" stroke-width="3"/>`;
        const bar = r === null ? text(x, 211, '—') :
          text(x, 230 - h, r, blue, String(r).length > 5 ? 13 : 16) +
          (r === 0 ? rect(x - 11, 238, 22, 2, blue) : rect(x - 11, 239 - h, 22, h, '#349dd3', 3));
        return temp + bar + arrow + text(x, 318, wind || '—', green);
      }).join('');
    const result = [
      temps.length ? `测温 ${temps.length} 天，${temps.length === 1 ? '读数 ' + high + '℃' : '最高 ' + high + '℃，最低 ' + low + '℃'}。` : '',
      rain.length ? `${rain.length} 天共测到 ${fmt(sum(rain))} 毫米降水，其中 ${rain.filter(r => r === 0).length} 天没有降水。` : '',
      '图中「—」表示未测，测过才可以记 0。',
    ].join('');
    return {svg: paper(328, description, drawing), result};
  }

  function week(rows, suffix) {
    const days = rows.filter(row => measured(row['cups' + suffix]));
    const total = sum(days.map(row => row['cups' + suffix]));
    return {n: days.length, total, mean: days.length ? total / days.length : null,
      people: days.map(row => row['people' + suffix])};
  }

  function cups(rows, selected, metric) {
    const a = week(rows, 'A'), b = week(rows, 'B');
    const daily = metric === 'daily';
    const value = w => w.n ? (daily ? w.mean : w.total) : null;
    const max = Math.max(1, value(a), value(b));
    const amount = w => w.n ? fmt(value(w)) + (daily ? ' 个/天' : ' 个') : '未测';
    const description = [a, b].map((w, i) => `第${i + 1}周，${w.n} 天，${amount(w)}`).join('。');
    const drawing = cols(rows, selected, 193) +
      [['A', '第一周', blue], ['B', '第二周', green]].map(([suffix, label, color], j) => {
        const w = j ? b : a, top = 52 + 79 * j;
        const counts = rows.map((row, i) => {
          const people = row['people' + suffix], x = i * 56 + 28;
          return text(x, top + 25, fmt(row['cups' + suffix]), color, 19) +
            text(x, top + 48, people === null ? '—' : people + '人', ink, 14);
        }).join('');
        return text(10, top, label + ' · 纸杯（个）与参加人数', color, 16, 'start') + counts +
          text(10, 217 + 61 * j, label + (w.n ? '  ' + w.total + ' 个 · ' + w.n + ' 天' : ''), color, 16, 'start') +
          text(382, 217 + 61 * j, amount(w), color, 17, 'end') +
          rect(10, 227 + 61 * j, 372, 16, '#e2ebee', 8) +
          (value(w) ? rect(10, 227 + 61 * j, 372 * value(w) / max, 16, color, 8) : '');
      }).join('');
    let result = '两周各填至少一天的纸杯数，就能比较。记下当天人数，看看两周的条件是否相近。';
    if (a.n && b.n) {
      const change = a.total * b.n - b.total * a.n;
      const people = a.people.concat(b.people);
      const caution = people.includes(null) ? '还缺参加人数，先补齐再判断。' :
        new Set(people).size > 1 ? '参加人数有变化，不能只凭纸杯数判断办法有没有用。' : '记录日的参加人数相同。';
      result = daily ? `每周总数除以各自记录的天数。${change === 0 ? '两周平均每天用量相同。' :
        '第二周平均每天' + (change > 0 ? '少' : '多') + '用约 ' + fmt(Math.abs(change) / (a.n * b.n)) + ' 个。'}${caution}` :
        `第一周记了 ${a.n} 天，第二周记了 ${b.n} 天。${a.n === b.n ? '' : '记录天数不同，直接比总数不公平。'}点「比日均」再看。`;
    }
    return {svg: paper(316, description, drawing), result};
  }

  // 每个知识点保存一份记录。浏览器限制存储时，换课再返回也能找到本页暂存的内容。
  const drafts = new Map();
  function allowed(spec, value) {
    if (value === null) return true;
    if (spec.options) return spec.options.includes(value);
    return Number.isFinite(value) && value >= spec.min && value <= spec.max &&
      Number.isInteger(value * (spec.step === 1 ? 1 : 10));
  }
  function restore(book, key) {
    if (drafts.has(key)) return {rows: drafts.get(key), saved: false, existing: true};
    try {
      if (!key) return {rows: blank(book), saved: false, existing: false};
      const raw = window.localStorage.getItem(key);
      if (raw === null) return {rows: blank(book), saved: true, existing: false};
      const rows = JSON.parse(raw);
      if (Array.isArray(rows) && rows.length === book.labels.length && rows.every(row =>
        row && Object.entries(book.inputs).every(([name, spec]) => allowed(spec, row[name])))) {
        return {rows, saved: true, existing: true};
      }
    } catch { /* 损坏的记录不会注入图表，当前页面仍可继续观察。 */ }
    return {rows: blank(book), saved: false, existing: false};
  }
  function save(key, rows) {
    try {
      if (!key) return false;
      window.localStorage.setItem(key, JSON.stringify(rows));
      drafts.delete(key);
      return true;
    } catch {
      drafts.set(key, rows);
      return false;
    }
  }

  function control(name, spec) {
    const input = spec.options ?
      `<select data-name="${name}"><option value="">未测</option>${spec.options.map(w => `<option>${w}</option>`).join('')}</select>` :
      `<input type="number" inputmode="${spec.min < 0 ? 'text' : spec.step === 1 ? 'numeric' : 'decimal'}" min="${spec.min}" max="${spec.max}" step="${spec.step}" data-name="${name}" placeholder="未测">`;
    return `<label>${spec.label}${input}</label>`;
  }
  const renderers = {'su7-3': drip, 'su7-4': weather, 'su7-5': cups};
  const button = (action, value, title) => `<button type="button" data-${action}="${value}">${title}</button>`;
  function html(id) {
    if (!Object.hasOwn(books, id)) return '';
    const book = books[id];
    const choose = book.labels.map((label, i) => button('day', i, label)).join('');
    const fields = Object.entries(book.inputs).map(([name, spec]) => control(name, spec)).join('');
    const compare = id === 'su7-5' ?
      `<div class="sfield-switch">${button('metric', 'total', '看总数')}${button('metric', 'daily', '比日均')}</div>` : '';
    return `<section class="sfield" data-field="${id}" aria-label="${book.title}">
      <div class="sfield-head"><strong>${book.title}</strong>
        <div class="sfield-switch">${button('mode', 'demo', '玩示例')}${button('mode', 'mine', '我的记录')}</div>
      </div>
      <div class="sfield-task">${book.task}</div>
      <div class="sfield-desk">
        <div><div data-field-chart></div>${compare}</div>
        <div class="sfield-notes">
          <strong data-field-label></strong>
          <div class="sfield-days">${choose}</div>
          <div class="sfield-inputs">${fields}</div>
          <div data-field-status role="status"></div>
        </div>
      </div>
      <div data-field-result aria-live="polite"></div>
      <div class="sfield-question"><strong>一起想想</strong>　${book.prompt}</div>
    </section>`;
  }

  function bind(root) {
    if (root.dataset.fieldBound) return;
    root.dataset.fieldBound = '1';
    const id = root.dataset.field, book = books[id];
    const reader = root.closest('.study-page')?.dataset.reader;
    const key = reader ? `sci_field_v1:${reader}:${id}` : null;
    const personal = restore(book, key);
    const practice = clone(book.demo);
    const get = selector => root.querySelector(selector);
    const inputs = Array.from(root.querySelectorAll('[data-name]'));
    const status = get('[data-field-status]');
    const label = get('[data-field-label]');
    const chart = get('[data-field-chart]');
    const result = get('[data-field-result]');
    let mode = personal.existing ? 'mine' : 'demo', day = 0, metric = 'daily';
    const current = () => mode === 'mine' ? personal.rows : practice;
    function draw() {
      const {svg, result: summary} = renderers[id](current(), day, metric);
      chart.innerHTML = svg;
      result.textContent = summary;
      status.dataset.warning = String(mode === 'mine' && !personal.saved);
      status.textContent = mode === 'demo' ? '示例数据，可改动试一试。切到「我的记录」再填实测值。' :
        !personal.saved ? '本浏览器无法保存记录。请把读数记在纸上，刷新前先核对。' :
        personal.existing ? '已保存在此浏览器的当前读者下。未测留空。' : '未测留空。填写后自动保存在此浏览器的当前读者下。';
    }
    function select() {
      label.textContent = (mode === 'demo' ? '示例 · ' : '我的记录 · ') + book.labels[day];
      for (const btn of root.querySelectorAll('button')) {
        const on = btn.dataset.mode === mode || btn.dataset.metric === metric || btn.dataset.day === String(day);
        btn.setAttribute('aria-pressed', String(on));
      }
      for (const input of inputs) input.value = current()[day][input.dataset.name] ?? '';
      draw();
    }
    root.addEventListener('click', event => {
      const btn = event.target.closest('button');
      if (!btn || !root.contains(btn)) return;
      const error = inputs.find(input => !input.validity.valid);
      if (error) return error.reportValidity();
      if (btn.dataset.mode) mode = btn.dataset.mode;
      if (btn.dataset.metric) metric = btn.dataset.metric;
      if (btn.dataset.day !== undefined) day = Number(btn.dataset.day);
      select();
    });
    root.addEventListener('input', event => {
      const input = event.target;
      const name = input.dataset.name;
      if (!name) return;
      const spec = book.inputs[name];
      const value = input.value === '' ? null : spec.options ? input.value : input.valueAsNumber;
      if (input.validity.valid && allowed(spec, value)) {
        current()[day][name] = value;
        if (mode === 'mine') {
          personal.saved = save(key, personal.rows);
          personal.existing = true;
        }
        draw();
      }
      const invalid = inputs.find(field => !field.validity.valid);
      if (invalid) {
        const rule = book.inputs[invalid.dataset.name];
        status.dataset.warning = 'true';
        status.textContent = `${rule.label}请填 ${rule.min} 到 ${rule.max} 的${rule.step === 1 ? '整数' : '数，最多一位小数'}。这项尚未记录。`;
      }
    });
    select();
  }
  function mount(cards) {
    cards.querySelectorAll('.sfield[data-field]').forEach(bind);
  }
  if (typeof window !== 'undefined') window.SciField = {html, mount};
  if (typeof module !== 'undefined') module.exports = {html, drip, weather, week, cups, restore, save, allowed};
})();
