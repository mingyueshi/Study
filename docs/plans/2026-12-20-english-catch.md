# 只差一分钟，赶上车了吗？

## 基线与范围

main 上一课已提交 25b064d，升级记录 c446ec1，工作区干净。四上《李翰的苹果树》讲 wait for spring，四下《花花和袁爷爷》有 I miss Grandpa.，miss 词卡还有 miss the train。新增 /english-catch/「leave、arrive、wait、catch、miss，赶上这班车了吗？」。五词速查开篇，区分出发地和目的地、等待和乘上、错过和想念。自编时刻表用于理解句子，另列教材原句和词卡拓展，不设年级上限。保留已有课目、导航和记录。

## 分工和接口

1. 主控负责 grammar/catching.py、content_sources/english-catch.json、主模板与样式、#bus 调时间赶公交、#reading 两篇课文和一张词卡、四处入口、整页和浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。五词顺序 leave arrive wait catch miss，每词四种词形。六组对照 trip (leave, arrive) 出发与到达、for (leave, leave) 离开某地和前往某地、place (arrive, arrive) at 车站与 in 城市、wait (wait, catch) 等车与乘上车、result (catch, miss) 赶上与错过、meaning (miss, miss) 错过和想念。
2. 实景组只负责 static/english_catch/photos/ 和 content_sources/english-catch-photos.json。15 张真实照片 ID 为 home 家门口、station 火车站、stop 公交站有人等车、boarding 乘客正上公交车、departing 远去的列车或公交车、bus 公交车、train 火车、platform 站台、clock 车站时钟、board 列车时刻屏、plane 飞机、ferry 渡轮、london 伦敦城市地标、paris 巴黎城市地标、family 祖孙同框。复用合适的站内已署名照片，核对真实内容、原始页、作者、许可。照片只交代情境，无法从照片判断是否赶上。
3. 车票组负责 grammar/catch_tickets.py、grammar/test_catch_tickets.py、content_sources/english-catch-tickets.json、templates/english_catch/_tickets.html、static/english_catch/tickets.js 和 tickets.css。prepare_tickets(photos) 返回 tickets。#tickets 伦敦和巴黎往返火车票。用两地实景 london/paris，去回程各四句共八句，读出发地、目的地、到达城市和到达车站四种表达。通过真实站名 London St Pancras 与 Paris Gare du Nord 和两座城市，翻转路线辨别 leave London / leave for Paris / arrive in Paris / arrive at ...。车票为自编，不涉及两地时差和真实班次。支持切换、深链、重试、点读、键盘、无脚本。注意改换介词后会改变地点角色，不能多解。
4. 练习组负责 grammar/catch_quiz.py、grammar/test_catch_quiz.py、content_sources/english-catch-quiz.json，另负责 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 实景改错、7 听辨。每个词六题，覆盖二十种词形、十五张图、五词卡和六对照。测试脚本 scripts/test_english_catch_browser.cjs。

## 验收

公交示意中明确第一班 08:00 到站、08:02 关门发车，第二班 08:15 到站。时间按同一上午、整分钟处理，08:02 到站已错过第一班。改变出门时间、步行时长后图示与句子同时更新，不能用等车推出是否乘上。结构校验先行，不改共享校验、学习记录和权限。退回新文件和配套入口、测试、文档即可回退。隔离数据库、课程文件校验、桌面竖屏和宽屏、独立会话只读验收。覆盖四个入口、图片与署名、原文定位、两项互动、键盘与朗读失败、错题回看和订正、大字和主题、无脚本。只在工作区新增专题，不提交。

## 素材与车票调整

外部图片站连接超时。为使用可核实的本地实景，将自编车票的城市由伦敦和巴黎换为北京和上海，起讫站改为北京南站、上海虹桥站。两张照片 ID 由 london / paris 改为 beijing / shanghai。结合实景可用性调整其他照片和对应例句，保留上述五词、六组辨析、往返车票、公交时间演示和课文锚点。

## 实施与验收结果

- 页面已接入学习广场英语分类、语法总览、语法初认识和英语口诀。15 张实景图均可在本地解码，图像内容互不重复，随图保留署名和许可。复用站内 12 张照片，另补 3 张。赶上和错过两张词卡用公交车和时刻屏交代场景，由例句给出结果。互动示意图按自编时刻显示车辆位置和车门开合。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，422 项通过，场景词库为空跳过 1 项，需要 PostgreSQL 行锁跳过 2 项。`make test-content-sources` 的 649 项断言全部通过。
- Chromium、WebKit 和 Firefox 运行 `scripts/test_english_catch_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs` 通过。覆盖桌面竖屏和宽屏、18 个专题的速查表、新课两项互动、教材与词卡原文、30 题和无脚本阅读。Chromium 另实点四个入口，回归其余 13 个动词专题的 336 题、错题重练、点读和图片放大。
- 独立会话在 Chromium 以 1080×1920 和 1920×1080 分别验证 39 组时间、3 个任务、车票 8 句和 12 项干扰提示。08:01 到站可上车，08:02 到站错过并等待 13 分钟。原文定位、三种大字主题、键盘操作、逐题错答回看与订正通过。朗读以模拟回调核对文本和失败处理，未试听设备音频。图片来源和许可按本地记录核对，未逐一验证外站可达性。
