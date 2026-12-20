# don't、didn't、not、no 都是「不」专题

## 核查与范围

mingyueshi/Study 的 main 基线 55db10d，工作区干净。站内已经有的是「怎么把一个句子改成否定句」：语法速查句型变换章的「肯定句变否定句」（gr8-1）列了 be 加 not、don't、doesn't、didn't 加原形四种情况，be 动词章的「缩写与否定」（gr5-4）讲了 isn't 和 aren't，英语口诀「动词与问句」组有一张 did 的卡，造句实验室能把八句话改成否定句。没有讲过的是「开口说『不』时选哪个词」：no 和 not 的分工全站没有，I no like fish、I not like fish、I didn't went、There is no any water 这类常见错误也没有集中讲过。场景词卡和日常用语里没有以否定词为词头的卡，这次不涉及单词页回链。

新增只读专题 `/english-negation/`：先看一个不肯睡觉的孩子怎么用四个词回妈妈——I am not sleepy.、I don't want to go to bed.、I didn't sleep at noon.、No!——点句子切换画面，看 not 跟在 be 后面、don't 和 didn't 帮动作说「不」、No 单独回答；再看四张卡（don't、didn't、not、no），各有一句规则、三个可点读的例句和一行常见错误；把 don't、doesn't、didn't、isn't、aren't、wasn't、weren't、can't 拆开，看到里面都藏着 not；顺口记八个说法；四对易混对照（没有还是不是、be 还是动作、现在还是过去、两种「没有」）和十二道选一选。只讲解、点读和页面内的即时反馈，不写答题记录、不做亲子共学、不改基础包、日常库、权限和奖励。

入口：学习广场的英语分类卡、语法总览卡、语法速查的句型变换章页和 be 动词章页（两章各有一课讲否定）、英语口诀「动词与问句」组和「冠词与数量」组的延伸链接。专题回到造句实验室的否定句型、语法速查的「肯定句变否定句」和口诀的 did 卡。

## 分工与次序

1. 先写计划，再逐个打开参考资料核对原文。
2. 内容与后端：`content_sources/english-negation.json`、`grammar/negation.py`。结构校验先于源文件。
3. 页面：`templates/english_negation/`、`static/english_negation/`。画面随所点的句子切换，不另加动画；点读沿用前几个专题的做法。
4. 图标：`static/icons/no-entry.svg`，按现有专题卡图标的风格新画一枚。
5. 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`（总览卡和两章交接）、`content_sources/english-mnemonics.json` 的两组链接、`grammar/test_navigation.py`。
6. 测试与文档：`grammar/test_negation.py`，README、课程文件源、阅读侧栏、数据与服务约定。

例句与规则为自编，读音和释义可能有误，需人工复核；参考资料需联网。回退时移除新文件和登记行，无数据需要回滚。

## 进度

已实施（2026-12-19），仅自验。

- 内容与后端：`content_sources/english-negation.json`、`grammar/negation.py`。校验先于内容：例句拆 before、word、after，整句只出现高亮的这一个说「不」的词形（not、no、don't、doesn't、didn't、isn't、aren't、wasn't、weren't、can't、cannot 按整词计），并按词形归到四个词；观察四句的画面、四张卡、八个缩写的顺序固定；卡片、常用说法和对照的例句须与所在的卡用同一个词，对照两边是不同的词；选一选填上答案后整句恰好有一个说「不」的词（空里可以填否定词，也可以填它后面的动词原形），各题合起来考到四个词；链接路由必须能反向解析。
- 页面：`templates/english_negation/`、`static/english_negation/negation.css`、`negation.js`。场景是内嵌 SVG：晚上的房间，门口的妈妈、窗外的月亮、右边的床，中间是不肯睡觉的小安。四种状态各占一组，只显示当前的一组——not 是睁大的眼睛加被划掉的枕头，don't 是抱着胳膊、摇头的线加被划掉的床，didn't 是想着被划掉的太阳，no 是对话框里的 No!。四个词各有一种颜色。选一选选错划掉该选项，选对后填空并给出原因，全部答对走统一动效层庆祝一次。无脚本时只留第一种状态，答案直接可见。
- 图标：`static/icons/no-entry.svg`，96×96、3.5 描边，一枚带斜杠的圆。
- 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`（总览卡，句型变换章和 be 动词章的交接）、`grammar/test_navigation.py`、`content_sources/english-mnemonics.json` 的「动词与问句」组和「冠词与数量」组各加延伸链接。
- 已有测试的一处调整：这是第一个名字带撇号的专题卡，页面上撇号会转义成 `&#x27;`。`catalog/tests.py` 和 `grammar/test_navigation.py` 原来用原始名称在页面上查找，改为按转义后的名称查找。
- 测试与文档：`grammar/test_negation.py`；README（专题数十改十一，功能说明和链接清单各一条）、课程文件源、阅读侧栏、数据与服务约定。

与计划不同之处：

