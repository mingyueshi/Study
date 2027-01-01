/* 发音人选择：页面声明的课程口音决定默认发音人，学习者明确选过的发音人仍然优先。 */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const VOICES = [
  {name: 'Samantha', lang: 'en-US', localService: true},
  {name: 'Google US English', lang: 'en-US', localService: false},
  {name: 'Daniel', lang: 'en-GB', localService: true},
  {name: 'Karen', lang: 'en_AU', localService: true},
];

function setup({pageLang = '', pref = '', voices = VOICES, explicitLang = null} = {}) {
  const spoken = [];
  const stored = pref ? {speech_pref_v1: JSON.stringify({voice: pref})} : {};
  const holder = pageLang === null ? null : pageLang ? {dataset: {speechLang: pageLang}} : null;
  const speechSynthesis = {
    getVoices: () => voices, speaking: false, pending: false, cancel() {},
    speak: utterance => spoken.push(utterance), addEventListener() {},
  };
  const window = {speechSynthesis, SpeechSynthesisUtterance: class { constructor(text) { this.text = text; } }};
  const document = {querySelector: selector => selector === '[data-speech-lang]' ? holder : null};
  const localStorage = {getItem: key => stored[key] ?? null, setItem: (key, value) => { stored[key] = value; }};
  const context = {window, document, localStorage, console, SpeechSynthesisUtterance: window.SpeechSynthesisUtterance};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../static/speech.js'), 'utf8'), context);
  const kit = window.SpeechKit;
  const say = (text = 'snow', options = {}) => {
    const utterance = kit.speak(text, explicitLang ? {...options, lang: explicitLang} : options);
    return utterance ? {voice: utterance.voice?.name || '', lang: utterance.lang, text: utterance.text} : null;
  };
  return {kit, say, spoken};
}

test('没有声明口音的页面沿用原来的优先级，speak 用选中的发音人', () => {
  const page = setup();
  assert.equal(page.kit.pageLang(), '');
  assert.equal(page.kit.chosenEn, 'Samantha');
  assert.deepEqual(page.kit.englishVoiceList().map(v => v.name), ['Samantha', 'Google US English', 'Daniel', 'Karen']);
  assert.deepEqual(page.say(), {voice: 'Samantha', lang: 'en-US', text: 'snow'});
});

test('英式课程页默认用英国发音人，选项把英国发音人排在前面', () => {
  const page = setup({pageLang: 'en-GB'});
  assert.equal(page.kit.pageLang(), 'en-gb');
  assert.equal(page.kit.chosenEn, 'Daniel');
  assert.deepEqual(page.kit.englishVoiceList().map(v => v.name), ['Daniel', 'Samantha', 'Google US English', 'Karen']);
  assert.deepEqual(page.say(), {voice: 'Daniel', lang: 'en-GB', text: 'snow'});
  assert.deepEqual(page.say('en', {lang: 'en'}), {voice: 'Daniel', lang: 'en-GB', text: 'en'});
});

test('学习者明确选过的发音人在英式课程页仍然优先，可改回美国发音人', () => {
  const page = setup({pageLang: 'en-GB', pref: 'Samantha'});
  assert.equal(page.kit.chosenEn, 'Samantha');
  assert.deepEqual(page.say(), {voice: 'Samantha', lang: 'en-US', text: 'snow'});
  page.kit.setVoicePref('Daniel');
  assert.equal(page.kit.chosenEn, 'Daniel');
  assert.deepEqual(page.say(), {voice: 'Daniel', lang: 'en-GB', text: 'snow'});
});

test('调用方传入带地区的语言时，以传入为准', () => {
  const page = setup({pageLang: 'en-GB', explicitLang: 'en-US'});
  assert.deepEqual(page.say(), {voice: 'Samantha', lang: 'en-US', text: 'snow'});
  const noPage = setup({explicitLang: 'en_GB'});
  assert.deepEqual(noPage.say(), {voice: 'Daniel', lang: 'en-GB', text: 'snow'});
  const plain = setup({explicitLang: 'en'});
  assert.deepEqual(plain.say(), {voice: 'Samantha', lang: 'en-US', text: 'snow'});
});

test('设备没有同地区的发音人时退回其他英语发音人，照常朗读', () => {
  const american = VOICES.filter(v => v.lang === 'en-US');
  const page = setup({pageLang: 'en-GB', voices: american});
  assert.equal(page.kit.chosenEn, 'Samantha');
  assert.deepEqual(page.say(), {voice: 'Samantha', lang: 'en-US', text: 'snow'});
});

test('选过的发音人不存在、页面没有声明口音或写法无效时，回到原有规则', () => {
  assert.equal(setup({pageLang: 'en-GB', pref: 'Microsoft Zira'}).kit.chosenEn, 'Daniel');
  assert.equal(setup({pref: 'Microsoft Zira'}).kit.chosenEn, 'Samantha');
  assert.equal(setup({pageLang: 'en'}).kit.chosenEn, 'Samantha');
  assert.equal(setup({pageLang: 'british'}).kit.chosenEn, 'Samantha');
  assert.equal(setup({pageLang: null}).kit.chosenEn, 'Samantha');
});

test('列不出发音人时，按页面口音或调用方给浏览器的语言朗读', () => {
  assert.deepEqual(setup({pageLang: 'en-GB', voices: []}).say(), {voice: '', lang: 'en-gb', text: 'snow'});
  assert.deepEqual(setup({voices: []}).say(), {voice: '', lang: 'en-US', text: 'snow'});
  assert.deepEqual(setup({voices: [], explicitLang: 'en'}).say(), {voice: '', lang: 'en', text: 'snow'});
  assert.equal(setup({explicitLang: 'zh-CN'}).say('你好'), null);
});
