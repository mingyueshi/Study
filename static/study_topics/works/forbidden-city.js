/* 只跟踪同一滴水。堵塞发生在台边，不会把已经通过的水拉回上游。 */
'use strict';

(() => {
  const initial = () => ({
    position: 'dry', blocked: false, axis: false,
    sawPool: false, reachedCanal: false,
  });

  function step(state, key) {
    const next = { ...state };
    switch (key) {
      case 'rain':
        next.position = 'terrace';
        break;
      case 'next':
        if (state.position === 'terrace') next.position = 'outlet';
        else if (state.position === 'outlet' && !state.blocked) next.position = 'ground';
        else if (state.position === 'ground') next.position = 'canal';
        break;
      case 'outlet':
        next.blocked = !state.blocked;
        break;
      case 'axis':
        next.axis = !state.axis;
        break;
      default:
        return state;
    }
    if (next.position === 'outlet' && next.blocked) next.sawPool = true;
    if (next.position === 'canal') next.reachedCanal = true;
    return next;
  }

  function describe(state) {
    const { position, blocked, axis, sawPool, reachedCanal } = state;
    const place = { dry: '还没下雨', terrace: '台面', outlet: '台边', ground: '台下', canal: '沟渠' };
    const pooled = position === 'outlet' && blocked;
    const solved = sawPool && reachedCanal;
    let message;
    if (position === 'dry') {
      message = blocked ? '排水口被落叶堵住了。下一场雨，猜猜哪儿会积水？' : '找找台边的石雕。下一场雨，看看台面上的一滴水会去哪儿。';
    } else if (position === 'terrace') {
      message = '雨落在台面上，顺着微微的坡度流动。下一站会在台阶中央，还是台面边缘？';
    } else if (pooled) {
      message = '水被落叶挡住，在台边积成一小摊。疏通排水口，看看这滴水能不能继续走。';
    } else if (position === 'outlet') {
      message = '水到了台边的排水口。找找石雕的出水处，跟着水滴看看台下还需要什么。';
    } else if (position === 'ground') {
      message = blocked ? '这滴水已经到了台下。现在堵住出口，它还能沿着院子的坡度走吗？'
        : '水从石雕口流到了台下。院子里还有坡度，接下来水会流向哪里？';
    } else if (!solved) {
      message = blocked ? '这滴水已经流进沟渠。再下一场雨，看看堵住的排水口会让新来的水停在哪里。'
        : '水沿着地面流进沟渠。堵住台边排水口，再下一场雨，哪儿会积水？';
    } else {
      message = axis ? '对比中央的红虚线与蓝色水路，为什么水会往侧边走？' : '水流进了沟渠。打开中轴线，让孩子指着图讲讲两条路线有什么不同。';
    }
    return {
      readings: [
        pooled ? '台边积水' : place[position],
        blocked ? '排水口堵塞' : '排水口畅通',
        axis ? '红虚线 · 中轴' : '中轴线已隐藏',
      ],
      message, solved,
      disabled: position === 'dry' || position === 'canal' || pooled ? ['next'] : [],
      labels: {
        outlet: blocked ? '疏通排水口' : '堵住排水口',
        axis: axis ? '隐藏中轴线' : '看中轴线',
      },
    };
  }

  function draw(svg, state) {
    const { position, blocked, axis } = state;
    const show = (name, visible) => svg.querySelector('#fc-' + name).setAttribute('opacity', visible ? 1 : 0);
    const atEdge = position === 'outlet';
    const below = position === 'ground' || position === 'canal';
    show('axis', axis);
    show('leaves', blocked);
    show('rain', position === 'terrace');
    show('pool', atEdge && blocked);
    show('terrace-path', atEdge || below);
    show('spout-path', below);
    show('ground-path', position === 'canal');
    show('drop', position !== 'dry');
    const points = {
      dry: [450, 167], terrace: [450, 167], outlet: [596, 179],
      ground: [659, 244], canal: [747, 266],
    };
    const [x, y] = points[position];
    svg.querySelector('#fc-drop').setAttribute('transform', 'translate(' + x + ' ' + y + ')');
  }

  const model = { initial, step, draw, describe };
  if (typeof window !== 'undefined') window.WorksModel = model;
  if (typeof module !== 'undefined') module.exports = model;
})();
