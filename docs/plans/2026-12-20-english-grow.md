# 怎样用英语讲一季番茄的故事

## 基线和目标

main 已提交比赛胜负专题 0d850cf 与升级快照 8304ce6，基线干净。新增 /english-grow/「plant、grow、pick、harvest，从种下到收获」。选取小学英语教材四下第四单元里种子生长、Sam 重新种一颗、花花讲爷爷种水稻的语境及第六单元 pick your clothes。区分种下、种植和生长、采摘、收获，鼓励按想表达的意思换主语和选词。四词速查在前，延伸到多义词、过去分词和主被动，分开原文与自编。页面只读，保留既有入口、教材、学习记录、点读、阅读设置、回看和重练。

## 接口和分工

1. 主控编写 grammar/growing.py、content_sources/english-grow.json、主模板、番茄采收日记 #crop、课文 #reading、目录入口、整页和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。四个动词依次 plant、grow、pick、harvest。六组对照依次 start (plant, grow)、subject (grow, grow)、fruit (pick, harvest)、field (plant, harvest)、choice (pick, pick)、change (grow, grow)。#crop 先看实景种下和生长，随后两轮模拟摘番茄，并用每次摘的数量和总收获复述。
2. 实景组只写 static/english_grow/photos 和 content_sources/english-grow-photos.json。十二张实景，seedling 栽种幼苗，vine 番茄植株挂着果实，basket 采下的一篮或一堆番茄，apples 苹果树挂果或采摘，rice 水稻田，wheat 小麦收获，strawberries 草莓，sunflower 向日葵，corn 玉米，potatoes 马铃薯，tree 树或植树，clothes 衣物选择。逐张校验拍摄画面、作者、原页、许可，部分可复用项目已有带署名照片。
3. 句型组只写 grammar/grow_subjects.py、grammar/test_grow_subjects.py、content_sources/english-grow-subjects.json、templates/english_grow/_subjects.html 和 static/english_grow/subjects.js、subjects.css。prepare_subjects(photos) 返回 subjects。#subjects 看同一实景换句首，点击选择正确补全。三组双句，含生长和种植、主动和被动，支持误选提示、重来、键盘、深链接、无脚本、点读。可用 rice、strawberries、potatoes。
4. 练习组只写 grammar/grow_quiz.py、grammar/test_grow_quiz.py、content_sources/english-grow-quiz.json，prepare_quiz(photos) 复用 verb_quiz，12 填空、6 实景改错、6 听辨，四个动词各六题，覆盖全部 16 个词形、12 张图、4 张词卡和 6 组对照的回看。另负责 README、content_sources/README、docs/local-development、docs/sidebar-layout、docs/system-design 五篇文档。
5. 结构校验先行。入口含学习广场、语法总览、语法初认识和口诀，数据在专题内维护，不调整共用校验。

## 风险、回退和验收

避免把 plant 和 grow、pick 和 harvest 硬分成唯一正确答案，注意 plant 作名词和 harvest 作名词不误判。不把模拟产量和颜色作为所有番茄的成熟规律，不暗示不同照片是同一株。竖屏 1080×1920 和宽屏 1920×1080 检查两轮采摘、计数、切换、句首练习、点读与失败回退、深链接、课文、回看、重练和无脚本。使用隔离库、课程检查、浏览器与独立只读验收。不改数据库，撤回新文件及上述入口和文档修改即可回退。

## 交付与验收

- 工作区新增 `/english-grow/`。可从英语分类、语法总览、语法初认识和英语口诀进入。四词速查后接番茄采收日记，另有三张图六句换主语、四张词卡、六组对照、十六条搭配、四篇课文的五句原文、两组拓展及二十四道练习。十二张实景照片含两张站内复用，逐张核对画面、来源、作者与许可，全部可解码且互不重复。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput` 共 375 项，372 项通过，因场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 的 649 项断言通过。两份活动脚本和两份浏览器脚本语法检查通过。升级记录与已提交历史一致，共 311 条。
- 本机访问局域网开发服务，在 Chromium、WebKit、Firefox 执行 `scripts/test_english_grow_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs`。核对 1080×1920 竖屏、1920×1080 宽屏，十四课速查、拓展与三种阅读配色。新课两轮采摘、回看进度、重置、换主语、教材定位、照片、听辨、错题回看、重练和无脚本阅读通过。Chromium 另实点四处入口，验证课末四条延伸链接和其他九个动词专题共 222 道题。
- 独立只读验收发现日记模板未闭合和小结提前显示，修正后复验通过。另明确第一题解析中三盆为假设，竖屏大字下用勾号替换已完成步骤的序号，独立复验通过。三种浏览器实测全部完成时五个标签单行等高。
- 点读与语音失败回退用模拟接口验证，未试听实际设备音色。按约定不测手机和极窄屏。新专题未提交，未推送、未部署。
