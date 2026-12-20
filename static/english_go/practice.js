/* 三组练习。回看规则、换组和切到错题时，保留当前页的首答和订正。 */
'use strict';

(() => {
  const board = document.querySelector('[data-go-practice]');
  if (!board) return;
  const find = selector => board.querySelector(selector);
  const cards = [...board.querySelectorAll('[data-go-question]')];
  const groups = [...board.querySelectorAll('[data-go-kind]')];

  function shuffled(values) {
    const copy = [...values];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  function startRound(selected) {
    // 三种答案位置轮流打乱，各组内每个位置各出现两次。
    let positions = [];
    const items = selected.map(card => {
      if (!positions.length) positions = shuffled([0, 1, 2]);
      const buttons = [...card.querySelectorAll('[data-go-choice]')];
      const right = buttons.find(option => option.dataset.goChoice === card.dataset.answer);
      const order = shuffled(buttons.filter(option => option !== right));
      order.splice(positions.pop(), 0, right);
      return {card, order, first: null, solved: false, missed: false, mistakes: new Set(), feedback: ''};
    });
    return {index: 0, items, celebrated: false};
  }

  let main = startRound(cards);
  let round = main;
  const current = () => round.items[round.index];
  const wrongCards = () => main.items.filter(item => item.missed).map(item => item.card);

  function progress() {
    const {index, items} = round;
    const total = items.length;
    const done = items.filter(item => item.solved).length;
    // 单题再练保留原始首答，但未完成前暂不计入本轮成绩。
    const first = items.filter(item => item.solved && item.first).length;
    const corrected = done - first;
    const review = round !== main;
    find('progress').max = total;
    find('progress').value = done;
    find('[data-go-score]').textContent = `${review ? '错题' : '本轮'}完成 ${done} / ${total}`;
    find('[data-go-stats]').textContent = `首次答对 ${first} · 已订正 ${corrected}`;
    find('[data-go-complete]').textContent = done === total ?
      (review ? '这组错题练完了！' : `${total} 道全部完成！`) : '';
    find('[data-go-prev]').disabled = index === 0;
    const next = find('[data-go-next]');
    next.hidden = index === total - 1 && items.every(item => item === current() || item.solved);
    next.textContent = index === total - 1 ? '回到未完成题' : '下一题';
    find('[data-go-missed]').hidden = review || !wrongCards().length;
    find('[data-go-all]').hidden = !review;
    find('[data-go-reset]').textContent = review ? '再练这组' : '重新做一遍';
    for (const group of groups) {
      const batch = items.filter(item => item.card.dataset.kind === group.dataset.goKind);
      group.hidden = !batch.length;
      group.setAttribute('aria-pressed', String(current().card.dataset.kind === group.dataset.goKind));
      group.querySelector('small').textContent = `${batch.filter(item => item.solved).length}/${batch.length}`;
    }
    if (done === total && !round.celebrated) {
      round.celebrated = true;
      window.StudyEffects?.celebrate({key: 'go-practice', target: board});
    }
  }

  function render() {
    const {card, order, solved, mistakes, feedback} = current();
    card.toggleAttribute('data-solved', solved);
    card.querySelector('[data-go-feedback]').textContent = feedback;
    const gap = card.querySelector('[data-go-gap]');
    if (gap) gap.hidden = solved;
    for (const el of card.querySelectorAll('[data-go-reveal]')) el.hidden = !solved;
    for (const button of order) {
      const value = button.dataset.goChoice;
      button.setAttribute('aria-pressed', String(solved && value === card.dataset.answer));
      button.setAttribute('aria-disabled', String(solved || mistakes.has(value)));
      button.toggleAttribute('data-mistake', mistakes.has(value));
    }
    progress();
  }

  function show(index, focus = true) {
    if (focus) board.dispatchEvent(new CustomEvent('go:stop', {bubbles: true}));
    round.index = index;
    const {card, order} = current();
    for (const el of cards) el.hidden = el !== card;
    card.querySelector('[data-go-number]').textContent = `第 ${index + 1} / ${round.items.length} 题`;
    card.querySelector('.gp-options').replaceChildren(...order);
    card.querySelector('[data-go-audio]').textContent = '';
    card.querySelectorAll('details').forEach(detail => { detail.open = false; });
    render();
    if (focus) {
      const heading = card.querySelector('h3');
      heading.focus({preventScroll: true});
      const top = heading.getBoundingClientRect().top;
      if (top < 0 || top > innerHeight / 2) heading.scrollIntoView({block: 'start'});
    }
  }

  function choose(item, button) {
    if (item.solved || button.getAttribute('aria-disabled') === 'true') return;
    const value = button.dataset.goChoice;
    item.solved = value === item.card.dataset.answer;
    item.first ??= item.solved;
    if (item.solved) {
      item.feedback = item.first ? '答对了！' : '订正成功！';
      const script = item.card.querySelector('[data-go-transcript]');
      if (script) script.open = false;
    } else {
      item.missed = true;
      item.mistakes.add(value);
      item.feedback = button.dataset.hint;
    }
    render();
  }

  board.addEventListener('go:speecherror', event => {
    if (event.target.matches('[data-go-listen]')) {
      event.target.closest('[data-go-question]').querySelector('[data-go-transcript]').open = true;
    }
  });

  board.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const {items, index} = round;
    const item = current();
    if (button.matches('[data-go-choice]')) {
      choose(item, button);
    } else if (button.matches('[data-go-kind]')) {
      const same = candidate => candidate.card.dataset.kind === button.dataset.goKind;
      const open = items.findIndex(candidate => same(candidate) && !candidate.solved);
      show(open < 0 ? items.findIndex(same) : open);
    } else if (button.matches('[data-go-prev]')) {
      show(index - 1);
    } else if (button.matches('[data-go-next]')) {
      show(index + 1 < items.length ? index + 1 : items.findIndex(candidate => !candidate.solved));
    } else if (button.matches('[data-go-retry]')) {
      item.solved = false;
      item.order = shuffled(item.order);
      item.mistakes.clear();
      item.feedback = '';
      show(index);
    } else if (button.matches('[data-go-missed]')) {
      round = startRound(wrongCards());
      show(0);
    } else if (button.matches('[data-go-all]')) {
      round = main;
      show(main.index);
    } else if (button.matches('[data-go-reset]')) {
      if (round === main) main = round = startRound(cards);
      else round = startRound(items.map(candidate => candidate.card));
      show(0);
    }
  });
  show(0, false);
  board.hidden = false;
})();
