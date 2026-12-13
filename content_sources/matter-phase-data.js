/* 五室中的第一室。所有活动为屏幕示意，温度、气压为近似值。 */
'use strict';
(() => {
  const data = {
    states: {
      ice: {label:'固态冰',detail:'水分子在各自位置附近振动'},
      water: {label:'液态水',detail:'水分子彼此靠近，能换位置'},
      vapor: {label:'水蒸气',detail:'水分子相距很远，四处运动'},
    },
    routes: [
      {from:'ice',to:'water',name:'熔化',heat:'吸热',example:'屋檐下的冰柱滴下水来。'},
      {from:'water',to:'ice',name:'凝固',heat:'放热',example:'池塘表面的一层水冻成冰。'},
      {from:'water',to:'vapor',name:'汽化',heat:'吸热',example:'晾衣绳上，湿衣服的水分蒸发了。'},
      {from:'vapor',to:'water',name:'液化',heat:'放热',example:'清晨，空气中的水蒸气在草尖变成小露珠。'},
      {from:'ice',to:'vapor',name:'升华',heat:'吸热',example:'寒冷、干燥时，冰一直没化，仍能慢慢变小。'},
      {from:'vapor',to:'ice',name:'凝华',heat:'放热',example:'水蒸气遇到很冷的叶片，直接结成霜晶。'},
    ],
    lessons: {
      'mu1-1': {
        title:'让水换个模样',task:'孩子选起点，家长选终点。说出变化的名字，再按「反过来」看看回程。',
        model:'圆点代表水分子，重点看排列和间距。点「看下一帧」追踪带方形标记的分子。每幅图各有四个位置快照，第四帧后回到第一帧。各图比例不同，不能用来比较实际速度。气态间距已大幅缩小。水蒸气本身看不见。图里只画变化前后，直达路线表示不经过第三种状态。',
        refs:['phase','snow'],
      },
      'mu1-2': {
        title:'温度计没动，冰去哪儿了？',task:'一人盯住温度计，另一人数冰块。每按一次，看看有什么变了，又有什么没变。',
        model:'按标准大气压下的纯水计算，忽略热量损失。四份表示相同质量，形状和体积为示意。只观察冰水共存以及冰刚好化完、水刚好冻完的时刻。继续吸热或放热，温度还会改变。',
        refs:['phase'],
      },
      'mu1-3': {
        title:'两杯水，一样热就会一起开吗？',task:'先把目标调到 90 ℃。孩子找哪杯水里有连续的气泡，家长比较两地的气压。再调到 100 ℃ 看看。',
        model:'敞口纯水达到沸点后继续吸热，只要还有液态水，气压稳定，水温就大致停在沸点。模拟把温度取整，忽略水量变化，箭头只表示水分子离开水面。现实中沸腾前也可能有少量溶解的气体逸出。高原气压只是一个例子。',
        refs:['phase','nist'],
      },
      'mu1-4': {
        title:'自然侦探 · 六幅画里的水',task:'家长读出线索，孩子说出水原来是什么态，再选变化名称。下一题换人来猜。',
        model:'图中每次只追踪一个变化。现实中几种过程可以先后发生，例如水蒸气先液化成露，露再凝固成冰珠。别只凭一张照片下结论。',
        refs:['dew','snow'],
      },
    },
    places:[
      {name:'海边',pressure:'标准大气压',boil:100},
      {name:'高原',pressure:'约 70 千帕',boil:90},
    ],
    clues:[
      {scene:'frost',answer:'凝华',question:'叶片上没有露珠。空气中的水蒸气直接变成了白色冰晶。',hint:'起点是气体，终点是固体。',why:'这里的霜晶由水蒸气直接形成，中间没有液态水。'},
      {scene:'bottle',answer:'液化',question:'一瓶冰水放在桌上。瓶盖一直没开，干燥的瓶子外面却有了水珠。',hint:'想想瓶外的空气里有什么，最后又变成了什么。',why:'空气中的水蒸气遇到冷瓶壁，凝结成一颗颗小水滴。'},
      {scene:'pond',answer:'凝固',question:'昨天还能看到水波。一个寒冷的夜晚过去，池塘表层的水冻成了一层薄冰。',hint:'原来会流动的水，现在能保持形状了。',why:'池塘表面的液态水放出热量，变成了固态冰。'},
      {scene:'melt',answer:'熔化',question:'晴天的屋檐下，冰柱慢慢变短，末端滴下一颗颗水滴。',hint:'观察冰柱和水滴各是什么状态。',why:'冰柱从周围吸收热量，部分冰变成液态水滴落。'},
      {scene:'dry',answer:'汽化',question:'湿围巾挂在通风处，没有水滴落下，过一阵却干了。',hint:'水从围巾表面跑进空气，肉眼看不见它。',why:'围巾上的液态水蒸发成水蒸气。蒸发是汽化的一种方式。'},
      {scene:'snow',answer:'升华',question:'寒冷、干燥的日子，雪一直没有化，也没被吹走，一部分冰晶却直接变成了水蒸气。',hint:'起点是固体，途中没有变成液体。',why:'这部分冰晶吸热后直接变成气态。气温低于零度，也可能发生这样的变化。'},
    ],
    sources:{
      phase:['OpenStax · 物态变化与热量','https://openstax.org/books/chemistry/pages/10-3-phase-transitions'],
      snow:['美国地质调查局 · 冰雪升华','https://www.usgs.gov/water-science-school/science/sublimation-and-water-cycle'],
      dew:['美国国家气象局 · 露与霜','https://www.weather.gov/source/zhu/ZHU_Training_Page/fog_stuff/Dew_Frost/Dew_Frost.htm'],
      nist:['美国国家标准与技术研究院 · 水的蒸气压','https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185&Type=ANTOINE'],
    },
  };
  if (typeof module !== 'undefined') module.exports = data;
  if (typeof window !== 'undefined') window.MatterPhaseData = data;
})();
