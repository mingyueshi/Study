/* ============================================================
   乐学堂 · 外研版教材同步英语数据测试
   运行：node test/test-english.js
   ============================================================ */
'use strict';
const { ENGLISH_UNITS, ENGLISH_BOOKS, ENGLISH_WORDS, ENGLISH_DIALOGUES, RELATION_ORDER } = require('../english-data.js');
const CURATED_WORD_LINKS = require('../english-word-links.json');

let fails = 0;
let checked = 0;
const ok = (condition, message) => {
  checked++;
  if (!condition) { fails++; console.error('  ❌ ' + message); }
};
const normalize = text => text.toLowerCase().replace(/[^a-z]/g, '');
const allWords = new Set(ENGLISH_UNITS.flatMap(unit => unit.words.map(word => word.en)));
const allKeys = new Set(ENGLISH_UNITS.flatMap(unit => unit.words.map(word => word.key)));

console.log('— 教材结构 —');
ok(ENGLISH_UNITS.length === 12, '四年级上下册应有 12 个单元，实际 ' + ENGLISH_UNITS.length);
ok(ENGLISH_BOOKS.length === 2 && ENGLISH_BOOKS[0] === '四年级上册' && ENGLISH_BOOKS[1] === '四年级下册', '册别顺序应为四年级上册、下册');
for (const book of ENGLISH_BOOKS) {
  ok(ENGLISH_UNITS.filter(unit => unit.book === book).length === 6, book + ' 应有 6 个单元');
}
const expectedTitles = [
  'I love sports', 'Helping at home', "What's the weather like?", 'Wonderful seasons', "Let's go!", 'Find your way',
  'People at work', 'How do you feel today?', "Everyone's got talent!", 'Plant life', 'School activities', 'Cool clothes',
];
ENGLISH_UNITS.forEach((unit, index) => {
  ok(unit.name.includes(expectedTitles[index]), '单元顺序或标题不符：' + unit.id + ' / ' + unit.name);
});

