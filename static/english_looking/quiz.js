/* 只在本页保存两轮作答。单题重试保留首答，错题轮不覆盖全部题的进度。 */
'use strict';

(() => {
  const root = document.querySelector('[data-lk-quiz]');
  if (!root) return;
  const find = selector => root.querySelector(selector);
  const cards = [...root.querySelectorAll('[data-lk-question]')];
  const groups = [...root.querySelectorAll('[data-lk-kind]')];

  function shuffle(list) {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  function start(selected) {
    // 每三题保留三个不同的正确位置，同时打乱两个干扰项。
    const slots = [];
    const items = selected.map(card => {
      if (!slots.length) slots.push(...shuffle([0, 1, 2]));
      const buttons = [...card.querySelectorAll('[data-lk-option]')];
      const answer = buttons.find(button => button.dataset.lkOption === card.dataset.answer);
      const order = shuffle(buttons.filter(button => button !== answer));
      order.splice(slots.pop(), 0, answer);
      return {card, order, answer, first: null, done: false, missed: false, wrong: new Set(), message: ''};
    });
    return {items, index: 0, celebrated: false};
  }
  let main = start(cards);
  let round = main;
  const current = () => round.items[round.index];
  const mistakes = () => main.items.filter(item => item.missed).map(item => item.card);

  function update() {
    const {items, index} = round;
    const {card, answer, done, wrong, message, order} = current();
    card.querySelector('[data-lk-feedback]').textContent = message;
    card.toggleAttribute('data-solved', done);
    const blank = card.querySelector('[data-lk-blank]');
    if (blank) blank.hidden = done;
    card.querySelectorAll('[data-lk-reveal]').forEach(el => { el.hidden = !done; });
    for (const button of order) {
      button.toggleAttribute('data-wrong', wrong.has(button));
      button.setAttribute('aria-disabled', String(done || wrong.has(button)));
      button.setAttribute('aria-pressed', String(done && button === answer));
    }
    const total = items.length;
    const completed = items.filter(item => item.done);
    const count = completed.length;
    const first = completed.filter(item => item.first).length;
    const review = round !== main;
    find('progress').max = total;
    find('progress').value = count;
    find('[data-lk-progress]').textContent = `${review ? '错题' : '本轮'}完成 ${count} / ${total}`;
    find('[data-lk-stats]').textContent = `首次答对 ${first} · 已订正 ${count - first}`;
    find('[data-lk-complete]').textContent = count === total ? `${total} 道全部完成！` : '';
    find('[data-lk-prev]').disabled = index === 0;
    const next = find('[data-lk-next]');
    next.hidden = index === total - 1 && items.every(item => item.done || item.card === card);
    next.textContent = index === total - 1 ? '回到未完成题' : '下一题';
    find('[data-lk-missed]').hidden = review || !mistakes().length;
    find('[data-lk-all]').hidden = !review;
    find('[data-lk-reset]').textContent = review ? '再练这组' : '重新做一遍';
    groups.forEach(group => {
      const batch = items.filter(item => item.card.dataset.kind === group.dataset.lkKind);
      group.hidden = !batch.length;
      group.setAttribute('aria-pressed', String(card.dataset.kind === group.dataset.lkKind));
      group.querySelector('small').textContent = `${batch.filter(item => item.done).length}/${batch.length}`;
    });
    if (count === total && !round.celebrated) {
      round.celebrated = true;
      window.StudyEffects?.celebrate?.({key: 'looking-quiz', target: root});
    }
  }

  function show(index, focus = true) {
    if (focus) root.dispatchEvent(new CustomEvent('lk:stop', {bubbles: true}));
    round.index = index;
    const {card, order} = current();
    for (const el of cards) el.hidden = el !== card;
    card.querySelector('[data-lk-number]').textContent = `第 ${index + 1} / ${round.items.length} 题`;
    card.querySelector('.lkq-options').replaceChildren(...order);
    card.querySelector('[data-lk-audio]').textContent = '';
    card.querySelectorAll('details').forEach(detail => { detail.open = false; });
    update();
    if (focus) {
      const heading = card.querySelector('h3');
      heading.focus({preventScroll: true});
      const top = heading.getBoundingClientRect().top;
      if (top < 0 || top > innerHeight / 2) heading.scrollIntoView({block: 'start'});
    }
  }

  root.addEventListener('lk:speecherror', event => {
    if (event.target.hasAttribute('data-lk-listen')) {
      event.target.closest('[data-lk-question]').querySelector('[data-lk-transcript]').open = true;
    }
  });

  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const {index, items} = round;
    const item = current();
    if (button.hasAttribute('data-lk-option')) {
      if (item.done || item.wrong.has(button)) return;
      item.done = item.answer === button;
      item.first ??= item.done;
      if (item.done) {
        item.message = item.first ? '答对了！' : '订正成功！';
        const transcript = item.card.querySelector('[data-lk-transcript]');
        if (transcript) transcript.open = false;
      } else {
        item.missed = true;
        item.wrong.add(button);
        item.message = button.dataset.hint;
      }
      update();
    } else if (button.hasAttribute('data-lk-kind')) {
      const same = candidate => candidate.card.dataset.kind === button.dataset.lkKind;
      const open = items.findIndex(candidate => same(candidate) && !candidate.done);
      show(open < 0 ? items.findIndex(same) : open);
    } else if (button.hasAttribute('data-lk-prev')) {
      show(index - 1);
    } else if (button.hasAttribute('data-lk-next')) {
      show(index + 1 < items.length ? index + 1 : items.findIndex(candidate => !candidate.done));
    } else if (button.hasAttribute('data-lk-retry')) {
      item.done = false;
      item.wrong.clear();
      item.message = '';
      shuffle(item.order);
      show(index);
      item.order[0].focus();
    } else if (button.hasAttribute('data-lk-missed')) {
      round = start(mistakes());
      show(0);
    } else if (button.hasAttribute('data-lk-all')) {
      round = main;
      show(main.index);
    } else if (button.hasAttribute('data-lk-reset')) {
      if (round === main) main = round = start(cards);
      else round = start(items.map(candidate => candidate.card));
      show(0);
    }
  });

  show(0, false);
  find('.lkq-board').hidden = false;
})();
