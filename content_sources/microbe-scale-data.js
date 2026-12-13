/* 尺度缩放台数据：从头发丝一路放大到水分子，向下的「宇宙地址」。
   挑战题的 first/last 记录口径与天文探索的观察挑战一致。 */
'use strict';
const MICROBE_SCALE = {
  storeKey: 'microbe_scale_v1',
  scaleNote: '换一站，画面就换一把尺。图里的对象画得差不多宽，实际尺寸差多少？先固定一站，再选另一站。',
  sources: {
    size: {name:'英国开放大学 · 细胞与分子的尺度',url:'https://www.open.edu/openlearn/science-maths-technology/exploring-cells-digital-fluorescence-microscopy/content-section-3.1'},
    detail: {name:'英国开放大学 · 放大和分辨率',url:'https://www.open.edu/openlearn/science-maths-technology/exploring-cells-digital-fluorescence-microscopy/content-section-3.2'},
    hair: {name:'美国环保署 · 头发丝的直径',url:'https://www.epa.gov/pm-pollution/particulate-matter-pm-basics'},
    skin: {name:'皮肤角质层细胞的大小与形态',url:'https://pmc.ncbi.nlm.nih.gov/articles/PMC5691061/'},
  },
  levels: [
    {
      id: 'hair', name: '头发丝', address: '发丝横切面', nm:70000, markNm:35000, markLabel:'35 微米',
      sizeLabel: '直径约 70 微米', tool: '肉眼能看见发丝',
      compare: '换到皮肤细胞那一站，看看两条标尺的数字一样吗？',
      text: '这幅插画把发丝横着切开来画。不同人的头发粗细各不相同，这里挑一根直径约 70 微米的做比较。',
      link: '#lesson-mm2-3', linkLabel: '认识微米和纳米',
    },
    {
      id: 'cell', name: '皮肤细胞', address: '表层角质细胞', nm:30000, markNm:10000, markLabel:'10 微米',
      sizeLabel: '宽约 30 微米', tool: '普通光学显微镜能分辨轮廓',
      compare: '发丝的直径大约是这个细胞宽度的 2.3 倍。',
      text: '皮肤最外层的角质细胞扁扁的，像拼图一样接在一起。成熟的角质细胞已经没有细胞核。',
      link: '#lesson-mm2-2', linkLabel: '分清放大倍数和分辨率',
    },
    {
      id: 'bacteria', name: '细菌', address: '一根杆状细菌', nm:2000, markNm:1000, markLabel:'1 微米',
      sizeLabel: '长约 2 微米', tool: '普通光学显微镜能分辨外形',
      compare: '15 根这样的细菌首尾相接，长度约等于上一个皮肤细胞的宽度。',
      text: '有的细菌像短棒，有的像小球。这里量的是从短棒一端到另一端的长度。',
      link: '#lesson-mm1-2', linkLabel: '对比微生物四大家族',
    },
    {
      id: 'virus', name: '病毒', address: '一个近球形病毒', nm:100, markNm:50, markLabel:'50 纳米',
      sizeLabel: '直径约 100 纳米', tool: '可用电子显微镜分辨形状',
      compare: '这种病毒的直径约为上一级细菌长度的二十分之一。',
      text: '100 纳米也可以写成 0.1 微米。病毒大小各异，这里只画一个代表，外形和配色都经过简化。',
      link: '#lesson-mm1-3', linkLabel: '聊聊病毒是不是生命',
    },
    {
      id: 'molecule', name: '水分子', address: '一个水分子的空间模型', nm:0.3, markNm:0.1, markLabel:'0.1 纳米',
      sizeLabel: '大小约 0.3 纳米', tool: '借助科学测量和模型表示',
      compare: '上一级病毒的直径，大约相当于 330 个这样的水分子排成一行。',
      text: '一个氧原子和两个氢原子组成一个水分子。水分子本身不是微生物，它只是用来比较大小的参照物。',
      link: '#lesson-mm5-4', linkLabel: '回头总结微生物与我',
    },
  ],
  challenges: [
    {
      id: 'hair-cell', question: '按图中的尺寸估一估，一根头发丝的直径大约是几个皮肤细胞的宽度？',
      options: ['两三个', '三四十个', '上千个'], answer: 0,
      explanation: '用 70 微米除以 30 微米，得到约 2.3。这里比较的是长度。',
      link: '#lesson-mm2-3',
    },
    {
      id: 'virus-see', question: '为什么学校的普通光学显微镜很难看清多数病毒的形状？',
      options: ['病毒是透明的', '多数病毒比光学显微镜能分清的极限还小', '显微镜倍数不够时病毒会躲开'], answer: 1,
      explanation: '普通光学显微镜的分辨极限约 0.2 微米。图中病毒的直径只有 0.1 微米，把模糊的图继续放大也难看清形状。',
      link: '#lesson-mm2-4',
    },
    {
      id: 'virus-life', question: '病毒必须在别的细胞里才能复制，这说明什么？',
      options: ['它一定不是物质', '它没有细胞结构，靠宿主细胞复制，算不算生命仍有争论', '它比细菌更「高级」'], answer: 1,
      explanation: '病毒由核酸和蛋白质组成，能遗传、能进化，但没有自己的代谢和细胞结构——科学家至今仍在讨论它算不算生命。',
      link: '#lesson-mm1-3',
    },
    {
      id: 'pond', question: '列文虎克在一滴池塘水里看到的「小动物」，最可能是什么？',
      options: ['小昆虫', '原生生物和藻类、细菌等微生物', '灰尘的反光'], answer: 1,
      explanation: '列文虎克在水里发现了微小的生物，把它们称作小动物。不同水滴里可能有不同的居民。',
      link: '#lesson-mm2-1',
    },
    {
      id: 'yogurt', question: '牛奶变酸奶，主要是哪种微生物在干活？',
      options: ['酵母菌产气', '乳酸菌把糖变成乳酸', '霉菌长出菌丝'], answer: 1,
      explanation: '乳酸菌把乳糖变成乳酸，酸让蛋白质抱团凝固——面包的膨胀才是酵母产气的功劳。',
      link: '#lesson-mm3-2',
    },
    {
      id: 'vaccine', question: '疫苗让身体提前准备的是什么？',
      options: ['直接注射抗体，一辈子免疫', '把病原特征「介绍」给免疫系统，练出抗体和记忆细胞', '把白细胞都消灭重来'], answer: 1,
      explanation: '疫苗帮助免疫系统认识特征，形成免疫记忆。以后遇到相应的病原体，身体往往能更快应对。',
      link: '#lesson-mm4-3',
    },
  ],
};

if (typeof module !== 'undefined' && module.exports) {
  module.exports = MICROBE_SCALE;
}
if (typeof window !== 'undefined') {
  window.MICROBE_SCALE = MICROBE_SCALE;
}
