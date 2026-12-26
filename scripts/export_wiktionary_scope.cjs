/* 重新生成 Wiktionary 第一批的词头清单，供 scripts/build_wiktionary_snapshot.py 取数。
   范围与 2026-12-25 的体积实测一致：content_sources/scene-english/u-*.json 的全部 primary 键，
   加 junior、senior、college 每行的第一个元素，加 english-data.js 导出的 ENGLISH_WORDS 的 en。
   去重后按不区分大小写排序（同拼写时原字符串次序），不依赖系统区域设置。
   用法：node scripts/export_wiktionary_scope.cjs <输出路径> */
'use strict';
const fs = require('fs');
const path = require('path');

const target = process.argv[2];
if (!target) {
  console.error('用法：node scripts/export_wiktionary_scope.cjs <输出路径>');
  process.exit(1);
}

const sceneDir = path.resolve(__dirname, '../content_sources/scene-english');
const DESCRIPTION = '现有场景词与教材词头：scene-english/u-*.json 的 primary 键和 junior、senior、college 首元素，加 english-data.js 的 ENGLISH_WORDS；去重，不据拼写推断义项。';

const errors = [];
const headwords = [];
const add = (word, origin) => {
  if (typeof word !== 'string' || !word.trim()) errors.push(`${origin} 的词头为空`);
  else headwords.push(word);
};

const units = fs.readdirSync(sceneDir).filter(name => /^u-.*\.json$/.test(name)).sort();
if (!units.length) errors.push('未找到 scene-english/u-*.json');
for (const name of units) {
  const unit = JSON.parse(fs.readFileSync(path.join(sceneDir, name), 'utf8'));
  if (!unit.primary || typeof unit.primary !== 'object' || Array.isArray(unit.primary)) {
    errors.push(`${name} 的 primary 不是对象`);
  } else {
    for (const word of Object.keys(unit.primary)) add(word, `${name} primary`);
  }
  for (const stage of ['junior', 'senior', 'college']) {
    if (!Array.isArray(unit[stage])) {
      errors.push(`${name} 的 ${stage} 不是数组`);
      continue;
    }
    unit[stage].forEach((row, index) => {
      if (!Array.isArray(row)) errors.push(`${name} 的 ${stage} 第 ${index + 1} 行不是数组`);
      else add(row[0], `${name} ${stage} 第 ${index + 1} 行`);
    });
  }
}
for (const word of require('../content_sources/english-data.js').ENGLISH_WORDS) add(word.en, 'english-data.js ENGLISH_WORDS');

// 先按小写比较，再按原字符串比较；两步都按码元顺序，结果不随系统区域设置变化。
const byCodeUnits = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const sorted = [...new Set(headwords)].sort((a, b) =>
  byCodeUnits(a.toLowerCase(), b.toLowerCase()) || byCodeUnits(a, b));

if (errors.length) {
  console.error(errors.slice(0, 20).join('\n'));
  process.exit(1);
}
fs.mkdirSync(path.dirname(path.resolve(target)), { recursive: true });
fs.writeFileSync(target, JSON.stringify({ description: DESCRIPTION, headwords: sorted }, null, 2) + '\n');
console.log(JSON.stringify({ target: path.basename(target), headwords: sorted.length, units: units.length }));
