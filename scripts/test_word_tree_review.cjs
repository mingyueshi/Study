const assert = require('node:assert/strict');
const test = require('node:test');
const schedule = require('../static/words/tree_review_plan.js');

const questions = Array.from({length: 26}, (_, i) => ({id: 'q' + i, skill: 's' + (i % 6)}));
const byId = new Map(questions.map(q => [q.id, q]));
const day = '2026-12-26';
const intervals = [1, 3, 7, 14, 30];
const event = (i, outcome, date = '2026-12-25', size = 0) => ({
  question_id: questions[i].id, outcome, day: date, daily_size: size,
  ...schedule.advance(null, date, outcome, intervals),
});

test('首次复习轮换知识点、优先旧错题、上限十题', () => {
  const first = schedule.daily([], questions, new Set(), day);
  assert.equal(first.list.length, 5);
  assert.equal(new Set(first.list.map(q => q.skill)).size, 5);
  const old = new Set(questions.slice(0, 12).map(q => q.id));
  const review = schedule.daily([], questions, old, day);
  assert.equal(review.target, 10);
  assert.equal(new Set(review.list).size, 10);
  assert.ok(review.list.every(q => old.has(q.id)));
});

test('到期先练错题，再复习提示题和独立答对的题，补题优先同一薄弱点', () => {
  const history = [event(0, 'solo'), event(1, 'help'), event(2, 'miss'), event(3, 'miss', day)];
  const review = schedule.daily(history, questions, new Set(['q3']), day);
  assert.equal(review.due, 3);
  assert.deepEqual(review.list.slice(0, 3).map(q => q.id), ['q2', 'q1', 'q0']);
  assert.equal(review.list[3].skill, 's3');
  assert.ok(!review.list.includes(questions[3]));
});

test('刷新接续当日未完成题量，完成后次日重新安排', () => {
  const history = [event(1, 'miss', day, 7), event(2, 'help', day, 7), event(2, 'solo', day)];
  const partial = schedule.daily(history, questions, new Set(), day);
  assert.deepEqual([partial.done, partial.target, partial.list.length], [2, 7, 5]);
  assert.ok(!partial.list.some(q => ['q1', 'q2'].includes(q.id)));
  history.unshift(...partial.list.map(q => event(questions.indexOf(q), 'solo', day, 7)));
  assert.equal(schedule.daily(history, questions, new Set(), day).list.length, 0);
  const tomorrow = schedule.daily(history, questions, new Set(), '2026-12-27');
  assert.deepEqual([tomorrow.done, tomorrow.due, tomorrow.target], [0, 7, 7]);
});

test('同题重复答对超过统计上限也保留到期日，提示和错误会重新安排', () => {
  let history = [];
  for (const date of ['01', '02', '05', '12', ...Array(21).fill('26')]) {
    const iso = '2026-12-' + date;
    const state = schedule.advance(history[0], iso, 'solo', intervals);
    history = schedule.recent([{...event(0, 'solo', iso), ...state}, ...history], byId, iso);
  }
  assert.equal(history.length, 10);
  assert.equal(history[0].step, 5);
  assert.equal(history[0].due, '2027-01-25');
  assert.equal(schedule.daily(history, questions, new Set(), '2027-01-24').due, 0);
  assert.equal(schedule.daily(history, questions, new Set(), '2027-01-25').due, 1);
  for (const result of ['miss', 'help']) {
    assert.deepEqual(schedule.advance(history[0], day, result, intervals), {step: 0, due: '2026-12-27'});
  }
});

test('分析按各知识点最近十次计算，过滤陈旧和损坏的本机记录', () => {
  const history = [null, {question_id: 'retired'}, {...event(1, 'miss'), due: 'bad'}, event(0, 'help'),
    event(0, 'miss'), event(1, 'solo'), ...Array(9).fill(event(6, 'solo')), event(12, 'miss')];
  const [weak, strong] = schedule.summary(schedule.recent(history, byId, day), byId);
  assert.deepEqual([weak.key, weak.total, weak.solo, weak.help, weak.miss], ['s0', 10, 8, 1, 1]);
  assert.deepEqual(weak.examples, [questions[0]]);
  assert.equal(strong.total, 1);
});

const pair = ['running', 'swimming'].map(word => ({
  id: 'transfer-' + word, kind: 'transfer', skill: 's0', origins: ['q0', 'q6'], group: 'double-ing',
}));
const bank = [...questions, ...pair];
const transfer = (i, result) => ({...event(0, result, day), question_id: pair[i].id});

test('换词进度只算改对以后同组每题的最近一次独立答对', () => {
  const history = [transfer(0, 'solo'), event(0, 'miss', day), transfer(1, 'solo')];
  const row = () => schedule.transfers(history, bank).rows[0];
  assert.equal(row().corrected, false);
  history.unshift(event(0, 'help', day));
  assert.ok(row().corrected);
  assert.deepEqual(row().results, [null, null]);
  history.unshift(transfer(0, 'solo'), transfer(0, 'solo'), transfer(1, 'help'));
  assert.equal(row().solo, 1);
  assert.deepEqual(row().results, ['solo', 'help']);
  history.unshift(event(0, 'solo', day), transfer(1, 'solo'));
  assert.equal(row().solo, 2);
  history.unshift(transfer(1, 'miss'));
  assert.equal(row().solo, 1);
  history.unshift(event(0, 'miss', day));
  assert.equal(row().corrected, false);
  history.unshift(event(0, 'solo', day));
  assert.equal(row().solo, 0);
});

