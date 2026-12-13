'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const books = require('../content_sources/sci-field-data.js');
const {html, drip, weather, week, cups, allowed, save, restore} = require('../content_sources/sci-field.js');

test('只接管三篇观察课，七日切换与输入控件均有标签', () => {
  assert.equal(html('su7-2'), '');
  for (const [id, book] of Object.entries(books)) {
    const view = html(id);
    assert.match(view, /data-mode="mine"/);
    assert.match(view, /data-mode="demo"/);
    assert.equal(view.match(/data-day=/g).length, book.labels.length);
    for (const [name, spec] of Object.entries(book.inputs)) {
      assert.ok(view.includes('<label>' + spec.label));
      assert.ok(view.includes('data-name="' + name + '"'));
    }
  }
});

test('滴水每次一分钟，空白不参与平均，零参与，按未舍入的平均值估算', () => {
  const measure = values => drip(values.map(volume => ({volume})), 0);
  assert.match(measure([null, null, null]).result, /先填/);
  assert.match(measure([null, 5, null]).result, /1 次平均每分钟接到 5 毫升.*300 毫升/);
  assert.match(measure([0, 5, null]).result, /2 次平均每分钟接到 2.5 毫升.*150 毫升/);
  assert.match(measure([1, 1, 2]).result, /1.33 毫升.*80 毫升/);
  for (const example of [[0, 0, 0], [0.1, 0, 999], [null, null, null]]) {
    assert.doesNotMatch(measure(example).svg, /NaN|Infinity|undefined/);
  }
});

test('天气按实测字段分别绘图，零降水有标记，缺测不连线，风从北往南吹', () => {
  const rows = books['su7-4'].demo;
  const {svg, result} = weather(rows, 0);
  assert.equal(svg.match(/<circle /g).length, 6);
  assert.match(svg, /<path d="M28 [^"]+L140 [^"]+M252 [^"]+"/);
  assert.match(svg, /周一，气温18℃，风向东，降水0毫米/);
  assert.match(svg, /周四，气温未测，风向未测，降水未测/);
  assert.match(svg, /translate\(140 284\) rotate\(0\)/);
  assert.match(result, /6 天共测到 17.5 毫米降水，其中 3 天没有降水/);
  const empty = rows.map(() => ({temperature: null, rain: null, wind: null}));
  assert.doesNotMatch(weather(empty, 0).svg, /<circle|<path|NaN|Infinity|undefined|降水0毫米/);
  empty[5].temperature = -4.5;
  empty[6].rain = 0;
  assert.match(weather(empty, 6).result, /读数 -4.5℃.*1 天共测到 0 毫米降水/);
});

test('两周纸杯按有记录的天数独立计算，少上一天和参加人数变化都会提醒', () => {
  const rows = books['su7-5'].demo.map(row => ({...row}));
  assert.equal(week(rows, 'A').total, 30);
  assert.equal(week(rows, 'B').total, 24);
  assert.match(cups(rows, 1, 'total').result, /记录天数不同/);
  assert.match(cups(rows, 1, 'daily').result, /平均每天用量相同/);
  rows[4].cupsB = 0;
  assert.equal(week(rows, 'B').mean, 4.8);
  assert.match(cups(rows, 4, 'daily').result, /少用约 1.2 个.*缺参加人数/);
  rows[4].peopleB = 20;
  assert.match(cups(rows, 4, 'daily').result, /人数有变化/);
  rows.forEach(row => { row.cupsA = null; });
  assert.equal(week(rows, 'A').mean, null);
  assert.match(cups(rows, 4, 'daily').result, /至少一天/);
});

test('记录按读者和课程分离，坏数据、异常数值与不可用存储有降级', t => {
  const storage = new Map();
  global.window = {localStorage: {getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value)}};
  t.after(() => { delete global.window; });
  const book = books['su7-4'];
  const a = 'sci_field_v1:a:su7-4', b = 'sci_field_v1:b:su7-4';
  assert.equal(allowed(book.inputs.temperature, -12.5), true);
  for (const bad of [undefined, '', NaN, Infinity, -1, 2.35, 2001]) assert.equal(allowed(book.inputs.rain, bad), false);
  assert.equal(allowed(books['su7-5'].inputs.cupsA, 3.5), false);
  assert.equal(save(a, book.demo), true);
  assert.deepEqual(restore(book, a).rows, book.demo);
  assert.ok(restore(book, b).rows.every(row => Object.values(row).every(v => v === null)));
  for (const bad of ['[', '{}', '[]', JSON.stringify(book.demo).replace('东南', '<script>')]) {
    storage.set(a, bad);
    assert.equal(restore(book, a).existing, false);
    assert.equal(restore(book, a).saved, false);
  }
  Object.defineProperty(global.window, 'localStorage', {get() { throw Error('blocked'); }});
  assert.equal(save(a, book.demo), false);
  assert.deepEqual(restore(book, a), {rows: book.demo, existing: true, saved: false});
  assert.equal(restore(book, b).existing, false);
  assert.equal(restore(book, b).saved, false);
});
