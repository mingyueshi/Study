/* 页面内作答。每轮单独保留各题的首次选择、已排除项与订正情况。 */
'use strict';

(() => {
  const root = document.querySelector('[data-sp-quiz]');
  if (!root) return;
  const find = selector => root.querySelector(selector);
  const cards = [...root.querySelectorAll('[data-sp-question]')];
  const kinds = [...root.querySelectorAll('[data-sp-kind]')];
  const stopReading = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function shuffle(list) {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }

  function start(selected) {
    // 分散正确选项的位置，错题重练也重新排一遍。
    const positions = [];
    const items = selected.map(card => {
      if (!positions.length) positions.push(...shuffle([0, 1, 2]));
      const buttons = [...card.querySelectorAll('[data-sp-option]')];
      const answer = buttons.find(button => button.dataset.spOption === card.dataset.answer);
      const order = shuffle(buttons.filter(button => button !== answer));
      order.splice(positions.pop(), 0, answer);
      return {card, order, answer, done: false, first: null, missed: false, wrong: new Set(), message: ''};
    });
    return {items, index: 0, celebrated: false};
  }
  let main = start(cards);
  let round = main;
  const mistakes = () => main.items.filter(item => item.missed).map(item => item.card);

  function update() {
    const {items, index} = round;
    const {card, done, wrong, answer, order, message} = items[index];
    card.querySelectorAll('[data-sp-before]').forEach(el => { el.hidden = done; });
    card.querySelectorAll('[data-sp-reveal]').forEach(el => { el.hidden = !done; });
    card.toggleAttribute('data-solved', done);
    card.querySelector('[data-sp-feedback]').textContent = message;
    for (const button of order) {
      button.setAttribute('aria-pressed', String(done && button === answer));
      button.setAttribute('aria-disabled', String(done || wrong.has(button)));
      button.toggleAttribute('data-wrong', wrong.has(button));
    }

    const review = main !== round;
    const total = items.length;
    const completed = items.filter(item => item.done);
    const count = completed.length;
    const first = completed.filter(item => item.first).length;
    find('progress').max = total;
    find('progress').value = count;
    find('[data-sp-progress]').textContent = `${review ? '错题' : '本轮'}完成 ${count} / ${total}`;
    find('[data-sp-stats]').textContent = `首次答对 ${first} · 已订正 ${count - first}`;
    find('[data-sp-complete]').textContent = count === total ? `${total} 道全部完成！` : '';
    find('[data-sp-prev]').disabled = index === 0;
    const next = find('[data-sp-next]');
    next.hidden = index === total - 1 && items.every(item => item.done || item.card === card);
    next.textContent = index === total - 1 ? '回到未完成题' : '下一题';
    find('[data-sp-missed]').hidden = review || !mistakes().length;
    find('[data-sp-all]').hidden = !review;
    find('[data-sp-reset]').textContent = review ? '再练这组' : '重新做一遍';
    for (const kind of kinds) {
      const group = items.filter(item => item.card.dataset.kind === kind.dataset.spKind);
      kind.hidden = !group.length;
      kind.setAttribute('aria-pressed', String(card.dataset.kind === kind.dataset.spKind));
      kind.querySelector('small').textContent = `${group.filter(item => item.done).length}/${group.length}`;
    }
    if (count === total && !round.celebrated) {
      round.celebrated = true;
      window.StudyEffects?.celebrate?.({key: root.dataset.spQuiz || 'speaking-quiz', target: root});
    }
  }

  function show(index, focus = true) {
    if (focus) stopReading();
    round.index = index;
    const {card, order} = round.items[index];
    cards.forEach(el => { el.hidden = el !== card; });
    card.querySelector('[data-sp-number]').textContent = `第 ${index + 1} / ${round.items.length} 题`;
    card.querySelector('.spq-options').replaceChildren(...order);
    card.querySelector('[data-sp-audio]').textContent = '';
    const transcript = card.querySelector('[data-sp-transcript]');
    if (transcript) transcript.open = false;
    update();
    if (focus) {
      const heading = card.querySelector('h3');
      heading.focus({preventScroll: true});
      const top = heading.getBoundingClientRect().top;
      if (top < 0 || top > innerHeight / 2) heading.scrollIntoView({block: 'start'});
    }
  }

  root.addEventListener('sp:speecherror', event => {
    if (event.target.hasAttribute('data-sp-listen')) {
      event.target.closest('[data-sp-question]').querySelector('[data-sp-transcript]').open = true;
    }
  });

  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const {index, items} = round;
    const item = items[index];
    if (button.hasAttribute('data-sp-option')) {
      if (item.done || item.wrong.has(button)) return;
      stopReading();
      item.card.querySelector('[data-sp-audio]').textContent = '';
      item.done = item.answer === button;
      item.first ??= item.done;
      if (item.done) {
        item.message = item.wrong.size ? '订正成功！' : '答对了！';
      } else {
        item.wrong.add(button);
        item.missed = true;
        item.message = button.dataset.hint;
      }
      update();
    } else if (button.hasAttribute('data-sp-kind')) {
      const same = candidate => candidate.card.dataset.kind === button.dataset.spKind;
      const open = items.findIndex(candidate => same(candidate) && !candidate.done);
      show(open < 0 ? items.findIndex(same) : open);
    } else if (button.hasAttribute('data-sp-prev')) {
      show(index - 1);
    } else if (button.hasAttribute('data-sp-next')) {
      show(index + 1 < items.length ? index + 1 : items.findIndex(candidate => !candidate.done));
    } else if (button.hasAttribute('data-sp-retry')) {
      item.done = false;
      item.message = '';
      item.wrong.clear();
      shuffle(item.order);
      show(index);
      (item.card.querySelector('[data-sp-listen]') || item.order[0]).focus();
    } else if (button.hasAttribute('data-sp-missed')) {
      round = start(mistakes());
      show(0);
    } else if (button.hasAttribute('data-sp-all')) {
      round = main;
      show(main.index);
    } else if (button.hasAttribute('data-sp-reset')) {
      if (round === main) main = round = start(cards);
      else round = start(items.map(item => item.card));
      show(0);
    }
  });

  show(0, false);
  find('.spq-board').hidden = false;
})();
