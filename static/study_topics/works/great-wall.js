/* 两个山头固定，分别比较选线和墙身纹理。 */
'use strict';

(() => {
  const initial = () => ({
    route: 'ridge', material: 'stone', lens: false,
    valleySeen: false, stoneSeen: false, earthSeen: false,
  });

  function step(state, key) {
    const next = { ...state };
    switch (key) {
      case 'straight':
      case 'ridge':
        next.route = key;
        break;
      case 'earth':
      case 'stone':
        next.material = key;
        break;
      case 'lens':
        next.lens = !state.lens;
        break;
      default:
        return state;
    }
    if (next.route === 'straight') next.valleySeen = true;
    if (next.lens) next[next.material + 'Seen'] = true;
    return next;
  }

  function describe(state) {
    const { route, material, lens, valleySeen, stoneSeen, earthSeen } = state;
    const stone = material === 'stone';
    const ridge = route === 'ridge';
    let message;
    if (lens) {
      const clue = stone ? '石块之间有横缝，也有上下错开的竖缝。' : '一层土压实后再铺下一层，墙上留下横向的层纹。';
      if (!stoneSeen || !earthSeen) {
        message = clue + (stone ? '换成夯土墙找找竖缝。' : '换成石砌墙看看石缝。');
      } else {
        message = clue + (valleySeen ? '遮住材料名，能指着纹理认出来吗？' : '收起放大镜，再看看直穿山谷要翻几次坡。');
      }
    } else if (!ridge) {
      message = '红虚线把两座山头直接连起来。墙脚要贴着地面，沿着墙走，哪里要下坡再上坡？';
    } else if (!valleySeen) {
      message = '从左边的大楼台沿墙走到右边的大楼台。换成直穿山谷，脚下的路也更平吗？';
    } else {
      message = '绕着山脊走能避开深谷，可是运料上山也费力。放大墙身，看看用了什么材料。';
    }
    return {
      readings: [
        ridge ? '山脊线 · 绕过深谷' : '直穿线 · 先下后上',
        stone ? '石砌墙' : '夯土墙',
        '已放大 ' + (Number(stoneSeen) + Number(earthSeen)) + ' / 2 种墙身',
      ],
      message,
      solved: valleySeen && stoneSeen && earthSeen,
      labels: { lens: lens ? '收起放大镜' : '放大墙身' },
      pressed: [route, material],
    };
  }

  function draw(svg, state) {
    const show = (name, visible) => svg.querySelector('#gw-' + name).setAttribute('opacity', visible ? 1 : 0);
    show('ridge', state.route === 'ridge');
    show('straight', state.route === 'straight');
    show('lens', state.lens);
    show('earth', state.material === 'earth');
    svg.querySelector('#gw-wall').setAttribute('stroke', 'url(#gw-' + state.material + '-texture)');
  }

  const model = { initial, step, draw, describe };
  if (typeof window !== 'undefined') window.WorksModel = model;
  if (typeof module !== 'undefined') module.exports = model;
})();
