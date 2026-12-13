/* 第四室。只解释示意图中的分工和证据，不提供诊疗判断。 */
'use strict';
const MicrobeDefenseData = (() => {
  const sources={
    response:{name:'美国国家医学图书馆 · 免疫反应',url:'https://medlineplus.gov/ency/article/000821.htm'},
    immune:{name:'默沙东诊疗手册 · 免疫系统概览',url:'https://www.msdmanuals.com/home/immune-disorders/biology-of-the-immune-system/overview-of-the-immune-system'},
    memory:{name:'默沙东诊疗手册 · 获得性免疫',url:'https://www.msdmanuals.com/home/immune-disorders/biology-of-the-immune-system/acquired-immunity'},
    who:{name:'世界卫生组织 · 疫苗如何发挥作用',url:'https://www.who.int/zh/news-room/feature-stories/detail/how-do-vaccines-work',zh:true},
    fever:{name:'英国国家医疗服务体系 · 儿童发热',url:'https://www.nhs.uk/symptoms/fever-in-children/'},
  };
  const lesson = (title,task,limit,refs)=>({title,task,limit,refs});
  const lessons={
    'mm4-1':lesson('打开身体的三扇窗','家长念出一个动作，孩子找出对应的画面。试试「挡住」「包住」「认出」。','为了讲清分工，把身体的防御画成三幅图。它们可以同时工作，也会互相帮助。大小和颜色均为示意。',['response','immune']),
    'mm4-2':lesson('谁来接这份工作？','轮流读任务，点一张细胞画像。说出你选它的理由，再换一份工作。','只选取三种细胞各自的一项工作。真实细胞没有这些配色，不能只凭插图辨认种类。',['immune','memory']),
    'mm4-3':lesson('给免疫记忆翻三页','沿着画面里的橙色星星读故事。翻到最后一页，再翻回第一页，找一找哪些地方变了。','星星代表一种可识别的特征，弯月标记帮助追踪记忆细胞，Y 形表示抗体。图画简化了免疫过程，数量和时间都不按实际比例。',['who','memory']),
    'mm4-4':lesson('体温计能告诉你多少？','这是一张虚构的体温记录卡。请家长读句子，孩子判断这张卡能不能直接证明它。','读数只用于练习分清记录和推断。发热可能有多种原因，不能凭这个例子诊断或判断病情。身体不舒服要及时告诉大人。',['fever']),
    'mm4-5':lesson('听听三位朋友怎么说','故事里的疫苗能减少某种病的传播。社区中已有很多人获得保护。挨个点头像，找出谁可能得到间接保护。','只讨论能降低传播机会的情形。不同疫苗的作用不同，群体保护程度也会不同。三个人物只为讲故事，不表示人群比例或个人风险。',['who']),
  };
  const scene=(label,alt,note)=>({label,alt,note});
  const layers={
    barrier:scene('皮肤和黏膜','紧密排列的皮肤细胞上方有几颗外来小颗粒。','挡住。完整的皮肤能挡住许多外来物。鼻子里还有黏膜，黏液能黏住一些小颗粒。'),
    patrol:scene('吞噬细胞','一个边缘弯曲的吞噬细胞伸展着，细胞内的小囊里包着外来颗粒。','包住。吞噬细胞能把一些外来物包起来，再分解。它还能清理受损细胞留下的碎片。'),
    memory:scene('淋巴细胞','带有橙色星形特征的颗粒旁，有对应的抗体和淋巴细胞。','认出。不同的淋巴细胞能识别不同特征。有些会成为记忆细胞。以后再遇到同样的特征时，身体通常能更快应答。'),
  };
  const cells={eater:'吞噬细胞',helper:'辅助 T 细胞',plasma:'浆细胞'};
  const quiz=(question,answer,hint,why)=>({question,answer,hint,why});
  const roles=[
    quiz('有一小块细胞碎片要被包住、分解。请谁来帮忙？','eater','找找哪一位的名字里有「吞」字。','吞噬细胞能把碎片包进细胞内的小囊里，再分解清理。'),
    quiz('这份工作要制造许多能认出特定目标的抗体。谁来做？','plasma','想想哪一位是由 B 细胞变化而来的。','一些 B 细胞会变成浆细胞，制造能识别特定特征的抗体。图里的 Y 表示抗体。'),
    quiz('要给其他免疫细胞发出帮助它们工作的信号。这里选哪位协调员？','helper','别忘了名字里带「辅助」的那位。','辅助 T 细胞能帮助 B 细胞等队友工作。许多免疫细胞都会传递信号。'),
  ];
  const story=[
    scene('初次认识','橙色星星代表抗原特征，旁边画着几种淋巴细胞。','疫苗让免疫系统有机会认识特定的抗原。图中的星星代表它能认出的一个特征。'),
    scene('留下记忆','外来的星星不在了，有些细胞带着弯月标记。','接种后，一些淋巴细胞能留下来，成为记忆细胞。特征不在眼前，免疫记忆也可能保留。'),
    scene('再次遇见','同样的星星再次出现。标有弯月的记忆细胞参与应答，周围有多枚 Y 形抗体。','同样的特征再次出现时，免疫系统通常能更快作出反应。记忆 B 细胞可以变成浆细胞，产生针对这个特征的抗体。'),
  ];
  const claims=[
    quiz('这次记录的体温是 38.3 ℃。','read','看看屏幕上的数字和单位。','读数可以直接核对。记录时别漏掉小数点和单位。'),
    quiz('只凭这次体温就知道是病毒引起的。','infer','温度计有没有标出原因？','发热原因不止一种。这张卡只记录了时间和一次体温。'),
    quiz('这条记录的时间是下午三点。','read','注意看时间，15 时就是下午三点。','记录卡上写着 15 时，可以核对。'),
    quiz('体温比早上高了。','infer','做比较需要几个时刻的记录？','这里只有下午的一次读数。没有早上的数据，无法作比较。'),
    quiz('一定是班上另一个同学传给他的。','infer','记录卡上能看到同学的信息吗？','记录中没有这样的信息。即使知道有人发热，也不能随意猜测或责怪别人。'),
  ];
  const people={
    lin:scene('小林','穿绿色条纹衫的小林','我接种后获得了针对这种病的保护，自己得这种病的可能性降低了。这叫直接保护。'),
    an:scene('安安','穿紫色背带裤的安安','我暂时不能接种这种疫苗。周围许多人有保护，这种病较难传播，我遇到它的机会也可能变少。这叫间接保护。'),
    qiao:scene('小乔','戴眼镜、穿橙色衣服的小乔','我也接种过。没有一种疫苗能保证每个人都不会生病。就算大家互相帮助，风险也不一定降到零。'),
  };
  return {sources,lessons,layers,cells,roles,story,claims,people};
})();
if (typeof window!=='undefined') window.MicrobeDefenseData=MicrobeDefenseData;
if (typeof module!=='undefined') module.exports=MicrobeDefenseData;
