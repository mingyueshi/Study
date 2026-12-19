'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {WORD_UNITS} = require('../words-data.js');
const data = JSON.parse(fs.readFileSync(path.join(__dirname, '../scene-english/counterparts.json'), 'utf8'));
function check(condition, message) {
  if (!condition) { console.error(message); process.exitCode = 1; }
}
const han = s => typeof s === 'string' && /[\u4e00-\u9fff]/u.test(s) && !/[<>"\r\n]/.test(s) && s.trim() === s;
// 数字键帽（1️⃣）由数字、变体选择符和 20E3 组成，不属于象形文字，单独放行。
const picture = s => typeof s === 'string' && s.length <= 10 && /(\p{Extended_Pictographic}|[\d*#]\uFE0F?\u20E3)/u.test(s);
const ids = new Set();
let total = 0;
check(data.schema_version === 1 && Array.isArray(data.groups) && data.groups.length, '对应组结构');
for (const group of data.groups) {
  check(typeof group.id === 'string' && /^[a-z]+(?:-[a-z]+)*$/.test(group.id) && !ids.has(group.id), '对应组 ID ' + group.id);
  ids.add(group.id);
  check(han(group.zh) && han(group.note) && han(group.from) && han(group.to), group.id + ' 名称与说明');
  check(picture(group.emoji), group.id + ' 图示');
  check(Array.isArray(group.pairs) && group.pairs.length >= 2, group.id + ' 对应数量');
  for (const pair of group.pairs) {
    total++;
    for (const side of [pair.from, pair.to]) {
      check(/^[a-z]+(?:-[a-z]+)*$/.test(side.en), group.id + ' 拼写 ' + side.en);
      check(/^\/[^/<>\s]+\/$/.test(side.ipa) && !han(side.ipa), group.id + ' 音标 ' + side.en);
      check(/^[a-z]+\. /.test(side.zh) && han(side.zh), group.id + ' 释义 ' + side.en);
      if ('emoji' in side) check(picture(side.emoji), group.id + ' 图示 ' + side.en);
    }
    if ('note' in pair) check(han(pair.note), group.id + ' 对应说明 ' + pair.from.en);
  }
}

// 场景里的动物、肉和小学数字都在对应里，词卡上才看得到对应行。
const covered = new Set(data.groups.flatMap(g => g.pairs.flatMap(p => [p.from.en, p.to.en])));
for (const en of ['pig', 'cow', 'sheep', 'chicken', 'duck', 'fish', 'beef']) check(covered.has(en), '场景里的动物没有对应 ' + en);
const numbers = WORD_UNITS.find(u => u.id === 'u-numbers').words.map(w => w.en);
const ordinals = data.groups.find(g => g.id === 'number-ordinal');
check(ordinals, '缺少数字和顺序');
const sources = new Set(ordinals.pairs.map(p => p.from.en));
for (const en of numbers) check(sources.has(en), '场景里的数字没有序数 ' + en);

// 基数按 1～20、整十、100 排列；缩写 11～13 用 th，其余按个位 1、2、3 取 st、nd、rd。
const cardinals = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
  'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty',
  'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety', 'hundred'];
const values = [...Array(20).keys()].map(n => n + 1).concat([30, 40, 50, 60, 70, 80, 90, 100]);
check(ordinals.pairs.length === cardinals.length, '序数数量');
ordinals.pairs.forEach((pair, index) => {
  const value = values[index];
  const suffix = value % 100 >= 11 && value % 100 <= 13 ? 'th' : ({1: 'st', 2: 'nd', 3: 'rd'}[value % 10] || 'th');
  check(pair.from.en === cardinals[index], '序数顺序：第 ' + (index + 1) + ' 组是 ' + pair.from.en);
  check(pair.to.tag === value + suffix, '序数缩写 ' + pair.from.en + ' → ' + pair.to.tag);
});
console.log(data.groups.length + ' 组，' + total + ' 条对应');
