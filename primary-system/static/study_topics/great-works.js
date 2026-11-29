/* 实景照片加载失败（离线/图床不可达）时静默隐藏图片容器，保留文字内容。
   事件委托（捕获阶段），动态插入的图片同样生效。 */
'use strict';

(() => {
  const mark = event => {
    const media = event.target && event.target.closest && event.target.closest('.works-media');
    if (media) media.classList.add('is-off');
  };
  document.addEventListener('error', mark, true);
})();
