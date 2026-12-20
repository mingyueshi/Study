'use strict';

(() => {
  const root = document.querySelector('#menu');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-menu-scene]')];
  const panels = [...root.querySelectorAll('[data-menu-panel]')];
  const rows = [...root.querySelectorAll('[data-menu-row]')];
  const next = root.querySelector('[data-menu-next]');
  const blanks = panel => panel.querySelectorAll('[data-menu-try]:not([hidden])');
  const dishes = [...root.querySelectorAll('[data-menu-list] button')];
  const clear = root.querySelector('[data-menu-clear]');
  const order = root.querySelector('[data-menu-order]');
  let selected = [];
  let current = 0;

  function stop() {
    root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));
    for (const status of root.querySelectorAll('[data-sp-audio]')) status.textContent = '';
  }

  function showOrder() {
    dishes.forEach(button => button.setAttribute('aria-pressed', String(selected.includes(button))));
    clear.disabled = !selected.length;
    order.hidden = selected.length < 2;
    root.querySelector('[data-menu-status]').textContent = [
      '点两个菜名，听听整句怎么说。', '再选一道菜。再点已选的菜可以取消。', '点读整句。再选一道菜会换掉第一道。',
    ][selected.length];
    if (order.hidden) return;
    const items = selected.map(button => button.closest('[data-serving]').dataset);
    order.querySelectorAll('strong').forEach((part, i) => { part.textContent = items[i].serving; });
    order.querySelector('.sp-zh').textContent = '请给我' + items.map(item => item.servingZh).join('和') + '。';
    order.dataset.spSay = order.querySelector('[lang=en]').textContent;
  }

  dishes.forEach(button => button.addEventListener('click', () => {
    // 菜名单独点读，点餐时连同 a 或 some 一起放入句子。
    selected = selected.includes(button)
      ? selected.filter(item => item !== button) : [...selected.slice(-1), button];
    showOrder();
  }));
  clear.addEventListener('click', () => {
    stop();
    selected = [];
    showOrder();
    dishes[0].focus();
  });

  function nextPanel() {
    // 优先补上同一道菜的另一句，再跳到下一道没完成的菜。
    if (blanks(panels[current]).length === 1) return current;
    for (let offset = 1; offset < panels.length; offset++) {
      const index = (current + offset) % panels.length;
      if (blanks(panels[index]).length) return index;
    }
    return -1;
  }

  function progress() {
    const left = blanks(root).length;
    root.querySelector('[data-menu-count]').textContent = rows.length - left;
    root.querySelector('[data-menu-final]').hidden = left > 0;
    panels.forEach((panel, i) => {
      const pending = blanks(panel).length > 0;
      panel.querySelector('[data-menu-compare]').hidden = pending;
      tabs[i].querySelector('span').hidden = pending;
    });
    const index = nextPanel();
    next.hidden = index < 0;
    next.textContent = index === current ? '补另一句 →' : '下一道菜 →';
  }

  function select(index) {
    stop();
    current = index;
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      tabs[i].setAttribute('aria-pressed', String(i === index));
    });
    progress();
  }

  function reset() {
    selected = [];
    showOrder();
    for (const row of rows) {
      row.querySelector('[data-menu-try]').hidden = false;
      row.querySelector('[data-menu-answer]').hidden = true;
      row.querySelector('[data-menu-feedback]').textContent = '';
      const group = row.querySelector('.sp-switch');
      const buttons = [...group.children];
      while (buttons.length) {
        const [button] = buttons.splice(Math.floor(Math.random() * buttons.length), 1);
        button.removeAttribute('data-retry');
        group.append(button);
      }
    }
    select(0);
  }

  for (const button of root.querySelectorAll('[data-menu-pick]')) {
    button.addEventListener('click', () => {
      stop();
      const row = button.closest('[data-menu-row]');
      row.querySelector('[data-menu-feedback]').textContent = button.dataset.hint;
      if (button.dataset.hint) {
        button.setAttribute('data-retry', '');
        return;
      }
      row.querySelector('[data-menu-try]').hidden = true;
      const answer = row.querySelector('[data-menu-answer]');
      answer.hidden = false;
      progress();
      const sentence = answer.querySelector('[data-sp-say]');
      sentence.focus();
      sentence.click();
    });
  }

  tabs.forEach((tab, i) => tab.addEventListener('click', () => select(i)));
  next.addEventListener('click', () => {
    const index = nextPanel();
    if (index < 0) return;
    select(index);
    blanks(panels[index])[0].querySelector('button').focus();
  });
  root.querySelector('[data-menu-reset]').addEventListener('click', () => {
    reset();
    tabs[0].focus();
  });

  function followHash() {
    const index = panels.findIndex(panel => '#' + panel.id === location.hash);
    if (index < 0) return;
    select(index);
    panels[index].scrollIntoView({block: 'start'});
  }

  root.querySelector('[data-menu-scenes]').hidden = false;
  root.querySelector('[data-menu-actions]').hidden = false;
  root.querySelector('[data-menu-combine]').hidden = false;
  reset();
  followHash();
  window.addEventListener('hashchange', followHash);
})();
