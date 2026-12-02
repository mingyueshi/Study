/* 从教材词卡和自编情境口语确定性生成日常用语。教材句式自动归类，
   情境对话按编排顺序与指定句式展示，两个来源共用浏览和练习数据。 */
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const TARGET = process.argv[2] || path.resolve(__dirname, '../phrases/data/phrases.json');

const ENGLISH = require('../content_sources/english-data.js');
const CONVERSATIONS = require('../content_sources/english-daily-phrases.json');
const { WORD_UNITS } = require('../content_sources/words-data.js');

const md5 = (text) => crypto.createHash('md5').update(text).digest('hex');

/* ── 教材单元 → words 应用情景码（46 个 u-* 的子集，保证互链可达）────────── */
const UNIT_SCENARIO = {
  '4a-u1': 'u-sports',      // I love sports
  '4a-u2': 'u-housework',   // Helping at home
  '4a-u3': 'u-seasons',     // What's the weather like?
  '4a-u4': 'u-seasons',     // Wonderful seasons
  '4a-u5': 'u-travel',      // Let's go!
  '4a-u6': 'u-directions',  // Find your way
  '4b-u1': 'u-jobs',        // People at work
  '4b-u2': 'u-feelings',    // How do you feel today?
  '4b-u3': 'u-actions',     // Everyone's got talent!
  '4b-u4': 'u-plants',      // Plant life
  '4b-u5': 'u-school',      // School activities
  '4b-u6': 'u-clothes',     // Cool clothes
};

/* 情景卡的展示信息（code 与 words-data.js 的单元 id 对齐） */
const SCENARIOS = [
  { code: 'u-sports', zh: '运动' },
  { code: 'u-housework', zh: '在家帮忙' },
  { code: 'u-seasons', zh: '天气与四季' },
  { code: 'u-travel', zh: '出行' },
  { code: 'u-directions', zh: '问路与方位' },
  { code: 'u-jobs', zh: '职业' },
  { code: 'u-feelings', zh: '心情感受' },
  { code: 'u-actions', zh: '动作与本领' },
  { code: 'u-plants', zh: '植物' },
  { code: 'u-school', zh: '学校生活' },
  { code: 'u-clothes', zh: '服装' },
  { code: 'u-classroom', zh: '借物' },
  { code: 'u-shopping', zh: '购物' },
];

