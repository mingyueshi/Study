# 太阳升起和升旗都用 rise 吗？

## 基线与目标

main 在 b867130 提交倒水专题，c5ebb69 同步升级记录，工作区干净。四下第三至五单元 shine、leaf、fall 词卡有 the sun shines、a leaf falls、leaves fall。新课 /english-rise/ 从「太阳升起和升旗都用 rise 吗？」出发，看同一件事里谁做动作、什么在变化，进而读懂数值的起点、终点和变化量。开篇速查表有美式音标、词性、意义、用法、过去式和点读。原有词卡和自编内容分开，拓展不受年级限制。

## 分工和接口

1. 主控负责 grammar/rising.py、grammar/test_rising.py、content_sources/english-rise.json、templates/english_rise/index.html、_field.html、_scene.html、_reading.html、static/english_rise/field.js、rise.css、图标、四入口和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。五词顺序 rise raise fall lower drop，四种词形按原形、三单、过去式、-ing，含 rose 和 fell。六组对照 flag (rise,raise)、weather (rise,fall)、hand (raise,lower)、ball (drop,fall)、prices (lower,drop)、level (fall,drop)。#field 运动场上升降旗、松手落球和听指令，对照人的动作和物的变化。#reading 回到三张词卡。
2. 实景组只负责 static/english_rise/photos/ 和 content_sources/english-rise-photos.json。15 张实拍 ID 为 sunrise 日出、flag 旗杆上的旗、hand 举手、leaf 落叶、basket 提篮或桶、ball 球、balloon 热气球、rain 雨、river 河流、snow 下雪或积雪、thermometer 温度计、price 标价或商品、curtain 舞台幕布、kite 风筝、plane 飞机。核对画面和署名许可。
3. 数值组只负责 grammar/rise_changes.py、grammar/test_rise_changes.py、content_sources/english-rise-changes.json、templates/english_rise/_changes.html、static/english_rise/changes.js 和 changes.css。prepare_changes(photos) 返回 changes。#changes 从气温、水位、价格等四个实景中的数值起点和终点练习 from、to、by。区分升高到、升高了，降低到、降低了，讲清谁调整、什么变化。约十二句，点读、键盘、重试、无脚本，避免多解。数字均为自编，与照片事实分开。
4. 练习组只负责 grammar/rise_quiz.py、grammar/test_rise_quiz.py、content_sources/english-rise-quiz.json 及 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz。15 填空、8 实景改错、7 听辨，每词六题，覆盖二十种词形、15 张图和 11 个回看目标。注意 drop 可及物也可不及物，避免语境下多个正确答案。

## 验收与回退

先补结构校验，再写课程数据。内容和交互分开，不改共用结构、权限或学习记录。核对操作、状态、语法与例句、变化量、纠错、照片与署名、四入口与词卡定位。隔离测试、课程文件源、竖屏与宽屏浏览器检查，交由独立会话只读验收并记录结果。新课留工作区预览，不提交。回退仅撤新课、相关入口、测试和文档。

## 验收记录

- 已接入学习广场英语分类、语法总览、「语法初认识」和英语口诀。运动场用自绘的旗杆和机械爪展示动作。15 张实景照片中 9 张新增、6 张来自站内，均可解码、像素不重复，逐张核对了画面、署名和许可。气温、水位、价格和热气球高度的读数为自编练习。
- 隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，482 项中 479 项通过。场景词库为空跳过 1 项，2 项需要 PostgreSQL 行锁。`make test-content-sources` 通过。脚本语法、JSON、SVG 和空白检查通过。
- Chromium、Firefox 和 WebKit 在 `scripts/test_english_rise_browser.cjs` 首轮发现旗子渐变和旗杆按钮组重名。改用独立渐变 ID，补上标签唯一性检查，三个浏览器复验通过。覆盖运动场、四组数值变化、三张教材词卡、30 题及错题重练、无脚本内容。另在 Chromium 开启动效复核抓球、升降和松开后球与机械爪的位置。
- 三种浏览器运行 `scripts/test_english_overviews_browser.cjs`，22 个专题的速查表、拓展点读、侧栏及三种阅读主题均通过。Chromium 实点四入口，回归原有 17 个动词专题的 456 道题与错题、点读、图片放大。
- 独立会话在修正后的版本确认 104 个页面 ID 唯一，辅助标签有效。在 1080×1920 和 1920×1080 各核对 9 种旗球位置组合的 54 次操作、3 组指令 9 步和 45 次误按、数值练习的 108 种组合（12 对、96 错），浅、暖、暗三种大字无溢出。四入口、四关联页、原词卡与自编句、照片、错题回看和订正均通过。朗读验证使用模拟回调，未试听设备声音。独立验收未逐一访问外站。
