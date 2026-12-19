# look、see、watch 都是「看」专题

## 核查与范围

mingyueshi/Study 的 main 基线 6ebaa0b；工作区另有同日未提交的 in、on、at 专题及场景单词回链，保留。全站只有搭配，没有讲过它们的分工：look at 16 处、see you 13 处、watch TV 4 处、see a doctor 4 处、visit 若干，分散在教材词卡、场景单词和日常用语里。语法速查八章没有动词辨析，英语口诀的易混词只有 borrow 和 lend、bring 和 take、say 和 tell。场景词卡里没有以 look、see、watch、read、visit 为词头的卡，这几个词的搭配都挂在别的词头下，所以这次不涉及单词页回链。

新增只读专题 `/english-looking/`：先看一只停在树上的鸟，小女孩和猫都在看它，点句子切换三种目光：look at（朝它看）、see（看见了）、watch（盯着看）；再说 look、see、watch 三张卡和 read、visit 两张小卡，各有一句规则、三个可点读的例句和一行常见错误；然后是十二条常用说法、三对易混对照（look at 和 see、watch TV 和 see a film、read a book 和 look at the pictures）和十道选一选。只讲解、点读和页面内的即时反馈，不写答题记录、不做亲子共学、不改基础包、日常库、权限和奖励。

入口四处：学习广场的英语分类卡、语法总览卡、语法速查「语法初认识」章页（讲的是动词辨析，八章里没有对应的章）、英语口诀「易混词与搭配」组的延伸链接。专题回到 in、on、at 时空指南和英语口诀；in、on、at 专题的相关学习也加上本专题。

## 分工与次序

1. 先写计划，再逐个打开参考资料核对原文。
2. 内容与后端：`content_sources/english-looking.json`、`grammar/looking.py`。结构校验先于源文件。
3. 页面：`templates/english_looking/`、`static/english_looking/`。目光线随所点的句子切换，不另加动画；点读沿用前两个专题的做法。
4. 图标：`static/icons/eye.svg`，按现有专题卡图标的风格新画一枚。
5. 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`、`content_sources/english-mnemonics.json` 的组链接、`grammar/test_navigation.py`。
6. 测试与文档：`grammar/test_looking.py`，README、课程文件源、阅读侧栏、数据与服务约定。

例句与规则为自编，读音和释义可能有误，需人工复核；参考资料需联网。回退时移除新文件和登记行，无数据需要回滚。

## 进度

已实施（2026-12-19），仅自验。

- 内容与后端：`content_sources/english-looking.json`、`grammar/looking.py`。校验先于内容：例句拆 before、word、after，整句只出现高亮的这一个「看」的词形（look、see、watch、read、visit 及 looks、sees、watched、reading 等词形按整词计）；观察三句的目光固定为 look、see、watch，三张主卡和两张小卡的顺序固定；卡片、常用说法和对照的例句须与所在的卡或短语用同一个词，对照两边是不同的词；选一选的选项都是「看」的词形且不重复，填上答案后整句只出现这一个词形，答案覆盖五个词；链接路由必须能反向解析。
- 页面：`templates/english_looking/`、`static/english_looking/looking.css`、`looking.js`。场景是内嵌 SVG：树上的鸟、小女孩和猫。三道目光各占一组，只显示当前的一组——look 是从小女孩指向鸟的虚线箭头，see 是从小女孩出发的实线加套住鸟的圆环和星光，watch 是从猫出发的实线加猫头上方的秒表；图的说明跟着当前这句。宽屏（1180 以上）三句话排在场景右侧。五个「看」的词各有一种颜色，卡片、说法、对照和场景的目光共用同一组变量。选一选选错划掉该选项，选对后填空并给出原因，全部答对走统一动效层庆祝一次。无脚本时只留 look 的目光，答案直接可见。
- 图标：`static/icons/eye.svg`，96×96、3.5 描边，按现有专题卡图标的风格新画一枚眼睛。
- 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`（总览卡和初认识章的交接都排在 in、on、at 之后）、`grammar/test_navigation.py`、`content_sources/english-mnemonics.json` 的「易混词与搭配」组加延伸链接（排在最前）、`content_sources/english-prepositions.json` 的相关学习加上本专题。
- 测试与文档：`grammar/test_looking.py`；README（专题数九改十，功能说明和链接清单各一条，in、on、at 的入口补上「看」专题）、课程文件源、阅读侧栏、数据与服务约定。

与计划不同之处：

- 秒表原先画在小女孩和猫之间，离猫较远，截图看过后移到猫头上方。
- 写测试时有四处断言先写错，改的是测试不是页面：渲染后属性顺序是 class 在前；链接参数混用要同时带两个参数才会被拦；常用说法和选一选要「条数够但没覆盖五个词」才会落到覆盖检查；对照两边用同一个词时，被替换的一侧要词形、说法和例句都自洽。
- 深色和暖色主题下场景和 in、on、at 专题一样是深色底：主题脚本不转换 SVG 的 fill 和 stroke，插画用中间色，在深浅底色上都看得清；目光线走主题变量，深色下变亮。
- 口诀页的分组是 section 不是可展开的卡，链到 `#confusing-usage` 时页面滚到该组并在目录里标出来，组里的口诀卡仍要自己点开。
- 全站是平滑滚动，深链接落点约一秒后才停稳，浏览器回归等落点停稳再量。

