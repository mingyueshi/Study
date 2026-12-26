/* 地图只在当前页筛选，不上传搜索词。无脚本时也能按组展开。 */
'use strict';

(() => {
  const index = document.querySelector('.map-index');
  if (!index) return;
  const filter = document.querySelector('.map-filter');
  const search = filter.querySelector('input');
  const empty = document.querySelector('.map-empty');
  const current = index.querySelector('[aria-current]');
  const groups = [...index.querySelectorAll('details')];

  function locate() {
    const top = current.getBoundingClientRect().top - index.getBoundingClientRect().top;
    if (top < 0 || top + current.offsetHeight > index.clientHeight) {
      index.scrollTop += top - index.clientHeight / 2;
    }
  }

  function update() {
    const value = search.value.trim().toLowerCase();
    for (const group of groups) {
      const links = [...group.querySelectorAll('[data-words]')];
      for (const link of links) {
        link.hidden = !(link.querySelector('b').textContent.toLowerCase() + ' ' + link.dataset.words).includes(value);
      }
      group.hidden = links.every(link => link.hidden);
      group.open = value ? !group.hidden : group.contains(current);
    }
    empty.hidden = groups.some(group => !group.hidden);
    if (!value) locate();
  }

  filter.hidden = false;
  search.addEventListener('input', update);
  window.addEventListener('hashchange', () => {
    if (location.hash === '#word-map' && !search.value) locate();
  });
  update();
})();