- 参考资料用了六个页面，逐个打开核对过原文。British Council 一般现在时页对得上否定用 don't、doesn't（We don't eat meat.、She doesn't have a lot of free time.）；「疑问与否定」页对得上 not 放在动词第一部分的后面、do/does/did 加 not、isn't、aren't、I'm not、wasn't、weren't；一般过去时页对得上 didn't（They didn't go to Spain this year.、I didn't see you yesterday.）；there be 页对得上 There isn't any milk.、There's no milk. 和 There are no toilets in the park.；牛津 no 限定词词条对得上 not any（There's no bread left.）和标牌 No smoking!；no 感叹词词条对得上 No! Don't touch it! It's hot. 和 No, thanks.。British Council 的「一般过去时」「疑问与否定」第一次猜的地址是「页面不存在」，改用语法参考页的地址；祈使句页没有找到，Don't 加动词原形以牛津 no 词条里的例句为据；剑桥词典被机器人验证拦下，没有采用。
- 自验时改掉一处不准确的分辨方法：原稿写「not 的后面不能直接跟名词」，可同一张卡里的例句 It is not water. 就是 not 直接跟名词。改为「no 自己就能放在名词前面，not 的前面必须有 be、do 这样的词」。
- 场景里有一行 No!，全站规则让带文字的教学图在深色和暖色主题下垫米色画纸，所以这个专题的场景在深色下是浅色底，和前三个专题的深色底不同。
- 卡片和画面的 ID 不带撇号（dont、didnt），写法单独列在 SPELLING 里。

## 验证

仅自验（2026-12-19），待独立验收。

- `.venv/bin/python manage.py test grammar catalog words`（隔离库副本）：258 项通过，2 项仅 PostgreSQL 可测而跳过。内容校验拦下并按预期报错的情况：整句出现两个说「不」的词、例句混入中文、高亮的不是否定词形、四张卡或观察四句顺序颠倒、卡片的例句或正确说法用了别的词、缩写的完整形式写错或顺序不对、常用说法含别的词或两个词形、常用说法没覆盖四个词、对照两边用同一个词、例句和短语不是同一个词、锚点重复、选一选选项重复、答案不在选项里、有两个空、填上答案后有两个或没有说「不」的词、各题没考到四个词、链接路由不存在或参数不是字符串、来源不是 https。另有一项直接测词形识别：know 里的 no、note 里的 not 不算，cannot 算一个。
- 全量 `manage.py test`（隔离库副本）：1097 项通过，17 项仅 PostgreSQL 可测而跳过。
- `make test-frontend`：251 项通过；`make test-content-sources`：649 项断言通过；`git diff --check` 无空白问题。
- 无头 Chromium 在隔离库（日常库的副本，8013 端口）上逐项通过，共 16 项：初始只显示「不困」、停在第一句，四种颜色各不同；点四句话后表情和小图标跟着换，每种状态的记号只在自己的状态里显示，朗读文本、图的说明和选中态一起变；初始可见的 48 个点读按钮各自朗读自己的文本，另外 12 个「听完整句」由作答覆盖；朗读失败给出提示，取消不提示；八个缩写都标出 n't，点一下读完整形式；八个说法和四对对照按词着色；选一选选错划掉、两个错的选项都划掉，选对揭晓，再练一次恢复原样并把焦点放回第一个选项，十二道全部答对后庆祝一次，「重新做一遍」恢复十二道，填动词原形和 wasn't 的两题填空正确；键盘 Tab 和回车可用；`#pairs` 深链接打开后对照一节在视口内；无脚本时只留第一种状态、答案直接可见；320～1440 九档宽度无横向溢出、元素不出视口，900 以下隐藏悬浮翻页按钮，560 以下和 1180 以上四句话竖排，中间宽度两行两列；浅色、深色、暖色和大字号下无溢出，深色和暖色下场景是浅色画纸；本页目录可收起、可换边、窄屏可展开，相关学习三处链接正确；学习广场英语分类（图标 `no-entry.svg`，名称里的撇号原样显示）、语法总览（十一张卡）、句型变换章页、be 动词章页各有一处入口，口诀页两处；专题链到造句实验室后停在否定句型，提醒链到语法速查的两课，口诀的 did 卡自动展开，口诀两组的延伸链接都能回到本专题；无重复 ID，点读文本全是英文。另截图看了四种状态、1440 宽的观察一节、拆开看一节、1440 宽整页和深色主题。
- 未验证：本机只有 Chromium，Safari 内核未测；语音用测试桩捕获文本，未实听；未做独立验收；未提交、推送或部署。
- 待人工复核：例句和规则为自编，尤其是 didn't、doesn't 后面用动词原形的说法（British Council 的一般过去时页没有这句原话，例句都是原形；语法速查 gr8-1、gr6-3 是这么教的）、No photos 的标牌写法（词条只给了 No smoking!），以及「no 自己就能放在名词前面，not 的前面必须有 be、do 这样的词」这条分辨方法。参考资料需联网。

