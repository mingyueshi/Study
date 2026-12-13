/* 三档来水只作定性对比。先示踪内江，再看水能否越过飞沙堰。 */
(() => {
  'use strict';

  const flow = {
    low: { name: '少水', width: 50, message: '来水较少，河滩露了出来。沿着内江找一找，水从哪里进农田？' },
    normal: { name: '平水', width: 72, message: '在鱼嘴处分两路。请先找下方的内江，两次追踪都从这里走。' },
    high: { name: '丰水', width: 99, message: '留意飞沙堰上方。水漫过低堰，能把部分泥沙带到哪里？' },
  };

  function initial() {
    return { water: 'normal', route: '', field: false, spill: false, message: flow.normal.message };
  }

  function step(s, key) {
    if (Object.hasOwn(flow, key)) {
      return { ...s, water: key, route: '', message: flow[key].message };
    }
    if (key === 'spill' && s.water !== 'high') {
      return {
        ...s, route: 'blocked',
        message: '这滴水已进内江，但图中的水还没漫过飞沙堰。换一种来水条件，再追一次。',
      };
    }
    if (key !== 'field' && key !== 'spill') return s;
    const message = key === 'field'
      ? '这滴水沿内江穿过宝瓶口，到了田边。'
      : '这滴水从内江越过飞沙堰，回到了外江。';
    const both = key === 'field' ? s.spill : s.field;
    return {
      ...s, route: key, [key]: true,
      message: message + (both ? '两滴水在哪儿分开？请用手指出来。' : '换个人带路，再追另一滴。'),
    };
  }

  function describe(s) {
    const path = {
      field: '内江 → 宝瓶口 → 农田', spill: '内江 → 飞沙堰 → 外江',
      blocked: '到堰前，未溢流', '': '从左向右看水流',
    };
    return {
      readings: [flow[s.water].name, path[s.route], `追到终点 ${Number(s.field) + Number(s.spill)} / 2`],
      message: s.message, solved: s.field && s.spill,
      pressed: [s.water, ...(!s.route || s.route === 'blocked' ? [] : [s.route])],
    };
  }

  function draw(svg, s) {
    const element = name => svg.querySelector('#djy-' + name);
    const visible = (name, show) => { element(name).style.opacity = show ? '1' : '0'; };
    const high = s.water === 'high';
    element('rivers').setAttribute('stroke-width', flow[s.water].width);
    visible('overflow', high);
    visible('common', s.route !== '');
    visible('blocked', s.route === 'blocked');
    // 在丰水模式追完两滴后可比较两条路径，换到少水或平水时不再画越堰路线。
    const showField = s.route === 'field' || (s.route === 'spill' && s.field);
    const showSpill = high && (s.route === 'spill' || (s.route === 'field' && s.spill));
    visible('field', showField);
    visible('spill', showSpill);
    visible('upstream', !s.route);
    visible('field-arrow', !showField);
    visible('outer-arrow', !showSpill);
    visible('overflow-arrow', !showSpill);
  }

  const model = { initial, step, describe, draw };
  if (typeof window !== 'undefined') window.WorksModel = model;
  if (typeof module !== 'undefined') module.exports = model;
})();
