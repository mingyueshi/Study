# 关上门，就锁好了吗？

## 基线与目标

main 工作区干净，上一课为 67af76b，升级快照 c21c9ce。四上第三单元收录 turn on，四下第二单元 bang 词卡有门关上的例句，四下第五单元 off 词卡有关灯的搭配。新增 /english-open/「open、close、lock、turn on、turn off，关上门就锁好了吗？」。从门、灯和电视的变化讲清动作和结果，再用实物名和 it、them 练习语序。开篇给美式音标、词性、意思、用法、过去式和点读。分清词卡拓展与自编活动，进阶内容不受年级限制。

## 分工与接口

1. 主控负责 grammar/opening.py、grammar/test_opening.py、content_sources/english-open.json、templates/english_open/index.html、_room.html、_scene.html、_reading.html、static/english_open/room.js、open.css、图标、四处入口和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。五词顺序 open close lock turn-on turn-off（短语用空格显示及朗读）。六组对照 door (open,close)、key (close,lock)、laptop (open,turn-on)、evening (close,turn-off)、power (turn-on,turn-off)、shop (open,close)。#room 可开关房门、上锁解锁、开关台灯和电视，点读指令，讲动作和状态，支持听指令操作和失败回退。#reading 链接 turn on、bang、off 三张词卡。
2. 实景组只负责 static/english_open/photos/ 和 content_sources/english-open-photos.json。15 张实拍 ID 为 door 房门、window 窗户、lock 门锁或挂锁、lamp 台灯、tv 电视、laptop 笔记本电脑、shop 店铺、lights 多盏灯、fan 风扇、radio 收音机、book 书、bag 书包、bike 自行车、gate 大门、drawer 抽屉。就图提问，不依靠照片推测锁好或通电。核对真实内容、来源和许可。
3. 语序组负责 grammar/open_order.py、grammar/test_open_order.py、content_sources/english-open-order.json、templates/english_open/_order.html、static/english_open/order.js 和 order.css。prepare_order(photos) 返回 order。#order 把完整名词换成 it 或 them，动手排列词块，比较完整名词两种合法位置和代词固定位置。用 lamp、lights、fan、radio 等实景，确保打开和关掉、单复数、错误选择均覆盖。支持键盘重试、点读和无脚本。独立于共用例句正则。
4. 练习组负责 grammar/open_quiz.py、grammar/test_open_quiz.py、content_sources/english-open-quiz.json，以及 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 实景改错、7 听辨，每词六题，覆盖二十种词形、15 张图和 11 个回看目标。避免选项多解。主控另写 scripts/test_english_open_browser.cjs。

## 验收与回退

结构校验先行，课程与互动分开，不改共用数据结构、权限或学习记录。核对房门三种状态及两件电器组合、指令和时态、语序和纠错、照片和署名、四入口与词卡定位。隔离测试、课程文件源、桌面竖屏与宽屏浏览器检查和独立只读验收，记录失败和复验。只留工作区预览，不提交。回退范围为新课和相应的入口、测试和文档。

## 验收记录

- 已接入学习广场英语分类、语法总览、「语法初认识」和英语口诀。从三张词卡核对搭配与原句。15 张实景照片均可解码且像素不重复，7 张本次新取，8 张复用站内照片。房间采用自绘示意图，门锁与门扇独立变化，台灯与电视各自控制。每次操作可对照指令、过去的动作和眼下的状态。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，454 项中 451 项通过，场景词库为空跳过 1 项，两项 PostgreSQL 行锁测试跳过。`make test-content-sources` 的 649 项断言全部通过。最后调整引导语后复测新课与导航 19 项通过。
- Chromium、Firefox 和 WebKit 的 `scripts/test_english_open_browser.cjs`、`scripts/test_english_overviews_browser.cjs` 均通过。覆盖 20 个专题的速查和新课两项互动、词卡、原句、30 道题、无脚本阅读、模拟朗读和回退。Chromium 另实点四个入口，回归原有 15 个动词专题的 396 题、错题重练和图片放大。
- 独立会话在 Chromium 以 1080×1920 和 1920×1080 分别核对 12 种房间状态下的 96 次操作、三组指令共十步和 70 次错按、四组排词共 100 种组合（正确 12 种）。三种大字主题、四入口和四关联页、三张词卡的原句与锚点、照片、错题回看和订正均通过。朗读验证使用模拟回调，未试听设备声音。独立验收未逐一联网复查外站。
- 根据验收反馈，修正了听指令任务结束后仍提示开门的文字，说明了自由操作与听指令起始状态的区别。竖屏中门锁动作独占一行，台灯与电视并排，三句对照标题留出足够列宽。
- 最终独立复验已确认新标题、引导语和上锁提示生效，三组听指令任务均能完成。两种桌面布局下的浅色、暖色和深色大字模式均无横向溢出。
