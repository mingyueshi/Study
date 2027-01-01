/* 打字题答错后的字母对照：分段能拼回输入和答案，说明只陈述差异。 */
const assert = require('node:assert/strict');
const test = require('node:test');
const {spellingChanges, spellingChangesNote} = require('../static/words/tree_writing.js');

const join = (parts, pick) => parts.map(part => typeof part === 'string' ? part : part[pick]).join('');

test('相邻的增删合成一处替换，沿用纠错题的对照格式', () => {
  assert.deepEqual(spellingChanges('happyness', 'happiness'), ['happ', ['y', 'i'], 'ness']);
  assert.deepEqual(spellingChanges('happines', 'happiness'), ['happines', ['', 's']]);
  assert.deepEqual(spellingChanges('writting', 'writing'), ['writ', ['t', ''], 'ing']);
  assert.deepEqual(spellingChanges('rite', 'write'), [['', 'w'], 'rite']);
  assert.deepEqual(spellingChanges('zzzz', 'predict'), [['zzzz', 'predict']]);
  assert.deepEqual(spellingChanges('careful', 'carefully'), ['careful', ['', 'ly']]);
});

test('说明只陈述少了、多了或写错了几个字母', () => {
  assert.equal(spellingChangesNote(spellingChanges('happines', 'happiness')), '少写了 1 个字母，对照绿色部分补上。');
  assert.equal(spellingChangesNote(spellingChanges('careful', 'carefully')), '少写了 2 个字母，对照绿色部分补上。');
  assert.equal(spellingChangesNote(spellingChanges('writting', 'writing')), '多写了 1 个字母，对照红色部分删掉。');
  assert.equal(spellingChangesNote(spellingChanges('happyness', 'happiness')), '有 1 个字母写得不一样，对照红色的部分改一改。');
  assert.equal(spellingChangesNote(spellingChanges('zzzz', 'predict')), '这个写法和正确答案不同，对照一下正确的拼法。');
  assert.match(spellingChangesNote(spellingChanges('unhapynes', 'unhappiness')), /有几处字母不一样/);
  assert.equal(spellingChangesNote(spellingChanges('unhapiness', 'unhappiness')), '少写了 1 个字母，对照绿色部分补上。');
});

test('每组分段都能分别拼回输入和正确答案', () => {
  const pairs = [['predicktion', 'prediction'], ['carfully', 'carefully'], ['toothbrash', 'toothbrush'],
                 ['sunglases', 'sunglasses'], ['microscop', 'microscope'], ['bbbb', 'aaaa'], ['a', ''], ['', 'abc'],
                 ['abcdefgh', 'hgfedcba'], ['reewrite', 'rewrite']];
  for (const [typed, answer] of pairs) {
    const parts = spellingChanges(typed, answer);
    assert.equal(join(parts, 0), typed, typed + ' 的对照应拼回输入');
    assert.equal(join(parts, 1), answer, typed + ' 的对照应拼回答案');
    assert.ok(parts.every(part => typeof part === 'string' || (part.length === 2 && (part[0] || part[1]))));
  }
  assert.deepEqual(spellingChanges('same', 'same'), ['same']);
});
