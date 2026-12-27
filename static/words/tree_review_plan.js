/* 复习按北京时间的自然日计算。传入当天日期和由新到旧的答题记录，便于跨日复现。 */
'use strict';

const TreeReviewPlan = (() => {
  const dayNumber = day => Date.parse(day + 'T00:00:00Z') / 86400000;
  const today = () => new Date(Date.now() + 8 * 3600000).toISOString().slice(0, 10);

  function recent(history, byId, day) {
    const seen = new Map();
    return history.filter(item => {
      if (!item || !byId.has(item.question_id) || !['miss', 'help', 'solo'].includes(item.outcome)
          || !/^\d{4}-\d{2}-\d{2}$/.test(item.day) || !Number.isFinite(dayNumber(item.day))
          || !/^\d{4}-\d{2}-\d{2}$/.test(item.due) || !Number.isFinite(dayNumber(item.due))
          || !Number.isInteger(item.step) || item.step < 0 || item.step > 5
          || ![0, 5, 6, 7, 8, 9, 10].includes(item.daily_size)) return false;
      const count = seen.get(item.question_id) || 0;
      seen.set(item.question_id, count + 1);
      return count < 10 || (item.day === day && item.daily_size >= 5);
    });
  }

  // 排程和最近十次的统计独立。提前复习且答对时，保持原来的阶段和到期日。
  function advance(previous, day, outcome, intervals) {
    if (outcome === 'solo' && previous && day < previous.due) {
      return {step: previous.step, due: previous.due};
    }
    const step = outcome === 'solo' ? Math.min((previous?.step || 0) + 1, intervals.length) : 0;
    const days = step ? intervals[step - 1] : 1;
    const due = new Date((dayNumber(day) + days) * 86400000).toISOString().slice(0, 10);
    return {step, due};
  }

  function summary(history, byId) {
    const groups = new Map();
    for (const item of history) {
      const question = byId.get(item.question_id);
      const key = question.skill;
      if (!groups.has(key)) groups.set(key, {key, total: 0, solo: 0, help: 0, miss: 0, examples: []});
      const group = groups.get(key);
      if (group.total === 10) continue;
      group.total++;
      group[item.outcome]++;
      if (item.outcome !== 'solo' && !group.examples.includes(question)) group.examples.push(question);
    }
    // 同等样本下，答错的练习优先于看过提示才答对的练习。
    const score = group => (group.miss * 2 + group.help) / (group.total + 2);
    return [...groups.values()].sort((a, b) => score(b) - score(a));
  }

  // 只用有先后顺序的实际作答。错题 ID 本身没有时间，不能证明曾经改对或独立换词。
  function transfers(history, questions) {
    const groups = new Map();
    for (const q of questions) {
      if (q.kind !== 'transfer') continue;
      if (!groups.has(q.group)) groups.set(q.group, []);
      groups.get(q.group).push(q);
    }
    const cycles = new Map(), latest = new Map();
    // 下标越小，作答越晚。一次新的错误开始新一轮，重复答对原题不改变起点。
    for (let i = history.length - 1; i >= 0; i--) {
      const {question_id: id, outcome} = history[i];
      latest.set(id, {index: i, outcome});
      if (outcome === 'miss') cycles.set(id, {miss: i, fixed: null});
      else if (cycles.has(id)) cycles.get(id).fixed ??= i;
    }
    const rows = [];
    for (const pair of groups.values()) {
      for (const origin of pair[0].origins) {
        const cycle = cycles.get(origin);
        if (!cycle) continue;
        const {fixed, miss} = cycle;
        const results = pair.map(q => {
          const answer = latest.get(q.id);
          return fixed !== null && answer && answer.index < fixed ? answer.outcome : null;
        });
        rows.push({origin, pair, miss, corrected: fixed !== null, results,
          solo: results.filter(outcome => outcome === 'solo').length});
      }
    }
    rows.sort((a, b) => a.miss - b.miss);
    return {groups, rows, latest};
  }

  // 语境题的词基、选项或答后讲解可能给出另一题的答案。小轮留到下次再出。
  function fits(q, selected) {
    return !selected.some(other => (q.kind === 'usage' || other.kind === 'usage') &&
      (q.word === other.word || q.clues?.includes(other.word) || other.clues?.includes(q.word)));
  }

  function draw(pool, size) {
    const selected = [];
    for (const q of pool) {
      if (selected.length === size) break;
      if (fits(q, selected)) selected.push(q);
    }
    return selected;
  }

  // 「全部」不丢题。相同拼写的两道语境题分轮，指定首题会提示的词也留到下一轮。
  function fullRounds(pool, first) {
    const pinned = pool[0]?.id === first ? pool[0] : null;
    const pending = new Map(), later = [], shared = new Set();
    for (const q of pool) {
      if (q.kind !== 'usage') continue;
      if (pending.has(q.word)) {
        shared.add(pending.get(q.word));
        later.push(q);
      } else {
        pending.set(q.word, q);
      }
    }
    for (const word of pinned?.clues || []) {
      const q = pending.get(word);
      if (q && q !== pinned) {
        // 指定的首题也可能给出 lock。两种用法都需延后，再分别安排。
        shared.delete(q);
        pending.delete(word);
        later.push(q);
      }
    }
    const ordered = [], seen = new Set(later);
    function add(q) {
      if (!q || seen.has(q)) return;
      seen.add(q);
      if (q !== pinned) for (const word of q.clues || []) add(pending.get(word));
      ordered.push(q);
    }
    pool.forEach(add);
    if (!later.length) return [ordered];
    // 分界必须落在第一种用法之后。下一轮仍先做会被后面题目提示的语境题。
    const cut = Math.max(Math.ceil(pool.length / 2), ...[...shared].map(q => ordered.indexOf(q) + 1));
    return [ordered.slice(0, cut), ...fullRounds([...later, ...ordered.slice(cut)])];
  }

  function daily(history, questions, mistakes, day, progress = transfers(history, questions)) {
    const now = dayNumber(day);
    const done = new Set();
    const records = new Map();
    let target = 0;
    for (const item of history) {
      if (!records.has(item.question_id)) records.set(item.question_id, item);
      if (item.day === day && item.daily_size) {
        done.add(item.question_id);
        target = Math.max(target, item.daily_size);
      }
    }
    const due = [], fresh = [], extra = [], weak = new Set();
    for (const q of questions) {
      if (done.has(q.id)) continue;
      const previous = records.get(q.id);
      const legacy = !previous && mistakes.has(q.id);
      const date = previous ? dayNumber(previous.due) : 0;
      if (legacy || (previous && date <= now)) {
        const outcome = legacy ? 'miss' : previous.outcome;
        due.push({q, date, rank: {miss: 0, help: 1, solo: 2}[outcome]});
      } else if (previous) extra.push({q, date});
      else fresh.push(q);
      if (legacy || (previous && previous.outcome !== 'solo')) weak.add(q.skill);
    }
    if (!target) target = Math.min(10, Math.max(5, due.length));
    due.sort((a, b) => a.rank - b.rank || a.date - b.date);
    extra.sort((a, b) => a.date - b.date);
    const completed = questions.filter(q => done.has(q.id));
    const selected = [];
    const remaining = Math.max(0, target - done.size);
    const eligible = q => fits(q, completed) && fits(q, selected);
    for (const item of due) {
      if (selected.length >= remaining) break;
      if (eligible(item.q)) selected.push(item.q);
    }
    // 到期题优先。改对原题后，先从相应的对照组补一道没做过的新题。
    for (const row of progress.rows) {
      if (selected.length >= remaining) break;
      if (!row.corrected || row.pair.some(q => selected.includes(q))) continue;
      const next = row.pair.find(q => !records.has(q.id) && !mistakes.has(q.id));
      if (next && eligible(next)) selected.push(next);
    }
    const skills = new Set(selected.map(q => q.skill));
    // 每日轮换起点，先练同一薄弱点的其他题，再补不同知识点。新题用尽才提前温习。
    const start = now % (fresh.length || 1);
    const pool = fresh.slice(start).concat(fresh.slice(0, start))
      .filter(q => q.kind !== 'transfer' || !q.origins.some(id => mistakes.has(id)));
    for (const test of [q => weak.has(q.skill) && !skills.has(q.skill), q => !skills.has(q.skill), () => true]) {
      for (const q of pool) {
        if (selected.length >= remaining) break;
        if (!selected.includes(q) && test(q) && eligible(q)) {
          selected.push(q);
          skills.add(q.skill);
        }
      }
    }
    for (const item of extra) {
      if (selected.length >= remaining) break;
      if (eligible(item.q)) selected.push(item.q);
    }
    return {list: selected, done: done.size, target, due: due.length, next: extra.length ? extra[0].date - now : 0};
  }
  return {today, recent, advance, summary, transfers, daily, draw, fullRounds, fits};
})();

if (typeof module !== 'undefined') module.exports = TreeReviewPlan;
