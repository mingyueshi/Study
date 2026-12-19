'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {WORD_UNITS} = require('../words-data.js');
const data = JSON.parse(fs.readFileSync(path.join(__dirname, '../scene-english/time-blocks.json'), 'utf8'));
const counterpartIds = new Set(require('../scene-english/counterparts.json').groups.map(group => group.id));
function check(condition, message) {
  if (!condition) { console.error(message); process.exitCode = 1; }
}
const han = s => typeof s === 'string' && /[\u4e00-\u9fff]/u.test(s) && !/[<>"\r\n]/.test(s) && s.trim() === s;
// 数字键帽（1️⃣）由数字、变体选择符和 20E3 组成，不属于象形文字，单独放行。
const picture = s => typeof s === 'string' && s.length <= 10 && /(\p{Extended_Pictographic}|[\d*#]\uFE0F?\u20E3)/u.test(s);
const slug = /^[a-z]+(?:-[a-z]+)*$/;
const heads = new Set(WORD_UNITS.flatMap(unit => unit.words.map(word => word.en.toLowerCase())));
// 教材另有的时间词，见 words/directory.py 的 TEXTBOOK_TIME_KEYS。
const textbook = new Set(['year', 'tomorrow']);
const sceneCodes = new Set(WORD_UNITS.map(unit => unit.id));
const usedScenes = new Set();
const blocks = new Map();
let words = 0, phrases = 0;

check(data.schema_version === 1 && Array.isArray(data.topics) && data.topics.length, '主题结构');
for (const topic of data.topics) {
  check(slug.test(topic.id) && han(topic.zh), '主题 ' + topic.id);
  check(Array.isArray(topic.blocks) && topic.blocks.length, '主题至少一个分块 ' + topic.id);
  for (const block of topic.blocks) {
    check(slug.test(block.id) && block.id.startsWith(topic.id + '-') && !blocks.has(block.id), '分块 ID ' + block.id);
    blocks.set(block.id, block);
    check(han(block.zh) && han(block.note), '分块名称与说明 ' + block.id);
    check(picture(block.emoji), '分块图示 ' + block.id);
    check(Array.isArray(block.scenes) && block.scenes.every(code => sceneCodes.has(code)), '分块场景 ' + block.id);
    block.scenes.forEach(code => usedScenes.add(code));
    check(Array.isArray(block.counterparts) && block.counterparts.every(id => counterpartIds.has(id)), '分块的对应组 ' + block.id);
    check(Array.isArray(block.sections) && block.sections.length, '分块至少一个小节 ' + block.id);
    const seen = new Set();
    for (const section of block.sections) {
      check(han(section.label), '小节名称 ' + block.id);
      check(Array.isArray(section.words) && Array.isArray(section.phrases), '小节结构 ' + block.id);
      for (const word of section.words) {
        const en = (typeof word === 'string' ? word : word.en).toLowerCase();
        check(!seen.has(en), '分块里重复的词 ' + en);
        seen.add(en);
        if (typeof word === 'string') check(heads.has(en) || textbook.has(en), '已有词不在场景或教材里 ' + en);
        else {
          check(slug.test(word.en), '新词拼写 ' + word.en);
          check(/^\/[^/<>\s]+\/$/.test(word.ipa) && !han(word.ipa), '新词音标 ' + word.en);
          check(/^[a-z]+\. /.test(word.zh) && han(word.zh), '新词释义 ' + word.en);
          if ('emoji' in word) check(picture(word.emoji), '新词图示 ' + word.en);
        }
        words++;
      }
      for (const phrase of section.phrases) {
        check(/^[a-zA-Z0-9 .,!?'"’-]+$/.test(phrase.en) && /[A-Za-z]/.test(phrase.en) && phrase.en.trim() === phrase.en, '表达的英文 ' + block.id + ' ' + phrase.en);
        check(han(phrase.zh), '表达的中文 ' + phrase.en);
        check(!('form' in phrase) || /^[0-9A-Za-z: ]{1,12}$/.test(phrase.form), '表达的标记 ' + phrase.en);
        phrases++;
      }
      if (section.pairs) check(section.words.length > 0 && section.words.length === section.phrases.length, '逐词对应的小节 ' + block.id);
      else check(section.words.length + section.phrases.length > 0, '小节至少有词或表达 ' + block.id);
    }
  }
}

// 原来挂在「时间」下的场景都要有分块入口，侧栏才不会出现进不去的场景。
for (const code of ['u-months', 'u-week', 'u-time', 'u-seasons', 'u-festivals']) check(usedScenes.has(code), '时间场景没有分块入口 ' + code);
const section = (id, label) => blocks.get(id).sections.find(item => item.label === label);
const spellings = items => items.map(item => (typeof item === 'string' ? item : item.en));
check(blocks.has('time-year-month-day') && blocks.has('time-hour-minute-second') && blocks.has('time-week')
  && blocks.has('time-day-parts') && blocks.has('time-expressions'), '五个分块齐全');

// 顺序就是教学顺序：月份、星期依次排列，早中晚从早到晚并与介词表达一一对应。
check(JSON.stringify(spellings(section('time-year-month-day', '月').words)) === JSON.stringify(['month', 'January', 'February', 'March',
  'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']), '月份顺序');
check(JSON.stringify(spellings(section('time-week', '一周七天').words)) === JSON.stringify(['week', 'Monday', 'Tuesday', 'Wednesday',
  'Thursday', 'Friday', 'Saturday', 'Sunday']), '星期顺序');
const parts = section('time-day-parts', '一天的时段');
check(JSON.stringify(spellings(parts.words)) === JSON.stringify(['morning', 'noon', 'afternoon', 'evening', 'night', 'midnight']), '早中晚顺序');
check(JSON.stringify(parts.phrases.map(phrase => phrase.en)) === JSON.stringify(['in the morning', 'at noon', 'in the afternoon',
  'in the evening', 'at night', 'at midnight']), '早中晚的介词表达');
console.log(data.topics.length + ' 个主题，' + blocks.size + ' 个分块，' + words + ' 个词，' + phrases + ' 条表达');
