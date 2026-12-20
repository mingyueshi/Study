# 一场球赛，怎样说谁赢了谁

## 基线与目标

main 基线 40e96c6，工作区干净。沿用英语动词专题布局与校验，新增 /english-win/。从四下《最棒的舞者》及四上运动单元的词句出发，区分赢得比赛、战胜对手、输给对手和打平。跨学段延伸到比分差、比赛过程与结果、过去分词、英美用法。实景用于观察，模拟比分和自编播报须明确标识。保留已有专题、阅读设置、教材定位和学习记录，只读，不动数据库或通用组件。

## 分工和接口

1. 主控负责 grammar/winning.py、主课 content_sources/english-win.json、首个活动 #score、课文 #reading、入口、整页与浏览器测试。词序 win、beat、lose、tie（美式）。FORMS 四种词形，beat 原形与过去式同形。PAIRS 依次是 object (win, beat)、sides (beat, lose)、result (win, lose)、level (tie, win)、time (win, win)、record (beat, win)。主课导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS，复用 VerbTopic。
2. 照片组只写 static/english_win/photos 和 content_sources/english-win-photos.json。13 张有许可实景，ID 为 soccer 足球比赛、basketball 篮球比赛、tennis 网球比赛、chess 国际象棋、race 赛跑、swim 游泳、medal 奖牌、trophy 奖杯、dance 舞蹈演出、pingpong 乒乓球、volleyball 排球、hockey 冰球和 scoreboard 冰球记分牌。可复用仓库完整署名的实景，核对原页、作者、许可和照片画面。照片仅为情境。
3. 听读组只写 grammar/win_reports.py、grammar/test_win_reports.py、content_sources/english-win-reports.json、templates/english_win/_reports.html 和 static/english_win/reports.js、reports.css。prepare_reports(photos) 提供 reports。#reports 听战报选比分，自编 6 条。直接播报、分差反推、平局均涉及，比分选项顺序由标明的队名决定。含键盘、失败回退和无脚本。
4. 练习组只写 grammar/win_quiz.py、grammar/test_win_quiz.py、content_sources/english-win-quiz.json，prepare_quiz(photos) 复用 verb_quiz，12 填空、6 改错、6 听辨，每词六题，覆盖四个词所有词形、六组对照与四词回看、十二张图。另负责 README、content_sources/README、docs/local-development、docs/sidebar-layout、docs/system-design 五篇维护文档。
5. 结构校验先行，入口含学习广场、语法总览、语法初认识和口诀。计分板保留无脚本图文，并可在终场前后、主队客队视角之间切换。共用朗读器、回看和练习，不保存或写入进度。

## 验收、风险和回退

重点防止把领先当成获胜、把比分顺序或分差弄反、把可用的另一表达当错项。隔离库测试、内容检查、浏览器桌面 1080×1920 和 1920×1080 回归、独立只读验收。核对目录与深链接、实景图、课文、点读与失败提示、错题订正、阅读偏好。无迁移，撤回本次新增文件及入口和文档修改可回退。

## 交付与验收

- `english-win` 留在工作区。首页英语分类、语法总览、语法初认识和英语口诀均可进入。先对照四词，再调比分、换视角、听六场战报，读六组对照、十六条搭配和两组进阶用法。教材原文、两张教材词卡和自编复述分开呈现。共十三张实景，含四张项目内复用照片。已逐图核实署名及许可，核对冰球记分牌与 [2011 年 3 月 11 日赛后报道](https://www.oursportscentral.com/services/releases/p-bruins-tame-sound-tigers-4-3/n-4165074)。
- 在隔离 SQLite 上执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，363 项中 360 项通过，场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。四份相关脚本通过语法检查，十三份 JPEG 均可解码且互不重复。升级快照与已提交历史 310 条一致。
- 本机在局域网开发服务用 Chromium、WebKit、Firefox 运行 `scripts/test_english_win_browser.cjs`、`scripts/test_english_overviews_browser.cjs`。通过桌面 1080×1920、1920×1080，浅色、深色与暖色，十三课速查及拓展，新课计分板、六场听读、词卡、搭配、对照、教材原句及词卡定位、24 题与错题订正和禁用脚本阅读。另用 Chromium 实访四处入口，完成既有八个动词专题的 198 道练习及错题重练。
- 独立会话只读验收通过。核对了进球上下限、平局和反超、主客队视角、球数单复数、十处错题回看、教材原句和两张词卡、照片及排版。根据复核意见把初始比分与重置任务写明，让 tie 的首句直接询问图中 3 比 3 的赛况，另将 won 和 one 同音例句加入点读。独立复验通过上述修改及重置操作。
- 点读以模拟英语回调核对文本与失败回退，未试听设备声音。按约定未测手机和极窄屏。未提交、推送或部署。
