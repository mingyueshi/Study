'use strict';

(() => {
  // 示意图坐标，水面依次低于两个小拱、穿过外侧小拱、穿过全部小拱。
  const levels = {
    low: {height: 230, label: '低水位', wet: 0},
    middle: {height: 161, label: '水位上涨', wet: 2},
    high: {height: 132, label: '高水位', wet: 4},
  };

  function initial() {
    return {water: 'low', shoulder: 'open', sawOpen: false, sawSolid: false};
  }

  function step(state, key) {
    const next = {...state};
    if (Object.hasOwn(levels, key)) next.water = key;
    else if (key === 'open' || key === 'solid') next.shoulder = key;
    else return state;
    if (next.water === 'high') {
      if (next.shoulder === 'open') next.sawOpen = true;
      else next.sawSolid = true;
    }
    return next;
  }

  function describe({water, shoulder, sawOpen, sawSolid}) {
    const level = levels[water];
    const filled = shoulder === 'solid';
    const solved = sawOpen && sawSolid;
    let message;
    if (water === 'low') {
      message = filled ? '河水还在主拱下流，红色的石料已经让桥更重了。'
        : '看主拱两边的小拱，水再涨一些，先碰到哪两个？';
    } else if (water === 'middle') {
      message = filled ? '红色的石料挡住了两侧较低的开口，试着把四个孔都留出来。'
        : '靠近岸边的两个小拱先过水了，再涨一些会怎样？';
    } else if (filled) {
      message = solved ? '水位相同，填石让桥更重，水也只剩主拱这一条路。'
        : '现在只有主拱过水。保持高水位，留出四个小拱再看。';
    } else {
      message = solved ? '水位相同，留出四个小拱既减少了石料，又多了四处过水空间。'
        : '现在四个小拱都能过水了。保持高水位，试着用石料填实。';
    }
    return {
      message, solved, pressed: [water, shoulder],
      readings: [level.label, filled ? '桥肩填石加重' : '桥肩留孔减重', '过水小拱 ' + (filled ? 0 : level.wet) + ' 个'],
    };
  }

  function draw(svg, state) {
    const offset = levels[state.water].height - levels.low.height;
    svg.querySelector('[data-river]').setAttribute('transform', 'translate(0 ' + offset + ')');
    svg.querySelector('[data-blocks]').setAttribute('opacity', state.shoulder === 'solid' ? '1' : '0');
  }

  const model = {initial, step, describe, draw};
  if (typeof module !== 'undefined') module.exports = model;
  else window.WorksModel = model;
})();
