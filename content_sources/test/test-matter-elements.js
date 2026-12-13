'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const data = require('../matter-elements-data.js');

function checkText(value) {
  assert.ok(typeof value === 'string' && value.trim() && !/[<>"\n]/.test(value), String(value));
}

// 小表只摘取教学所需字段；序数、符号、中文名称、周期、族与资料库保持一致。
const root = path.join(__dirname, '../../data/baseline');
const table = require(path.join(root, 'manifest.json')).tables.find(t => t.name === 'science_element');
const columns = table.columns.map(([name]) => name);
const fields = ['number', 'symbol', 'chinese_name', 'period', 'group', 'category_zh', 'phase_zh'];
const reference = new Map();
for (const file of table.files) {
  const rows = zlib.gunzipSync(fs.readFileSync(path.join(root, file.path))).toString('utf8').trim().split('\n');
  for (const line of rows) {
    const r = JSON.parse(line);
    if (r[columns.indexOf('valid')]) reference.set(r[columns.indexOf('number')], fields.map(f => r[columns.indexOf(f)]));
  }
}
const numbers = new Set();
for (const r of data.elements) {
  assert.deepEqual(r, reference.get(r[0]));
  assert.ok(!numbers.has(r[0]));
  numbers.add(r[0]);
  [r[1], r[2], r[5], r[6]].forEach(checkText);
}
const miniature = Array.from({length:18}, (_,i) => i+1);
assert.deepEqual(data.targets.slice().sort((a,b)=>a-b), miniature);
assert.ok(data.targets.every(n => numbers.has(n)));
assert.ok(data.matches.length >= 8);
assert.equal(new Set(data.matches.map(row=>row.target)).size, data.matches.length);
for (const row of [...data.matches, ...data.cases]) {
  assert.ok(row.choices.every(n => numbers.has(n)));
  assert.ok(row.choices.includes(row.target));
  assert.equal(new Set(row.choices).size, row.choices.length);
  assert.ok(row.choices.length >= 3);
  checkText(row.explain);
}
assert.ok(data.cases.length >= 4);
data.cases.forEach(row => {
  assert.equal(row.clues.length,2);
  row.clues.forEach(checkText);
});
assert.deepEqual(Object.keys(data.molecules), ['water','carbon','oxygen']);
for (const key of Object.keys(data.molecules)) {
  const sample = data.molecules[key];
  [sample.label,sample.formula,sample.prompt,sample.what].forEach(checkText);
  assert.deepEqual(sample.atoms, {water:['H','O','H'],carbon:['O','C','O'],oxygen:['O','O']}[key]);
}
for (const lesson of ['mu5-1','mu5-2','mu5-3','mu5-4']) {
  const entry = data.lessons[lesson];
  [entry.title,entry.prompt,entry.model,entry.swap].forEach(checkText);
  const source = data.sources[entry.source];
  checkText(source.title);
  checkText(source.url);
  assert.equal(new URL(source.url).protocol,'https:');
}
console.log('✅ 物质实验室 · 元素四课、分子组成、定位目标与资料库数据一致');
