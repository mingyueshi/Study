# in、on、at 时空指南专题

## 核查与范围

mingyueshi/Study 的 main 基线 6ebaa0b，工作区干净。全站只有两处讲到 in、on、at：英语口诀的「时间前选 at、on 还是 in？」一条（口诀、两组例子、一道换例题），以及场景单词「时间」分块的两句提示（「在星期几」用 on；morning、afternoon、evening 前用 in，noon、night、midnight 前用 at）。语法速查八章没有介词章，只在代词章提过「介词后面用宾格」。地点用法（里面、表面、某个点）和易混搭配（in 和 on the tree、in 和 on the wall、at 和 on the weekend、on time 和 in time、in the end 和 at the end of、arrive in 和 arrive at）全站没有讲过。

新增只读专题 `/english-prepositions/`：先在一个「猫在哪儿」的场景里看三句话，点句子猫就走到盒子、桌子或门口；再说地点、说时间各三张卡（in、on、at），各有一句规则、三个可点读的例句和一行常见错误。时间部分配三样东西：从年到时刻的嵌套图、一天的时段色带、点明哪一天就把 in 换成 on 的对照。后面是九对易混搭配（地点四对、时间三对、再进一步两对）和十道「选一选」。只讲解、点读和页面内的即时反馈，不写答题记录、不做亲子共学、不改基础包、日常库、权限和奖励。

入口有五处：学习广场的英语分类卡、语法总览卡、语法速查「语法初认识」章页（八章里没有介词章，词类速查的介词一行是总览上最接近的位置，所以挂在初认识章）、英语口诀「易混词与搭配」组的延伸链接、场景单词的四个时间分块页（年季月日、星期、早中晚、常见表达）。专题自己也可以回到口诀的这条卡、go 出门指南、场景单词的时间表达和语法的 there be 句型。

## 分工与次序

1. 先写计划，再逐个打开参考资料，核对原文。
2. 内容与后端：`content_sources/english-prepositions.json`、`grammar/prepositions.py`。结构校验先于源文件。
3. 页面：`templates/english_prepositions/`、`static/english_prepositions/`。猫的走动只在完整动效下有过渡，沿用统一动效偏好，不另起一套。点读沿用 go 页的做法（只加载 speech.js，失败有提示）。
4. 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`（总览卡和初认识章交接）、`content_sources/english-mnemonics.json` 的组链接、`grammar/test_navigation.py`。
5. 场景单词回链：`words/directory.py` 给四个时间分块挂链接，落到专题的时间一节；`static/words/words.js`、`words.css`，升模板里的版本号。
6. 测试与文档：`grammar/test_prepositions.py`、`words/tests.py`、`scripts/test_frontend.cjs`，README、课程文件源、阅读侧栏、数据与服务约定。

例句与规则为自编，读音和释义可能有误，需人工复核；参考资料需联网。回退时移除新文件和登记行，无数据需要回滚。

## 进度

已实施（2026-12-19），仅自验。

- 内容与后端：`content_sources/english-prepositions.json`、`grammar/prepositions.py`。校验先于内容：例句拆 before、word、after，整句只出现高亮的这一个介词（in、on、at 按整词计，morning 里的 in 不算）；观察三句依次落在盒子、桌子、门口，两张卡各三张、嵌套图四层、时段五个的 ID 和顺序写死；嵌套图四层依次以 in、in、on、at 开头，时段依次以 in、at、in、in、at 开头；对照表的右列必须是 on 加星期几加同一个时段；选一选的选项各有一个 in、on、at，填上答案后整句只出现这一个介词，答案覆盖三个介词；链接路由必须能反向解析。
- 页面：`templates/english_prepositions/`、`static/english_prepositions/prepositions.css`、`prepositions.js`。场景是内嵌 SVG，猫夹在纸箱的前后壁之间；宽屏（1180 以上）三句话排在场景右侧。嵌套图的四层框上各有标签，按钮和标签都能切换；时段色带按 in、at 分色；选一选选错划掉该选项，选对后填空并给出原因，全部答对走统一动效层庆祝一次。无脚本时猫停在盒子里、四层说法全部列出、答案直接可见。
- 登记：`config/urls.py`、`catalog/entry_registry.py`（图标沿用 `map-skills`）、`content_sources/grammar/topic-links.json`（总览卡和初认识章交接）、`grammar/test_navigation.py`、`content_sources/english-mnemonics.json` 的「易混词与搭配」组加延伸链接。
- 场景单词回链：`words/directory.py` 的 `BLOCK_TOPIC_LINKS` 给四个时间分块挂链接，落到 `/english-prepositions/#time`；`static/words/words.js`、`words.css`，模板版本升到 css v11、js v12。
- 测试与文档：`grammar/test_prepositions.py`、`words/tests.py`、`scripts/test_frontend.cjs`；README、课程文件源、阅读侧栏、数据与服务约定。