test('同组原题各自判断，只有旧错题编号或直接做迁移题不会推算纠错成绩', () => {
  const history = [transfer(0, 'solo'), event(0, 'solo', day)];
  assert.deepEqual(schedule.transfers(history, bank).rows, []);
  history.push(event(0, 'miss'));
  history.unshift(event(6, 'solo', day), event(6, 'miss', day));
  const rows = schedule.transfers(history, bank).rows;
  assert.deepEqual(rows.map(r => [r.origin, r.solo]), [['q6', 0], ['q0', 1]]);
});

test('改对后优先安排同组未练过的新词，保留到期顺序、当日上限和跨日间隔', () => {
  const history = [event(0, 'solo', day), event(0, 'miss'), event(1, 'miss')];
  const review = () => schedule.daily(history, bank, new Set(['q1']), day);
  assert.deepEqual(review().list.slice(0, 2), [questions[1], pair[0]]);
  history.unshift({...transfer(0, 'help'), daily_size: 5});
  assert.deepEqual(review().list.slice(0, 2), [questions[1], pair[1]]);
  assert.ok(!review().list.includes(pair[0]));
  assert.equal(review().list.length, 4);
  history.unshift(event(0, 'miss', day));
  const retry = schedule.daily(history, bank, new Set(['q0', 'q1']), day);
  assert.ok(!retry.list.some(q => q.kind === 'transfer'));
});

test('语境写词小轮避开会提前给出答案的题，今日复习续练也检查已做的题', () => {
  const applied = {id: 'usage-family-careful', kind: 'usage', word: 'careful', skill: 'usage',
    clues: ['care', 'careful', 'carefully']};
  const recall = {id: 'recall-carefully', word: 'carefully', kind: 'recall', skill: 'suffix', clues: ['careful']};
  const base = {id: 'usage-family-care', word: 'care', kind: 'usage', skill: 'usage', clues: ['care']};
  assert.deepEqual(schedule.draw([applied, recall, base, ...questions], 2), [applied, questions[0]]);
  assert.deepEqual(schedule.draw([base, applied, recall], 2), [base, recall]);
  const history = [{...event(1, 'miss', day, 5), question_id: applied.id}];
  const bank = [applied, recall, base, ...questions];
  const review = schedule.daily(history, bank, new Set([recall.id, base.id]), day);
  assert.equal(review.list.length, 4);
  assert.ok(review.list.every(q => questions.includes(q)));
});

test('全部练习保留首题和总数，同形的两种用法分轮，先做会被提示的题', () => {
  const usage = (id, word, ...clues) => ({id, word, kind: 'usage', clues: [word, ...clues]});
  const noun = usage('usage-spelling-lock', 'lock');
  const verb = usage('usage-family-lock', 'lock');
  const clue = usage('usage-family-useless', 'useless', 'lock');
  const care = usage('usage-family-care', 'care');
  const careful = usage('usage-family-careful', 'careful', 'care');
  const all = [noun, verb, clue, careful, care];
  for (const first of [noun, verb, clue, careful]) {
    const rounds = schedule.fullRounds([first, ...all.filter(q => q !== first)], first.id);
    assert.equal(rounds[0][0], first);
    assert.deepEqual(rounds.flat().map(q => q.id).sort(), all.map(q => q.id).sort());
    assert.equal(rounds.filter(batch => batch.some(q => q.word === 'lock')).length, 2);
    for (const batch of rounds) {
      const shown = new Set();
      for (const q of batch) {
        assert.ok(!shown.has(q.word));
        q.clues.forEach(word => shown.add(word));
      }
    }
  }
  assert.deepEqual(schedule.fullRounds([careful, care]), [[care, careful]]);
});

test('答后双语卡互相给出答案时，短轮、全部和今日续练都避开后续提示', () => {
  const contrast = (word, ...clues) => ({id: 'usage-contrast-' + word, kind: 'usage', word, clues: [word, ...clues]});
  const pair = contrast('pair', 'pear');
  const pear = contrast('pear', 'pair');
  const cap = contrast('cap', 'cape', 'cup');
  const cup = contrast('cup', 'cap');
  const cape = contrast('cape', 'cap');
  const bank = [pair, pear, cap, cup, cape];
  for (const first of bank) {
    const pool = [first, ...bank.filter(q => q !== first)];
    const rounds = schedule.fullRounds(pool, first.id);
    assert.equal(rounds[0][0], first);
    assert.deepEqual(rounds.flat().map(q => q.id).sort(), bank.map(q => q.id).sort());
    for (const row of [...rounds, schedule.draw(pool, 5)]) {
      assert.ok(row.length);
      for (const [i, q] of row.entries()) assert.ok(schedule.fits(q, row.slice(0, i)));
    }
  }
  const history = [{...event(0, 'miss', day, 5), question_id: pear.id}];
  const remaining = schedule.daily(history, [...bank, ...questions], new Set([pair.id]), day);
  assert.equal(remaining.list.length, 4);
  assert.ok(!remaining.list.includes(pair));
});
