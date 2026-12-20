/* 四组练习只保留本轮作答。错题重练另开一轮，回来时保留原来的题目和成绩。 */
'use strict';

(() => {
  const root = document.querySelector('[data-prep-quiz]');
  if (!root) return;
  const board = root.querySelector('[data-pq-board]');
  const cards = [...root.querySelectorAll('[data-prep-question]')];
  const groups = [...root.querySelectorAll('[data-pq-group]')];
  const bar = root.querySelector('progress');
  const options = card => [...card.querySelectorAll('[data-prep-option]')];
  const back = document.createElement('a');
  back.href = '#quiz';
  back.className = 'pq-return';
  back.textContent = '回到这道题 ↓';
  back.addEventListener('click', () => {
    back.remove();
    current().card.querySelector('h3').focus({preventScroll: true});
  });

  function shuffled(items) {
    const copy = [...items];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  // 从各位置轮流抽取答案位，减少单选固定位置就能猜中的机会。
  function newRound(selected) {
    const slots = new Map();
    const items = selected.map(card => {
      const choices = options(card);
      const right = choices.find(option => option.dataset.prepOption === card.dataset.answer);
      const order = shuffled(choices.filter(option => option !== right));
      if (!slots.get(choices.length)?.length) slots.set(choices.length, shuffled(choices.keys()));
      order.splice(slots.get(choices.length).pop(), 0, right);
      return {card, order, misses: new Set(), done: false, found: false, first: null, message: '', missed: false};
    });
    return {items, index: 0, celebrated: false};
  }

  let main = newRound(cards);
  let round = main;
  const current = () => round.items[round.index];
  const missed = () => main.items.filter(item => item.missed);

  function progress() {
    const {items, index} = round;
    const total = items.length;
    const count = items.filter(item => item.done).length;
    const first = items.filter(item => item.first === true).length;
    const corrected = items.filter(item => item.done && !item.first).length;
    const review = round !== main;
    const next = root.querySelector('[data-prep-next]');
    bar.max = total;
    bar.value = count;
    root.querySelector('[data-prep-progress]').textContent = (review ? '错题' : '本轮') + `完成 ${count} / ${total}`;
    root.querySelector('[data-pq-score]').textContent = `首次答对 ${first} · 已订正 ${corrected}`;
    root.querySelector('[data-pq-complete]').textContent = count === total ?
      (review ? '这组错题练完了！' : `${total} 道全部完成！`) : '';
    root.querySelector('[data-pq-prev]').disabled = index === 0;
    next.hidden = index === total - 1 && items.every((item, i) => i === index || item.done);
    next.textContent = index === total - 1 ? '回到未完成题' : '下一题';
    root.querySelector('[data-prep-missed]').hidden = review || !missed().length;
    root.querySelector('[data-pq-back]').hidden = !review;
    root.querySelector('[data-prep-reset]').textContent = review ? '再练这组错题' : '重新做一遍';
    groups.forEach(button => {
      const kind = button.dataset.pqGroup;
      const batch = items.filter(item => item.card.dataset.kind === kind);
      button.hidden = !batch.length;
      button.setAttribute('aria-pressed', String(current().card.dataset.kind === kind));
      button.querySelector('small').textContent = `${batch.filter(item => item.done).length}/${batch.length}`;
    });
    if (count === total && !round.celebrated) {
      round.celebrated = true;
      window.StudyEffects?.celebrate({key: 'prep-quiz', target: root});
    }
  }

  function render() {
    const {card, found, done, misses, message} = current();
    card.toggleAttribute('data-solved', done);
    card.querySelector('[data-prep-feedback]').textContent = message;
    card.querySelector('[data-prep-answer]').hidden = !done;
    const blank = card.querySelector('[data-prep-blank]');
    if (blank) {
      blank.hidden = done;
      card.querySelector('[data-pq-word]').hidden = !done;
    }
    const fix = card.dataset.kind === 'fix';
    card.querySelector('.pq-options').hidden = fix && !found;
    if (fix) {
      card.querySelector('[data-pq-instruction]').textContent = found ?
        (done ? '对照下面的正确句子，读一遍。' : '找到了！选一项改正它。') : '先点出句中用错的词。';
      card.querySelectorAll('[data-pq-token]').forEach(token => {
        token.setAttribute('aria-disabled', String(found));
        token.toggleAttribute('data-mark', found && token.hasAttribute('data-pq-error'));
      });
    }
    options(card).forEach(option => {
      const value = option.dataset.prepOption;
      option.setAttribute('aria-disabled', String(done || misses.has(value)));
      option.setAttribute('aria-pressed', String(done && value === card.dataset.answer));
      option.toggleAttribute('data-wrong', misses.has(value));
    });
    progress();
  }

  function show(index, focus = true) {
    round.index = index;
    const {card, order} = current();
    cards.forEach(el => { el.hidden = el !== card; });
    card.querySelector('[data-pq-number]').textContent = `第 ${index + 1} / ${round.items.length} 题`;
    card.querySelector('.pq-options').replaceChildren(...order);
    card.querySelectorAll('details').forEach(details => { details.open = false; });
    card.querySelector('[data-prep-audio]').textContent = '';
    back.remove();
    render();
    if (focus) {
      const heading = card.querySelector('h3');
      heading.focus({preventScroll: true});
      if (heading.getBoundingClientRect().top < 0 || heading.getBoundingClientRect().top > innerHeight / 2) {
        heading.scrollIntoView({block: 'start'});
      }
    }
  }

  function choose(item, button) {
    if (item.done || button.getAttribute('aria-disabled') === 'true') return;
    if (button.hasAttribute('data-pq-token')) {
      item.found = button.hasAttribute('data-pq-error');
      item.message = item.found ? '' : '这个词可以保留。看看表示时间或地点的短语前面，有哪个词用错了？';
      if (!item.found) {
        item.first ??= false;
        item.missed = true;
      }
      render();
      if (item.found) options(item.card)[0].focus();
      return;
    }
    if (item.card.dataset.kind === 'fix' && !item.found) return;
    const picked = button.dataset.prepOption;
    item.done = picked === item.card.dataset.answer;
    item.first ??= item.done;
    if (!item.done) {
      item.missed = true;
      item.misses.add(picked);
    }
    item.message = item.done ? (item.missed ? '订正成功！' : '答对了！') : button.dataset.hint;
    render();
  }

  root.addEventListener('click', event => {
    const link = event.target.closest('[data-pq-link]');
    if (link) {
      document.getElementById(link.hash.slice(1))?.prepend(back);
      return;
    }
    const button = event.target.closest('button');
    if (!button) return;
    const item = current();
    const {index, items} = round;
    if (button.matches('[data-prep-option], [data-pq-token]')) {
      choose(item, button);
    } else if (button.matches('[data-pq-group]')) {
      const same = candidate => candidate.card.dataset.kind === button.dataset.pqGroup;
      const unfinished = items.findIndex(candidate => same(candidate) && !candidate.done);
      show(unfinished < 0 ? items.findIndex(same) : unfinished);
    } else if (button.matches('[data-pq-prev]')) {
      show(index - 1);
    } else if (button.matches('[data-prep-next]')) {
      show(index + 1 < items.length ? index + 1 : items.findIndex(candidate => !candidate.done));
    } else if (button.matches('[data-prep-retry]')) {
      // 单题重试只清空本次选项，保留首次答题情况。
      item.order = shuffled(item.order);
      item.done = item.found = false;
      item.misses.clear();
      item.message = '';
      show(index);
    } else if (button.matches('[data-prep-missed]')) {
      round = newRound(missed().map(candidate => candidate.card));
      show(0);
    } else if (button.matches('[data-pq-back]')) {
      round = main;
      show(main.index);
    } else if (button.matches('[data-prep-reset]')) {
      if (round === main) main = round = newRound(cards);
      else round = newRound(items.map(candidate => candidate.card));
      show(0);
    }
  });

  show(0, false);
  board.hidden = false;
})();