补充（2026-12-19，自验后）：用户看四上第六单元的词卡时问到，hospital 配 in、supermarket 配 at、museum 配 in，为什么一会儿 in 一会儿 on。实际是 in 和 at 的分工，课文里 go straight on to the museum 的 on 属于 straight。原页面只把门口、车站、红绿灯这类点算作 at，没讲大地方的 in 和 at。补了三处：地点的 at 卡加一句「博物馆、超市、医院这样的大地方，只说在那个地点、做那里的事时，也用 at」，例句换成 Mum is at the supermarket 和 Turn right at the hospital；易混对照加第四对「in the museum 还是 at the museum？」，分辨方法里列出超市、医院、商店、体育场和英式 in hospital；提醒加一条「Go straight on 里的 on」。

补充二（2026-12-19，自验后）：首版和第一次补充已随 e8aa8c7 提交。之后用户要求补上「大型公共交通工具通常用介词 on」。原页面只在两句提醒里顺带列过 on the bus 和 in a car，没有讲分工。补了四处：地点 on 卡的规则加一句「坐公共汽车、火车、飞机，也说 on」；地点组加第五对「in the car 还是 on the bus？」；提醒加一条「大交通工具用 on，小车用 in」，带一句 I came on my bike.；选一选加两题（I read books on the train.、Mum is in the taxi.）。现在共十对对照、六句提醒、十二道选一选、90 个点读按钮。依据是牛津高阶 on 词条「表示交通方式」一义（on the plane、travel on the bus/tube/coach、I came on my bike）和 in 词条的 She got in her car。把轮船、地铁、出租车也照这个分法，是我自编的归纳：词条的例句只到公共汽车、地铁（tube）、长途汽车、飞机、自行车和小汽车，列入待复核。

与计划不同之处：

- 参考资料用了八个页面，逐个打开核对过原文。牛津高阶 in、on、at 三个词条对得上 in 2021、in March、in spring、in the morning／afternoon／evening、on Sunday、on May the first、on the evening of May the first、a picture on a wall、on the left／right、on the bus、on the phone、on TV、at 2 o'clock、at night、at the weekend（标为英式）、at home、at the airport；British Council 的时间介词页写明 on the weekend 在美式英语里更常见，地点介词页对得上 in a bigger space、on a surface、at 后接做某项活动的地方（at work、at school）和 in a car；牛津 time、end 词条对得上 on time、in time、in the end、at the end of，noon、midnight、door 词条对得上 at noon、at midnight、at the door。British Council 地点介词页第一次猜的地址是「页面不存在」，搜索后才找到；剑桥词典被机器人验证拦下，没有采用。
- 树上用 in 还是用 on 的分辨方法、on Sunday morning 这类「星期几加时段」的说法，参考资料里没有逐句对应的原文（牛津 tree 词条只把 in a/the tree、on a/the tree 并列为搭配），按教材常见讲法自编，需人工复核。
- 阅读主题脚本不转换 SVG 的 fill 和 stroke，场景图的配色是固定的，所以都选了深浅底色上都看得清的中间色，去掉了原先过亮的墙面；钟面走主题变量。
- 场景单词分块上原先想叫 `topic` 的字段，和前端已有的「所属主题名」撞名（搜索在用），改为 `topic_link`。
- 写测试时发现原校验只看「整句一个介词」，放过了和卡片介词对不上的例句，补上了卡片、对照的例句须与所在的卡或短语用同一个介词。
- 与 go 页一样，900 像素以下隐藏右侧悬浮的翻页按钮，实测 640～880 宽它会压住标题区的返回链接。

## 验证

仅自验（2026-12-19），待独立验收。

