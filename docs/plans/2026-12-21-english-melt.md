# 冰和盐「化了」都用 melt 吗？

## 基线和学习目标

main 在 961d172 工作区干净，前课为 english-rise。四上第三单元有 snow 和 ice cream，四下第五单元有 raindrop。新课 /english-melt/ 从冰块化水、食盐溶于水入手，解释液态水如何变成看不见的水蒸气，冷表面又为什么会出现小水珠。开篇给美式音标、词性、意思、用法、搭配、过去式和点读。词卡原搭配、自编演示和进阶用法分开。示意图压缩时间，不当作实验测量，不将可见白雾画成水蒸气。

## 分工和接口

1. 主控负责 grammar/melting.py、grammar/test_melting.py、content_sources/english-melt.json、templates/english_melt/index.html、_lab.html、_scene.html、_reading.html、static/english_melt/lab.js、melt.css、图标、四入口和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。顺序 melt freeze dissolve evaporate condense，过去式用 melted froze dissolved evaporated condensed。六组对照 mix (melt,dissolve)、ice (melt,freeze)、air (evaporate,condense)、salt (dissolve,evaporate)、cold (condense,freeze)、puddle (melt,evaporate)。#lab 用互动示意图和三组听指令任务观察冰水互变、溶盐和水蒸发留下晶体、空气中的水蒸气遇冷凝结。#reading 回到三张词卡。
2. 实景组仅负责 static/english_melt/photos/ 和 content_sources/english-melt-photos.json。15 张清晰实拍 ID 为 ice 冰块、salt 盐或盐晶、icecream 冰激凌、snow 雪、lake 结冰的湖或水面、glass 冷饮杯外水珠、window 窗上凝结的小水珠、laundry 晾晒衣物、puddle 水洼、pond 晒盐池或盐田、sugar 糖、chocolate 巧克力、dew 露珠、cloud 云、water 水或水杯。核对实景、原始页、作者与许可。
3. 例句组仅负责 grammar/melt_reports.py、grammar/test_melt_reports.py、content_sources/english-melt-reports.json、templates/english_melt/_reports.html、static/english_melt/reports.js 和 reports.css。prepare_reports(photos) 返回 reports。#reports 四组实景观察记录，约 12 句，切换一般规律、正在发生和过去发生等时间线索，动手选词形拼出完整句。注意 freeze 的不规则变化、提示和唯一解，支持点读、重试、键盘和无脚本。
4. 练习组仅负责 grammar/melt_quiz.py、grammar/test_melt_quiz.py、content_sources/english-melt-quiz.json 和 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz。15 填空、8 实景改错、7 听辨，每词六题，覆盖二十种词形、15 张图和 11 个回看目标。给足上下文，避免仅凭静态画面断定方向，避免多解。

## 验收与回退

先补结构校验再写课程数据。内容与交互分开，不改共用结构、权限或学习记录。核对科学表述、场景前后变化、指令、词形、纠错、照片与署名、四入口、词卡定位和相关学习。隔离测试、课程文件源、竖屏和宽屏浏览器检查，交给独立会话只读验收，记录失败和复验。新课留本地预览，不提交。回退限新课、相关入口、测试和文档。

## 实施和验收记录

2026-12-21，本地 main 基于 961d172，课程保留为工作区改动。沿用共用模板、点读和练习组件。四个入口已接通。15 张实景中 12 张新收录，3 张复用站内实景，每张均记录原始页、作者和许可。主课列出词典、美国化学会和美国地质调查局资料。

- 自由操作可展开盐水粒子示意，先预测盘底是否会留下盐晶体，等水蒸发核对。即使跳过预测也可完成实验。初验时发现盘子干了还在提示化冰，改为按七种状态分别提问。相关学习中的种子生长已改为实际的番茄采收内容。切换版本时一度出现旧模板缺少预测按钮，重启本地服务加载完整模板后复验通过。
- 隔离 SQLite 下运行 `.venv/bin/python manage.py test grammar catalog.tests learning.tests words phrases --noinput`。496 项中 493 项通过。因场景词库为空跳过 1 项，因需要 PostgreSQL 并发环境跳过 2 项。`make test-content-sources` 649 项断言通过。JS 语法、SVG 解析、照片完整解码与去重、差异格式检查通过。升级历史只读校验通过，基线 320 条。
- `scripts/test_english_melt_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs` 在 Chromium、WebKit 和 Firefox 下通过。覆盖 1080×1920 和 1920×1080，包含 23 个速查专题、三种主题、目录、键盘、点读、错题回看和无脚本阅读。另用共用的 `verb_quiz_browser.cjs` 在 Chromium 回归其余 18 个动词专题的 486 道题。
- 独立会话在最终本地服务按两种桌面尺寸复验。通过七种状态下全部五个操作、预测切换与重开、三组听指令、四组十二句观察、十五张照片、四入口、四个相关学习、三张词卡原文原译、深链接、无脚本页面和三十题逐题试错、回看及重练。浏览器未报页面或请求错误。点读用模拟语音核对朗读内容和失败回退，未实听设备。独立会话未复核外部网站。按项目约定未测移动端和极窄屏幕。
