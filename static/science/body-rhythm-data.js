/* 纸上模型。亮色轮廓、汗滴个数与夜间分格均为画图所用。 */
'use strict';
(() => {
  const labs = {
    immunity:{
      title:'给三幅防御图配旁白',
      prompt:'家长读线索，孩子选出对应的角色。下一张交换，再看看画面哪里变了。',
      limit:'图中只选三种防御工作。不同过程可以同时发生。星星代表能被识别的特征，颜色和大小都是示意。',
      source:'默沙东诊疗手册 · 免疫系统概述',
      url:'https://www.msdmanuals.com/home/immune-disorders/biology-of-the-immune-system/overview-of-the-immune-system',
    },
    skin:{
      title:'同样的汗，哪边先变少？',
      prompt:'两边起初有一样多的汗。往后走几格，再改变右边的空气湿度，比较还剩几滴。',
      limit:'只比较空气湿度。气温、风和经过的时间相同，假设没有新汗，也没有汗流走。汗滴和箭头用来讲原理，不能用来算降温幅度或真实速度。',
      source:'美国国家气象局 · 湿度和蒸发',
      url:'https://www.weather.gov/ama/heatindex',
    },
    sleep:{
      title:'追踪一整夜的睡眠',
      prompt:'拖动滑杆，让月亮走过一夜。孩子找一段深睡，家长再找一段快速眼动睡眠。哪一种在后半夜占的格子更多？',
      limit:'虚构的一晚。每格一样长，浅睡合并了非快速眼动睡眠的前两个阶段，省略短暂清醒。每晚的节奏会变，不能用这张图评价自己的睡眠。',
      source:'美国国家心肺血液研究所 · 睡眠阶段',
      url:'https://www.nhlbi.nih.gov/health/sleep/stages-of-sleep',
    },
  };
  const roles = {wall:'皮肤屏障',eat:'吞噬细胞',memory:'记忆细胞'};
  const scenes = [
    {answer:'wall',question:'哪一位紧密排列，挡在身体最外面？',
      alt:'小颗粒来到一排挨得很紧的扁平细胞上方。',
      hint:'指一指橘色细胞。它们一层挨着一层，像砌好的砖墙。',
      detail:'完整的皮肤能挡住许多外来物。橙色箭头被挡在表面了。'},
    {answer:'eat',question:'哪一位能改变形状，把小颗粒包到里面？',
      alt:'一个白细胞伸出两条弯曲的突起，正围住小颗粒。',
      hint:'看紫色细胞弯起来的边缘。小颗粒正被它围住。',
      detail:'小颗粒已经到了细胞里面。有些白细胞能包住并消化外来物，这叫吞噬。'},
    {answer:'memory',question:'哪一位在这次反应后留下来，帮助下次更快认出相同特征？',
      alt:'左图有一颗橙色星星，右图再次出现一颗。带相同标记的蓝色细胞跨过两幅图。',
      hint:'看左右两颗星星，它们的形状相同。什么能帮身体记住这个特征？',
      detail:'有些免疫细胞会留下来，帮助身体在以后遇到相同特征时更快应答。记住一种特征，不能保证认得所有外来物。'},
  ];
  const air = {
    dry:{label:'较干燥',remaining:[6,4,2,0]},
    humid:{label:'较潮湿',remaining:[6,5,4,3]},
  };
  const stages = {
    rem:{label:'快速眼动',detail:'眼球在闭着的眼皮下快速转动，大脑很活跃。'},
    light:{label:'浅睡',detail:'这里把刚入睡的阶段和稍深一点的睡眠画在同一排。'},
    deep:{label:'深睡',detail:'这是非快速眼动睡眠较深的阶段，在前半夜通常更多。'},
  };
  const night = [
    'light','light','deep','deep','deep','deep','light','rem',
    'light','light','deep','deep','deep','light','rem','rem',
    'light','light','deep','light','light','rem','rem','rem',
    'light','light','light','light','rem','rem','rem','rem',
  ];
  const data = {labs,roles,scenes,air,stages,night};
  if(typeof module!=='undefined') module.exports=data;
  else window.BodyRhythmData=data;
})();