- `.venv/bin/python manage.py test grammar words catalog.tests learning.tests phrases --noinput`：207 项通过，3 项仅 PostgreSQL 可测而跳过。内容校验拦下并按预期报错的情况：整句出现两个介词、例句高亮的不是介词或与卡片的介词对不上、例句混入中文、三张卡或观察三句顺序颠倒、常见错误里没有正确说法、嵌套图层次用错介词或顺序不对、时段用错介词、对照表换成别的时段或没有星期几、对照两边用同一个介词或锚点重复、选一选选项重复、有两个空、填上答案后还出现别的介词、答案没有覆盖三个介词、链接路由不存在或参数混用、来源不是 https。
- 全量 `manage.py test --noinput`（隔离库副本）：1086 项通过，17 项仅 PostgreSQL 可测而跳过。
- `node --test scripts/test_frontend.cjs`：78 项通过，新增时间分块专题链接一项。
- 无头 Chromium 在隔离库（日常库的副本，8013 端口）上逐项通过，共 17 项：初始猫在盒子里、停在「年」；点三句话后猫落到桌子和门口，朗读文本、图的标题和选中态一起变；初始可见的 67 个点读按钮各自朗读自己的文本，另外 3 个嵌套图说法和 10 个「听完整句」由切换和作答两项覆盖；朗读失败给出提示，取消不提示；嵌套图四个按钮和框上的标签都能切换，只列当前一层；五个时段的颜色分组和点读；选一选选错划掉、选对揭晓、再练一次恢复原样并把焦点放回第一个选项、十道全部答对后庆祝一次、「重新做一遍」恢复十道；键盘 Tab 和回车可用；`#time` 深链接打开后时间一节在视口内；无脚本时四层说法全部列出、切换按钮不出现、答案直接可见；动效跟随系统时猫有 0.5 秒过渡，轻柔、关闭和系统减少动态时直接落位，页面内切换偏好立即生效；320～1440 九档宽度（320、390、560、640、760、880、900、1074、1440）无横向溢出、元素不出视口，900 以下隐藏悬浮翻页按钮，1440 宽时句子排在场景右侧（断点是 1180）；深色、暖色和大字号下无溢出；本页目录可收起、可换边、窄屏可展开，相关学习三处链接正确；学习广场英语分类、语法总览（九张卡）、语法初认识章页、口诀页各有一处入口；场景单词四个时间分块各有一处链接、时分秒分块没有，点击后落到时间一节，口诀里的链接能展开那条卡；无重复 ID。
- 仓库已有的 `scripts/test_sidebar_layout_browser.cjs`（chromium）和 `scripts/test_english_family_browser.cjs`（chromium，1080×1920、1440×2560、390×844）通过。
- 补充之后：`manage.py test grammar words catalog.tests learning.tests phrases --noinput` 207 项通过、3 项跳过，`node --test scripts/test_frontend.cjs` 78 项通过。17 项浏览器回归是补充之前跑的，没有整套重跑；补充之后只重启 8012 的本地服务，在只读页面上核对了点读按钮 84 个、新对照和新提醒各一处，并截图看了 1440 和 390 宽的新对照和 at 卡，无横向溢出。
- 补充二之后：`manage.py test grammar.test_prepositions grammar.test_looking grammar.test_negation grammar.test_navigation catalog.tests` 68 项通过；全量 `manage.py test`（隔离库副本）1097 项通过、17 项跳过；`make test-frontend` 251 项通过。这次 17 项浏览器回归在隔离库上整套重跑并通过（按十对对照、十二道题更新了脚本里的计数）：初始可见的点读按钮 75 个，十二道全部答对后庆祝一次，相关学习四处链接，语法总览十一张卡。另截图看了新对照「in the car 还是 on the bus？」和 390 宽的整页。
- 未验证：本机只有 Chromium，Safari 内核未测；语音用测试桩捕获文本，未实听；未做独立验收；未提交、推送或部署。8012 的局域网服务为加载新内容重启过两次，日常库没有被验证写入。
- 待人工复核：例句和规则为自编，尤其是树上 in 和 on 的分辨方法、星期几加时段用 on、in the evening 和 at night 的分工、大地方 in 和 at 的分工，以及大交通工具用 on、小车用 in 的分法（轮船、地铁、出租车是我按公共汽车、地铁、飞机类推的）。
