/* 名录与详情页的公共辅助：实景照片加载失败（离线/图床不可达）时静默隐藏
   图片、保留 emoji 与文字视觉。事件委托，动态插入的图同样生效。 */
'use strict';

(() => {
  const mark = event => {
    const media = event.target && event.target.closest && event.target.closest('.heritage-media');
    if (media) media.classList.add('is-off');
  };
  document.addEventListener('error', mark, true);
})();
