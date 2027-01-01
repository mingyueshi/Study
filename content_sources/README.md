# 小学课程文件源

从仓库根目录维护。课程、素材和图示改这里的源文件；`make` 生成的静态文件与数据随项目提交，供 Django 直接读取。

| 内容 | 编辑位置 | 生成命令 |
|---|---|---|
| 跨学科 · 能源与环境 | `energy-environment.json`（五站正文、风机讲解、用电量与碳账本初始值）；复用地理图谱的三峡卫星影像 | Django 直接读取，`node content_sources/test/test-energy-environment.js` 校验 |
| 跨学科 · 货币与贸易 | `money-trade.json`（五站正文、购物篮分值、供需模型、照片署名及出处）；实物照片在 `static/study_topics/money-trade/` | Django 直接读取，`node content_sources/test/test-money-trade.js` 校验 |
| 跨学科 · 伟大工程 | `great-works.json` 第 3 版，`trails` 决定两条路线及下一站，`works[].lab` 维护亲子任务、操作键与名称、两人猜想（`answer` 从 0 起）、提示、换位、纸上活动和示意范围。保留档案、读图点位、推理、图库和出处，外链白名单见 `catalog/great_works.py` | Django 直接读取，无需生成。`node content_sources/test/test-great-works.js` 校验。见[工程插画与互动](#工程插画与互动) |
| 跨学科 · 时间的故事 | `time-story.json`（五站正文、自测、换算参数及出处）；四张节气卡引用 `solar-terms.json` | Django 直接读取；`node content_sources/test/test-time-story.js` 校验 |
| 数学 · 数学家的故事 | `mathematicians.json`（中外人物生平、问题、解法、动手题、出处与联读路线）；七桥实验的地点与桥也在对应人物条目中 | Django 直接读取。保留人物 `id` 和分组 `id` 以维持详情与目录深链接。运行 `node content_sources/test/test-mathematicians.js` 和 `.venv/bin/python manage.py test catalog.test_study_topics.StudyTopicPageTests.test_mathematicians_directory_and_stable_person_pages` |
| 数学、语文教材 | `math-data.js`、`knowledge-data.js`、图示与 `images/` | `make mathbook-data chinesebook-data` |
| 图形运动实验室 | `geometry-lab.json`（图形顶点、实验手记和挑战目标，生成时校验） | `make study-topics-data` |
| 英语教材、日常用语 | `english-data.js`、`english-word-links.json`、`english-daily-phrases.json` | 教材关联词由 Django 直接读取，教材快照导出也使用同一编排。运行 `node content_sources/test/test-english.js` 校验。日常用语将教材词卡与借物、购物、问路自编口语合并，修改后运行 `make phrases-data` 和 `.venv/bin/python manage.py test phrases` |
| 英语复习补词 | 在单元末尾用 `reviewWord` 编排独立词卡和关联词，搭配与对话沿用下方单元文件。 | 按单元保留独立学习记录，不参与历史题库抽样，不沿用其他单元同形词的例子或词义绑定。新增词卡和单元编排须同步[基础包](../docs/local-development.md#基础包维护)。 |
| 教材词卡拓展 | `english-expressions/<单元编号>.json`，按教材英文词头排列。`phrases` 放两条搭配或常用语，`dialogue` 放一来一回的两句台词，每条按 `[英文, 中文]` 保存。 | 单元页和学习页共用这份自编内容。Django 直接读文件，保留原有例子，受导入保护的词卡不追加。运行 `node content_sources/test/test-english.js` 校验，无需重新导入教材或生成日常用语题库。 |
| 英语语法 | `grammar/`（原始知识点和巩固题），`grammar/topic-links.json`（专题总览、整章专题入口和速查笔记） | 原始知识点改后运行 `make grammar-data`。导航由 Django 读取，修改后运行 `.venv/bin/python manage.py test grammar`，保留知识点 ID 和题库关联 |
| 英语代词 | `english-pronouns.json`（8 课词形、音标、双语例句、亲子活动与填空） | Django 直接读取并校验。保留各课 `id`，每个例句写一次目标词，音标字段不含斜线。改后运行 `.venv/bin/python manage.py test grammar.tests.PronounTopicTests` |
| 英语时间线 | `english-timeline.json`（时间提示、动作搭配、动词词形、美式音标、中文与题目） | Django 直接读取并校验。时间切换、对照和练习共用例句。保留动作及时间 ID，对应 `action`、`moment` 深链接。音标字段不含斜线，可用 `speech` 指定同音拼写（read 原形用 reed，过去式用 red）。修改后运行 `.venv/bin/python manage.py test grammar.test_timeline` |
| 英语造句实验室 | `english-sentence-lab.json`（句子成分、中文、音标、题目） | Django 直接读取并校验。三种句型、对照和练习共用例句，题目选项里的 `null` 由同源例句填入正确答案。保留例句 ID 和句型 ID，两者分别用于 `example`、`mode` 深链接。修改后运行 `.venv/bin/python manage.py test grammar.test_sentence_lab` |
| 比一比 | `english-comparison.json`（物品尺寸、方向、词形、美式音标、双语例句和练习） | Django 直接读取并校验。同场景的四种颜色尺寸须各不相同，按场景最大尺寸计算模型比例。保留场景 ID 和物品 ID，用于 `scene` 和 `item` 深链接。修改后运行 `.venv/bin/python manage.py test grammar.test_comparison` |
| 英语小商店 | `english-shop.json`（商品、单复数、计量单位、美式音标和练习） | Django 直接读取并校验。顾客与店员的两句对话和练习共用词形；`photo` 对应 `static/english_shop/products.jpg` 中从零起算的列、行，商品图由 ImageGen 生成。保留商品 ID，对应 `product` 深链接。修改后运行 `.venv/bin/python manage.py test grammar.test_shop` |
| go 出门指南 | [搭配、实景、拼句与练习](#go-出门指南) | Django 直接校验四个文件。保留 `demo` 与 `route` 深链接，练习和订正只保留在当前页面。 |
| in、on、at 时空指南 | [课程、实景、演示与练习](#英文时空指南) | Django 直接读取四个文件。保留原有章节和对照锚点，练习只保留本轮状态。 |
| look、see、watch 都是「看」 | [课程、照片、活动与练习](#英语动词辨析) | Django 直接读取并校验。三个找动物场景、四道目光、小种子活动、六张动词卡、六组对照、十八条搭配、二十四道题和三组用法提醒 |
| good、nice、well、fine、great，英语里的「好」怎么说？ | [课程、照片、对话与练习](#英语里的好) | Django 直接读取。同图换句、四组对话、六组对照和三十题 |
| cut、slice、chop、dice、peel，切片、切块、切丁都能说 cut 吗？ | [课程、照片、份量与练习](#英语切法与份量) | Django 直接读取。虚拟砧板、份量表达、六组对照和三十题 |
| melt、freeze、dissolve、evaporate、condense，冰和盐「化了」都用 melt 吗？ | [课程、照片、观察记录与练习](#英语冰和盐) | Django 直接读取。浅盘实验、实景观察、六组对照和三十题 |
| rise、raise、fall、lower、drop，太阳升起和升旗都用 rise 吗？ | [课程、照片、数值变化与练习](#英语升降) | Django 直接读取。运动场听指令、实景读数、六组对照和三十题 |
| pour、fill、spill、empty、flow，倒了水，杯子就满了吗？ | [课程、照片、句型与练习](#英语倒水) | Django 直接读取。听指令倒水、看实景补句、六组对照和三十题 |
| open、close、lock、turn on、turn off，关上门就锁好了吗？ | [课程、照片、排词与练习](#英语开关) | Django 直接读取。听指令操作房间、用词块改写、六组对照和三十题 |
| buy、sell、pay、cost、spend，同一笔买卖怎么说？ | [课程、照片、小票与练习](#英语买卖) | Django 直接读取。校园小摊、两张购物小票、六组对照和三十题 |
| leave、arrive、wait、catch、miss，赶上这班车了吗？ | [课程、照片、车票与练习](#英语赶车) | Django 直接读取。调时间赶公交、往返车票、六组对照和三十题 |
| cook、boil、steam、fry、bake，厨房里的英语 | [课程、照片、菜单与练习](#厨房里的英语) | Django 直接读取。比较土豆的四种做法、看图点菜、六组对照和三十题 |
| walk、turn、cross、pass、stop，听懂路线，学会指路 | [课程、照片、句型与练习](#英语指路) | Django 直接读取。往返地图、路线复述、六组对照和三十题 |
| tidy、clean、wash、wipe、sweep，整理和清洁 | [课程、照片、句型与练习](#英语整理和清洁) | Django 直接读取。书桌实验、工具与动作、六组对照和三十题 |
| plant、grow、pick、harvest，从种下到收获 | [课程、照片、句型与练习](#英语从种下到收获) | Django 直接读取。分两轮摘番茄、看图换主语、六组对照和二十四题 |
| win、beat、lose、tie，谁赢了谁？ | [课程、照片、战报与练习](#英语比赛胜负) | Django 直接读取。调比分说赛况、听六场战报选比分、六组对照和二十四题 |
| do、make、build、create，都是「做」吗？ | [课程、照片、搭配与练习](#英语做和创造) | Django 直接读取。设计班级花园、六张实景选搭配、六组对照和二十四题 |
| learn、study、teach、practice，学会了吗？ | [课程、照片、句型与练习](#英语学与教) | Django 直接读取。观察钢琴找 C、三种本领的句型练习、六组对照和二十四题 |
| look for、find、find out、search，找到了吗？ | [课程、照片、句型与练习](#英语寻找动词) | Django 直接读取。三张实景找动物、三组 search 句型练习、六组对照和二十四题 |
| look、sound、smell、taste、feel，五感怎么说？ | [课程、照片、句型与练习](#英语感官系动词) | Django 直接读取。两组五感观察、五组 like 句型练习、六组对照和三十题 |
| put on、wear、take off、dress，穿衣怎么说？ | [课程、照片、语序与练习](#英语穿戴动词) | Django 直接读取。观察三件配饰的穿戴过程，配有四组语序练习、六组对照和二十四题 |
| borrow、lend、keep、return，借和还怎么说？ | [课程、照片、借期与练习](#英语借还动词) | Django 直接读取。三件物品、两种问法、过去式复述、三组借期和二十四题 |
| bring、take、carry、fetch 都是「拿」吗？ | [课程、照片、路线与练习](#英语拿取动词) | Django 直接读取并校验。两条送物路线、四张词卡、三组取物任务、六组对照、十六条搭配、课文和二十四题 |
| say、tell、speak、talk 都是「说」 | [课程、照片、传话与练习](#英语说话动词) | Django 直接读取并校验。校运会四个场景、四张词卡、九组传话、六组对照、十六条搭配、课文和二十四题 |
| don't、didn't、not、no 都是「不」 | [课程、实景与活动](#英语否定句) | Django 直接读取并校验。十四张照片、两杯问答、四种表情、四张词卡、篮球场变句、八个缩写、七组对照、十六条日常说法、课文和二十四题 |
| 作文坊 | `writing-data.js` | `make writing-data` |
| 积分兑换奖励 | `rewards.json`（版本 2，22 项，五类分类，50～5000 积分）；`rewards-activities.json`、`rewards-device-time.json` 保留旧活动和设备时长目录 | 先迁移，再用 `.venv/bin/python manage.py import_rewards --dry-run` 预览，去掉 `--dry-run` 导入并补齐空白分类；可用 `--retire-source` 下架未修改的旧项目，已有同名配置保留，见 [奖励目录维护](../incentives/data/README.md) |
| 对联工坊 | `couplets.json`（入门线索、主题分类、例联词组与句尾拼音、选择题、拼联引用、词语素材、自查与出处） | Django 直接读取。保留规则、例联和练习的 `id` 以维持深链接，修改后运行 `node content_sources/test/test-couplets.js`。选择题的内容指纹变化后重新计进度；作品在当前浏览器按账号保存，草稿在当前标签页刷新后恢复 |
| 标点符号实验室 | `punctuation.json`（12 种标点、12 组辨析、24 道练习与出处） | Django 直接读取，无需生成或入库。修改前补 `test/test-punctuation.js` 校验，修改后运行该校验、`node --test scripts/test_punctuation.cjs` 和 `.venv/bin/python manage.py test chinesebook.test_punctuation`。练习 `chunks` 是相邻空格之间的原文，`answers` 是完整答案向量列表，空字符串表示不加标点；判题按完整向量匹配，不混拼不同答案。保留稳定 ID；内容指纹变化后重新计该题进度。用法深链接为 `/punctuation/?view=usage#mark-quotation`，练习为 `?view=practice&question=complete-quote`；记录按账号保存在当前浏览器，游客共用游客记录 |
| 修辞手法馆 | `rhetoric.json`（8 种手法、16 条标注例句、16 组辨析与出处） | Django 直接读取。讲解例句的 `parts` 用 `focus` 标出关键字句，辨析的 `sentences` 可直接写句子或用 `example` 引用例句 ID。保留手法与辨析 ID 以维持深链接，如 `/rhetoric/#technique-simile` 和 `/rhetoric/?technique=simile#cases`。修改后运行 `node content_sources/test/test-rhetoric.js` 和 `.venv/bin/python manage.py test chinesebook.test_rhetoric` |
| 近反义词迷宫 | `word-maze.json`（3 条路线、18 关与出处） | Django 直接读取。每关 `examples` 用「前文、目标词、后文」标出词语，`answer` 引用选项 ID。保留路线和关卡 ID，内容指纹变化后重新计该关进度。路线可用 `/word-maze/?route=polysemy#play` 直达。修改后运行 `node content_sources/test/test-word-maze.js` 和 `.venv/bin/python manage.py test chinesebook.test_word_maze` |
| 古文精读馆 | `classical/catalog.json` 与一篇章一个 JSON（11 篇古文、1 首古诗、《论语》二十篇和《道德经》八十一章，共 1058 个精读段、371 道练习） | Django 直接读取并校验，无需入库。运行 `node content_sources/test/test-classical.js` 和 `.venv/bin/python manage.py test classical`。分类、插图、原典定位与打印见 [专题维护](../classical/README.md) |
| 病句医院、错别字诊所 | `chinese-clinics.json`（病例、句子和辨析提示），形近字与多音字候选来自四上教材的 `knowledge-data.js` | 病例由 Django 直接读取。改教材字词后运行 `make chinesebook-data`，再运行 `.venv/bin/python manage.py test chinesebook.test_clinics` |
| 场景单词导入来源 | `words-data.js` | `node scripts/export_words_scenario.cjs`，默认导出到 `data/words-scenario.json` |
| 场景单词分级与常用搭配 | `scene-english/u-*.json` 与 `scene-english/targets.json` | Django 页面直接读取。小学按原场景、词头、目标 UUID 和中文版本 UUID 关联，失效时暂停搭配。`junior`（初中）、`senior`（高中）、`college`（高中以上）是三档自编词，按词头、英式音标、场景释义、图示、两组中英搭配排列。高中每场景 6 词；初中和高中以上每场景至少 6 词，不设上限，目前初中每场景 18 到 28 词、高中以上 18 到 23 词。时间分块 `time-blocks.json` 自带的新词（yesterday、hour、minute 等）不重复收进场景词头。新词词头不得与已有词重复，搭配里要出现原形且全书不重复。调整固定目标或版本须复核语义。改后运行 `node content_sources/test/test-scene-english.js` 和 `.venv/bin/python manage.py test words`。 |
| 场景单词对应词 | `scene-english/counterparts.json` | Django 页面直接读取并校验，无需入库。每组含名称、图示、一句说明、两侧名称和成对的词（拼写、英式音标、词性及释义，可选图示、缩写和说明）。词卡上的对应行按拼写挂到小学原词，同名对应只标一次。改后运行 `node content_sources/test/test-counterparts.js` 和 `.venv/bin/python manage.py test words.test_counterparts`。 |
| 场景单词时间分块 | `scene-english/time-blocks.json` | Django 页面直接读取并校验，无需入库。主题下分块，每块含名称、图示、一句说明、若干小节（词与表达）、相关场景与对应组。已有词只写拼写（场景词，或教材里的 year、tomorrow），页面按拼写回到词卡，同形不同义时不链接；新词自带英式音标、词性和释义。侧栏「时间」只列分块，分块 `scenes` 引用的场景不在侧栏重复出现，所以原「时间」场景必须至少被一个分块引用。改后运行 `node content_sources/test/test-time-blocks.js` 和 `.venv/bin/python manage.py test words.test_time_blocks`。 |
| 英语单词思维导图 | [课程、照片和练习](#英语单词思维导图) | Django 直接读取四十二张导图，共用节点、朗读、练习和打印内容。 |
| 词以类聚 · 拼写家族 | `word-families.json`（词尾、例词、音标和释义） | Django 直接读取。改后运行 `.venv/bin/python manage.py test words.test_tree` |
| 词以类聚 · 词根词缀树 | `word-morphology.json`（前缀、后缀、词根家族、整词英式音标、拆分、拼写说明、双语例句与出处） | Django 直接读取并校验，无需生成或入库。保留家族及例词 ID，修改后运行 `.venv/bin/python manage.py test words.test_morphology words.test_tree` |
| 词以类聚 · 单词家谱 | `word-pedigrees.json`（父词、拼写变化、英式音标、词性、释义和双语例句） | Django 直接读取。见[单词家谱](../words/tree_data/README.md#单词家谱) |
| 词以类聚 · 拼读辨析 | `word-contrasts.json`（成对例词、目标字母、读音、提示和双语例句） | Django 直接读取。见[辨析和听辨练习](../words/tree_data/README.md#拼读辨析) |
| 词以类聚 · 构词实验室 | `word-lab.json`（词缀、词基、组合、特殊变化和误搭纠正）、`word-lab-demos.json`（分步字母对照） | 引用家谱和构词卡。见[构词实验室](../words/tree_data/README.md#构词实验室) |
| 词以类聚 · 复合词工坊 | `word-compounds.json`（词块、搭配、整词和词块的英式音标、词义类型、说明和双语例句） | 用英文词头匹配本地插图。见[复合词工坊](../words/tree_data/README.md#复合词工坊) |
| 词以类聚 · 专项练习 | `word-practice.json`（基础题与家谱综合应用）、`word-practice-compounds.json`（复合词）、`word-transfer.json` 和 `word-transfer-extra.json`（举一反三）、`word-fill.json`（独立词形填空）、`word-correct.json`（单词纠错）、`word-reading.json`（短文里的单词家族）、`word-recall-audio.json`、`word-recall-clues.json`、`word-recall-family.json`、`word-recall-extra.json` 和 `word-recall-gaps.json`（[独立写词](../words/tree_data/README.md#独立写词)）、`word-usage-{family,spelling,morphology,base,spelling-extra,morphology-extra,contrast,compound}.json`（[语境写词](../words/tree_data/README.md#语境写词)） | 复用课程中的释义、词块、插图、音标和例句。保留稳定题号，见[专项练习](../words/tree_data/README.md#专项练习)和[复习分类](../words/tree_data/README.md#今日复习与薄弱点) |
| 教材练习 | 与教材共用语数英数据 | `make questionbank-data` |
| 历史、地理 | `history/`、`history-timeline/`、`geo/`、`geo-map/` | `make study-topics-data` |
| 天文、文学、科学 | `astro-*`、`lit-*`、`sci-*` 及 `images/` | `make study-topics-data` |
| 物质实验室 | `matter-data.js` 的 5 室 21 课与物质速查、`matter-app.js` 及 `matter.css`。活动分工见[物质实验室的亲子活动](#物质实验室的亲子活动) | `make study-topics-data` 后运行 `make test-content-sources`、`make test-frontend`、`.venv/bin/python manage.py test catalog.test_study_topics science` 和[浏览器回归](../docs/local-development.md#回归检查) |
| 微生物·看不见的世界 | `microbes-data.js` 的 5 室 21 课和 30 条速查、`microbes-app.js`、`microbes-figures.js` 与 `microbes.css`。分工见[微生物的亲子活动](#微生物的亲子活动) | `make study-topics-data` 后运行 `make test-content-sources`、`make test-frontend`、`.venv/bin/python manage.py test catalog.test_study_topics science` 和[浏览器回归](../docs/local-development.md#回归检查) |
| 概率与统计乐园 | `probability-data.js`（5 园 21 知识点与概率速查）、`probability-figures.js`（图示库与四个实验台包装）、`probability.css`、`probability-app.js`；`probability-labs-data.js` + `probability-labs.js`（掷骰模拟器、调查生成器、蒙特卡洛估 π、反直觉查证台） | `make study-topics-data`。两骰模式的理论值必须等于组合数/36（7 为 6/36）；计数按位置索引（和 2 存 0 号位）；调查模板与查证题 `id` 须稳定，查证沿用天文口径的 `first`/`last` 记录。掷骰频率存 `prob_dice_v1`，调查存 `prob_survey_v1`，撒点存 `prob_pi_v1`，查证存 `prob_myths_v1`；知识点 `id`（ps1-1…）保留维持深链接。模拟计算用 `probability-labs.js` 导出的 `applyRolls`/`piEstimate` 在 Node 校验（固定种子），撒点档在加载时校验 inside≤total，坏档清零。修改后运行 `node content_sources/test/test-probability.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics` |
| 电脑与 AI 怎样工作 | `computing-data.js`（5 站 21 知识点与计算机速查）、`computing-figures.js`（图示库与四个实验台包装）、`computing.css`、`computing-app.js`；`computing-labs-data.js` + `computing-labs.js`（二进制开关台、排序实验台、二分查找台、分类器训练台） | `make study-topics-data`。二分台固定 1～100（floor 取中最坏 7 轮），排序步骤由 `bubbleSortSteps`/`selectionSortSteps` 生成、画面显示最后一步执行后的状态；训练果子固定 12 个，阈值 6 必须全对，考试果子按苹果 5～10、柠檬 1～7 生成保留重叠区。开关档存 `computing_binary_v1`，目标数存 `computing_search_v1`，阈值与考试累计存 `computing_classify_v1`；知识点 `id`（cp1-1…）保留维持深链接。纯计算（二进制往返、排序收敛、二分轮数、分类口径）用 `computing-labs.js` 导出的函数在 Node 校验。修改后运行 `node content_sources/test/test-computing.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics` |
| 食物的旅行 | `food-data.js`（5 站 20 知识点与食物速查）、`food-figures.js`（图示库与三个实验台包装）、`food.css`、`food-app.js`；`food-labs-data.js` + `food-labs.js`（溯源台、作物传播时间线地图、营养搭配模拟器） | `make study-topics-data`。溯源台三餐各有 5 站旅程与一道小问题，`farthestIngredient`/`nearestIngredient` 依赖概略距离排序；传播地图固定 4 种作物，事件按年代递增、玉米马铃薯 1492 年前不得离开美洲，地图坐标对应 640×360 简化底图；营养模拟器 20 道菜品按五类取一份，星级 = 基础五档（主食/蛋白/蔬菜/少糖/能量）加水果或奶、粗粮两个半星加分。溯源档存 `food_origin_v1`，餐盘存 `food_meal_v1`，知识点 `id`（fd1-1…）保留维持深链接。纯计算（最远/最近食材、传播点亮、营养评价）用 `food-labs.js` 导出的函数在 Node 校验。修改后运行 `node content_sources/test/test-food.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics` |
| 科学流言粉碎机 | `science-rumors.json`（24 项任务的说法、证据卡、判断、迁移题与出处，另含可选 `icon`、`media` 和 `activity`） | Django 直接读取。`skills` 为四种查证方法，任务 `skill` 引用其 ID；`challenge` 为迁移题，含题干、三个稳定选项 ID、逐项反馈和正确选项，详情与五题训练共用；`toolkit_sources` 保存方法出处。`media` 记录本地素材路径、图注、署名与原始资料页，`activity` 记录材料、步骤和注意事项。新增媒体放在 `static/science/rumor-media/`，也可复用本系统已有素材。保留任务 `slug` 以维持深链接和旧版进度；本机收藏、手记、待巩固和训练轮次由 `static/science/rumors-learning.js` 管理，不写入题库或数据库。修改后运行 `node content_sources/test/test-science-rumors.js`、`node --test scripts/test_rumors_learning.cjs` 与 `.venv/bin/python manage.py test science.test_rumors` |
| 二十四节气馆 | `solar-terms.json`（节气、三候、习俗、农谚、24 个观察任务、12 道挑战、72 个联读任务、课程关联、出处与诗篇定位） | Django 直接读取。诗篇按题名、作者及从零开始的段落序号在当前简体语料中取句。保留季节与节气 `id` 以维持深链接和本机观察笔记，挑战的 `term` 指向节气卡。`learning_lessons` 登记课程 ID 与标题，`learning` 维护每卡地理、文学与读诗问题，校验时核对课程源中的真实 ID 和标题；跨页 `solar_term` 只按已知节气 ID 恢复。修改后运行 `node content_sources/test/test-solar-terms.js` |
| 人体奥秘站 | `human-body.json` 的 12 课、三条路线、18 幅本地观察图和出处、36 道自测、人体图层、健康生活情境、成长路线和脉搏手册。见[人体奥秘站的亲子活动](#人体奥秘站的亲子活动) | Django 直接读取。运行 `make test-content-sources`、`make test-frontend`、`.venv/bin/python manage.py test science.test_body` 和[浏览器回归](../docs/local-development.md#回归检查) |
| 汉字演变馆 | `hanzi-evo-*`、`images/glyphs/`（古字形 SVG）与 `hanzi-evo-availability.json` | `make study-topics-data`；字形重抓见 `scripts/fetch_hanzi_glyphs.py` |

`make test-content-sources` 运行本目录的源文件校验。`make content-data` 重生成全部随项目维护的文件和题库批次；命令只写文件。题库题目发生变化时，按[题库数据说明](../questionbank/data/README.md)处理新批次。已发布批次的备注可能保留旧来源名称，以维持原有导入指纹。

专题的统一版关联和去重内容维护在 `static/study_topics/connections-data.js`，平台样式维护在同目录的 `platform-bridge.css` 和 `course.css`。历史和地理的知识摘要保留在各自的 `assets/audio/*.txt`，按原链接提供 UTF-8 文字稿。地理图谱底图随源文件保存，重制工具在 `geo-map/scripts/`。

音标、成语场景和接龙的现行实现及测试分别在 `phonetics`、`idioms` 和 `chain`。旧离线页面、旧音标数据和旧成语玩法的实现与测试随离线版归档。

### 英语单词思维导图

[课程文件](english-mind-maps.json)按 take、School、happy、play、sun、water、light、tree、breakfast、hand、move、home、baby、food、shape、weather、job、rhyme、sea、material、habitat、body、opposite、tool、letter、menu、music、hidden、wear、builder、double、sport、cook、vowel、travel、change、silent、group、visit、join、cover、season 排列，其中 take、play、sun、light、breakfast、hand、move 各 6 个分支，其余各 8 个。图和节点的 `id` 用于链接，例如 [直接看读书的例句](http://127.0.0.1:8012/words/maps/?map=school&node=read)。保持 ID 稳定，音标使用美式读音，数据不带外层斜杠。填空打印版也会显示题头 `question`，避免在题头写出分支英文。每张图的 `label` 用在目录，`guide` 提示怎样观察分支。各项练习沿用课程顺序逐批增加，实际启用范围见[导图配置](../words/mind_maps.py)。同图英文、中文线索和照片不能重复，回忆提示使用中文。School 按人物、动作、物品、地点分成四对，四种动宾搭配及用法说明保存在同图的 `patterns` 中。调整选词时须同步核对主谓一致、动词搭配和 16 种句意。

从 play 起，每个节点附带一道 `quiz`。分支英文须在例句中作为完整词或搭配出现一次，`answer` 是其中连续的一段原文，`others` 提供两个不同的干扰项。play 挖掉搭配开头，sun 挖掉后半段，water 和 tree 挖掉完整词。light 练习搭配词，breakfast 练习 of 前的计量词。hand 练动词或合成词后半段，从 move 起练完整的单词。服务端按原文生成缺口两侧的文字，保留 sun hat 的空格。换题时检查译文和图片是否足以选出唯一答案，避免把其他自然说法当作错误选项。

从 light 起，「想一想」里支持「只看照片」。`photo_prompt` 用中文写观察方法，隐藏中英文词语和分类时使用。主动查看提示的分支会进入本轮重练，切换显示方式不清空进度。

从 hand 起，「找搭档」在每个节点用 `partner.id` 指向另一列同行的分支，前半列和后半列按相同顺序排成对。每个方向各写一道 `partner.prompt` 中文联想题，从另一整列英文中选出唯一搭档。答错时用目标分支的 `hint` 提示，将出题分支加入重练。答对后并排核对两张照片，点读搭档及例句。

从 baby 起，「选一选」可勾选「自己拼写」。`quiz.answer` 必须等于整个分支英文，使用一个小写单词。照片、中文和句子要能确定词形，包括单复数。输入忽略首尾空格和大小写。空答案只提醒，拼错提示首次不同的字母位置，答错或点击「看选项」会把本题加入重练。换练习后保留本题草稿，完成或重开时清空。

从 weather 起，「拼一拼」可勾选「听音找图」。每次读一个分支词，四个选项包含本词与同行搭档，另两张从同图其他分支抽取。可重听，点「中文提示」或选错会将本词加入重练。听音与原配对分别保留本页进度。rhyme 的「找搭档」答对后还可点「听一对」，比较开头的辅音和相同的韵尾。

从 sea 起，「找搭档」可选择「照片连线」。用两列各四张照片，将左列每张图和右列对应的搭档连起来。两列分别打乱，出题依据与「找搭档」共用的 `partner`。选错会提示并把左图加入重练。连对后显示两个词和相同的编号，点击可分别听读。切换练习保留次序、选择和已连好的线。单对重练仍提供右列全部四张图。换图时核对外形、材质和环境线索，避免仅凭卡片原来的位置猜答案。

从 body 起，在「照片连线」中可勾选「盖住右图」。先看右图和字母的位置，再盖住未连上的照片。选错时翻开这张右图供核对。切换左图后，只展示当前左图选错过的照片和已连好的搭档。可随时取消遮盖，位置和连线不变。重练或重开后重新洗牌并展示照片。body 右列例句要同时说出物品和左列的身体部位，opposite 要让两边的相反状态能从图中区分，tool 要能从工具外形辨认搭档。

从 letter 起，「找搭档」有「选英文」「听音配对」「照片连线」三种玩法，各自保留本页进度。听音配对的中文指引写入 `audio_partner_prompt`，避免透露英文答案。听到本词后从另一列的四张照片中选搭档，和「拼一拼」中听本词找本图的任务分开。重听不计错，看中文提示或选错后可重练。答对后两个词和联想例句都能点读。左列例句必须同时包含两个完整的分支词，正反向共用。可用中文 `listen_prompt` 单独说明听音找图的观察方法。letter 的同行词只换第一个字母，menu 选食物举例，music 用能看清的局部和演奏用品指向乐器。

hidden 用连续的三个字母联想两个词。左列短词在对应的右列长词中只出现一次，其他三个长词均不能包含它。只把拼写当作记忆线索，不据此推断词源或读音。在「找搭档」的「选英文」中配对后可以点出短词的起点，选错会加入重练，点「下一题」可跳过这一步。wear 通过身体部位练习穿戴和位置，注意腰带用 around。builder 的动物与作品配对须有实拍依据，比如筑坝时区分河狸坝和巢屋。三图均可反向练习。

double 的每个词只能有一对挨在一起的相同字母，同行共用一对，两列中每对都只出现一次。服务端从英文推导 `double_letters`，无需在源文件另填。在「找搭档」里选对英文后，点所选词里双写字母的第一个。点第二个会提示向左移一格。与 hidden 共用切换恢复和错题重练。sport 将运动员照片与器材特写配对。cook 将厨具和成品配对，题目要说清做法和器具特征，避免把其他可行搭配判错。

vowel 的每个词内部恰有一个元音字母。把这个字母遮住，同行剩下的字母和空位要完全一样，不同行要能分清。服务端从英文推导 `vowel_letter`。在「找搭档」里选对英文后，点原词里的元音字母就能换出新词，再点「听一对」比较读音。点错会加入重练，切换模式保留选中的位置。travel 通过交通工具全景和轨道、部件、用具的照片区分听本词与听搭档。change 用两组生长和两组动手制作的例子，练习按时间顺序正推、倒推。照片用来表示不同阶段，无需假定是同一个体。

silent 在每个分支标注 `silent_letter`。先核实读音，再选两个词中都不发音的同一个辅音字母，每词只出现一次，不同行的目标要有区别。选对搭档后，在目标词中点出字母，点错可重练。group 左列动物用单数，`plural` 写复数，如 goose 对应 geese。右列例句需包含完整搭配，如 a flock of geese。服务端生成 `group_phrase`，正反向配对后都能从单只读到一群。visit 按行连接地点和能见到的事物，场景和特写可来自不同地点，文案避免把两个地点当成同一处。

join 的左列分支在 `compound` 中填写合成词的 `en`、`zh`、独立 `photo`、含该词的 `sentence` 和对应的 `translation`。英文必须是同行两词从左到右直接合写的结果。两种出题方向都按这个顺序拼词。进入「找搭档」的「选英文」，选对搭档后再选哪个词在前。选反计入重练，拼对揭晓第三张照片和新词例句，点表达式依次听两个短词和合成词。合成词照片也有单独署名，打印页底部另列四个合成词，填空版隐藏英文。cover 使用动物全貌与身体细节的特写，season 区分四季风景和物品近照。季节仅作为联想线索，出题需结合本图场景。

每条 `photo` 以 `专题名/照片键` 直接引用对应的 `english-专题名-photos.json` 原始登记。322 个分支和 4 个合成词共用 326 张照片，其中 60 张复用现有专题，另 266 张见[补充照片及许可](english-mindmaps-photos.json)和[本地素材](../static/english_mindmaps/photos/)。使用站内缩略图和原照，卡片按版面裁切展示，详情保留原比例。作者指定个人网站署名时，在照片清单的 `author_url` 中登记 HTTPS 网址。来源列表、词卡、练习和打印页会保留该链接。替换照片须先核对来源、作者、许可、中文说明和实际裁切。无需导入词库或生成基础包。

修改后执行 `.venv/bin/python manage.py test words.test_mind_maps`。本地服务运行时可执行 `node scripts/test_english_mind_maps_browser.cjs http://127.0.0.1:8012`，按环境设置 `PLAYWRIGHT_MODULE`，使用已安装的 Chrome 可加 `PLAYWRIGHT_CHANNEL=chrome`。脚本在竖屏、宽屏实测点读参数、无语音提示、只看照片与提示后重练、拖放和键盘配对、听音找图、听音配对、双向找搭档与押韵对读、照片连线、盖住右图与单对重练、补句与拼写纠错、错题重练、造句及口述自评，另检查署名链接和大字下的中心词。

### 工程插画与互动

总览和详情复用 `templates/study_topics/works/<id>.html` 的 800 × 320 SVG 场景。元素 ID 带专属前缀，图片引用限图内，初始图在无脚本时也要能读懂。原理图沿用 `static/study_topics/great-works.svg` 的 360 × 160 坐标及原有线索锚点。

详情只载入这一项的 `static/study_topics/works/<id>.js`。用 `initial` 初始化，`step` 返回新状态，`draw` 更新场景，`describe` 提供读数、反馈、达成条件和按钮状态。共用的 `great-works.js` 管理亲子交互。猜想、操作及对照图只保留在页面中，自评由本人标记和撤销。运行 `node --test scripts/test_works_*.cjs`，启动开发服务后可用 `node scripts/test_great_works_browser.cjs http://127.0.0.1:8012 chromium` 检查整页，也可将浏览器换为 `webkit`。浏览器依赖见[本地开发](../docs/local-development.md#回归检查)。

### 文学人物关系与作家名片

`lit-data.js` 的 `authors` 保存 41 张名片（稳定 ID、年代、代表作、趣闻、课程 ID 与出处），`classics` 保存四大名著 31 位人物的情节、回目、版本和关系分支。每条 `links` 用 `from`、`to`、`label` 标明两个人的关系，分支需从 `rootId` 连通且无环；人物只在一个分支出现。小说中的关系与历史事实分开说明，作者署名沿用课程通行说法，格林兄弟注明共同搜集整理。外部原文标注需联网，本地情节和名片不依赖网络。

新增字段先补 `test/test-lit.js` 的结构、关系完整性与课程引用校验。`lit-app.js` 负责展开、人物选择、分类、搜索与深链接，`lit.css` 负责卡片和关系树，沿用共用侧栏的右侧默认位置与位置记忆。入口为 `/literature/#view-relationships`、`/literature/#view-authors`；人物可用 `#relationships-sanguo-zhugeliang`，作家可用 `#author-sushi`，原有 `#lesson-lu6-5` 等课程链接和掌握记录继续可用。

修改后运行 `node content_sources/test/test-lit.js`、`make study-topics-data`、`.venv/bin/python scripts/build_study_topics.py --check`、`make test-frontend` 和 `.venv/bin/python manage.py test catalog.test_study_topics`。交互回归在 `scripts/test_lit_explore.cjs`，覆盖切书、选人物、分类、搜索、深链接、旧记录与不可用的浏览器存储。

### 天文宇宙漫游

`astro-media-data.js` 维护 3 个主题的中文图注、观察任务、原始媒体与外部资料链接，以及 8 颗行星的近似数值和模型说明；`astro-media.js` 负责大图、原生视频和三种比例视图。6 幅图、2 张额外视频封面和 3 段 WebM 动画保存在 `images/astro/roam-*`，随 `make study-topics-data` 发布，页面无需连接外部图库即可看图和播放。各素材的 `source` 是说明页，`original` 是原始下载地址，核对日期记录在 `checked`。外部探索明确标为需联网。

修改后运行 `node content_sources/test/test-astro-media.js`、`node content_sources/test/test-astro.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics`。入口为 `/astronomy/?view=universe`，可用 `#roam-solar`、`#roam-galaxy`、`#roam-deep` 直达各主题；课程仍使用原知识点与学习记录。

### 科学微粒与电路演示

`sci-demo-data.js` 维护三态说明、温度与模型限制、串并联通断反馈和出处；`sci-figures.js` 负责图示与开关，`sci-demo-motion.js` 负责显式播放、步进和暂停清理。复用 `su2-2`、`su5-2` 课程，保留原课文与知识点 ID。新增说明字段先补 `test/test-sci-demos.js` 的校验，再运行 `node content_sources/test/test-sci-demos.js`、`node content_sources/test/test-sci.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics`。

### 光路与水循环观察

`sci-process-data.js` 维护光路介质参数、分段说明、水循环四步和模型限制，`sci-process.js` 与 `sci-process.css` 负责观察交互。光路接在科学 `su4-2`；水循环接在地理 `gu5-1` 原有的「动画：水循环过程」实验中。统一编排已将科学 `su7-3` 改为节水测量活动，不在这里重复水循环正文。地理文件源通过 `../sci-process*` 引用本系统内的共享文件，生成器将其解析到本地 `study_topics/sci/`；两项保留原课程和实验入口。

新增说明字段先补 `test/test-sci-process.js`。修改后运行该校验、`test/test-sci.js`、`test/test-geo.js`、`make study-topics-data`、`make test-frontend` 和 `.venv/bin/python manage.py test catalog.test_study_topics`。水循环的旧图保留作脚本或数据缺失时的手动四步降级，旧的无限自动循环已移除。

### 光合作用与食物链观察

继续复用 `sci-process-data.js`、`sci-process.js` 与 `sci-process.css`，新增 `photo`、`foodchain` 两组观察说明。节点名称、关系方向、分段说明、模型限制和出处维护在数据文件，SVG 布局和播放逻辑留在渲染器。`test/test-sci-process.js` 校验节点／阶段 ID 唯一性、关系引用与方向，避免把原料进出、取食方向画反。原知识点 `su6-2`、`su6-4` 和五种生物保持不变，动效模块或数据缺失时由 `sci-figures.js` 保留原静态图。

修改后运行 `node content_sources/test/test-sci-process.js`、`node content_sources/test/test-sci.js`、`node content_sources/test/test-geo.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics science`；共用控制器改动也应回归地理水循环。分段顺序只用于讲解，不代表自然过程必须排队进行；食物链亮点只表示传递方向，不表示不变的能量数量。

### 人体奥秘站的亲子活动

主文件保留原课程 `slug`、题目 `id` 和科学实验室的 `su6-5`，延续深链接及学习足迹。新增字段先补 `test/test-human-body.js` 或 `test/test-body-*.js`。主文件和 `static/science/` 的互动资源直接加载，不经过专题生成器。新增版本同步 `templates/science/body/base.html` 的静态资源版本号。

- `trails[].steps` 每条四站，每课恰好出现一次。`lessons[].family` 维护猜想、选项、正确下标、家长提示、证据、复述、接力线索和下一站的问题。Django 从同一份课程组装路线与接力赛。原课可用 `#together`、`#activity`、`#discovery`，首页可用 `#trails`、`#relay`、`#discoveries`。无脚本时保留静态图文、复述问题和各站链接。
- `body-family.js` 的轮答只在当前课保留，第一票隐藏，两人选完后再展开证据，也可以直接跳过。发现册使用独立键 `study.body.discoveries.v1`，每课按 `slug` 保存观察 `seen` 和解释 `idea`，两栏清空即移除，存储失败时只留在本页。发现卡打印只取当前问题、提示、文字和换位任务。保留 `study.body.progress.v1` 学习足迹、`study.body.pulse.v1` 脉搏手册及原重置范围。
- 前六课的 `animation.modes[].phases[]` 驱动 `body-process.js`。定格侦探、物质去向与免疫等新互动分为 `frames`、`exchange`、`rhythm` 三组，每课只加载一组 `body-组名-data.js`、`body-组名.js` 和 `body-组名.css`。画面应交代简化之处，模型数值只用于比较。后六课同时保留 `route_title` 与 `stops[]` 的三步讲解。图库 `gallery[].clues` 的两条线索同时供课文和大图窗口使用。
- `expedition.organs[]` 维护器官档案，`expedition.layers[]` 维护图层说明，图形在 `templates/science/body/system-layers.html`。`health.scenarios[].links[]` 同时生成情境到课程及课程回情境的入口。`growth.stages[]` 维护成长时间线。

### 微生物的亲子活动

课程锚点 `#lesson-mmX-Y`、图示 ID 和掌握标记 `microbebook_v1` 保持稳定。活动材料为本地插画、概念模型和生活情境。观察限定在屏幕内，食品课围绕成品和安全判断展开。数据中的图注说明简化之处，联网资料供家长选读。新增字段先更新 `test/test-microbe*.js`，生成清单在 `scripts/build_study_topics.py`，交互测试在 `scripts/test_microbe_*.cjs`。

- `microbes-data.js` 维护每课的猜想、证据、提示、换位讲解和三条三站路线。`microbe-family.js` 负责轮答、单课、手册和打印。第一票保密，提前看证据就结束本轮。重绘卡片会重置本轮猜想。`#microbe-notes` 按课汇总观察和解释，存于 `microbe_notebook_v1` 的 `seen`、`thought`。两栏清空移除该课记录。打印后恢复原折叠状态。
- 第一、三室由 `microbe-atlas-data.js`、`microbe-art.js` 和 `microbes-figures.js` 维护水滴、家族与食品线索。成品观察在 `microbe-food.js`，面包切面按同一组球形气室求交。配套脚本缺失时显示原课要点和观察问题。
- 第二室的 `microbe-optics-*` 数据和同名 JS、CSS 维护工具、分辨率和单位活动。五级缩放台使用 `microbe-scale-data.js` 与 `microbe-scale.js`，级序为 hair、cell、bacteria、virus、molecule。图中标尺与代表尺寸共用一套数值。保持 6 道挑战 ID、选项顺序和课程回链，`microbe_scale_v1` 的 `first` 和 `last` 分别记录首次和最近选择。
- 第四室的 `microbe-defense-*` 数据和同名 JS、CSS 讲解身体防御与免疫记忆，免疫课延伸到人体奥秘站。第五室由 `microbe-habits-*` 数据和同名 JS、CSS 维护。洗手公平比较台的虚拟亮片不能用来估算实际清洁效果。沿用 `microbe_handwash_v1`，保留原猜想、揭晓与笔记，亮片使用独立的 `starGuess`、`starSeen`。观察和解释分别写入 `note`、`reason`。存储不可用时在当前页面暂存，刷新会丢失。

### 物质实验室的亲子活动

课程数据和互动沿用 `mu1-1` 至 `mu5-4`，直接链接用 `#lesson-mu2-1` 这样的锚点。模板只在本专题按数据、活动、图示、应用的次序加载。生成清单在 `scripts/build_study_topics.py`。先在 `test/test-matter*.js` 增加结构校验，调整活动时同步维护 `scripts/test_matter_*.cjs`。原图保留作活动脚本缺失时的后备。

- `matter-family-data.js` 维护每课的猜想、证据、提示和换位任务，以及三条路线。`matter-family.js` 管轮答、单课、打印和路线链接。第一票先隐藏，明确跳过即结束本轮。课堂猜想和参数只保留在当前卡片，重绘会复原。掌握标记沿用 `matterbook_v1`。
- `matter-phase-*`、`matter-elements-*` 的数据与同名 JS、CSS 负责三态及元素活动。元素定位省略空列，保留实际族号，跳转本站元素资料卡。`matter-bench.js` 使用家庭活动数据里的 11 个模型，涵盖溶解分离、酸碱显色和反应观察。图、读数和提示由同一状态绘制。溶解量按[美国化学会数据表第 4 页](https://www.acs.org/content/dam/acsorg/msc/downloads/chapter-5/lesson-6/ch5-l6-activity-sheet.pdf#page=4)取约数。中和配对只对给定强酸和强碱模型成立。
- `matter-figures.js`、`matter-figures.css` 维护 pH 双杯及反应表。颜色以 `samples` 为准。`matter_reactions_v1` 的旧 `guess/seen/note` 仍可读，新 `reason` 记录解释。勿将笔记直接拼进 HTML。
- `#mix` 对应 `matter-mix-data.js`、`matter-mix.js` 与 `matter-mix.css`。材料 ID、按字典序拼出的 `a+b` 和 `kind` 保持稳定，45 组必须全覆盖。`matter_mix_records_v1` 沿用原数组，存最近 40 次，另保留未在其中的其他配对各自最近一次，重复不增加已观察组数。记录只在混合完成时写入，清空须二次确认。混合与反应表遇到存储不可用时会提示并在当前页暂存，不走后端。

#### 物质实验室的分段观察

`sci-process-data.js` 另维护物质实验室共用的 `dissolve`（溶解）、`filter`（过滤）与 `burn`（燃烧条件与灭火）三组场景：溶解、过滤是带路径的静态实验场景，燃烧沿用节点高亮（步骤含 `from`/`to`）。物质实验室在 `matter-figures.js` 注册 `process-*` 包装图调用 `SciProcess.html(kind)`，播放器、样式与动效偏好和科学课程共用；播放器或数据缺失时退回静态示意。修改场景说明后运行 `node content_sources/test/test-sci-process.js` 与 `node --test scripts/test_sci_process.cjs`，并按上表回归物质实验室页面。

### 科学实验室的亲子活动

- `sci-data.js` 维护原课和动物翻卡。`sci-family-data.js` 按课号提供两选一的 `rounds`、独立的例题提示 `hints`、三份 `scenes` 和试听参数 `listening`。先更新 `test/test-sci-family.js`，再改数据。选项从 0 编号，提示留到孩子需要时再看，原有 `example.steps` 跟随答案揭晓。`sci-family.js` 管理轮答、换位、单课和打印，`sci-scenes.js` 绘制水位、发芽和照明示意。猜想不计分，掌握标记沿用 `scibook_v1`。
- `sci-optics`、`sci-design`、`sci-field` 分别维护光学、力与材料、观察手册。每组的 `-data.js` 放条件和讲解，同名脚本与样式负责操作和显示，校验在 `test/test-sci-组名.js`。小孔两端光线按孔心和距离比例延伸，`sci-figures.js` 另有静态回退。手册使用 `sci_field_v1:<读者>:<课号>`，读者取当前账号编号或 `guest`，空读数用 `null`，示例不写实测。存储被拒时暂存于当前页面并提示。
- `sci-app.js` 先合并专题关联再按 ID 挂载，换页或搜索时清理播放器。原课的覆盖内容和跨专题链接维护在 `static/study_topics/connections-data.js`。生成器清单见 `scripts/build_study_topics.py`，模板依赖见 `templates/study_topics/course.html`。运行 `make test-content-sources`、`make study-topics-data`、`make test-frontend` 和[本地浏览器回归](../docs/local-development.md#回归检查)。

### 声音与简单机械观察

`sci-experiments-data.js` 维护声音介质、快慢与幅度参数、三种机械的说明、理想模型限制与出处，`sci-experiments.js` 负责数值计算和播放，复用 `sci-process.css`。入口沿用科学 `su4-4`、`su4-5` 和 `su3-5`，不新增课程或学习记录。`sci-listen.js` 读取 `su4-5` 波形滑杆的档位，按需试听、保存对照音和出听辨题，播放与回退见[学习动效](../docs/learning-effects.md#科学实验室亲子试听)。动效模块或数据缺失时由 `sci-figures.js` 保留原静态图。

新增字段先补 `test/test-sci-experiments.js`。修改后运行该校验、`test/test-sci.js`、`make study-topics-data`、`make test-frontend` 和 `.venv/bin/python manage.py test catalog.test_study_topics science`。原有心跳控制在 `static/science/body.js`，丝路旅行控制在 `history/lab.js`，两者也遵守统一动效和系统减少动态设置；后台、离屏、离页时停止，手动阶段仍可用。

### 磁铁、电磁铁与昼夜四季

磁铁 `su5-4` 和电磁铁 `su5-5` 继续扩展 `sci-experiments-data.js`、`sci-experiments.js`，分别维护相对磁极说明、电流／匝数范围、通断电说明、模型限制和出处，字段由 `test/test-sci-experiments.js` 校验。计算与 SVG 留在控制器，`sci-figures.js` 保留静态回退。正文和静态图同步使用「断电后磁性大大减弱」，不再把剩磁说成必定为零。

地理沿用 `gu4-3` 的四季探究实验，`geo/earth-data.js` 维护昼夜与四季的四个位置、纬度、倾角和模型说明，结构先由 `test/test-geo-earth.js` 校验；`geo/earth.js` 负责两种图示、示意昼长计算和有限播放。`geo/lab.js` 挂载到原弹窗，与水循环互斥，关闭或切页时暂停；依赖失效仍使用原四季图与四个位置按钮。发布文件由 `build_study_topics.py` 同步，复用 `sci-process.css`，不新增天文入口或课程知识点。

修改后运行上述两项结构校验、`node content_sources/test/test-sci.js`、`node content_sources/test/test-geo.js`、`make study-topics-data`、`make test-frontend` 和 `.venv/bin/python manage.py test catalog.test_study_topics science`。前端回归分别在 `scripts/test_sci_experiments.cjs` 和 `scripts/test_geo_earth.cjs`，覆盖方向、昼长、条件独立、播放生命周期及降级。浏览器同时回归原电路、地图与水循环。

### 浮沉与框架稳定观察

科学原知识点 `su3-2`、`su8-4` 继续扩展 `sci-experiments-data.js` 的 `buoyancy`、`structure` 数据，物块相对密度、观察说明、推动方向、斜杆选项、图中标签和模型限制由 `test/test-sci-experiments.js` 先校验。`sci-experiments.js` 计算浸入比例、浮力与重力对照，以及固定杆长的框架几何，沿用原播放器生命周期；没有新库或额外入口。

`sci-data.js` 同步说明漂浮稳定时受力平衡，限定三角框架保持形状的条件；`sci-figures.js` 保留静态回退并同步修正受力、框架斜杆及图注。修改后运行 `node content_sources/test/test-sci-experiments.js`、`node content_sources/test/test-sci.js`、`make study-topics-data`、`make test-frontend`、`.venv/bin/python manage.py test catalog.test_study_topics science`。浏览器核对三种浮沉结果、框架左右推动和拆装循环，并回归共用播放器的简单机械与电磁铁。

### 月相与日月食观察

`astro-observation-data.js` 是八种月相说明、两类日月食步骤、模型限制和出处的主来源；`astro-observation.js` 负责联动图示与播放清理。`astro-figures.js` 沿用 `demo-astro-moonphases`、`astro-eclipse`，动效脚本失效时读取同一份月相说明显示静态图；`astro-app.js` 支持原知识点 ID 的直达链接。修改后运行 `node content_sources/test/test-astro-observation.js`、`node content_sources/test/test-astro.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics`。不要把模型中的月相天数用作当日天象预报。

天文漫游进阶功能：`astro-discovery-data.js` 维护五级宇宙地址、三条光信号路线与六道观察挑战；`astro-discovery.js` 计算传播时间并管理浏览器挑战记录（首次答案与最新答案分开，存储不可用时使用当前页面内存）。不计入账号积分或原课程掌握标记。增加 `node content_sources/test/test-astro-discovery.js` 校验数据、计算和存档过滤；新增锚点为 `#roam-address`、`#roam-light`、`#roam-challenges`。图片沿用本专题素材，传播时间使用真空光速与平均距离估算，非实时天体测距。

### 二十四节气馆：交节、简笔画与家乡日记

`solar-terms.json` 的 `solarLongitude` 为每节气的太阳黄经，`phenology[].scene` 与 `custom_scene` 引用 `experience.scenes.kinds` 的简笔画类型；说明继续读原三候、地方习俗，不再复制正文。`experience` 维护北京时间、支持年份、模型说明、6 秒单幅时长与天气选项。新增结构由 `test/test-solar-terms.js` 先校验，Django 直接读取，不需要生成或导入数据库。

`static/study_topics/solar-calendar.js` 复用本系统 Astronomy Engine 2.1.19，用太阳视黄经每 15°的交节时刻判断当前区间。计算覆盖当前及相邻年份，避免一月与冬至跨年出错；支持 1900—2100 年，统一显示北京时间。当前卡和目录入口同时突出，顶部倒计时可直接回卡或记今天；每分钟与返回前台时刷新，保留原季节筛选和深链接。节气含义参照[香港天文台](https://www.hko.gov.hk/tc/gts/time/24solarterms.htm)，2026 年立冬与小雪时刻对照其年历；不拿卡片常见日期硬套每一年。

`solar-scenes.js` 为 24 张卡提供共 96 幅简笔画。每卡按初候、二候、三候和习俗点选，单幅 6 秒、连看 24 秒，到尾停止，多个播放器互斥；收起、离屏、筛掉卡片、开日记或挑战、后台和离页时暂停。减少动态仍可读画面与原说明。解冻、隐虹与雷收声分别减少冰面或淡出，旧说用书页和想象提示，不把动物互变画成现代生物学事实。

`solar-diary.js` 按条目保存 `study_solar_diary_v2:<条目ID>`，字段为节气、日期、家乡、可选地点、天气、可选实测气温、植物、动物和手记。家乡以城市或乡镇自由填写，不读取定位或外部天气。可以按年、季节和家乡组合筛选，按日期倒序阅读，同节气跨年、连续多天均可记；导出包含全部条目，不受当前筛选限制。新记录不覆盖同节气的旧页。

旧键 `study_solar_note_v1:<节气ID>` 只在读取时适配，不自动迁移、删除或改写。编辑旧页仍写原键并保留版本 1 的日期、地点和文字，同时增加可选日记字段，让旧窗口仍能读取基本笔记；删除旧页需主动确认。新旧记录的保存、删除都比对打开时的原值，遇到其他窗口修改先提示，不静默覆盖。存储受限或已满时保留表单并显示未保存；坏记录留在原存储，不当作空记录覆盖。家乡预填单独保存在 `study_solar_hometown_v1`，观察记录仍由当前浏览器的使用者共同查看。

验证：`node content_sources/test/test-solar-terms.js`、`node --test scripts/test_solar_terms.cjs`、`make test-frontend` 与 `.venv/bin/python manage.py test geographystudy.test_solar_terms catalog.test_study_topics`。行为测试覆盖独立交节时刻、跨年、闰日、旧笔记兼容、多条保存、并发修改、坏存储、筛选导出和有限场景帧。

### 天文实验室

入口 `/astronomy/?view=lab`，四项玩法分别使用 `#sky-moon`、`#sky-planets`、`#sky-polaris` 和 `#sky-missions`。侧栏直接进入实验室，太阳系、月球、恒星、航天课程也提供对应链接；原知识点 ID、搜索、宇宙漫游与掌握记录继续使用。

`astro-lab-data.js` 维护日期范围与说明、冥王星、3 道比较题、北斗七星的示意坐标和四步找星说明，以及 7 个探月、7 个探火星代表性里程碑。任务日期区分发射、入轨、着陆、返回；成果不是都发生在同一天。14 站是已发生的精选清单，不代表完整或最新任务名录。每站保存 NASA 或国家航天局出处。原八行星数值集中在 `astro-media-data.js`，补充稳定 ID、平均参考温度与公转天数，直径统一为 NASA 数据表的近似赤道直径。冥王星属于矮行星，不写成九大行星；岩石表面温度和四颗巨行星约 1 巴大气处温度分开说明。

`astro-moon-calendar.js` 在原 `astro-observation.js` 图示上挂接日期。选日期统一取北京时间 20 时，前后换日不受电脑所在时区或夏令时影响；此刻使用系统时间，每分钟刷新，后台暂停刷新，手动选月相、拖滑块或播放模型后退出日期同步。月相角和亮面比例由本地 Astronomy Engine 2.1.19 计算，避免把固定 29.5 天模型直接当成日期月相。引擎原文件与 MIT 许可放在 `vendor/astronomy-engine/`，生成时复制到本专题；校验元数据保存原文件 SHA-256。来源为官方 npm `astronomy-engine@2.1.19`，下载包完整性以 npm 发布的 SHA-512 核对，无需运行时联网或 npm 构建。

`astro-lab.js` 负责排序、三题反馈、目的地筛选和有限找星播放。星位经过简化，天璇指向天枢、从天枢继续约五倍的方向由坐标校验；不是实时星图。播放遵循系统减少动态和统一偏好，离屏、后台、离页和切换课程会清理。数据结构与引用先由 `node content_sources/test/test-astro-lab.js` 校验；`scripts/test_astro_lab.cjs` 对照[美国海军天文台 2024 月相历表](https://aa.usno.navy.mil/api/moon/phases/year?year=2024)，并验证闰日、时区、日期控制清理、数值排序和时间顺序。

修改后运行上述源校验、`node content_sources/test/test-astro-media.js`、`node content_sources/test/test-astro-observation.js`、`node content_sources/test/test-astro.js`、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics`。

### 天文专题总入口

`/astronomy/` 使用独立的轻量目录模板 `astronomy_portal.html`，加载 `astro-data.js`、`astro-photos.js`、`astro-portal.js` 与 `astro-portal.css`。9 个主题卡片用 `ASTRO_PHOTOS.banner` 配本地实景照片，46 个问题复用原 `units`，七个工具入口的文案维护在 `ASTRO.portal`，由 `test/test-astro.js` 校验；搜索同时筛选工具、主题与问题，并展开对应问题。具体讲解及互动通过 `?view=au1`、`?view=lab` 等原视图打开。旧 `/astronomy/study/` 保留永久跳转，参数与锚点继续解析；无视图参数的 `#lesson-*`、`#roam-*`、`#sky-*`、`#mission-*` 在目录中补齐视图后定位。星表独立为 `/astronomy/stars/`，原 `/astronomy/<编号>/` 不变，旧根地址的星表筛选参数转到新星表入口。修改后运行源校验、`make study-topics-data`、`make test-frontend` 与 `.venv/bin/python manage.py test catalog.test_study_topics astronomy`。

### 天文实景照片

`astro-photos.js` 是单元横幅与「宇宙真面目」知识点照片的唯一清单，图片文件保存在 `images/astro/`（本机随包发布，不外链）。照片来自 NASA/ESA/CSA/NOAO 公有领域图库与 Wikimedia Commons（EHT、ESO 等 CC 授权图在注解里注明机构），新增照片先下载小图目验内容、写注解，再逐一验证可达后入库；`test/test-astro.js` 会校验每个知识点都有照片条目、每条引用的文件随包存在。总入口主题卡与第九站「未解之谜」的横幅、知识点照片共用这套清单。

三个观测专题分别从 `?view=constellations`、`?view=sky` 和 `?view=telescope` 进入。星图书签使用 IAU 三字母缩写（如 `#Ori`）。`astro-constellations.json` 同时提供星表沿用的中文名，以及识图用的拉丁名、星点、路径索引和观察提示。数据整理自 [D3-Celestial 0.7.35](https://www.npmjs.com/package/d3-celestial/v/0.7.35) 的 `constellations.json`、`constellations.lines.json` 、`stars.8.json` 和 `starnames.json`：按 J2000 经纬对匹配 XHIP 视星等，保留连线使用的星点，标注图中最亮星的原名或编号，并合并巨蛇座两段。每个星点存放赤经（度，−180 至 180）、赤纬（度）、视星等。许可在 `vendor/d3-celestial/LICENSE.txt`。识别连线仅用于认形，区域定义参照 [IAU 星座表](https://www.iau.org/IAU/IAU/Astronomy-FAQs/Constellations.aspx)。

`astro-sky.js` 在本机调用 Astronomy Engine 的 SearchRiseSet、Equator、Horizon、Elongation 及原月相计算。所有地点的日期边界和输入输出均为 UTC+8；按分钟更新，手动选时后暂停跟随。默认北京，支持城市和自定经纬度。`astro-telescope.json` 维护架镜、校准、观测与故障问答。`node content_sources/test/test-astro-field.js` 校验数据结构、跨日、极区和可见性判断，并对照[香港天文台 2024 年历](https://www.hko.gov.hk/en/gts/astron2024/files/HKO_almanac_2024.pdf)的夏至日出日落。

### 中国省份文化

`geo-map/province-culture-data.js` 按 34 个原省级行政区代码维护简称别称、特产、民俗技艺、代表景观、观察问题与来源索引。照片在对应档案或条目的 `photo` 字段维护，实物与民俗照片随 `geo-map/assets/province/culture/` 发布。行政区、地图和中心参考点复用原文件；页面为 `geo-map/province-culture.html`，发布入口 `/geography/province-culture/`，旧 `/geography/atlas/province-culture.html` 继续跳转。先运行 `node content_sources/test/test-province-culture.js`，再按[图谱说明](geo-map/README.md)生成与验证。

## 英语专题速查与拓展

介词、go、看、说、拿、英语里的「好」、切法与份量、冰和盐、升降、倒水、开关、买卖、赶车、厨房、指路、整理和清洁、从种下到收获、比赛胜负、做和创造、学与教、寻找、五感、穿戴、借还和否定二十五个专题的开篇速查表和拓展例句由 [word_overview.py](../grammar/word_overview.py) 校验，Django 直接渲染。保留目录的 `#overview` 和 `#extensions`。模板沿用各页的朗读事件和错误提示，点读只发送英文。

- 速查表含美式音标 `ipa`（不带斜线）、本课释义、词性、用法和双语例子。`english-prepositions.json` 的 `overview` 用 `spot` 和 `level` 分别取观察句与时间层级的搭配。`english-go.json` 按五种词形排列，每个 `example` 含对应的词形。
- 看与否定在词卡的 `overview.pair` 引用对照组。看的释义沿用词卡标签，短语取自对照组，read 的过去式另标 `past_ipa`，用带时间线索的 `past_say` 整句点读并显示 `past_zh`。否定直接读完整对照句，缩写全称取自 `FULL`。说、拿、切法与份量、冰和盐、升降、倒水、开关、买卖、赶车、厨房、指路、整理和清洁、从种下到收获、比赛胜负、做和创造、学与教、寻找、五感、穿戴、借还的过去式来自词形表，搭配取自该词的首条 `phrases`。
- 每份主课的 `extensions` 目前有两组拓展。每组一个问题 `title`、两条不同的 `examples`（`en` 与 `zh`）和一段解释 `text`。可按主题需要引入词义变化、句法和语义范围，和原课文、题库分开维护。补充参考资料时更新同一文件的 `sources`。

说、拿、切法与份量、冰和盐、升降、倒水、开关、买卖、赶车、厨房、指路、整理和清洁、从种下到收获、比赛胜负、做和创造、学与教、寻找、五感、穿戴、借还共用 `grammar/verb_topic.py` 的例句、照片、搭配和词形校验，`grammar/verb_quiz.py` 按动词数校验三类练习的题量，每个动词共六题。修改这些文件、`templates/grammar/_verb_topic.html` 或 `english_speaking` 下的共用组件和脚本后，按[回归检查](../docs/local-development.md#回归检查)验证这二十个动词专题，以及复用例句、搭配和练习的「英语里的好」。

## 英语里的好

`/english-good/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-good.json)由 `grammar/good.py` 校验。五词速查里的词性取自词卡的 `pos`，搭配取自各词首条 `phrases`。展开词卡可比较原级、比较级和最高级。good 和 well 都用 better 和 best。`#studio` 有游泳、弹吉他、画画三张照片，每张用 good、well 和 great 各说一句。拼句的词块与点读原句共用 `parts`，句末标点另存为 `end`。六组对照和二十五条搭配支持点读。`#reading` 引用四下《小鸡学本领》《最棒的舞者》《Amy 的京剧之约》《我穿着它呢》的[原文和原译](english-data.js)，每句另配一条自编例句。
- [实景照片](english-good-photos.json)只维护来源专题 `topic` 和本课图注 `caption`。十五个键沿用原专题的照片 ID。`grammar/good_photos.py` 从 `english-<topic>-photos.json` 读取替代文字、作者、原始页和许可，校验本地图片并沿用原路径。换图后核对引用它的词卡、对照、对话、练习和 `#credit-<ID>`。
- [对话](english-good-replies.json)由 `grammar/good_replies.py` 校验。`#replies` 围绕问候、约时间、添汤和初次见面，每组给出三种回应和相应的接话。比较说话意图时允许多种自然表达。
- [练习](english-good-quiz.json)由 `grammar/good_quiz.py` 和 `grammar/verb_quiz.py` 校验。十五道填空、八道实景改错和七道听辨，每词六题。改错和听辨使用不同照片，回看指向五张词卡和六组对照。遇到多种说法都通顺的句子，题干应点明语境和要表达的意思。

## 英语切法与份量

`/english-cut/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-cut.json)由 `grammar/cutting.py` 校验。`#board` 分别记录黄瓜是否去皮和切成的形状，支持自由比较、看英文猜结果和三组听指令备菜。指令用动词原形，结果用过去式。保留 cut 的原形和过去式两个位置，拼写相同。`#reading` 从四上第二单元 cut、pick 和四下第一单元 bake 的[词卡搭配](english-data.js)引出自编例句。
- [照片清单](english-cut-photos.json)关联[十五张实景](../static/english_cut/photos/)，每张保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。照片描述画面，切法、时间和份数由题目补足。
- [份量表达](english-cut-portions.json)由 `grammar/cut_portions.py` 校验。`#portions` 用面包、蛋糕、比萨和苹果四组实景练习十二句，比较 slice the bread 和 a slice of bread，区分 in half、one half 和 both halves。
- [练习](english-cut-quiz.json)由 `grammar/cut_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题。填空和改错覆盖十九种拼写，改错和听辨各用不同照片。回看覆盖五张词卡与六组对照的两侧。cut 可以泛指多种切法，单选题中避免把 cut 与 slice、chop、dice 的同类词形并列。chop 可以粗切也可以切碎，情境要说明成品形状。

## 英语冰和盐

`/english-melt/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-melt.json)由 `grammar/melting.py` 校验。`#lab` 在浅盘中演示冰和水互变、溶盐、水蒸发后留下盐晶，以及冷板上出现水珠。自由操作时可以展开盐水粒子示意，先预测盘底会留下什么，再等水蒸发核对。三组听指令任务从冰或水开始，合起来要覆盖七种实验结果。演示压缩了时间，水蒸气看不见，冷板上的水珠来自周围空气。`#reading` 从四上第三单元 snow、ice cream 和四下第五单元 raindrop 的[词卡搭配](english-data.js)引出自编例句。
- [照片清单](english-melt-photos.json)关联[十五张实景](../static/english_melt/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。照片交代场景，变化方向、时间和条件由题目给出。
- [观察记录](english-melt-reports.json)由 `grammar/melt_reports.py` 校验。`#reports` 用冰激凌、湖面、方糖和杯壁四组实景练习十二句。结合语境和时间词，选出表示一般规律、正在发生或过去发生的词形，留意 freeze 的过去式是 froze。
- [练习](english-melt-quiz.json)由 `grammar/melt_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题。填空和改错覆盖二十种词形，改错和听辨用不同照片，回看覆盖五张词卡和六组对照的两侧。写题时交代哪种物质发生了什么变化，尤其要分清盐溶进水里、水蒸发进入空气这两个过程。

## 英语升降

`/english-rise/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-rise.json)由 `grammar/rising.py` 校验。`#field` 让旗子在底部、中间和顶端移动，让机械爪拿起、升高、放低或松开小球。修改三组听指令任务时，从指定的旗子和小球位置逐步检查动作是否可行。`#reading` 从四下第三至五单元 shine、leaf、fall 的[词卡搭配](english-data.js)引出自编例句。
- [照片清单](english-rise-photos.json)关联[十五张实景](../static/english_rise/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。照片交代场景，变化方向和数值由题目给出。
- [数值变化](english-rise-changes.json)由 `grammar/rise_changes.py` 校验。`#changes` 在气温、水位、价格和热气球高度四组情境中，用十二句练习 from、to、by 和相应的数值。核对起点、终点和变化量，特别留意降到多少和降了多少的区别。
- [练习](english-rise-quiz.json)由 `grammar/rise_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题。填空与改错覆盖二十种词形，回看覆盖五张词卡和六组对照的两侧。下降时 fall 和 drop 常能互换，店主降价也可能用 lower 或 drop，编写干扰项时要排除多解。

## 英语倒水

`/english-pour/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-pour.json)由 `grammar/pouring.py` 校验。`#lab` 开始时壶里有 600 毫升水，旁边的空杯能装 300 毫升。每次可倒出 100 或 200 毫升，也可将杯中水全部倒进水槽。修改三组听指令任务时，核对每步可执行、最终杯中水量和溢出量。`#reading` 从[词卡](english-data.js)中四上第二单元 water、第三单元 rain 和四下第五单元 raindrop 的搭配引出自编例句。
- [照片清单](english-pour-photos.json)关联[十五张实景](../static/english_pour/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。照片交代场景，具体水量由题目给出。
- [句型](english-pour-patterns.json)由 `grammar/pour_patterns.py` 校验。`#patterns` 用玻璃杯、瓶子、杯子和水桶四组实景生成十二句指令。每组用 pour、fill、empty 各说一次，练习选择动词后的宾语和介词。
- [练习](english-pour-quiz.json)由 `grammar/pour_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题。填空与改错覆盖二十种词形，回看覆盖五张词卡和六组对照的两侧。写题时注意 fill 可指定高度，水越过杯沿也能用 flow 描述。

## 英语开关

`/english-open/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-open.json)由 `grammar/opening.py` 校验。`#room` 里房门有敞开、合上未锁、上锁三种状态，台灯与电视各自控制。调整指令时要核对每步的起始和结果状态，三组任务合起来需覆盖八种操作。`#reading` 对应[词卡](english-data.js)中四上第三单元 turn on、四下第二单元 bang 和四下第五单元 off 的搭配或例句。
- [照片清单](english-open-photos.json)关联[十五张实景](../static/english_open/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。用场景文字交代门有没有上锁、电器有没有启动。
- [排词](english-open-order.json)由 `grammar/open_order.py` 校验。`#order` 把四种电器各放进三句指令。名词词组可以放在 turn 后或整条短语后，代词 it、them 只放在 turn 和 on 或 off 之间。
- [练习](english-open-quiz.json)由 `grammar/open_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题，回看覆盖五张词卡和六组对照。填空与改错覆盖二十种词形。这里的 turn 与 on 或 off 相邻，拆开的语序另在排词活动练习。

## 英语买卖

`/english-buy/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-buy.json)由 `grammar/buying.py` 校验。`#trade` 根据买卖双方、三种商品和一到三件的数量组合出十八笔交易。每笔生成五句英文，听句任务须能唯一确定交易。`#reading` 引用四下 [farmer](english-expressions/4b-u1.json) 和 [fair](english-expressions/4b-u5.json) 词卡的拓展对话，以及[日常用语](english-daily-phrases.json)里购物找零的原句。
- [照片清单](english-buy-photos.json)关联[十五张实景](../static/english_buy/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。商品价格由课堂情境给出。
- [购物小票](english-buy-receipt.json)由 `grammar/buy_receipt.py` 校验。`#receipt` 根据单价、数量和递出的现金生成应付金额与找零。挑选用时另记。调整单价时要核对小摊、两张小票和购物对话中六元所指的金额。
- [练习](english-buy-quiz.json)由 `grammar/buy_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每词六题，回看覆盖五张词卡和六组对照。讲价格时 cost 的原形与过去式同形，填空和改错需分别保留两种用法。

## 英语赶车

`/english-catch/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-catch.json)由 `grammar/catching.py` 校验。`#bus` 的自编时刻表按同一上午的整分钟计算。第一班车到站、关门和下一班到站的时间分别取自 `FIRST`、`CLOSE` 和 `SECOND`。关门时刻才到站算错过，调整时要同步核对倒推任务和练习中的时间线索。`#reading` 区分[教材](english-data.js)四上、四下第四单元的两句原文和 [miss 词卡的拓展搭配](english-expressions/4b-u4.json)。
- [照片清单](english-catch-photos.json)关联[十五张实景](../static/english_catch/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。照片交代出行环境，是否赶上车由题目里的时间或动作说明。
- [往返车票](english-catch-tickets.json)由 `grammar/catch_tickets.py` 校验。`#tickets` 下的 `#ticket-out` 和 `#ticket-back` 交换出发地与目的地。两程各四句，比较 leave 和 leave for 后接的地点，以及到达城市和车站时 in 与 at 的用法。
- [练习](english-catch-quiz.json)由 `grammar/catch_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错和七道听辨，每词六题。填空和改错覆盖二十种词形，回看覆盖五张词卡和六组对照。保留区分等车、赶上车和错过车的线索。

## 厨房里的英语

`/english-cook/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-cook.json)由 `grammar/cooking.py` 校验。`#kitchen` 的五句只换动词。四幅剖面图分别展示水煮、隔水蒸、油煎与烘烤，单听 cook 无法确定做法。`#reading` 保留[教材](english-data.js)四下第一、第三单元两首歌谣的原句与第一单元 bake 词卡的搭配和定位。
- [照片清单](english-cook-photos.json)关联[十五张实景](../static/english_cook/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。遇到多种做法都能做出的食物，补充具体情境，避免只看成品猜做法。
- [英文菜单](english-cook-menu.json)由 `grammar/cook_menu.py` 校验。`#menu` 下的 `#menu-eggs`、`#menu-fried`、`#menu-buns` 和 `#menu-baked` 各有一组请求和点餐句。八次选择对照 can 后的动词原形和菜名中修饰食物的过去分词。完成后可任选两道菜，按所选次序组合点餐句，数量词随菜名变化。
- [练习](english-cook-quiz.json)由 `grammar/cook_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错和七道听辨，每词六题。填空和改错覆盖二十种词形，回看覆盖五张词卡和六组对照。cook 和四个具体做法的同类词形分开出题，避免多个答案都说得通。

## 英语指路

`/english-directions/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-directions.json)由 `grammar/directions.py` 校验。`#route` 依次连接学校、喷泉、桥、博物馆、面包店和公园门口。去程和回程的转向由进入和离开路口的方向计算。调整地图时同步核对 `TRIPS` 坐标及地标。`#reading` 保留[教材](english-data.js)四上第六单元三篇课文的原句、说话人、译文与原文定位。
- [照片清单](english-directions-photos.json)关联[十五张实景](../static/english_directions/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。往返地图和练习路线为自编示意，照片仅用于观察场景。
- [路线复述](english-directions-report.json)由 `grammar/directions_report.py` 校验。选取过街、经过面包店和在喷泉旁停下三个场景。在 `#report` 对照口令、一般现在时和一般过去时，注意主语和时间提示。
- [练习](english-directions-quiz.json)由 `grammar/directions_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错和七道听辨，每词六题。填空和改错覆盖二十种词形，回看覆盖五张词卡和六组对照。比较横穿与经过时，保留 across、past 等路径提示。

## 英语整理和清洁

`/english-clean/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-clean.json)由 `grammar/cleaning.py` 校验。`#desk` 把物品摆放和桌面污迹分开处理，两个动作可组合出四种状态。`#reading` 对照[教材](english-data.js)四上第二单元三篇课文的说话人、原句和译文。wipe 属于课外拓展。
- [照片清单](english-clean-photos.json)关联[十五张实景](../static/english_clean/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。练习中的人物、时间及故事为自编情境。
- [工具与动作](english-clean-methods.json)由 `grammar/clean_methods.py` 校验。`#methods` 用洗手、擦桌和扫地三组实景，每组共用一个句首。问工具或材料可接 with 和名词，问做法可接 by 和动名词。两个句尾都能成句，按提问选择。
- [练习](english-clean-quiz.json)由 `grammar/clean_quiz.py` 和 `verb_quiz.py` 校验。十五道填空、八道实景改错和七道听辨，每词六题。填空和改错覆盖二十种词形。clean 和 wash、wipe、sweep 有时都能描述同一动作，单选题将总称与具体做法的同类词形分开。回看覆盖五张词卡和六组对照。

## 英语从种下到收获

`/english-grow/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-grow.json)由 `grammar/growing.py` 校验。`#crop` 按种下、生长、两轮采摘和总收获分五步。`ROUNDS` 按果实位置指定采摘轮次，各轮及总数要与中英文日记一致。`#reading` 节选[教材](english-data.js)四下第四单元三篇课文和第六单元《穿衣歌谣》。花花讲爷爷种水稻时，grow 是动词，plants 是名词，按原句单独校验。
- [照片清单](english-grow-photos.json)关联[十二张实景](../static/english_grow/photos/)，保留替代文字、图注、作者、原始页、许可和 `#credit-<ID>`。模拟的果实数量和采摘轮次只用于日记，不从照片推算。
- [换主语](english-grow-subjects.json)由 `grammar/grow_subjects.py` 校验。`#subjects` 中每张照片有一组共用句尾的双语例句。水稻对照人种作物和作物生长，草莓与马铃薯分别对照现在和过去的主动句与被动句。
- [练习](english-grow-quiz.json)由 `grammar/grow_quiz.py` 和 `verb_quiz.py` 校验。十二道填空、六道实景改错和六道听辨，每词六题。填空与改错覆盖十六种词形。plant 和 grow、pick 和 harvest 有些用法相通，单选题将每对动词的同类词形分开。答错可回看四张词卡和六组对照。

## 英语比赛胜负

`/english-win/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-win.json)由 `grammar/winning.py` 校验。`#score` 的六种赛况按比赛中和终场后分组，各有领先、落后和同分三种关系。维护例句时让英文和中文的队名、比分、分差占位符对应。`#reading` 保留[教材](english-data.js)四下 `4b-u3-d2`《最棒的舞者》的原句，自编复述另列，链接四下第三单元 win 和四上第一单元 lose 两张词卡。
- [照片清单](english-win-photos.json)关联[十三张实景](../static/english_win/photos/)，保留替代文字、图注、作者、来源、许可和 `#credit-<ID>`。冰球记分牌用于 tie 词卡，另十二张照片配合练习。自编战报、比分和照片中的真实赛事分开说明。
- [听战报](english-win-reports.json)由 `grammar/win_reports.py` 校验。`#reports` 有六场比赛。`points` 是句子主语一方的得分，`margin` 是双方分差。按动词算出对方得分，再按 `reverse` 决定是否对调双方位置。两个错项按画面从左到右填写，并各配一条提示。
- [练习](english-win-quiz.json)由 `grammar/win_quiz.py` 与 `verb_quiz.py` 校验。十二道填空、六道实景改错、六道听辨，每个动词六题。填空和改错覆盖十五种不同拼写，其中 beat 的原形和过去式相同。回看可定位到四张词卡和六组对照。

## 英语做和创造

`/english-make/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-make.json)由 `grammar/making.py` 校验。`#garden` 按算株数、定方案、搭围栏、排图案的顺序练四个动词。三套方案各含 3 × 4 个花位，按行排列，0、1、2 表示三种花。`#reading` 节选[教材](english-data.js)四下 `4b-u4-d2` 中的 doing 和 making、四上 `4a-u2-d3` 的铺床、四下 `4b-u2-d3` 的模型船与 `4b-u1-d2` 的职业问句。仅 What does he do? 同时标出助动词和实义动词。
- [照片清单](english-make-photos.json)关联[十二张实景](../static/english_make/photos/)，保留替代文字、说明、作者、原图页、许可和 `#credit-<ID>`。实景搭配和练习放大图用替代文字作图注，避免提前给出答案。
- [实景搭配](english-make-tasks.json)由 `grammar/make_tasks.py` 校验。`#tasks` 里六张照片对应七句话。拼图照片同时练习 do a puzzle（拼拼图）和 make a puzzle（制作拼图），根据情境选择动作。
- [练习](english-make-quiz.json)由 `grammar/make_quiz.py` 与 `verb_quiz.py` 校验。十二道填空、六道实景改错和六道听辨，每词六题。填空和改错覆盖四个动词的十六种词形，每题至少涉及两个动词。make、build、create 有些用法相通，单选题中不把它们的同类词形放在一起。回看落在四张词卡或六组对照。

## 英语学与教

`/english-learn/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-learn.json)由 `grammar/learn.py` 校验。`#keys` 先观察钢琴实景，再用不同起点的琴键示范、练习并检验能否找到 C。调整键盘范围时保留完整的两黑键组和三黑键组。`#reading` 直达[教材](english-data.js)四上 `4a-u1-d2`、四下 `4b-u3-d3` 与 `4b-u5-d2` 三篇课文及四下 `4b-u2` 词表中的 practise。保留原文和英式拼写，自编例句使用美式拼写 practice。
- [照片清单](english-learn-photos.json)关联[十二张实景](../static/english_learn/photos/)，保留替代文字、说明、作者、原图页、许可和 `#credit-<ID>`。替换钢琴图时检查黑键分组是否清晰。
- [句型练习](english-learn-skills.json)由 `grammar/learn_skills.py` 生成。`#skills` 里游泳、骑车和弹吉他各练三句，对比 learn to swim、teach me to swim 和 practice swimming 等用法。每种误选有对应提示。
- [练习](english-learn-quiz.json)由 `grammar/learn_quiz.py` 与 `verb_quiz.py` 校验。十二道填空、六道实景改错和六道听辨，每词六题。填空和改错覆盖四个动词的十六种词形，每题至少涉及两个动词。learn 和 study 都能接学科，单选时分开出题。回看落在四张词卡或六组对照。

## 英语寻找动词

`/english-find/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-find.json)由 `grammar/finding.py` 校验。`#trail` 的猫、青蛙和鸟各有一个定位框。`box` 依次记录左边距、上边距、宽和高，占未裁切照片相应尺寸的百分比。`#reading` 节选四下 `4b-u6-d2`、`4b-u5-d3` 和四上 `4a-u6-d2`，保留[教材](english-data.js)的原句和册次。`#extensions` 另讲 find out 后的语序和用 find 表达看法。
- [照片清单](english-find-photos.json)关联[十二张实景](../static/english_find/photos/)，保留替代文字、说明、作者、原图页、许可和 `#credit-<ID>`。替换寻踪照片时同步核对定位框和线索。
- [句型练习](english-find-search.json)由 `grammar/find_search.py` 生成。`#search` 中书包与钥匙、抽屉与眼镜、球场与足球各用两个名词词块。程序按任务拼出 `search + 范围`、`search for + 目标` 和 `search + 范围 + for + 目标` 的过去式。关闭脚本后可直接对照九句。
- [练习](english-find-quiz.json)由 `grammar/find_quiz.py` 与 `verb_quiz.py` 校验。十二道填空、六道实景改错、六道听辨，每个词六题。空位应覆盖完整短语。单选题把 find 和 find out 分开出题，look for 和 search 也分开。回看指向 `#word-<ID>` 或 `#pair-<ID>`，两个短语的词卡 ID 是 `look-for` 和 `find-out`。

## 英语感官系动词

`/english-senses/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-senses.json)由 `grammar/senses.py` 校验。`#observe` 中苹果和面包各有五条线索，从看图开始。听觉、气味、味道和触感由情境交代。`#reading` 节选四上 `4a-u3-d3` 和四下 `4b-u2-d2`，保留[教材](english-data.js)的原句和册次。`#extensions` 另讲 feel like 和音高、响度的区别。
- [照片清单](english-senses-photos.json)关联[十二张实景](../static/english_senses/photos/)，保留替代文字、说明、作者、原图页、许可和 `#credit-<ID>`。
- [句型练习](english-senses-like.json)由 `grammar/senses_like.py` 生成五组对照。`#like` 的每组共用主语和动词，`adj` 填形容词，`noun` 填名词或名词短语，由程序补上 like。
- [练习](english-senses-quiz.json)由 `grammar/senses_quiz.py` 与 `verb_quiz.py` 校验。十五道填空、八道实景改错、七道听辨，每类都覆盖五个动词。回看指向 `#word-<ID>` 或 `#pair-<ID>`。

## 英语穿戴动词

`/english-wear/` 直接读取以下四份文件。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-wear.json)由 `grammar/wear.py` 校验。`#stages` 对照帽子、眼镜、围巾从戴上到摘下的三个时刻。`#reading` 摘录[四下第六单元](english-data.js)的 `4b-u6-d2` 开头两句和结尾两句，保留蓝裙子和 it 的指代关系。
- [照片清单](english-wear-photos.json)关联[十张实景](../static/english_wear/photos/)。保留替代文字、观察提示、作者、原图页、许可和 `#credit-<ID>`。
- [语序练习](english-wear-order.json)由 `grammar/wear_order.py` 生成例句。`#order` 用外套、手套、靴子和帽子练习 put on 和 take off。短名词词组可放在中间或末尾，换成 it 或 them 只能放在中间。
- [练习](english-wear-quiz.json)由 `grammar/wear_quiz.py` 与 `verb_quiz.py` 校验。十二道填空、六道实景改错、六道听辨。提醒别人穿戴时 put on 和 wear 都可能成立，单选题将两者分开。回看指向 `#word-<ID>` 或 `#pair-<ID>`。

保留短语动词的 ID `put-on` 和 `take-off`。词卡和速查表用 `FORMS` 的原形显示和点读，如 `put on`。音标 `ipa` 也按单词用一个空格分隔。

## 英语借还动词

`/english-borrow/` 由 Django 直接读取，无需生成文件。先维护校验，再改课程。速查和课外拓展见[共用约定](#英语专题速查与拓展)。

- [主课](english-borrow.json)由 `grammar/borrow.py` 校验。每次借用只维护一次物主、借用人和物品，`translations` 依次对应 Can I、Can you、borrowed 和 lent。两句请求由同一个借用人提出，事后可以换主语，物品的去向相同。课文引用[四上第一单元](english-data.js)的 `4a-u1-d3` 一句，另列自编对照。
- [实景清单](english-borrow-photos.json)对应[十张照片](../static/english_borrow/photos/)。保留说明、观察提示、来源、作者、许可和 `#credit-<ID>`。路跑照片仅作场景参考。
- [借期时间线](english-borrow-time.json)由 `grammar/borrow_time.py` 校验。周一借，`duration` 和 `due` 表示实际持有和规定借期的天数，相隔 1 至 6 天。可直接打开 `#timeline-book`、`#timeline-camera` 和 `#timeline-bike`。
- [练习](english-borrow-quiz.json)由 `grammar/borrow_quiz.py` 和共用的 `verb_quiz.py` 校验。每个动词各六题，回看目标对应词卡或对照组。borrow 和 keep 都能出现在商量借期的句子里，练习将这两个选项分开。

## 英语拿取动词

`/english-bring/` 直接加载四份内容。变更字段时先补校验，无需生成数据。

- [主课](english-bring.json)由 `grammar/bring.py` 校验。开篇和课外对照的字段见[速查与拓展](#英语专题速查与拓展)。
- 送书和送蛋糕的两位说话人共用同一条路线，依次从出发点和收件处说话。约定见面地点也可以成为 bring 的参照点。课文只引用[四上第三单元](english-data.js)的 `4a-u3-d3` 三句原文，孩子视角的补写单列为 `reply`。
- [照片清单](english-bring-photos.json)按 ID 关联[十二张实景](../static/english_bring/photos/)，保留替代文字、观察说明、作者、原图页及许可。使用 `#credit-<ID>` 定位。换图时注意书架、生日布置、小狗嘴里的球、扁担两端的桶是否完整。
- [去取与搬运](english-bring-route.json)由 `grammar/bring_route.py` 校验。小狗捡球、挑水、取书分别从全程和负重回程观察。保留 `#route-dog`、`#route-water`、`#route-books`。
- [练习](english-bring-quiz.json)由 `grammar/bring_quiz.py` 校验。区别说话位置、目的地、搬运方式和往返全程，不能把同一件事的不同描述简单判错。错题回看指向对应的 `#word-<ID>` 或 `#pair-<ID>`。

保留 `#trips`、`#words`、`#route`、`#pairs`、`#phrases`、`#reading` 和 `#quiz`。用 `.venv/bin/python manage.py test grammar.test_bring grammar.test_bring_route grammar.test_bring_quiz grammar.test_navigation` 检查课程与入口。

## 英语说话动词

`/english-speaking/` 直接读取四份文件。修改字段先补对应模块的结构校验，无需生成数据。

- [主课](english-speaking.json)由 `grammar/speaking.py` 校验。例句由 `before`、`word`、`after` 拼接，高亮的词形要与对应动词一致。对话中 speak to 和 talk to 都可以用，保留电话场景的两种表达。课文按[四下第二单元](english-data.js)的 `4b-u2-d1` 核对中英文。
- [照片清单](english-speaking-photos.json)按 ID 对应[本地 JPG](../static/english_speaking/photos/)，保留替代文字、观察提示、作者、出处和许可。页面用 `#credit-<ID>` 定位。换图时核对手机上的接力棒、教练、书页和交谈者。
- [传话接力](english-speaking-relay.json)由 `grammar/speaking_relay.py` 校验。动作、人称、肯否同时用于原话和转达。图书馆用 `not to`，另外两组用 `to`。
- [练习](english-speaking-quiz.json)由 `grammar/speaking_quiz.py` 校验。四个动词各六题，每题两条独立的错项提示。填空和实景改错不把 speak 和 talk 同时列为选项。回看指向 `#word-<ID>` 或 `#pair-<ID>`，核对目标能解释相应句子。

保留 `#sports`、`#words`、`#relay`、`#pairs`、`#phrases`、`#reading`、`#quiz`。用 `.venv/bin/python manage.py test grammar.test_speaking grammar.test_speaking_relay grammar.test_speaking_quiz grammar.test_navigation` 检查内容和入口。浏览器测试见[回归检查](../docs/local-development.md#回归检查)。

## 英语否定句

`/english-negation/` 直接读取课程文件，不需要生成数据。修改字段先补相应的结构校验。

- [主课](english-negation.json)由 `grammar/negation.py` 校验。词卡、对照和标牌的点读例句用 `before`、`word`、`after` 拼接，整句只含高亮的一个否定词形。观察四句、四张词卡与八组缩写顺序固定。首屏从 `no-not` 的两边取实景和答句。人称组 `person` 对比同一组里的 don't 和 doesn't。简答与课文按整段校验，保留回答用的 No 和后面句子中的否定。三句课文摘自[四下第三单元](english-data.js)的 `4b-u3-d3`。
- [照片清单](english-negation-photos.json)按 ID 对应[本地 JPG](../static/english_negation/photos/)，保存替代文字、观察提示、作者、来源和许可。用 `#credit-<ID>` 定位署名。换图时在窄屏核对空杯杯口、篮筐和标牌文字。
- [篮球场变句](english-negation-builder.json)由 `grammar/negation_builder.py` 校验。三个人称分别搭配打球、在球场和会打球。前两种可换成过去，能力只讨论现在。每组肯定句和否定句共用主语与句尾。
- [练习](english-negation-quiz.json)由 `grammar/negation_quiz.py` 校验。按 ID 关联主课十二道填空，另有六道实景改错和六道听辨。保留每题两个不同的干扰项提示。回看锚点应对应实际存在的词卡或对照组。听辨失败展开原文，改错只朗读修正后的句子。

保留 `#observe`、`#words`、`#word-<ID>`、`#forms`、`#phrases`、`#pairs`、`#pair-<ID>`、`#quiz` 和 `#notes`。新增 `#cups`、`#builder`、`#reading`、`#signs`。运行 `.venv/bin/python manage.py test grammar.test_negation grammar.test_negation_builder grammar.test_negation_quiz` 和[浏览器回归](../docs/local-development.md#回归检查)。

## 英语动词辨析

`/english-looking/` 由 Django 直接加载。修改结构时先调整校验，无需另行生成数据。

- [主课](english-looking.json)由 `grammar/looking.py` 校验。例句用 `before`、`word`、`after` 拼接，整句只出现一个目标动词的词形。观察依次用 look、see、watch、stare。每张卡的首句配图，余下例句和纠错可展开。对照两边用不同的动词，引用相同照片时合并展示。
- [照片清单](english-looking-photos.json)关联[本地照片](../static/english_looking/photos/)。按 ID 保存说明、替代文字、原图页、作者和许可，页面用 `#credit-<ID>` 定位。找动物的 `target` 用完整照片的百分比记录左上角坐标及宽高，替换时同时核对触摸区域、键盘落点和文字线索。
- [小种子活动](english-looking-growth.json)由 `grammar/looking_growth.py` 校验。三张向日葵照片来自不同植株。首尾两句保留[四下第四单元](english-data.js)《小种子之歌》的原文和译文，中间一句是观察员补充的描述。
- [练习](english-looking-quiz.json)由 `grammar/looking_quiz.py` 校验。按主课十二个填空题的 ID 维护两个干扰项的提示。实景、听辨各覆盖六个动词，听辨另配三个不同的中文意思。回看默认打开对应词卡，也可指向包含该动词的对照组。修改例句时核对回看内容能解释原题。

保留 `#observe`、`#verbs`、`#more`、`#phrases`、`#pairs`、`#pair-<ID>`、`#quiz` 和 `#notes`，新增 `#find`、`#growth`。运行 `.venv/bin/python manage.py test grammar.test_looking grammar.test_looking_growth grammar.test_looking_quiz` 和[浏览器回归](../docs/local-development.md#回归检查)。

## go 出门指南

`/english-go/` 由 Django 直接读取，无需生成数据。修改结构时先调整校验。

- [主课](english-go.json)由 `grammar/go.py` 校验。三个场景和六条路的点读例句用 `before`、`word`、`after` 拼接。校园演示两句的主语和句尾相同，保留 `study`、`visit` 及六条路的 ID 和顺序。末尾两句摘自[四上第六单元](english-data.js)的 `4a-u6-d3`。
- [照片清单](english-go-photos.json)的 ID 对应[本地实景](../static/english_go/photos/)的同名 JPG 文件。保留观察提示、替代文字、作者、原图页、许可名称与链接，页面署名使用 `#credit-<ID>`。校门和教室分别示意两种场景，拍摄地点不同。
- [拼句](english-go-builder.json)由 `grammar/go_builder.py` 校验。人称、时间共同决定动词形式。四个地点可以指定交通方式或省略，四项活动直接成句，切回地点时恢复选择。
- [练习](english-go-practice.json)由 `grammar/go_practice.py` 校验。每组各覆盖六条路，保留题目 ID、一个独立的 `___`、正确搭配和两条针对干扰项的提示。听辨题另给中文意思，改错题另给错误搭配。回看沿用主课的规则与例句。

保留 `#observe`、`#demo`、`#routes` 和 `#notes`，新增 `#builder`、`#practice`、`#reading`。运行 `.venv/bin/python manage.py test grammar.test_go grammar.test_go_builder grammar.test_go_practice` 和[浏览器回归](../docs/local-development.md#回归检查)。

## 英文时空指南

`/english-prepositions/` 由 Django 直接加载，不需要生成数据。编辑时先更新相应的结构校验。

- [课程](english-prepositions.json)由 `grammar/prepositions.py` 校验。观察依次是纸箱里、箱盖上、桌面和门口，四句共用相应的指令、位置和线索。地点与时间卡、易混对照的例句按 `before`、`word`、`after` 高亮，整句仅含一个目标介词。时间短语和不加介词的变式保留相同的时间名词。苏苏行程由五道题生成分句和复述提示。
- [实景清单](english-prepositions-photos.json)按 ID 复用 [12 张本地照片](../static/english_prepositions/photos/)。保留作者、原始来源页、许可名称及链接、中文替代文本和观察说明。易混对照所用的八张照片还带 `focus`，其中 x、y、w、h 分别是居中显示的 3∶2 图中标注框左上角及宽高的百分数，换图时复核落点。标注由网页叠加。
- [探索](english-prepositions-labs.json)由 `grammar/preposition_labs.py` 校验。博物馆和交通工具引用清单 ID。日历联动月份、日期、星期和时刻，赶车分别比较计划发车、实际发车、到达车门的时间，假定到达时间须早于关门时间。
- [练习](english-prepositions-quiz.json)由 `grammar/preposition_quiz.py` 校验。每题保留稳定 ID、答案、选错时各自的提示、本题对照例句和回看目标。看图、填空和改错用一个独立的 `___`，不填用 `none`，改错还要指定错词。听音题的答案和干扰项均为照片 ID。原题重试保留首答，错题另开一轮，返回时恢复原题。

旧锚点 `#observe`、`#place`、`#time`、`#pairs`、`#pair-<ID>`、`#quiz`、`#notes` 继续可用。另有 `#no-prep`、`#lab-map`、`#lab-transport`、`#lab-calendar`、`#lab-train`、`#journey` 和 `#credit-<ID>`。修改后运行 `.venv/bin/python manage.py test grammar.test_prepositions grammar.test_preposition_labs grammar.test_preposition_quiz` 和[浏览器回归](../docs/local-development.md#回归检查)。
