'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {WORD_UNITS} = require('../words-data.js');
const root = path.join(__dirname, '../scene-english');
const units = process.argv.length > 2 ? WORD_UNITS.filter(u => process.argv.includes(u.id)) : WORD_UNITS;
const heads = new Set(WORD_UNITS.flatMap(u => u.words.map(w => w.en.toLowerCase())));
heads.add('year');
heads.add('tomorrow');
const phrases = new Map();
function check(condition, message) {
  if (!condition) { console.error(message); process.exitCode = 1; }
}
const han = s => typeof s === 'string' && /[\u4e00-\u9fff]/u.test(s) && !/[<>"\r\n]/.test(s) && s.trim() === s;
function pairs(en, items, code) {
  const key = code + ' ' + en;
  check(Array.isArray(items) && items.length === 2, key + ' 需要两条搭配');
  const head = new RegExp("\\b" + en + "(?:s|es)?\\b", 'i');
  for (const pair of items || []) {
    check(Array.isArray(pair) && pair.length === 2, key + ' 搭配结构');
    const [text, zh] = pair;
    check(typeof text === 'string' && /^[a-zA-Z0-9 .,!?'"’-]+$/.test(text) && text.trim() === text && han(zh), key + ' 双语格式 ' + pair);
    check(head.test(text) && text.split(/\s+/).length > en.split(/\s+/).length, key + ' 缺目标词或扩展 ' + text);
    const normalized = text.toLowerCase().replace(/[^a-z0-9]/g, '');
    check(!phrases.has(normalized), key + ' 重复 ' + text + ' ' + phrases.get(normalized));
    phrases.set(normalized, key);
  }
}
// 高中以上每个场景 6 词；居家生活和校园学习的场景补充常见词，初中和高中以上最多 18 词。
const expanded = new Set(['u-home', 'u-bathroom', 'u-clothes', 'u-housework',
  'u-classroom', 'u-schoolbag', 'u-school', 'u-subjects']);
const limit = (id, level) => level !== 'senior' && expanded.has(id) ? 18 : 6;
check(units.length, '没有可检查的场景');
for (const {id, words} of units) {
  const file = path.join(root, id + '.json');
  if (!fs.existsSync(file)) { check(false, id + ' 缺少文件'); continue; }
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  check(Object.keys(data).sort().join() === 'college,junior,primary,senior', id + ' 分级结构');
  check(Object.keys(data.primary).length === words.length, id + ' 原词数');
  for (const w of words) pairs(w.en, data.primary[w.en], id);
  if (expanded.has(id)) check((Array.isArray(data.junior) ? data.junior.length : 0) > 6 && (Array.isArray(data.college) ? data.college.length : 0) > 6, id + ' 缺少补充的常见词');
  for (const level of ['junior', 'senior', 'college']) {
    const rows = Array.isArray(data[level]) ? data[level] : [];
    check(rows.length >= 6 && rows.length <= limit(id, level), id + ' ' + level + ' 需要 6 到 ' + limit(id, level) + ' 词');
    for (const [en, ipa, zh, emoji, ...items] of rows) {
      check(/^[a-z]+(?:-[a-z]+)*$/.test(en) && !heads.has(en), id + ' 新词拼写或重复 ' + en);
      heads.add(en);
      check(typeof emoji === 'string' && /\p{Extended_Pictographic}/u.test(emoji) && emoji.length <= 10, id + ' 图示 ' + en);
      check(/^\/[^\/<>\s]+\/$/.test(ipa) && !han(ipa) && han(zh) && /^[a-z]+\. /.test(zh), id + ' 音标或词性 ' + en);
      pairs(en, items, id);
    }
  }
}
console.log(units.length + ' 个场景，' + phrases.size + ' 条不同搭配');
const targets = require('../scene-english/targets.json');
const ids = new Set();
for (const unit of WORD_UNITS) {
  for (const {en} of unit.words) {
    const pair = targets[en] || [];
    check(pair.length === 2, en + ' 固定目标及中文版本');
    for (const id of pair) {
      check(/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(id) && !ids.has(id), en + ' 无效或重复标识 ' + id);
      ids.add(id);
    }
  }
}
check(Object.keys(targets).length === WORD_UNITS.flatMap(u => u.words).length, '词卡标识清单有冗余');
