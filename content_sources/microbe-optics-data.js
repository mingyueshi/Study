/* 工具判断与分辨率游戏只使用预绘制的示意图。尺寸、出处统一读取五级缩放台。 */
'use strict';
const MicrobeOpticsData = {
  lessons: {
    'mm2-1': {
      title:'给图画展挑工具', prompt:'孩子读任务，家长挑出三种工具中最简单、又能看清指定轮廓的那一种。下一张交换角色。',
      limit:'这些图是放大后的插画。实际能分清什么，还和物体的对比度、细节间距以及成像方式有关。',source:'size',
    },
    'mm2-2': {
      title:'一团亮光，还是两颗亮点？', prompt:'先把同一张图放大四倍，再换一张细节更多的原图。两次操作，哪一次能看见中间的缝？',
      limit:'亮点图案模拟记录下来的细节。这里比较同一画面的两种清晰度，不代表某一台显微镜的真实成像。',source:'detail',
    },
    'mm2-3': {
      title:'一条线，三种读法', prompt:'家长指一个物体，孩子挑一个单位，先口算再点选。换了单位，线段的两头移动了吗？',
      limit:'每个物体各选一个代表值。线段只用来表示换单位前后的同一段长度，跨物体的大小对比请去下一课。',source:'size',
    },
  },
  missions:[
    {target:'hair',task:'看清白纸上的一根深色发丝',answer:'eye',reason:'发丝细却很长，在浅色背景上能看见一条线。要看表面小纹路，还需要更多细节。'},
    {target:'cell',task:'分清相邻的皮肤表层细胞',answer:'light',reason:'图里一个细胞宽约 30 微米。裸眼难以分清边界，普通光学显微镜能显示轮廓。'},
    {target:'virus',task:'分清直径约 100 纳米的病毒轮廓',answer:'electron',reason:'普通光学显微镜能分开的最小间距约 200 纳米。要看清图中这类小病毒的形状，电子显微镜更合适。'},
    {target:'bacteria',task:'区分长约 2 微米的杆状细菌和小圆点',answer:'light',reason:'图中细菌长约 2000 纳米，普通光学显微镜可以分辨它的粗略外形。'},
  ],
  tools:{eye:'肉眼', light:'普通光学显微镜', electron:'电子显微镜'},
  units:{mm:{name:'毫米',nm:1000000}, um:{name:'微米',nm:1000}, nm:{name:'纳米',nm:1}},
};
if(typeof module!=='undefined') module.exports=MicrobeOpticsData;
if(typeof window!=='undefined') window.MicrobeOpticsData=MicrobeOpticsData;