console.log('— 词卡完整性 —');
const unitIds = new Set();
const keys = new Set();
let total = 0;
for (const unit of ENGLISH_UNITS) {
  ok(unit.id && !unitIds.has(unit.id), '单元 id 唯一：' + unit.id);
  unitIds.add(unit.id);
  ok(unit.words.length >= 10, unit.id + ' 至少 10 条词汇，实际 ' + unit.words.length);
  ok(!unit.patterns, unit.id + ' 不应再包含句型数据');
  const localWords = new Set(unit.words.map(word => word.en));
  for (const word of unit.words) {
    total++;
    const tag = '[' + unit.id + '] ' + word.en;
    ok(word.key === unit.id + ':' + word.en, tag + ' key 应由单元和英文组成');
    ok(!keys.has(word.key), tag + ' key 重复');
    keys.add(word.key);
    ok(/^\/.+\/$/.test(word.ipa || ''), tag + ' 音标需用 / / 包裹');
    ok(word.zh && word.zh.length > 0, tag + ' 缺少中文释义');
    ok(typeof word.emoji === 'string', tag + ' emoji 应为字符串');
    ok(Array.isArray(word.parts) && word.parts.length >= 1 && word.parts.length <= 4, tag + ' 拆分段应为 1～4 段');
    ok(normalize(word.parts.map(part => part.t).join('')) === normalize(word.en), tag + ' 拆分后不能还原原词');
    for (const part of word.parts) ok(part.t && part.d, tag + ' 拆分段缺少文本或说明');
    ok(word.memo && word.memo.length >= 4, tag + ' 缺少记忆提示');
    ok(Array.isArray(word.links) && word.links.length >= 3, tag + ' 至少 3 条关联词');
    ok(word.links.filter(link => link.inBook).length >= 2, tag + ' 至少 2 条课内关联词');
    for (const link of word.links) {
      ok(link.en && link.en !== word.en, tag + ' 关联词不能是自己');
      ok(RELATION_ORDER.includes(link.type), tag + ' 关联类型未知：' + link.type);
      ok(link.zh && link.zh.length > 0, tag + ' 关联词缺少中文：' + link.en);
      ok(/^[A-Za-z][A-Za-z \-']*$/.test(link.en), tag + ' 关联词应为英文单词：' + link.en);
      if (link.inBook) {
        ok(allWords.has(link.en), tag + ' 课内关联词不在教材中：' + link.en);
        ok(allKeys.has(link.key), tag + ' 课内关联词缺少词卡定位：' + link.en);
      }
    }
  }
}
ok(total === 315, '总词数应为 315，实际 ' + total);
ok(ENGLISH_WORDS.length === total, '练习索引导出数应与词卡数一致');

const directions = ENGLISH_UNITS.find(unit => unit.id === '4a-u6').words;
const review = ['straight', 'left', 'right', 'supermarket', 'library', 'cinema', 'hospital', 'sports centre',
  'museum', 'woman', 'girl', 'tomorrow', 'walk', 'wish', 'aunt', 'careful'];
for (const en of review) {
  ok(directions.filter(word => word.en === en).length === 1, '四上第 6 单元复习词需有独立词卡：' + en);
}
ok(directions.length === 26 && directions.slice(21).every(word => word.tag === 'review'),
  '四上第 6 单元的 5 张复习词卡应排在原有 21 张词卡之后');
ok(directions.find(word => word.en === 'right')?.zh.includes('向右'), '问路时 right 表示向右');
ok(directions.find(word => word.en === 'sports centre')?.zh.includes('体育中心'), 'sports centre 表示体育中心');
const straight = directions.find(word => word.en === 'straight');
ok(straight?.ipa === '/streɪt/' && straight.memo.includes('ai 读 /eɪ/') && straight.memo.includes('gh 不发音'),
  'straight 的音标和发音提示应一致，ai 读 /eɪ/，gh 不发音');

console.log('— 搭配和双人对话 —');
const expressionKey = en => en.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
const extensionsByHeadword = new Map();
for (const unit of ENGLISH_UNITS) {
  const entries = require('../english-expressions/' + unit.id + '.json');
  ok(Object.keys(entries).length === unit.words.length, unit.id + ' 拓展应逐词对应教材');
  for (const word of unit.words) {
    const tag = word.key;
    const entry = entries[word.en];
    ok(entry && Object.keys(entry).sort().join(',') === 'dialogue,phrases', tag + ' 缺搭配或对话');
    if (!entry) continue;
    const seen = extensionsByHeadword.get(word.en) || new Set();
    extensionsByHeadword.set(word.en, seen);
    for (const item of [...word.phrases, ...word.links, word]) seen.add(expressionKey(item.en));
    const head = new RegExp('\\b' + expressionKey(word.en) + '(?:es|s)?\\b');
    for (const name of ['phrases', 'dialogue']) {
      const lines = entry[name];
      ok(Array.isArray(lines) && lines.length === 2, tag + ' ' + name + ' 应有两条');
      if (!Array.isArray(lines)) continue;
      let matches = 0;
      for (const pair of lines) {
        const valid = Array.isArray(pair) && pair.length === 2 && pair.every(s => typeof s === 'string' && s.trim() === s && s);
        ok(valid, tag + ' 需一对双语文本');
        if (!valid) continue;
        const [en, zh] = pair;
        ok(/[a-z]/i.test(en) && !/[\u4e00-\u9fff<>\n]| {2}/.test(en), tag + ' 点读只能使用英文：' + en);
        ok(/[\u4e00-\u9fff]/.test(zh) && !/[<>\n]/.test(zh), tag + ' 译文缺失：' + en);
        if (name === 'dialogue') ok(/^[A-Z].*[.!?]$/.test(en), tag + ' 对话须有首字母大写和句末标点：' + en);
        const key = expressionKey(en);
        if (head.test(key)) matches++;
        ok(!seen.has(key), tag + ' 重复表达：' + en);
        seen.add(key);
      }
      ok(matches >= (name === 'phrases' ? 2 : 1), tag + ' 两条搭配和整段对话都要用到目标词');
    }
  }
}

console.log('— 单元关联词 —');
for (const [unitId, words] of Object.entries(CURATED_WORD_LINKS)) {
  const unit = ENGLISH_UNITS.find(item => item.id === unitId);
  ok(unit, '关联词单元必须存在：' + unitId);
  if (!unit) continue;
  ok(Object.keys(words).length === unit.words.length, unitId + ' 应覆盖全部词卡');
  for (const word of unit.words) {
    const groups = words[word.en];
    const label = unitId + ': ' + word.en;
    ok(groups && Object.keys(groups).length >= 2, label + ' 缺少多种有效关系');
    if (!groups) continue;
    const seen = new Set([word.en.toLowerCase()]);
    for (const [type, entries] of Object.entries(groups)) {
      ok(RELATION_ORDER.includes(type), label + ' 关系类型无效：' + type);
      ok(Array.isArray(entries) && entries.length > 0, label + ' 关系组为空：' + type);
      for (const entry of entries) {
        ok(Array.isArray(entry) && entry.length === 2, label + ' 应为英文和中文各一项');
        const [en, zh] = entry;
        ok(typeof en === 'string' && en === en.trim(), label + ' 英文需要去除首尾空白');
        ok(typeof zh === 'string' && zh.trim().length > 0, label + ' 缺少中文释义');
        const lower = en.toLowerCase();
        ok(!seen.has(lower), label + ' 重复关联：' + en);
        seen.add(lower);
      }
    }
    ok(word.links.length === seen.size - 1, label + ' 导出应保留所有编排，未通过通用上限截断');
  }
}

console.log('— 课文对话 —');
const unitIdSet = new Set(ENGLISH_UNITS.map(unit => unit.id));
const dlgIds = new Set();
let dlgLineTotal = 0;
for (const dlg of ENGLISH_DIALOGUES) {
  const tag = '[' + dlg.id + ']';
  ok(dlg.id && !dlgIds.has(dlg.id), tag + ' 对话 id 缺失或重复');
  dlgIds.add(dlg.id);
  ok(unitIdSet.has(dlg.unitId), tag + ' unitId 不在教材中：' + dlg.unitId);
  ok(dlg.title && dlg.zh && typeof dlg.emoji === 'string', tag + ' 缺少标题、场景名或 emoji');
  ok(Array.isArray(dlg.lines) && dlg.lines.length >= 2, tag + ' 对话至少 2 句');
  const speakers = new Set();
  for (const line of dlg.lines) {
    dlgLineTotal++;
    const lineTag = tag + ' ' + (line.who || '?');
    ok(line.who && typeof line.who === 'string', lineTag + ' 缺少说话人');
    speakers.add(line.who);
    ok(typeof line.emoji === 'string', lineTag + ' emoji 应为字符串');
    ok(line.en && /^[A-Za-z.][A-Za-z0-9 ,.!?;:'’\-]*$/.test(line.en), lineTag + ' 英文句不合法：' + line.en);
    ok(line.zh && line.zh.length > 0, lineTag + ' 缺少中文翻译');
    ok(!/["'\n]/.test(line.zh), lineTag + ' 中文翻译应使用中文标点：' + line.zh);
  }
  ok(speakers.size >= 1 && speakers.size <= 6, tag + ' 说话人应为 1～6 人（歌谣可为 1 人齐唱）');
}
ok(dlgIds.size === ENGLISH_DIALOGUES.length, '对话 id 应唯一');
ok(ENGLISH_DIALOGUES.length >= 1, '至少录入 1 段课文对话');

console.log(fails === 0
  ? '\n✅ 全部通过（' + ENGLISH_UNITS.length + ' 单元，' + total + ' 条词卡，共断言 ' + checked + ' 项）'
  : '\n❌ 共 ' + fails + ' / ' + checked + ' 项失败');
process.exit(fails === 0 ? 0 : 1);
