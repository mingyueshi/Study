/* 找动物。图片始终显示完整原图，取景框、点击位置和键盘光标共用百分比坐标。 */
'use strict';

(() => {
  const menu = document.querySelector('[data-lk-animals]');
  if (!menu) return;
  const tabs = [...menu.querySelectorAll('[data-lk-animal]')];
  const scenes = [...document.querySelectorAll('[data-lk-find]')];
  const stopReading = () => menu.dispatchEvent(new CustomEvent('lk:stop', {bubbles: true}));

  function select(index) {
    stopReading();
    scenes.forEach((scene, i) => { scene.hidden = index !== i; });
    tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', String(index === i)));
  }

  scenes.forEach((scene, index) => {
    const get = selector => scene.querySelector(selector);
    const picture = get('[data-lk-landscape]');
    const ring = get('[data-lk-ring]');
    const cursor = get('[data-lk-cursor]');
    const status = get('[data-lk-find-status]');
    const intro = status.textContent;
    const hint = get('[data-lk-hint]');
    const clue = get('[data-lk-clue]');
    const [left, top, width, height] = ['left', 'top', 'width', 'height'].map(key => parseFloat(ring.style[key]));
    let x, y;

    function display(found, message) {
      stopReading();
      ring.hidden = !found;
      cursor.hidden = true;
      get('[data-lk-found]').hidden = !found;
      get('[data-lk-not-found]').hidden = found;
      get('[data-lk-tools]').hidden = found;
      get('[data-lk-again]').hidden = !found;
      get('[data-lk-audio]').textContent = '';
      status.textContent = message;
      hint.setAttribute('aria-expanded', 'false');
      clue.hidden = true;
      picture.setAttribute('aria-disabled', String(found));
      x = y = 50;
    }

    function move(nextX, nextY) {
      x = nextX;
      y = nextY;
      cursor.style.left = x + '%';
      cursor.style.top = y + '%';
      cursor.hidden = false;
    }

    picture.addEventListener('keydown', event => {
      if (!ring.hidden) return;
      const delta = {ArrowLeft: [-10, 0], ArrowRight: [10, 0], ArrowUp: [0, -10], ArrowDown: [0, 10]}[event.key];
      if (!delta) return;
      event.preventDefault();
      move(Math.min(95, Math.max(5, x + delta[0])), Math.min(95, Math.max(5, y + delta[1])));
    });
    picture.addEventListener('focus', () => {
      if (ring.hidden && picture.matches(':focus-visible')) move(x, y);
    });
    picture.addEventListener('click', event => {
      if (!ring.hidden) return;
      const rect = picture.getBoundingClientRect();
      if (event.detail) move((event.clientX - rect.left) * 100 / rect.width, (event.clientY - rect.top) * 100 / rect.height);
      // 在小图上也给手指留出一点余量。
      const dx = Math.max(6, (44 - width * rect.width / 100) / 2) * 100 / rect.width;
      const dy = Math.max(6, (44 - height * rect.height / 100) / 2) * 100 / rect.height;
      const horizontal = x < left - dx ? '右' : x > left + width + dx ? '左' : '';
      const vertical = y < top - dy ? '下' : y > top + height + dy ? '上' : '';
      if (horizontal || vertical) {
        move(x, y);
        status.textContent = '还差一点，往' + horizontal + vertical + '方再找找。';
      } else {
        display(true, '找到了！' + status.dataset.found);
      }
    });

    tabs[index].addEventListener('click', () => select(index));
    hint.addEventListener('click', () => {
      clue.hidden = !clue.hidden;
      hint.setAttribute('aria-expanded', String(!clue.hidden));
    });
    get('[data-lk-show]').addEventListener('click', () => {
      display(true, '看白圈里。' + status.dataset.found);
      get('[data-lk-found] button').focus({preventScroll: true});
      picture.scrollIntoView({block: 'nearest'});
    });
    get('[data-lk-restart]').addEventListener('click', () => {
      display(false, intro);
      picture.focus();
    });
    get('[data-lk-next-animal]').addEventListener('click', () => {
      const next = (index + 1) % scenes.length;
      select(next);
      tabs[next].focus();
    });
    display(false, intro);
  });
  select(0);
  menu.hidden = false;
})();
