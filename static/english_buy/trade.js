'use strict';

(() => {
  const root = document.querySelector('#trade');
  if (!root) return;
  const cases = JSON.parse(document.querySelector('#trade-cases').textContent);
  const products = [...root.querySelectorAll('[data-product]')];
  const quantities = [...root.querySelectorAll('[data-quantity]')];
  const goals = [...root.querySelectorAll('[data-trade-goal]')];
  const tasks = [...root.querySelectorAll('[data-trade-task]')];
  const buttons = [...root.querySelectorAll('[data-trade-lines] button')];
  const diagram = root.querySelector('[data-buyer]');
  let product, count, buyer, goal;

  function show() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    root.querySelectorAll('[data-sp-audio]').forEach(note => { note.textContent = ''; });
    const key = [product, count, buyer].join('-');
    const deal = cases[key];
    products.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.product === product)));
    quantities.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.quantity === count)));
    diagram.dataset.buyer = buyer;
    diagram.querySelectorAll('[data-role]').forEach(node => {
      node.textContent = node.dataset.role === buyer ? '买家' : '卖家';
    });
    diagram.querySelector('[data-trade-goods]').textContent = deal.goods;
    diagram.querySelector('[data-trade-amount]').textContent = deal.amount;
    root.querySelector('[data-trade-status]').textContent =
      '买家 ' + buyer + '，卖家 ' + deal.seller + '，' + deal.goods + '，共 ' + deal.amount + '。';
    deal.lines.forEach((line, i) => {
      const button = buttons[i];
      const mark = document.createElement('strong');
      mark.textContent = line.word;
      button.querySelector('[lang=en]').replaceChildren(line.before, mark, line.after);
      button.querySelector('.sp-zh').textContent = line.zh;
      button.dataset.spSay = line.en;
      button.setAttribute('aria-label', '朗读 ' + line.en + ' ' + line.zh);
    });
    root.querySelector('[data-trade-tip]').hidden = Boolean(goal);
    goals.forEach(b => b.setAttribute('aria-pressed', String(b === goal)));
    tasks.forEach(task => {
      task.hidden = task.dataset.tradeTask !== goal?.dataset.tradeGoal;
      if (task.hidden) return;
      const match = key === task.dataset.tradeTask;
      if (match) {
        goal.querySelector('span').hidden = false;
        task.querySelector('details').open = true;
      }
      task.querySelector('.sp-zh').hidden = !match;
      task.querySelector('[data-trade-hint]').hidden = match;
      task.querySelector('[data-trade-result]').textContent = match ? '对上了！看看同一笔买卖的另外四种说法。' : '';
    });
  }

  function reset() {
    product = products[0].dataset.product;
    count = quantities[0].dataset.quantity;
    buyer = 'Mia';
    goal = null;
    goals.forEach(b => { b.querySelector('span').hidden = true; });
    show();
  }

  products.forEach(button => {
    button.disabled = false;
    button.addEventListener('click', () => { product = button.dataset.product; show(); });
  });
  quantities.forEach(button => button.addEventListener('click', () => {
    count = button.dataset.quantity;
    show();
  }));
  root.querySelector('[data-trade-swap]').addEventListener('click', () => {
    buyer = buyer === 'Mia' ? 'Ben' : 'Mia';
    show();
  });
  tasks.forEach(task => task.addEventListener('sp:speecherror', () => {
    task.querySelector('details').open = true;
  }));
  goals.forEach((button, i) => button.addEventListener('click', () => {
    goal = button;
    tasks[i].querySelector('details').open = false;
    show();
    tasks[i].querySelector('[data-sp-say]').click();
  }));
  root.querySelector('[data-trade-reset]').addEventListener('click', reset);
  root.querySelector('[data-trade-controls]').hidden = false;
  root.querySelector('[data-trade-game]').hidden = false;
  reset();
})();
