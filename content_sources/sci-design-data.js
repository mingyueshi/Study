/* 情境、读数条件和亲子提问。速度单位为米/秒，减速度大小单位为米/秒²。 */
(function () {
  'use strict';
  const data = {
    'su3-1': {
      title: '哪只足球先停下？',
      prompt: '家长选起步速度，孩子拖动时间。两只一样的球同时出发，第 2 秒时，哪只还在滚？',
      seconds: 4,
      deceleration: 1,
      groups: {
        kick: { label: '一起出发', initial: 'strong', options: [
          { id: 'light', label: '轻踢 · 2 米/秒', speed: 2 },
          { id: 'strong', label: '用力踢 · 4 米/秒', speed: 4 }
        ] },
        track: { label: '下方球道', initial: 'grass', options: [
          { id: 'grass', label: '长草地', deceleration: 2 },
          { id: 'ideal', label: '假如没有阻力', deceleration: 0 }
        ] }
      },
      feedback: {
        start: '现在脚已经离开了球。记住两只球的起步速度，每次拨快 1 秒，比比哪只球慢得更快。',
        rolling: '两只球都在减速。再过 1 秒，比比两只球的速度各减小了多少。',
        stopped: '先停下的球受到了更大的阻力。保持踢法不变，让下方球道没有阻力，再试一次。',
        ideal: '假如水平方向没有阻力，球会保持起步时的速度。试试轻踢，它还会一直滚吗？'
      },
      model: '水平球道示意。假设球滚动时，短草地上速度每秒减小 1 米/秒，长草地上每秒减小 2 米/秒，停下后不再移动。数字供比较，未经实测。',
      sources: [{ label: 'OpenStax · 匀变速运动', url: 'https://openstax.org/books/university-physics-volume-1/pages/3-4-motion-with-constant-acceleration' }]
    },
    'su3-4': {
      title: '坐上竹排，青山往哪儿走？',
      prompt: '家长看岸边的红亭，孩子看竹排上的小船夫。拨快几秒，再换个地方看。谁一直留在原位？',
      seconds: 5,
      raftSpeed: 2,
      groups: {
        view: { label: '站在哪儿看', initial: 'shore', options: [
          { id: 'shore', label: '站在岸上' }, { id: 'raft', label: '坐上竹排' }
        ] },
        boat: { label: '帆船相对岸', initial: 'same', options: [
          { id: 'slow', label: '1 米/秒', speed: 1 },
          { id: 'same', label: '2 米/秒', speed: 2 },
          { id: 'fast', label: '3 米/秒', speed: 3 }
        ] }
      },
      feedback: {
        start: '两船刚好并排。选好观察的位置，按「进 1 秒」，看红亭和两条船相对你怎么动。',
        shore: '岸上的人看到红亭和青山都没动，竹排向右走。',
        raft: '坐在竹排上，红亭和青山一起向左退。',
        slow: '帆船追不上竹排。竹排上的人会看到帆船往哪边移？',
        same: '帆船和竹排同向同速。拖动时间，看它们能不能一直并排。',
        fast: '帆船比竹排每秒多走 1 米。从竹排看，过 5 秒它会领先几米？'
      },
      model: '两船沿岸平行匀速向右行驶。竹排相对岸每秒走 2 米。画面按水平方向比较，速度读数都相对你选的位置。',
      sources: [{ label: 'OpenStax · 相对运动', url: 'https://openstax.org/books/university-physics-volume-1/pages/4-5-relative-motion-in-one-and-two-dimensions' }]
    },
    'su8-3': {
      title: '给林间小屋配一扇窗',
      prompt: '家长选房间，孩子当设计师。搭配窗面和窗框，看看两条要求能不能同时满足。',
      groups: {
        task: { label: '房间', initial: 'bird', options: [
          { id: 'bird', label: '观鸟屋', pane: 'transparent', needPane: '看清鸟的羽毛', frame: 'weather', needFrame: '淋雨后少保养' },
          { id: 'art', label: '画室', pane: 'diffuse', needPane: '透光又看不清外景', frame: 'grain', needFrame: '保留天然木纹' },
          { id: 'stars', label: '星空放映室', pane: 'blackout', needPane: '白天也能遮住光', frame: 'insulate', needFrame: '框的材料传热慢' }
        ] },
        pane: { label: '窗面', initial: 'frost', options: [
          { id: 'clear', label: '透明玻璃', properties: ['transparent'], note: '透明玻璃让光透过，窗外的鸟和树枝都看得清。' },
          { id: 'frost', label: '磨砂玻璃', properties: ['diffuse'], note: '磨砂玻璃把透过的光分散到许多方向。屋里仍然亮，外面的轮廓却模糊了。' },
          { id: 'panel', label: '遮光板', properties: ['blackout'], note: '不透光的整块板挡住了日光，也挡住了风景。' }
        ] },
        frame: { label: '窗框', initial: 'wood', options: [
          { id: 'wood', label: '原木', properties: ['grain', 'insulate'], note: '原木有天然纹路，传热比铝慢。没做防护的木头淋雨受潮后容易变形。' },
          { id: 'pvc', label: '塑料', properties: ['weather', 'insulate'], note: '这种塑料窗框耐水，传热比铝慢，但没有天然木纹。' },
          { id: 'aluminum', label: '铝合金', properties: ['weather'], note: '铝合金窗框耐用，淋雨后好打理。金属传热快，实际窗框常加隔热条。' }
        ] }
      },
      success: '两条都满足了！换个房间，能保留哪一件材料？',
      retry: '还差一点，试着只换掉没满足要求的那一件。',
      bothMissing: '先挑窗面，留意屋里的光，再选窗框。',
      model: '只比较图中样品。塑料指硬质 PVC，铝框未加隔热条，遮光板按完全盖住窗口演示。实际选窗还要考虑结构、密封和安全。',
      sources: [
        { label: '美国能源部 · 窗框材料', url: 'https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/measure_guide_windows.pdf#page=25' },
        { label: '伊利诺伊大学 · 玻璃透光与散射', url: 'https://matse1.matse.illinois.edu/ceramics/prin.html' }
      ]
    }
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = data;
  else window.SciDesignData = data;
})();
