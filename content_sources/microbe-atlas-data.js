/* 预绘水滴图鉴和成品观察。插图与人体、生活场景均为概念示意。 */
'use strict';
const MicrobeAtlasData=(()=>{
  const site='https://microbiologysociety.org/why-microbiology-matters/what-is-microbiology';
  const refs={
    pond:['夏威夷大学开放教材 · 原生生物的特点','https://pressbooks-dev.oer.hawaii.edu/biology/chapter/characteristics-of-protists/'],
    family:['英国微生物学会 · 微生物的多样性',site+'.html'],
    virus:['英国微生物学会 · 病毒是生命吗',site+'/what-are-viruses/are-viruses-alive.html'],
    roles:['英国微生物学会 · 细菌的作用',site+'/what-are-bacteria.html'],
    foods:['食品科学期刊 · 酱油的风味成分','https://pmc.ncbi.nlm.nih.gov/articles/PMC7581291/'],
    milk:['威斯康星大学乳品研究中心 · 酸奶质地','https://cdr.wisc.edu/yogurt-monograph-sensory-properties'],
    bread:['探索博物馆 · 面包的结构','https://www.exploratorium.edu/explore/cooking/bread-science'],
    safety:['美国农业部 · 食物上的霉菌','https://ucfoodsafety.ucdavis.edu/sites/g/files/dgvnsk7366/files/inline-files/26438.pdf#page=5'],
  };
  const lab=(title,task,limit,ref)=>({title,task,limit,ref});
  const labs={
    'mm1-1':lab('水滴里藏着谁？','家长描述一个轮廓，孩子在图中点选。翻到下一帧，看看谁改变了形状。','这是一幅想象的池塘水滴图。四个代表分别放大、着色，便于辨认。移动不按真实速度，物种不能只靠轮廓判定。','pond'),
    'mm1-2':lab('谁的身份卡？','先听家长读线索，孩子猜一组。遇到相似的线索，找找细胞核。','四张图只画代表对象，尺寸和颜色不作分类依据。图中结构经过简化。','family'),
    'mm1-3':lab('病毒的两面证据','读一张证据卡，判断它说的是病毒和细胞生物相似还是不同。最后把两面都讲给家长听。','本活动用两类证据讨论特征，没有用票数裁定病毒是否属于生命。形状是示意。','virus'),
    'mm1-4':lab('一句话的漏洞','有人说“细菌只会带来麻烦”。轮流看情境，能找到反例吗？','这里只看卡片描述的一种作用。换一个环境，同类微生物的作用也可能变化。','roles'),
    'mm3-1':lab('消失的早餐标签','包装上的名字被遮住了。请家长读成分和质地的线索，孩子从四幅成品图里选出最合适的一幅。','这些成分未必只出现在一种食品中。题目依据多条线索判断，不依靠尝或闻。','foods'),
    'mm3-2':lab('水藏进了哪里？','对照牛奶和凝固型酸奶，留意蛋白质微粒的位置，再找一找水。','图中把蛋白质微粒和网眼放大，蓝色表示水分。只比较结构，不表示真实比例、配方或制作过程。','milk'),
    'mm3-3':lab('同一片面包，不同的切面','移动屏幕上的切面，数一数露出的孔。家长猜下一个切面会多几个还是少几个。','这是一块想象的面包。气室用球形简化，实际孔洞形状各异。移动的是观察位置，气室本身没有变化。','bread'),
    'mm3-4':lab('包装上的线索','轮流读图回答，给出理由。遇到发霉的面包，不吃、不闻，交给大人处理。','这些判断只针对卡片给出的信息。屏幕不能判定真实食品安全。遇到异常请交给大人。','safety'),
  };
  const entry=(id,name,clue,detail)=>({id,name,clue,detail});
  const pond=[
    entry('slipper','草履虫','像只鞋底','边缘有一圈像短毛一样的纤毛。它们一摆一摆，帮助草履虫游动。'),
    entry('amoeba','变形虫','边缘会变','它能伸出叫作伪足的突起。仔细看，每一帧的轮廓都有一点不同。'),
    entry('alga','单细胞绿藻','一颗绿珠','画的是一种微小绿藻。它有叶绿体，可以利用光能制造有机物。'),
    entry('rod','杆状细菌','短短的小棒','细菌有很多形状。图里特意放大了几根短杆，真实的它们通常比草履虫小得多。'),
  ];
  const families=[
    entry('yeast','真菌','我叫酵母，通常只有一个细胞，有细胞核。','看到一个细胞就选细菌，会漏掉细胞核这条重要线索。'),
    entry('rod','细菌','我是一根小短杆，有细胞结构，但没有由膜包围的细胞核。','细菌具有遗传物质，却没有像酵母那样的细胞核。'),
    entry('slipper','原生生物','我有细胞核，身体像鞋底，一圈纤毛帮我游动。','草履虫只有一个细胞，常被归入原生生物。'),
    entry('virus','病毒','我有遗传物质和蛋白质外壳，却没有细胞结构。','它跟细菌的区别，在于有没有细胞结构。'),
  ];
  const foods=[
    entry('bread','面包','我是松软的主食，切面能看到气泡留下的孔。','酵母产生的二氧化碳与这些气孔有关。'),
    entry('soy','酱油','我是深色的调味汁，游离氨基酸等带来鲜味。','酱油的风味来自多种成分，不能只靠颜色判定。'),
    entry('milk','酸奶','我来自牛奶，乳酸参与了变化，质地可以像凝胶一样。','酸度变化与酪蛋白聚集有关。'),
    entry('vinegar','食醋','我是常见调味品，主要的酸味成分是醋酸。','酸奶与食醋都可能有酸味，但主要的酸味成分不同。'),
  ];
  const caseOf=(id,label,answer,reason)=>({id,label,answer,reason});
  const judgments=[
    caseOf('virus','病毒有遗传物质。',0,'细胞生物也有遗传物质。这是一条相似点。'),
    caseOf('virus','病毒没有细胞结构。',1,'细胞生物由一个或多个细胞构成，病毒没有这种结构。'),
    caseOf('virus','病毒的复制必须依赖宿主细胞。',1,'病毒缺少独立完成复制所需的整套细胞系统。'),
    caseOf('virus','病毒群体也能随世代演化。',0,'细胞生物的群体也会演化。选用哪条生命标准，仍然需要讨论。'),
  ];
  const claims=[
    caseOf('milk','有些乳酸菌为酸奶带来酸味。',0,'这是细菌对人有用的例子，足以反驳“只会带来麻烦”。'),
    caseOf('bread','面包里的酵母能产生气体。',1,'它有用，但它是真菌。这条证据谈的不是细菌。'),
    caseOf('rod','有些细菌会使人生病。',1,'这只说明部分细菌能引起疾病。要找反例，得找到有帮助的细菌。'),
    caseOf('leaf','有些细菌参与分解落叶，让物质回到自然循环。',0,'这是一种重要的生态作用，也能反驳原来的说法。'),
  ];
  const market=[
    caseOf('mold','看见一处霉斑，能确定面包其他地方安全吗？',1,'不能。看不到的地方也可能受到影响。不要尝、闻或继续吃，交给大人处理。'),
    caseOf('soy','有些正规酿造食品的生产会用到特定真菌吗？',0,'某些真菌在受控生产中有用途。这不能用来判断来路不明的霉斑。'),
    caseOf('milk','包装上写着“发酵”，就能保证永远不会变质吗？',1,'发酵食品也有储存要求和保质期。对安全有疑问就停下，告诉大人。'),
    caseOf('vinegar','瓶中的调味汁看上去像醋，还需要核对标签吗？',0,'颜色不是可靠的身份证明。不认识的东西不能靠品尝来确认。'),
  ];
  return {labs,refs,pond,families,foods,judgments,claims,market};
})();
if(typeof window!=='undefined') window.MicrobeAtlasData=MicrobeAtlasData;
if(typeof module!=='undefined') module.exports=MicrobeAtlasData;
