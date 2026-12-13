/* 健康习惯室只比较虚拟亮片。观察和解释分开记录。 */
'use strict';
(() => {
  const sources={
    cough:{name:'美国疾控中心 · 咳嗽与喷嚏礼仪（英文）',url:'https://www.cdc.gov/hygiene/about/coughing-and-sneezing.html'},
    wash:{name:'美国疾控中心 · 日常洗手（英文）',url:'https://www.cdc.gov/clean-hands/about/index.html'},
    steps:{name:'国家疾控局 · 正确洗手步骤（附录 B，PDF）',url:'https://www.ndcpa.gov.cn/jbkzzx/c100202/1660903957136740352/YkMnKfk1.pdf#page=8'},
    memory:{name:'世界卫生组织 · 疫苗如何起作用（英文）',url:'https://www.who.int/news-room/feature-stories/detail/how-do-vaccines-work'},
  };
  const lessons={
    'mm5-1':{title:'小禾的一天',intro:'给小禾的故事选下一幕。孩子做选择，家长接着讲会发生什么。',limit:'画面只演示日常习惯。看不出谁生病了，也不能据此判断会不会传染。',refs:['cough','wash']},
    'mm5-2':{title:'看手上的小星星',intro:'三只手起初有一样多的亮片。每只手选一个猜想，再揭开结果。最后请家长找出能公平比较的一对。',limit:'亮片是虚拟图标，数量由插图预设，只用来练习比较。不能用它计算洗手效果、判断手上有多少微生物，或代表实际亮片的去除情况。',refs:['wash']},
    'mm5-3':{title:'洗手找漏处',intro:'家长指图，孩子点选对应部位。点亮七处，再换人把动作说一遍。',limit:'图中标出的是关注部位，两只手都要照顾。七处都找到了，只说明记住了位置。',refs:['steps','wash']},
    'mm5-4':{title:'五室接力赛',intro:'每间实验室带来一幅回忆图。轮流找出更有证据的一句，答对一题就盖一枚印章。',limit:'题目回顾五室的例子。分子和微生物图案不按实际大小绘制。最后一题考的是公平比较。',refs:['memory','wash']},
  };
  const scenes=[
    {visual:'sneeze',name:'图书角',task:'小禾鼻子发痒，马上要打喷嚏，手边没有纸巾。',options:['用手心捂住口鼻','用肘弯遮住口鼻'],answer:1,hint:'这双手待会儿还要翻公共图书呢。',explain:'用肘弯遮住口鼻，可以少让飞沫落到手上。之后记得洗手。'},
    {visual:'tissue',name:'下课了',task:'小禾用纸巾擤了鼻涕。这张纸巾接下来去哪里？',options:['丢进垃圾桶，再洗手','放在同桌的书本上'],answer:0,hint:'想想看，同桌拿书时会碰到什么？',explain:'用过的纸巾要放进垃圾桶。擤鼻涕后及时洗手。'},
    {visual:'snack',name:'午饭前',task:'面包和水果已经摆好。小禾看了看手，没发现脏东西。',options:['看起来干净就能吃','先洗手，再吃东西'],answer:1,hint:'眼睛能看清所有微小的东西吗？',explain:'吃东西前要洗手。即使看不到污渍，也别跳过这一步。'},
  ];
  const storeKey='microbe_handwash_v1';
  const options={many:'最多',middle:'居中',few:'最少'};
  const rows=[
    {id:'no-wash',name:'保持原样',answer:'many',result:'小星星和开始时一样多。这张图留作起点。'},
    {id:'water-only',name:'只用清水',answer:'middle',result:'少了一些小星星，还能看到几颗。'},
    {id:'soap-20',name:'肥皂和水',answer:'few',result:'这只手剩下的小星星最少。图里仍有亮片。'},
  ];
  const zones=[
    {key:'内',label:'掌心',action:'两个掌心贴在一起，相互揉搓。'},
    {key:'外',label:'手背',action:'用手掌搓另一只手的手背，再交换。'},
    {key:'夹',label:'指缝',action:'掌心相对，手指交叉，让指缝也能搓到。'},
    {key:'弓',label:'指背',action:'手指弯一弯，让指背在另一只手的掌心里转一转。换手。'},
    {key:'大',label:'拇指',action:'用一只手握住另一只手的大拇指，转动揉搓。换手。'},
    {key:'立',label:'指尖',action:'把指尖并拢，在另一只手的掌心里转动揉搓。换手。'},
    {key:'腕',label:'手腕',action:'环住另一只手的手腕转动揉搓。换手。'},
  ];
  const review=[
    {visual:'drop',name:'一滴水',task:'水滴看起来很清，哪种说法更严谨？',options:['只凭外观还不能确定里面有什么','肯定没有微生物'],answer:0,hint:'想想肉眼能看到多小的东西。',explain:'眼睛能辨认的细节有限，清澈只描述外观。'},
    {visual:'scale',name:'一把尺',task:'一根头发丝宽约 70 微米，换成纳米呢？',options:['约 700 纳米','约 70 000 纳米'],answer:1,hint:'1 微米相当于 1 000 纳米。',explain:'换成更小的单位，数字变大了，头发的宽度没有改变。'},
    {visual:'bread',name:'一片面包',task:'在酵母面包的故事里，哪种解释能说清许多小孔的来历？',options:['小孔是酵母的身体','面团里曾有许多气泡'],answer:1,hint:'想想海绵的孔洞，那里原来能装什么？',explain:'面团里能留住气泡。酵母产生的二氧化碳有助于形成这些小孔。'},
    {visual:'defense',name:'一面盾牌',task:'为什么把免疫记忆比作认出老朋友？',options:['再次遇到熟悉的特征时，反应可能更快','从此什么病都不会得'],answer:0,hint:'认得一位朋友，等于认得所有人吗？',explain:'免疫记忆有针对性。记住一种特征，不能保证对所有疾病都有效。'},
    {visual:'hands',name:'两只手',task:'想比较两张图上亮片的变化，起初的亮片应该怎样安排？',options:['一张多，一张少','一样多，位置也一样'],answer:1,hint:'起点不一样，最后的差异还可能是什么造成的？',explain:'先让其他条件一致，才好判断我们关心的那一个条件。'},
  ];
  const data={sources,lessons,scenes,storeKey,options,rows,zones,review};
  if(typeof window!=='undefined') window.MicrobeHabitsData=data;
  if(typeof module!=='undefined') module.exports=data;
})();
