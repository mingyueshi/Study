# 穿上、穿着、脱下和给人穿衣

## 基线与目标

本地 main 上借还专题 a626b8e、升级记录 442dda2 均已提交并校验，工作区干净。四下第六单元 Cool clothes 的 4b-u6-d2《我穿着它呢》同时出现 wearing 和名词 dress。新增 /english-wear/，用实景和动作顺序判断 put on、wear、take off、dress，用物品和人的区别解释宾语，再用 it 和 them 试着移动句子里的词。课外可延伸到动词和短语的其他用法。专题只读，保留原入口、点读、错题回看与学习记录。

## 分工和约定

1. 主控负责 grammar/wear.py、主课 JSON、模板首页及阅读、主样式和交互、路由与目录入口、文档和整页测试。VerbTopic 需区分多词动词的稳定 ID 和显示文本。词卡 ID 依次为 put-on、wear、take-off、dress，显示词形取 FORMS 的原形，FAMILY 以带空格的真实拼写为键。旧页也要回归。先写结构校验再录入。
2. 实景分工只写 static/english_wear/photos/ 和 content_sources/english-wear-photos.json，沿用现有校验，保存图片、说明、原图页、署名和许可。约定十个 ID 为 coat、hat、scarf、gloves、boots、shoes、glasses、helmet、uniform、blue-dress。
3. 语序互动只写 grammar/wear_order.py、grammar/test_wear_order.py、content_sources/english-wear-order.json、templates/english_wear/_order.html、static/english_wear/order.css 和 order.js。prepare_order(photos) 对应上下文 order、锚点 #order，按需复用 data-sp-unit、data-sp-say、data-sp-audio、sp:stop 事件。
4. 练习分工只写 grammar/wear_quiz.py、grammar/test_wear_quiz.py 和 content_sources/english-wear-quiz.json，复用 verb_quiz。六组对照 ID 为 action、opposite、person、ready、past、accessory。错题回看指向 #word- 或 #pair-。三项可并行，主控联调。
5. 学习广场英语分类、语法总览、语法初认识和英语口诀可访问。主课、升阶例句和教材分开编排，避免把现在进行时等同于穿上衣服的动作，也不要把正常的可选语序判错。

## 验收和回退

用隔离 SQLite 验证课源、练习、目录；桌面竖屏、宽屏验证速查和点读、实景、语序、回看、原课文与无脚本。独立会话验收，记录实测与未覆盖项。回退仅移除本课及相关接入，保留已提交的借还专题。

## 完成与复验

- 主课、十张实景及许可、三个时刻的动图和静态箭头、四组语序、教材节选、两组拓展和 24 道练习已接通。四个入口和四个相关学习链接均已实访。保留 GET 和 HEAD 只读入口，新课留在工作区。
- 隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，302 项中 299 通过。空场景词库跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项，升级记录校验为 305 条。
- Chromium、WebKit、Firefox 在 1080×1920 和 1920×1080 验证 `test_english_wear_browser.cjs` 和 `test_english_overviews_browser.cjs`。九个时刻、十二种拼句、练习与回看、教材四句逐字核对、无脚本阅读通过。八个专题的速查、拓展、目录与三种阅读主题通过。Chromium 还回归了说话、拿取和借还专题的各 24 题。
- 独立会话在 Chromium 桌面两种布局验收。首轮发现深色箭头不清、动图结束后不能重播、摄影师听辨题指代含混、课文跳到了上册。保留插画浅底和动画末帧，改清指代，课文改连下册 `primary-english-second`。四项已在本地服务复验通过。另核对了减少动态效果、深链接、照片、答错回看、模拟语音与无脚本内容。
- 点读检查覆盖发送的英文和语音失败提示，未试听设备声音。未测移动端和极窄屏。无待定事项。