## 第二轮 · 同样说“不”，究竟在否定什么？

2026-12-20 核对 main 482ec30 的课程、入口和页面。保留前面三个英语专题的工作区改动。原版有四种表情、四张词卡、八个缩写、八个短语、四组对照、十二道题。部分讲法把一般动词等同于动作，忽略 can，混淆 cannot 和 can not，且把谢绝邀请的答句配给了询问喜好的问题。原练习只反馈对错，没有就近回看。沿用原 ID、标题、入口与深链接，仍只读，不接入账号、学习记录或奖励，不改其他专题。

1. 主控在 grammar/negation.py 先加校验，再更新 english-negation.json、原模板、原样式脚本、专题测试和文档。照片导入为 photos[ID]，含 src、alt、caption 和署名。首屏观察空杯、牛奶和婉拒，接入标牌与口语，保留睡前四句，强化缩写听辨、易混对照与搭配。各模块共用 data-neg-say 朗读、data-neg-unit 和 data-neg-audio 反馈、neg:stop / neg:speecherror 冒泡事件。
2. 素材仅维护 static/english_negation/photos/ 与 content_sources/english-negation-photos.json。逐张核对清晰度、内容、原图页、作者和许可。模板不远程加载。
3. 句子变换独立维护 grammar/negation_builder.py、grammar/test_negation_builder.py、content_sources/english-negation-builder.json、templates/english_negation/_builder.html 与 static/english_negation/builder.js、builder.css。用同一情境改变人称、时间或谓语，预测并验证哪里变、哪里还原，保留通往造句实验室的链接。
4. 练习独立维护对应 negation_quiz 文件、english-negation-quiz.json、_quiz.html 及 quiz.js、quiz.css。原十二题加逐项反馈，增加改错和听辨。回看链接返回当前题，分开统计首次正确与订正，支持错题轮。各分工先校验结构再改源，按接口整合。
5. 重点验证是否有多解、语音失败能否继续、回看后保留选择、键盘与触摸、窄屏、主题字号、无脚本、课文和站内入口。隔离库测试后用真实浏览器走查，请独立会话只读验收。回退仅撤销本轮 negation 代码、数据和文档段落，无需迁移。无待确认事项。

### 第二轮交付与复验（2026-12-20）

- 本地 main 482ec30 上完成。十四张实拍 JPG 随项目保存，宽 960 像素，总计约 3.26 MiB，逐张保留出处、作者与许可。空杯和牛奶共用 `no-not` 对照里的例句与照片，区分“有没有水”和“是不是水”。询问喜好和礼貌婉拒另用两组可点读的牛奶问答。保留小安四种表情，标牌用禁止停车、游泳和拍照的实景对照口头提醒。
- 篮球场支持十五组肯定句和否定句。四张词卡、八组可分别朗读和遮盖的缩写、七组易混对照、十六条说法与四下课文串联。修正 cannot 的拼写说明，以及过去式、一般动词和简答的适用条件。十二题填空加六题实景改错、六题听辨，逐项反馈，错题轮独立，单题重试保留首次选择。维护入口见[英语否定句](../../content_sources/README.md#英语否定句)。
- 隔离 SQLite 运行 `.venv/bin/python manage.py test grammar.test_negation grammar.test_negation_builder grammar.test_negation_quiz --noinput`，14 项通过。扩展运行 `grammar words catalog.tests learning.tests phrases` 共 251 项，248 项通过，2 项需要 PostgreSQL 行锁，1 项场景词库为空而跳过。`make test-frontend` 504 项通过，`make test-content-sources`、`manage.py check`、`node --check` 和 `git diff --check` 通过。
- 独立会话只读验收通过。检查了十四张照片、96 个唯一 ID、三种阅读主题、320～1440 宽度、十五组变句、二十四道题逐题回看与键盘返回、首答 21 道正确与 3 道订正、错题重练、无脚本及语音不可用。修正小安画面滚出视口、反向键盘焦点被遮住、懒加载与字号变化导致练习定位偏移的问题。复测 320 × 646 下触摸最后一句仍看得到小安，三种浏览器五种窄屏与字号组合正反向 Tab 和 Enter 均可见。
- 本机经局域网地址 8012 从专题进入四下第三单元《小鸡学本领》，核对三句原文。另查学习广场、语法总览、句型变换和 be 动词两章、口诀两处入口、语法两课、口诀两张卡和造句实验室的否定模式。仅模拟窄屏和触摸，语音核对英文文本、打断和失败处理，未实测另一台设备或扬声器听感。未提交、推送或部署。
- 最后按[浏览器回归](../local-development.md#回归检查)执行 `scripts/test_english_negation_browser.cjs`。为不同视口单独加载页面，避免切换锚点时重用旧的模拟语音状态。一次并行运行中 Firefox 首次导航超过 6 秒，拆分导航与交互的超时后分批复跑，Chromium、Firefox、WebKit 均通过，含 `#quiz` 首次直达、最后一句表情与教材原文核对。
