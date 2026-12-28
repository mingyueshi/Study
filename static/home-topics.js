(() => {
  'use strict';
  const grid = document.getElementById('home-topics');
  const more = document.getElementById('more-topics');
  const count = document.getElementById('topic-count');
  if (!grid || !more || !window.fetch) return;

  const batches = [];
  function appendBatch(batch) {
    const template = document.createElement('template');
    template.innerHTML = batch.html;
    const first = template.content.querySelector('.module-card');
    if (!first) throw new Error('专题批次为空');
    grid.append(template.content);
    batches.push(batch);
    const shown = grid.querySelectorAll('.module-card').length;
    count.textContent = shown === batch.total
      ? `已显示全部 ${shown} 个专题`
      : `已显示 ${shown} / ${batch.total} 个专题`;
    if (batch.next_url) more.href = batch.next_url;
    return first;
  }

  // 只恢复此历史条目已经请求过的批次，让前进和后退沿用原来的滚动位置。
  for (const batch of history.state?.homeTopicPages || []) appendBatch(batch);
  if (batches.at(-1)?.next_url === '') {
    more.remove();
    return;
  }

  let scrolled = false;
  let loading = false;
  let failed = false;
  const observer = typeof IntersectionObserver === 'function' ? new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) loadMore();
  }, {rootMargin: '0px 0px 240px'}) : null;

  async function loadMore(manual = false) {
    if (loading || !more.isConnected) return;
    loading = true;
    observer?.disconnect();
    more.setAttribute('aria-disabled', 'true');
    count.textContent = '正在加载更多专题…';
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(more.href, {
        headers: {Accept: 'application/json'},
        signal: controller.signal,
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const batch = await response.json();
      const first = appendBatch(batch);
      if (manual || document.activeElement === more) first.focus();
      if (!batch.next_url) more.remove();
      failed = false;
      try {
        history.replaceState({...history.state, homeTopicPages: batches}, '');
      } catch {
        // 浏览器限制写入历史时，当前列表仍可继续浏览。
      }
    } catch {
      failed = true;
      count.textContent = '加载失败，请点击「加载更多专题」重试。';
    } finally {
      clearTimeout(timeout);
      loading = false;
      more.removeAttribute('aria-disabled');
      if (scrolled && !failed && more.isConnected) observer?.observe(more);
    }
  }

  function startObserving() {
    if (window.scrollY <= 0) return;
    // 学科切换和搜索会定位到专题区，等读者继续下滚再取下一批。
    if (location.hash === '#modules-title' && grid.closest('section').getBoundingClientRect().top >= 0) return;
    window.removeEventListener('scroll', startObserving);
    scrolled = true;
    if (!loading && !failed && more.isConnected) observer.observe(more);
  }

  more.textContent = '加载更多专题';
  more.addEventListener('click', event => {
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    loadMore(true);
  });
  if (observer) window.addEventListener('scroll', startObserving, {passive: true});
})();