补充（2026-12-19，自验后）：用户问「还有 stare 呢」。原页面把 watch 说成「盯着看」，中文的「盯着看」其实对应 watch 和 stare 两个词。牛津高阶把 watch 释为看一段时间、留意发生的事，把 stare 释为长时间地看着某人某物，句型有 stare at、stare into space。补了五处：观察加第四句 The cat is staring at the bird.，场景里猫瞪大眼睛，一条笔直的目光；watch 的说法从「盯着看」改成「看一阵子」，规则补上「留意它在做什么」；「还有两个「看」」改成三个，加 stare 卡；常用说法加 stare into space 和 Stop staring at me.，共十四条；易混对照加「watch 还是 stare？」；选一选加两道 stare 题，共十二道。「眼睛一动不动」和「一直盯着人看不礼貌」是我自编的口径，词条里没有这两句原文，列入待复核。标题和学习广场的卡名没有改，仍以 look、see、watch 三个词开头。

## 验证

仅自验（2026-12-19），待独立验收。

- `.venv/bin/python manage.py test grammar catalog words`（隔离库副本）：252 项通过，2 项仅 PostgreSQL 可测而跳过。内容校验拦下并按预期报错的情况：整句出现两个「看」的词形、例句混入中文、高亮的不是「看」的词形、三张主卡、两张小卡或观察三句顺序颠倒、卡片的例句或正确说法用了别的词、常用说法含别的词或两个词形、常用说法没覆盖五个词、对照两边用同一个词、例句和短语不是同一个词、锚点重复、选一选选项重复或不是「看」的词形、答案不在选项里、有两个空、填上答案后还出现别的词形、提示不是中文、答案没覆盖五个词、链接路由不存在或参数混用、来源不是 https。
- 全量 `manage.py test`（隔离库副本）：1091 项通过，17 项仅 PostgreSQL 可测而跳过。
- `make test-frontend`：251 项通过；`make test-content-sources`：649 项断言通过；`git diff --check` 无空白问题。
- 无头 Chromium 在隔离库（日常库的副本，8013 端口）上逐项通过，共 15 项：初始只显示 look 的目光、停在第一句；点三句话后目光切换，朗读文本、图的说明和选中态一起变；初始可见的 42 个点读按钮各自朗读自己的文本，另外 10 个「听完整句」由作答覆盖；朗读失败给出提示，取消不提示；十二条说法和三对对照按动词着色；选一选选错划掉、两个错的选项都划掉，选对揭晓，再练一次恢复原样并把焦点放回第一个选项，十道全部答对后庆祝一次，「重新做一遍」恢复十道；键盘 Tab 和回车可用；`#pairs` 深链接打开后对照一节在视口内；无脚本时只留 look 的目光、答案直接可见；320～1440 九档宽度（320、390、560、640、760、880、900、1074、1440）无横向溢出、元素不出视口，900 以下隐藏悬浮翻页按钮，560 以下三句话竖排，1440 宽时句子排在场景右侧（断点是 1180）；浅色、深色、暖色和大字号下无溢出，深色下目光变亮；本页目录可收起、可换边、窄屏可展开，相关学习两处链接正确；学习广场英语分类（图标 `eye.svg`）、语法总览（十张卡）、语法初认识章页、口诀页和 in、on、at 页各有一处入口；提醒链到 in、on、at 的 `#pairs` 对照一节，该页的相关学习和口诀组的延伸链接都能回到本专题，落到口诀组后目录里标出当前组；无重复 ID，点读文本全是英文。另截图看了 1440 和 390 宽的整页、三道目光、深色整页、学习广场的卡和语法初认识章页。
- 补充之后（同日）：`manage.py test grammar.test_looking grammar.test_prepositions grammar.test_navigation` 15 项通过；全量 `manage.py test`（隔离库副本）1091 项通过、17 项跳过；`make test-frontend` 251 项通过。无头 Chromium 15 项浏览器回归整套重跑通过，按四道目光、十四条说法、四对对照和十二道题更新：瞪大的眼睛只在 stare 的目光里显示、秒表只在 watch 里；初始可见的点读按钮 52 个；四句话在 560 以下和 1180 以上竖排，中间宽度两行两列。另截图看了 stare 的目光、1440 宽的观察一节和 760 宽的整页。8012 的本地服务为加载补充重启，只读核对了点读按钮 64 个和十二道题的答案。
- 未验证：本机只有 Chromium，Safari 内核未测；语音用测试桩捕获文本，未实听；未做独立验收；未提交、推送或部署。
- 待人工复核：例句和规则为自编，尤其是「说看见时 see 一般不用进行时」的提醒、「说 watch a film 也可以」的说明、visit 用于看望和参观的分工，以及 stare 的「眼睛一动不动」和「一直盯着人看不太礼貌」。参考资料列的是牛津高阶 look、see、watch、read、visit、stare 六个词条，需联网。
