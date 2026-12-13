'use strict';

(() => {
  // 车沿桥隧纵剖面行驶，船迎面驶来。各站取自 hm-route 中的平路与坡道中点。
  const stops = [
    {x: 43, y: 110, angle: 0, ship: .64, label: '左侧桥面', note: '沿公路向右看，车要从哪座岛进入隧道？'},
    {x: 204, y: 190, angle: 48, ship: .79, label: '下坡段', note: '车沿第一座人工岛中的坡道向下开，乘客还能看见船吗？'},
    {x: 400, y: 270, angle: 0, ship: 1, label: '海床下方', note: '手指从船底往下移，穿过海水和海床，就能找到隧道里的车。'},
    {x: 596, y: 190, angle: -48, ship: 1.13, label: '上坡段', note: '车沿第二座人工岛中的坡道向上开。现在能说出两座岛的作用了吗？'},
    {x: 757, y: 110, angle: 0, ship: 1.27, label: '右侧桥面', note: '车回到桥面，船已驶过。请指一指车和船在哪儿上下交错。'},
  ];
  const last = stops.length - 1;
  const initial = () => ({scheme: 'tunnel', stop: 0, compared: false, crossed: false});

  function step(state, key) {
    if (key === 'low' || key === 'high' || key === 'tunnel') {
      if (state.scheme === key) return state;
      return {...state, scheme: key, stop: 0, compared: state.compared || key !== 'tunnel'};
    }
    if (key !== 'next' || state.scheme !== 'tunnel') return state;
    const stop = state.stop === last ? 0 : state.stop + 1;
    return {...state, stop, crossed: state.crossed || stop === last};
  }

  function describe({scheme, stop, compared, crossed}) {
    const solved = compared && crossed;
    if (scheme !== 'tunnel') {
      const low = scheme === 'low';
      return {
        pressed: [scheme], solved, disabled: ['next'],
        readings: low ? ['低桥方案', '桥下空间不足', '船待通行'] : ['高桥方案', '桥下空间足够', '桥塔超出限高'],
        message: low ? '看红叉旁的船桅。这座低桥下留的高度不够，大船过不去。'
          : '这座高桥让船过得去，桥塔却超过了图中为航空留出的限高线。',
      };
    }
    const finished = stop === last;
    let message = stops[stop].note;
    if (!compared && (stop === 0 || finished)) {
      message = finished ? '车船都通过了。再选低桥或高桥，比较一下别的方案遇到了什么难处。'
        : '试试低桥或高桥。既要让大船通过，又要给飞机留出空间，哪儿会卡住？';
    }
    return {
      pressed: [scheme], solved, message, labels: {next: finished ? '重新出发' : '车船前进'},
      readings: ['桥岛隧方案', '车在' + stops[stop].label, finished ? '船已通过' : stop < 2 ? '船正驶来' : '船在航道上'],
    };
  }

  function draw(svg, {scheme, stop}) {
    for (const key of ['low', 'high', 'tunnel']) {
      svg.querySelector('[data-scheme="' + key + '"]').setAttribute('visibility', key === scheme ? 'visible' : 'hidden');
    }
    const {x, y, angle, ship} = stops[stop];
    svg.querySelector('[data-car]').setAttribute('transform', 'translate(' + x + ' ' + y + ') rotate(' + angle + ') translate(0 -9)');
    svg.querySelector('[data-ship]').setAttribute('transform', 'translate(400 148) scale(' + ship + ')');
  }

  const model = {initial, step, describe, draw};
  if (typeof module !== 'undefined') module.exports = model;
  else window.WorksModel = model;
})();
