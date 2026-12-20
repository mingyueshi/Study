# 倒了水，杯子就满了吗？

## 基线与目标

main 在 1baa74c 提交开关专题，4f57316 同步升级记录，工作区干净。四上第二单元 water、第三单元 rain 和四下第五单元 raindrop 词卡已有 drink water、heavy rain、raindrops fall。从这些搭配引出自编例句和 /english-pour/。开篇有美式读音、词性、词义、用法、过去式和点读，进阶搭配不受年级限制。通过可操作的水量变化分清倾倒、装满、洒出、倒空和流动，再换宾语和介词练习。

## 分工与接口

1. 主控负责 grammar/pouring.py、grammar/test_pouring.py、content_sources/english-pour.json、templates/english_pour/index.html、_lab.html、_scene.html、_reading.html、static/english_pour/lab.js、pour.css、图标、四处入口和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。五词顺序 pour fill spill empty flow，过去式用 spilled。六组对照 vessel (pour,fill)、accident (pour,spill)、amount (fill,empty)、path (pour,flow)、edge (flow,spill)、contents (empty,pour)。#lab 用 600 mL 水壶和 300 mL 杯子做水量实验与听指令任务。#reading 回到三张词卡。
2. 实景组只负责 static/english_pour/photos/ 和 content_sources/english-pour-photos.json。15 张实拍 ID 为 jug 水壶或壶倒水、glass 饮水玻璃杯、spill 饮品洒出、bucket 水桶、river 河流、tap 水龙头、bottle 瓶子、cup 杯子、bowl 碗、milk 牛奶、watering 浇水壶、rain 雨、sink 水槽、stream 溪流、juice 果汁。核对画面、署名和许可。
3. 句型组负责 grammar/pour_patterns.py、grammar/test_pour_patterns.py、content_sources/english-pour-patterns.json、templates/english_pour/_patterns.html、static/english_pour/patterns.js 和 patterns.css。prepare_patterns(photos) 返回 patterns。#patterns 用实景任务练习 pour water into the glass、fill the glass with water、empty the glass into the sink 等句型。覆盖换宾语和介词、点读、键盘、重试、无脚本。独立于共用例句正则。
4. 练习组负责 grammar/pour_quiz.py、grammar/test_pour_quiz.py、content_sources/english-pour-quiz.json，以及 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 实景改错、7 听辨，每词六题，覆盖二十种词形、15 张图和 11 个回看目标。避免选项多解。

## 验收与回退

结构校验先行，内容与交互分开，不改共用数据结构、权限或学习记录。核对水量守恒、刚好装满和溢出、指令反馈、句型和纠错、真实照片和署名、四入口与词卡。用隔离测试、课程文件源和桌面竖屏与宽屏实测，交独立会话只读验收，记录失败和复验。新课只作本地工作区预览。回退范围为新课和对应的入口、测试和文档。

## 验收记录

- 接入学习广场英语分类、语法总览、「语法初认识」和英语口诀。五词速查后可以先听 100 和 200 毫升的英文，也可直接操作。对照实景调整了词卡的名词和配图。装水用水龙头下接水的玻璃杯，壶嘴对准塑料杯时用 cup。水量变化用自绘图。十五张照片中十张新增、五张复用，图像可解码，像素不重复，附原始页和许可。
- 使用隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`。468 项中 465 项通过，场景词库为空跳过一项，两项行锁测试需 PostgreSQL。`make test-content-sources` 通过。检查 JSON、SVG、脚本语法、空白和升级记录均通过。
- Chromium、WebKit、Firefox 均通过 `scripts/test_english_pour_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs`，覆盖新课互动、三张词卡、30 题和错题重练、无脚本阅读，以及 21 个专题的速查和拓展。Firefox 首次加载介词专题超时，单独重跑完整通过。水位断言改为等待浏览器画出对应水位，三端复验通过。Chromium 另从四处入口进入，回归原有 16 个动词专题共 426 题。
- 独立会话在最新预览上以 1080×1920 和 1920×1080 分别核对 38 种水量状态、114 次操作、三组指令的 7 个步骤和 14 次误按，以及 48 种句型组合（12 对、36 错）。浅、暖、暗三种主题大字均无横向溢出。四入口、四关联页、三张原词卡和自编例句、照片、无脚本、错答回看和订正均通过。语音用模拟回调检查英文和失败提示，未试听设备声音。独立验收未逐一访问外站。
