# 英语里怎样说「好」？

## 目标与基线

从本地 main 的 1551806 开始，已有 24 个辨词专题。新课 `/english-good/` 依次比较 good、nice、well、fine、great。先给美式音标、词性、意思、用法和搭配，再用同一张照片对照人和动作，用对话说明健康、认可、礼貌和热情。说明 good 和 well 的比较级、最高级相同，交代口语与正式用法，不把自然的多种回答判成错误。课内例句与自编拓展分开。

## 接口与分工

- 主控维护 `grammar/good.py`、`grammar/test_good.py`、`content_sources/english-good.json`，负责开篇速查、`#studio` 同图换句与拼句、五张词卡、六组对照、常用搭配、教材定位、拓展和整页。主控负责入口、图标、课程样式、浏览器回归和串联验收。复用通用词汇页、点读和三类练习，不展示动词时态。锚点用 word-单词、pair-组名。对照搭配为 skill (good, well)、kind (good, nice)、health (well, fine)、plan (fine, great)、praise (nice, great)、feeling (good, well)。
- 照片和说明组负责 `grammar/good_photos.py`、`grammar/test_good_photos.py`、`content_sources/english-good-photos.json`，以及 README、课程维护、本地开发、侧栏和系统说明。prepare_photos() 复用已有课程的 15 张本地实拍和出处，按本课重写图注。ID 依次 swim、guitar、art、friends、clock、cheer、soup、park、doctor、medal、teacher、team、stage、picnic、piano。
- 对话组负责 `grammar/good_replies.py`、对应测试、`content_sources/english-good-replies.json`、`templates/english_good/_replies.html` 及 `static/english_good/replies.js` 和 replies.css。prepare_replies(photos) 返回 replies，`#replies` 用四种实景对话各三种说法比较语气和意图。保留键盘、朗读、深链接和无脚本阅读。
- 练习组负责 `grammar/good_quiz.py`、对应测试和 `content_sources/english-good-quiz.json`。prepare_quiz(photos) 返回 quiz。15 道填空、8 道实景改错、7 道听辨，五词各六题，15 张实拍和 11 个回看锚点。用明确形式、固定搭配或题设中的说话意图消除歧义。

## 验收和回退

先校验结构，再填内容和接入口。核对词典用法、教材出处、图片授权及同形词，检查对话和拼句反馈、点读、错题回看与无脚本阅读。隔离运行 Django 与内容源测试，在桌面竖屏、宽屏验收并安排独立复核。无数据库变更、无学习记录写入。回退限本课和相应导航、文档与测试。本次仅在本地提交课程和升级记录。

## 实施和验收

已接入学习广场、语法总览、语法初认识、形容词与副词以及英语口诀。15 张实拍直接引用站内照片，核对原图、作者和许可后另写图注。五词速查、词卡、25 条搭配、6 组对照和两组进阶用法共用原有点读控件。对照语义和词性时参考 Cambridge Dictionary 和 English Grammar Today，具体链接保留在主课。四下四处原文和译文已逐句核对。

- 结构校验覆盖词形、照片、词块、标点、原句、回答和错题回看。隔离 SQLite 运行 `.venv/bin/python manage.py test grammar catalog.tests learning.tests words phrases --noinput`，519 项中 517 项通过，两项需要 PostgreSQL 行锁的测试跳过。课程源、脚本语法、图标解析及差异格式检查通过。
- Chromium、Firefox、WebKit 通过 `scripts/test_english_good_browser.cjs`。三种浏览器的速查回归覆盖 25 个专题、114 行、三种主题。WebKit 初次在旧的买卖专题目录跳转超时，单独重跑全部 25 个专题通过。共用错题测试在最后会重做一题，已将最后一题留作首次答对的样本。
- 独立验收在 1080×1920 和 1920×1080 检查有脚本及无脚本阅读、照片与署名、入口、9 句拼句、4 组对话、6 组对照和教材链接。在两种浏览器分别逐一做完 30 题，每题两次试错、回看返回、订正和错题重练，11 个回看目标均通过。朗读用模拟回调检查英文、语言和失败提示，未实听设备语音。
- 已调整导语标点和竖屏词性换行。拼句的标点现在先校验再拼接，异常时指出场景和句序。上述三项经独立复验通过。
