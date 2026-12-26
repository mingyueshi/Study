/* 只记录前台实际进入视口的课程单元。浏览是单独的记录，不触发判分、复习或奖励。 */
'use strict';

(() => {
  const marker = document.querySelector('[data-tree-visit]');
  if (!marker || !window.IntersectionObserver) return;
  const {treeVisit, owner, root} = marker.dataset;
  const csrf = marker.querySelector('[name=csrfmiddlewaretoken]').value;
  const pending = new Set(), saved = new Map();
  const visible = new Set();
  let reference = marker.dataset.reference;

  async function record() {
    if (document.visibilityState !== 'visible' || !visible.size || !reference) return;
    const current = reference;
    // 页面内只减少重复请求，日期和唯一性最终由服务端决定。
    const today = new Date(Date.now() + 8 * 3600000).toISOString().slice(0, 10);
    if (pending.has(current) || saved.get(current) === today) return;
    pending.add(current);
    try {
      const response = await fetch(treeVisit, {
        method: 'POST', credentials: 'same-origin', keepalive: true, referrerPolicy: 'origin',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf},
        body: JSON.stringify({owner, root, reference: current}),
      });
      if (response.ok) saved.set(current, (await response.json()).day);
    } catch {
      // 掉线不打断学习。恢复网络时只重试仍在浏览的单元。
    } finally {
      pending.delete(current);
    }
  }

  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting && entry.intersectionRatio >= 0.01) visible.add(entry.target);
      else visible.delete(entry.target);
    }
    record();
  }, {threshold: 0.01});
  const outline = document.querySelector('[data-tree-outline]');
  if (outline) {
    // 拼写翻卡、听拼、词墙和构词卡可以原地换家族。目录大类和搜索结果不是课程。
    const watchBranch = () => {
      observer.disconnect();
      visible.clear();
      const branch = outline.querySelector('[data-branch-id][aria-current="true"]');
      const words = branch?.parentElement.querySelector(':scope > .tree-node-words');
      reference = words ? branch.dataset.branchId : '';
      if (!reference) return;
      observer.observe(words);
      document.querySelectorAll('#tree-panel, [data-family-memory]').forEach(node => observer.observe(node));
    };
    new MutationObserver(watchBranch).observe(outline, {subtree: true, attributeFilter: ['aria-current']});
    if (!document.getElementById('tree-results') || outline.querySelector('[data-tree-word][aria-current]')) {
      watchBranch();
    }
  } else {
    const content = {
      family: '.pedigree, #tree-panel',
      contrast: '.contrast-pair, [data-contrast-quiz]',
      lab: '[data-lab-result="valid"], [data-lab-demo]',
      compound: '[data-compound-result="valid"], [data-split-at]',
    };
    const watchLesson = () => document.querySelectorAll(content[root]).forEach(node => observer.observe(node));
    // 搜索结果下方可能是默认家谱或辨析组。只有进入具体课或点选其中的内容才计浏览。
    if (marker.hasAttribute('data-search-only')) {
      document.querySelector('.word-lesson').addEventListener('click', watchLesson, {once: true});
    } else watchLesson();
  }
  document.addEventListener('visibilitychange', record);
  window.addEventListener('online', record);
})();
