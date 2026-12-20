# 同样是“做”，怎么换动词

## 基线、目标和范围

main 已提交学与教 73f3a1b 和升级记录 9005968，基线干净。从教材四下 4b-u4-d2 中的 What are you doing? 和 We're making a small garden for the class! 引出 /english-make/。实景引导，实际动手设计花园，理解任务、做出成果、动手搭建、创造新意等侧重点。处理固定搭配、可接受的多种说法及课外用法。保留原有教材、目录、深链接、点读及学习记录，页面只读，不改数据库。

## 实施与分工

1. 主控编写 grammar/making.py、content_sources/english-make.json、主模板、班级花园 #garden、课文、入口和整页测试。复用 VerbTopic，词序 do、make、build、create。六组对照按顺序是 chores (do, make)、puzzle (do, make)、model (make, build)、design (build, create)、change (make, create)、habits (do, build)。共用目标词校验不放宽，What does he do? 按教材专门处理。
2. 实景组仅写 static/english_make/photos 与 content_sources/english-make-photos.json。12 张实景，ID 为 garden 花园、fence 木栅栏、pattern 花卉图案或花坛、homework 写作业、bed 整齐的床、dishes 洗餐具、cake 蛋糕、ship 模型船、bridge 桥、blocks 积木、art 绘画创作、puzzle 拼图。保留图注、作者、原始页、许可和本地 JPEG，逐一核对实际内容。
3. 搭配组仅写 grammar/make_tasks.py、grammar/test_make_tasks.py、content_sources/english-make-tasks.json、templates/english_make/_tasks.html、static/english_make/tasks.js、tasks.css。prepare_tasks(photos) 对应 tasks；#tasks 让读者对照六张实景辨别 do 和 make，选出整句、讲清含义，允许改错、再练。使用 homework、bed、dishes、cake、puzzle、ship。拼图照片下可体验同一物品的两种说法，给别人制作与自己拼好区分开。保留键盘操作、点读和无脚本阅读。
4. 练习组只写 grammar/make_quiz.py、grammar/test_make_quiz.py、content_sources/english-make-quiz.json。prepare_quiz(photos) 用 verb_quiz，12 填空、6 实景改错、6 听辨，各词 6 题，覆盖四张词卡、六组对照、12 张实景。不要把同样合适的近义表达当作错误。练习组另负责五份说明文档，README、content_sources/README、docs/sidebar-layout、docs/local-development、docs/system-design。
5. 以上三项分工并行，先校验再录入。入口含学习广场、语法总览、语法初认识和英语口诀，沿用全站阅读设置。自编与课文分开，三处教材篇目及一处含双 do 的问句均可回原文。

## 风险、验收与回退

同词重复、成品与搭建的重叠、花坛图案和围栏状态、配色影响教学图是主要风险。隔离库测试、课程校验、浏览器和独立只读验收。桌面宽屏 1920×1080、竖屏 1080×1920 检查入口、两组活动、点读、课文定位、错题回看、深链接、无脚本和旧课回归。不涉及生产；撤回本次新文件及入口即可回退。

## 交付与验收

- `english-learn` 已在本地提交为 `73f3a1b`，升级记录快照为 `9005968`，`scripts/build_upgrade_history.py --check` 核对 309 条。新专题保留在工作区，未推送或部署。
- 新课从四词速查进入班级花园。四步操作后可点读 did、made、built、created 的回顾句。六张实景图有七句选词，拼图可讲两种动作，模型船可讲两种侧重点。全课共十二张实景、四张词卡、六组对照、十六条搭配、四处教材选句、两组课外拓展及二十四题。实景逐张核对画面、署名及许可，十二张 JPEG 均可解码。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，351 项中 348 项通过，场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。两份新脚本与浏览器回归脚本通过语法检查，`git diff --check` 通过。
- 本机在局域网开发服务用 Chromium、WebKit、Firefox 跑通 `scripts/test_english_make_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs`。检查 1080×1920 竖屏与 1920×1080 宽屏、三种配色、十二份速查及拓展、新课的键盘操作、图案撤销和重置、选错再答、照片放大、四篇原文定位、深链接、错题回看、只练错题、关闭脚本后的图文与答案。另用 Chromium 验证四个入口和说、拿、借还、穿戴、五感、寻找、学与教七个旧专题共 174 道题。点读以模拟回调检查英文文本、错误提示及听力原文回退，未试听设备音频。按约定未测手机和极窄屏。
- 独立只读验收通过两种桌面布局、三种配色、大字、四个入口、花园、实景选词、五句课文定位、全部十个错题回看位置与禁用脚本阅读。按反馈补充了用过去式回顾定方案的说明。主控复查时修正了进入搭围栏步骤时首段未获得键盘焦点的问题，增加连续三次回车和花坛配色的回归检查，改为完整展示作业与模型船竖图。
- 修正后独立复验通过。两种桌面布局下，从“下一步”进入搭围栏时焦点落在左段，连续三次 Enter 可依次完成左、中、右段，改图、撤销、再存和重置均正常。三处竖图均完整显示。测试环境的 WebKit 默认 Tab 跳过按钮，通过 Option+Tab 可移到下一步。
