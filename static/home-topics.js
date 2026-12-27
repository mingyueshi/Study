(() => {
  'use strict';
  const grid = document.getElementById('home-topics');
  const more = document.getElementById('more-topics');
  const count = document.getElementById('topic-count');
  const batches = [...grid.querySelectorAll('template')];
  if (!batches[0]?.content) return;

  // 返回学习广场时先还原列表高度，让浏览器恢复原来的滚动位置。
  let loaded = 1;
  function appendBatch(focusFirst = false) {
    const batch = batches.shift();
    const first = batch.content.querySelector('.module-card');
    batch.replaceWith(batch.content);
    loaded++;
    if (focusFirst) first.focus();
  }

  function updateCount() {
    if (batches.length) {
      count.textContent = `已显示 ${grid.querySelectorAll('.module-card').length} / ${count.dataset.total} 个专题`;
    } else {
      count.textContent = `已显示全部 ${count.dataset.total} 个专题`;
      more.remove();
    }
  }

  while (batches.length && loaded < history.state?.homeTopicBatches) appendBatch();
  updateCount();
  if (!batches.length) return;

  const observer = typeof IntersectionObserver === 'function' ? new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) loadMore();
  }, {rootMargin: '0px 0px 240px'}) : null;

  function loadMore(manual = false) {
    if (!batches.length) return;
    observer?.disconnect();
    appendBatch(manual || document.activeElement === more);
    updateCount();
    if (batches.length) observer?.observe(more);
    history.replaceState({...history.state, homeTopicBatches: loaded}, '');
  }

  more.textContent = '加载更多专题';
  more.addEventListener('click', event => {
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    loadMore(true);
  });
  observer?.observe(more);
})();
