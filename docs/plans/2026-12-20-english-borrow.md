# 借来、借出、留用和归还

## 基线与目标

本地 main 的 2a3ef89 和 5cf4e17 已提交拿取专题及六页速查优化，快照已校验，工作区干净。英语口诀已有 borrow-lend，四上第一单元的 4a-u1-d3 有 keep running。新增只读 /english-borrow/，从借用人、出借人的不同主语观察同一件事，再比较取得、留用和归还。拓展到持续时间、动词补语和词义变化，讲清楚借来的物品与拥有某物的区别。保留现有学习记录与 URL，不加依赖、数据库写入或生产操作。

## 分工和约定

1. 主控维护主课 JSON、grammar/borrow.py 和 test_borrow.py、首页换位互动、课文、入口、配色、目录、文档和浏览器回归。沿用 VerbTopic 和共享词卡、概览、对照、拓展、练习与朗读组件。各模块先补校验再维护数据。四个词按 borrow、lend、keep、return 排列，词形顺序为原形、第三人称单数、过去式、现在分词。
2. 照片分工只写 static/english_borrow/photos/ 及 content_sources/english-borrow-photos.json，沿用既有文件、说明、署名和许可字段。约定 book、desk、shelf、drop、ruler、pencil、umbrella、bike、camera、run 十张实景。
3. 时间线分工只写 grammar/borrow_time.py、grammar/test_borrow_time.py、content_sources/english-borrow-time.json、templates/english_borrow/_time.html、static/english_borrow/time.js 和 time.css。prepare_time(photos) 返回上下文 timeline，锚点 #timeline，沿用 data-sp-say、data-sp-unit、data-sp-audio 和 sp:stop 事件。
4. 练习分工只写 grammar/borrow_quiz.py、grammar/test_borrow_quiz.py、content_sources/english-borrow-quiz.json。复用 verb_quiz，输出 12 道填空、6 道实景改错、6 道听辨和逐项提示。对照 ID 依次 roles、request、period、due、past、back，回看指向 #word- 或 #pair-。
5. 学习广场、语法总览、语法初认识和英语口诀可进入。照片和时间线、练习可独立准备，所有组件就绪后联调。修改共享代码须检查旧页。

## 验收和回退

隔离库校验课程、题库和入口。桌面竖屏、宽屏检查速查、点读失败、两种视角、天数和时限、错题重练、目录和无脚本。独立会话只读复核。重点防止把 borrow 当持续动作、单选题语境不明、混淆物主与主语、实景误配。回退时撤回新增文件与对应接入，保留已提交的六个专题。

## 实施与验收

- 已接入四个入口。主课含四词速查、十张署名实景照片、三件物品的十二句请求和回述、四张词卡、三张可变借期的记录、六组对照、十六条搭配、课文原句与自编对照、二十四题和两组进阶例句。句子和借期依据课程数据生成。词卡的 return 用配色类，错题返回链接改用原有数据属性，避免同名样式影响新词卡和打印。
- 独立会话发现 Firefox 桌面竖屏切换大字会挤窄用法列，已调整并复核。自行车借用题的反馈也已改为明确指出物品去向。三种浏览器独立复核 12 句换位、18 个借期组合、实拍、打印、点读失败恢复和无脚本阅读。Chromium 逐题订正，覆盖 10 个回看位置。
- 主控用局域网开发服务核对四个入口和《泰瑞的长跑》课文链接。Chromium、WebKit、Firefox 运行 `test_english_borrow_browser.cjs` 和 `test_english_overviews_browser.cjs` 通过，包括 1080×1920 竖屏、1920×1080 宽屏与七个专题速查。另用 Chromium 复跑说、拿两页的 24 题、照片放大和错题返回。仅模拟英语点读接口，未实听扬声器或在其他设备访问。
- 隔离 SQLite 运行 `.venv/bin/python manage.py test grammar catalog.tests learning.tests words phrases --noinput`，291 项中 288 项通过，场景词库为空跳过 1 项，依赖 PostgreSQL 行锁跳过 2 项。`make test-content-sources` 的 649 项断言、脚本语法与 `git diff --check` 均通过。新专题保留在工作区。
