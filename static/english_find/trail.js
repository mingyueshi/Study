'use strict';

(() => {
  const root = document.querySelector('#trail');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-trail-item]')];
  const scenes = [...root.querySelectorAll('[data-trail-scene]')];
  const stop = () => root.dispatchEvent(new CustomEvent('sp:stop', {bubbles: true}));

  function show(index) {
    stop();
    items.forEach((item, i) => item.setAttribute('aria-pressed', String(i === index)));
    scenes.forEach((scene, i) => { scene.hidden = i !== index; });
  }

  function read(area) {
    const button = area.querySelector('[data-sp-say]');
    button.focus();
    button.click();
  }

  scenes.forEach((scene, index) => {
    const get = name => scene.querySelector('[data-trail-' + name + ']');
    const aim = get('aim');
    const grid = get('grid');
    const feedback = get('feedback');
    const ring = get('ring');
    // 从定位圈读取原图百分比。缩放、切换阅读字号后不用重新计算目标。
    const [x, y, w, h] = ['left', 'top', 'width', 'height'].map(key => parseFloat(ring.style[key]));
    const options = get('options');

    function tiles(visible) {
      get('tiles').setAttribute('aria-pressed', String(visible));
      grid.hidden = !visible;
      aim.hidden = visible;
    }

    function reset() {
      stop();
      tiles(false);
      items[index].removeAttribute('data-done');
      for (const name of ['reset', 'ring', 'solve', 'found', 'investigate', 'fact', 'line', 'actions']) {
        get(name).hidden = true;
      }
      for (const name of ['tiles', 'help', 'open', 'options', 'preview']) get(name).hidden = false;
      for (const button of grid.children) button.removeAttribute('data-missed');
      feedback.textContent = get('check').textContent = scene.querySelector('[data-sp-audio]').textContent = '';
    }

    function found(assisted) {
      aim.hidden = grid.hidden = get('tiles').hidden = get('help').hidden = get('solve').hidden = true;
      get('preview').hidden = true;
      ring.hidden = get('reset').hidden = get('found').hidden = get('investigate').hidden = false;
      feedback.textContent = assisted ? '看圈里的位置，再读一遍。' : '找对了！现在可以说找到了。';
      read(get('found'));
    }

    function miss() {
      feedback.textContent = '再找一找。还没找到，可以说 I’m still looking.';
    }

    aim.addEventListener('click', event => {
      if (!event.detail) {
        tiles(true);
        grid.firstElementChild.focus();
        return;
      }
      const bounds = aim.getBoundingClientRect();
      const px = (event.clientX - bounds.left) * 100 / bounds.width;
      const py = (event.clientY - bounds.top) * 100 / bounds.height;
      if (px >= x && px <= x + w && py >= y && py <= y + h) found(false);
      else miss();
    });

    // 九宫格按动物主体所在区域判断，边界穿过动物时也接受覆盖主体的相邻格。
    const labels = ['左上', '中上', '右上', '左侧中间', '正中', '右侧中间', '左下', '中下', '右下'];
    labels.forEach((label, i) => {
      const cell = document.createElement('button');
      cell.type = 'button';
      cell.textContent = i + 1;
      cell.setAttribute('aria-label', (i + 1) + '，' + label);
      const left = (i % 3) * 100 / 3;
      const top = Math.floor(i / 3) * 100 / 3;
      const width = Math.max(0, Math.min(x + w, left + 100 / 3) - Math.max(x, left));
      const height = Math.max(0, Math.min(y + h, top + 100 / 3) - Math.max(y, top));
      cell.addEventListener('click', () => {
        if (width * height >= w * h * .2) found(false);
        else {
          cell.setAttribute('data-missed', '');
          miss();
        }
      });
      grid.append(cell);
    });
    get('tiles').addEventListener('click', () => {
      tiles(grid.hidden);
      if (!grid.hidden) grid.firstElementChild.focus();
    });
    get('help').addEventListener('click', () => {
      feedback.textContent = get('help').dataset.trailHelp;
      get('solve').hidden = false;
    });
    get('solve').addEventListener('click', () => found(true));
    get('open').querySelector('button').addEventListener('click', () => {
      stop();
      get('open').hidden = true;
      get('fact').hidden = false;
      options.firstElementChild.focus();
    });
    for (const option of options.children) {
      option.addEventListener('click', () => {
        if (option.dataset.trailChoice !== 'yes') {
          get('check').textContent = '再读一遍记录，看看问的是哪条信息。';
          return;
        }
        options.hidden = true;
        get('check').textContent = '查清楚了！听听 found out 后面接了什么。';
        get('line').hidden = get('actions').hidden = false;
        items[index].setAttribute('data-done', '');
        read(get('line'));
      });
    }
    get('next').addEventListener('click', () => {
      const next = (index + 1) % scenes.length;
      show(next);
      items[next].focus();
    });
    get('reset').addEventListener('click', () => {
      reset();
      aim.focus();
    });
    items[index].addEventListener('click', () => show(index));
    get('tools').hidden = false;
    reset();
  });

  function follow() {
    const index = scenes.findIndex(scene => '#' + scene.id === location.hash);
    if (index < 0) return;
    show(index);
    scenes[index].scrollIntoView({block: 'start'});
  }
  root.querySelector('[data-trail-items]').hidden = false;
  root.querySelector('[data-trail-intro]').hidden = false;
  show(0);
  follow();
  window.addEventListener('hashchange', follow);
})();