/* ── 句式分组：正则按序首中即停；formula 给孩子一句中文口诀 ───────────────── */
const PATTERNS = [
  { code: 'lets', name: "Let's… 提议", formula: "Let's + 动词原形 = 我们……吧", re: /^let's\b/i },
  { code: 'would', name: 'Will/Would… 询问与将来', formula: 'Will you come? / Would you like…? = 你会来吗？你想要……吗？', re: /^(will|would)\b/i },
  { code: 'going-to', name: 'be going to 计划', formula: "I'm going to… = 我打算……", re: /^i'?m going to\b/i },
  { code: 'can', name: 'can/may 会、能与许可', formula: 'Can you…? / May I…? / I can… = 你会……吗？我可以……吗？我会……', re: /^(can|could|can't|may)\b|\b(i|you) (can|may)\b/i },
  { code: 'how-many', name: 'How many/much 多少', formula: 'How many 问数量，How much 问多少或价钱', re: /^how (many|much|old|long|often)\b/i },
  { code: 'how', name: 'How 怎么样', formula: 'How…? = ……怎么样/怎么……', re: /^how\b/i },
  { code: 'what', name: 'What 什么', formula: 'What…? = 什么/什么样的……', re: /^what\b/i },
  { code: 'where', name: 'Where 哪里', formula: 'Where is/are…? = ……在哪里', re: /^where\b/i },
  { code: 'question-word', name: '其他疑问词', formula: 'When 何时 / Who 谁 / Why 为什么 / Which 哪个', re: /^(when|who|whose|why|which)\b/i },
  { code: 'do-you', name: 'Do/Does… 一般疑问', formula: 'Do you + 动词原形…? = 你……吗？', re: /^(do|does)\b/i },
  { code: 'imperative', name: '动词开头祈使', formula: '动词原形开头 = 去做……（Be careful! 小心！）', re: /^(have a|wait a|be |get |try |never mind)\b/i },
  { code: 'be-q', name: 'Is/Are/Have…? 确认', formula: 'Is it…? / Are you…? / Have you got…? = 它是……吗？你有……吗？', re: /^(is|are|am|was|were|have|has|had)\b/i },
  { code: 'there-be', name: 'There be 有', formula: 'There is + 单个 / There are + 多个 = 有……', re: /^there\b/i },
  { code: 'i-like', name: 'I like… 喜好', formula: 'I (really) like/love… = 我（很）喜欢……', re: /^(i|we) (really |also |always )?(like|love|enjoy)\b/i },
  { code: 'i-statement', name: 'I… 自我陈述', formula: 'I + 动词 = 我……', re: /^i\b/i },
  { code: 'be', name: 'be 动词陈述', formula: "I'm / It's / He's… = ……是……的样子", re: /^(i'm|i am|it's|it is|he's|she's|they're|we're|you're|that's|this is|that is)\b/i },
  { code: 'don-t', name: "Don't… 劝阻", formula: "Don't + 动词原形 = 不要……", re: /^(don't|do not|doesn't)\b/i },
  { code: 'daily', name: '日常套语', formula: 'Good job! / See you. / No problem. = 整句记、整句用', re: /^(good|see you|no problem|hope|thank|thanks|sorry|excuse|welcome|nice|congratulations|happy|well done|merry)\b/i },
  { code: 'statement', name: '人/物陈述', formula: '某物/某人 + 动词 = 谁怎么样、谁做什么', re: /^(he|she|it|they|we|you|my|our|his|her|their|people|everyone|everyone's|the|spring|summer|autumn|winter|snowstorms|tomorrow|snow|that)\b/i },
];

/* 覆盖表：正则切错或落空的短语按 en 精确指派（pattern 为空 = 搭配类只浏览） */
const PATTERN_OVERRIDES = {
  'Never fail to try.': 'imperative',
  'Please speak slowly.': 'imperative',
};

const isSentence = (en) => /[.?!]$/.test(en.trim());

/* 句首的感叹词与时间副词先剥掉再判组：Phew! It's hot. → It's hot. */
const LEAD_STRIP_RE = /^(phew|wow|oops|oh|ah|well|woof|meow|beep|whoosh|bang|cock-a-doodle-doo|first|then|sometimes|usually|often|always|never|now|today|at first)[,!\s]+/i;

function classify(en) {
  if (Object.prototype.hasOwnProperty.call(PATTERN_OVERRIDES, en)) {
    return PATTERN_OVERRIDES[en] || null;
  }
  if (!isSentence(en)) return null; // 搭配类不进句式视图
  let text = en.trim();
  for (let round = 0; round < 2; round += 1) {
    const stripped = text.replace(LEAD_STRIP_RE, '');
    if (stripped === text) break;
    text = stripped;
  }
  if (!text.trim()) return 'daily';
  for (const pattern of PATTERNS) {
    if (pattern.re.test(text)) return pattern.code;
  }
  return 'misc';
}

function build() {
  const items = new Map();
  for (const unit of ENGLISH.ENGLISH_UNITS) {
    const scenario = UNIT_SCENARIO[unit.id];
    if (!scenario) throw new Error(`单元缺少情景映射：${unit.id}`);
    for (const word of unit.words) {
      for (const phrase of word.phrases || []) {
        if (items.has(phrase.en)) {
          items.get(phrase.en).heads.push(word.en);
          continue;
        }
        items.set(phrase.en, {
          id: 'ph-' + md5(phrase.en).slice(0, 10),
          en: phrase.en,
          zh: phrase.zh,
          head: word.en,
          heads: [word.en],
          unit_id: unit.id,
          scenario,
          pattern: classify(phrase.en),
          tier: isSentence(phrase.en) ? 'core' : 'extended',
        });
      }
    }
  }
  const dialogueItems = [];
  const seen = new Set(items.keys());
  for (const { scenario, head, lines } of CONVERSATIONS) {
    const unit = WORD_UNITS.find((unit) => unit.id === scenario);
    if (!unit?.words.some((word) => word.en === head)) {
      throw new Error(`情境口语找不到场景单词：${scenario} / ${head}`);
    }
    if (!Array.isArray(lines) || !lines.length) throw new Error(`情境口语缺少对话：${scenario}`);
    for (const { en, zh, pattern } of lines) {
      if (!en?.trim() || !zh?.trim() || !isSentence(en) || !PATTERNS.some((p) => p.code === pattern)) {
        throw new Error(`情境口语需有完整双语句子与句式：${scenario} / ${en}`);
      }
      if (seen.has(en)) throw new Error(`情境口语重复：${en}`);
      seen.add(en);
      dialogueItems.push({
        id: 'ph-' + md5(en).slice(0, 10), en, zh, head, heads: [head],
        unit_id: null, scenario, pattern, tier: 'core',
      });
    }
  }
  return [...dialogueItems, ...items.values()];
}

/* 审计：内容契约——中文标点（zh/note 不允许英文双引号与裸换行）、情景码合法、
   句子必须有句式分组、覆盖表指向的短语真实存在。 */
function audit(items) {
  const errors = [];
  const scenarioCodes = new Set(SCENARIOS.map((scenario) => scenario.code));
  const patternCodes = new Set([...PATTERNS.map((pattern) => pattern.code), 'misc', null]);
  const enSet = new Set(items.map((item) => item.en));
  for (const key of Object.keys(PATTERN_OVERRIDES)) {
    if (!enSet.has(key)) errors.push(`覆盖表指向不存在的短语：${key}`);
  }
  for (const item of items) {
    if (!scenarioCodes.has(item.scenario)) errors.push(`${item.en} 情景码不合法：${item.scenario}`);
    if (!patternCodes.has(item.pattern)) errors.push(`${item.en} 句式码不合法：${item.pattern}`);
    if (item.tier === 'core' && !item.pattern) errors.push(`${item.en} 是句子但缺句式分组`);
    for (const value of [item.en, item.zh]) {
      if (value.includes('"') || /[\n\r]/.test(value)) errors.push(`${item.en} 出现英文双引号或裸换行`);
    }
  }
  if (items.length < 400) errors.push(`短语条目不足 400：${items.length}`);
  if (errors.length) {
    console.error(errors.slice(0, 20).join('\n'));
    process.exit(1);
  }
}

const items = build();
audit(items);

const payload = {
  schema_version: 1,
  source: {
    name: 'primary-english-phrases',
    references: '外研版《英语（新标准）》四年级上/下册词卡短语（english-data.js）与专题自编情境口语（english-daily-phrases.json）',
    method: '保留两份内容源的中英文。教材短语按单元映射话题并判定句式，自编口语按对话顺序与指定句式编排，完整句子进入练习池。',
  },
  patterns: PATTERNS.map(({ code, name, formula }) => ({ code, name, formula })),
  scenarios: SCENARIOS,
  items,
};

fs.mkdirSync(path.dirname(TARGET), { recursive: true });
fs.writeFileSync(TARGET, JSON.stringify(payload, null, 1) + '\n');

const countBy = (field) => items.reduce((acc, item) => {
  const key = String(item[field]);
  return { ...acc, [key]: (acc[key] || 0) + 1 };
}, {});
const misc = items.filter((item) => item.pattern === 'misc').map((item) => item.en);
console.log(JSON.stringify({
  total: items.length,
  core: items.filter((item) => item.tier === 'core').length,
  by_pattern: countBy('pattern'),
  by_scenario: countBy('scenario'),
  misc_sample: misc.slice(0, 25),
  misc_total: misc.length,
  target: path.basename(TARGET),
}, null, 2));
