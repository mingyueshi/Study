/* 阶梯分区和实景素材分别复用地形与实景图册数据。 */
(() => {
  'use strict';
  const list = document.getElementById('landscape-steps');
  const {esc} = window.GMShared;
  const assetBase = new URL('.', document.currentScript.src);
  const photos = new Map(window.GM_MEDIA.map(item => [item.id, item]));
  const stepPhotos = list.dataset.stepPhotos.split(' ');

  function showPhoto(id) {
    const entry = photos.get(id);
    const photo = entry?.images?.[0];
    if (!photo) return '';
    const image = esc(new URL(photo.src, assetBase).href);
    return `<figure class="geo-guide-photo">
      <a class="geo-guide-photo-link" href="${image}" target="_blank" rel="noopener" aria-label="打开大图：${esc(entry.title)}">
        <img src="${image}" alt="${esc(photo.alt)}" loading="lazy" decoding="async">
      </a>
      <figcaption>
        <strong>${esc(entry.title)}</strong>
        <span>${esc(entry.caption)}</span>
        <small>${esc(entry.credit)} · <a href="${esc(entry.source)}" target="_blank" rel="noopener noreferrer">图源 ↗</a>${
          entry.license ? ` · <a href="${esc(entry.license)}" target="_blank" rel="noopener noreferrer">许可 ↗</a>` : ''
        }</small>
      </figcaption>
    </figure>`;
  }

  list.innerHTML = window.GM_STEPS.map(step => `
    <li style="--guide-step:${esc(step.color)}">
      <h3>${esc(step.name)}</h3>
      <strong>${esc(step.altitude)}</strong>
      <p>${esc(step.areas)}</p>
      ${showPhoto(stepPhotos[step.no - 1])}
    </li>`).join('');

  document.querySelectorAll('[data-landscape-photos]').forEach(group => {
    group.innerHTML = group.dataset.landscapePhotos.split(' ').map(showPhoto).join('');
  });
})();
