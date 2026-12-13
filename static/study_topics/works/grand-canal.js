/* 两侧水面标高取自大运河档案的推理题。每次调水一步，船只随所在水面移动。 */
(() => {
  'use strict';

  const ends = { left: 2, right: 5 };
  const names = { left: '左', right: '右' };

  function initial() {
    return {
      boat: 'left', level: ends.left, gate: null, target: 'right', solved: false,
      message: '船在左边。先比较三处水面的高度，哪道闸门能打开？',
    };
  }

  function step(s, key) {
    const say = message => ({ ...s, message });
    if (key === 'left' || key === 'right') {
      if (s.gate === key) {
        return { ...s, gate: null, message: '两扇闸门都关好了。船在哪里？接下来要调哪一段的水位？' };
      }
      const gap = Math.abs(s.level - ends[key]);
      if (gap) {
        return say(`这扇门两边还差 ${gap} 米，不能开。要让闸室水面${key === 'right' ? '升高' : '降低'}才会齐平。`);
      }
      return { ...s, gate: key, message: `${names[key]}边的水面和闸室齐平，${names[key]}闸打开了。船能朝目标前进吗？` };
    }

    if (key === 'fill' || key === 'drain') {
      if (s.gate) return say(`${names[s.gate]}闸还开着，闸室和河道相通。先关好门再调水。`);
      const level = s.level + (key === 'fill' ? 1 : -1);
      if (level < ends.left || level > ends.right) {
        return say(`闸室已经到了这次实验的${key === 'fill' ? '最高' : '最低'}水位。看一看，哪边能开门？`);
      }
      const gap = Math.abs(level - ends[s.target]);
      const motion = key === 'fill' ? '升高' : '降低';
      const message = s.boat !== 'inside'
        ? `闸室水面${motion}了，船还在外面。让水面跟船所在的一侧齐平，船才能进闸。`
        : `船随水面${motion}了 1 米，${gap ? '和出口还差 ' + gap + ' 米' : '已经与出口齐平'}。`;
      return { ...s, level, message };
    }

    if (key === 'sail') {
      const entering = s.boat !== 'inside';
      const side = entering ? s.boat : s.target;
      if (s.gate !== side) {
        return say(`船要从${names[side]}边${entering ? '进' : '出'}闸。先看水面是否齐平，再打开${names[side]}闸。`);
      }
      if (entering) {
        return { ...s, boat: 'inside', message: '船已停在两道闸门之间。现在直接调水，水会从哪里跑掉？' };
      }
      const outbound = side === 'right';
      return {
        ...s, boat: side, solved: true, target: outbound ? 'left' : 'right',
        message: outbound
          ? '运粮船到了！请指出刚才升高了 3 米的是什么。交换角色，试试返航。'
          : '船回到了低水位一侧！请小船长讲讲，返航时哪一步和去程相反？',
      };
    }
    return s;
  }

  function describe(s) {
    const location = s.boat === 'inside' ? '闸室内' : names[s.boat] + '侧';
    return {
      readings: [`船在${location}`, `闸室 ${s.level} 米`, s.gate ? names[s.gate] + '闸开' : '双闸关', `目标 · ${names[s.target]}侧 ${ends[s.target]} 米`],
      message: s.message, solved: s.solved,
      labels: {
        left: s.gate === 'left' ? '关左闸' : '开左闸',
        right: s.gate === 'right' ? '关右闸' : '开右闸',
        sail: s.boat === 'inside' ? '驶出闸室' : s.boat === 'right' ? '返航进闸' : '驶入闸室',
      },
    };
  }

  function draw(svg, s) {
    const element = name => svg.querySelector('#gc-' + name);
    const lift = level => (ends.left - level) * 30;
    const x = { left: 0, inside: 280, right: 560 }[s.boat];
    const y = lift(s.boat === 'inside' ? s.level : ends[s.boat]);
    element('ship').style.transform = `translate(${x}px, ${y}px)`;
    element('pool').style.transform = `translateY(${lift(s.level)}px)`;
    element('level').textContent = `闸室 ${s.level} 米`;
    for (const side of ['left', 'right']) {
      const open = s.gate === side;
      element(side).style.opacity = open ? '0' : '1';
      element(side + '-label').textContent = names[side] + (open ? '闸开' : '闸关');
      element(side + '-sign').setAttribute('fill', open ? '#135d4b' : '#823b25');
    }
  }

  const model = { initial, step, describe, draw };
  if (typeof window !== 'undefined') window.WorksModel = model;
  if (typeof module !== 'undefined') module.exports = model;
})();
