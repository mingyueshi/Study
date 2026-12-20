# 书桌整齐了，也干净了吗？

## 基线和目标

main 已提交种植与收获专题 c3d38ae 及升级快照 a9d6919，工作区干净。新增 /english-clean/「tidy、clean、wash、wipe、sweep，整理和清洁」。从四上第二单元爸爸请 Sam 整理房间、Sam 请 Bobby 清洁地板的对话出发，辨别摆放是否整齐和表面是否干净，再学习水洗、擦拭、扫除。速查表在前。自编任务和原文分开，拓展词性、结果、代词位置及短语动词，不设年级上限。沿用现有目录、阅读设置、点读、错题复习与学习记录约定。

## 分工与接口

1. 主控负责 grammar/cleaning.py、content_sources/english-clean.json、主模板、静态样式、#desk 书桌实验、#reading 三篇原文、目录和入口、页面及浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。动词依次 tidy clean wash wipe sweep。六组对照为 room (tidy, clean)、dishes (clean, wash)、table (clean, wipe)、floor (clean, sweep)、hands (wash, wipe)、away (wipe, sweep)。#desk 可独立收好物件和擦去污迹，观察四种组合并点读动作和状态。
2. 实景组只维护 static/english_clean/photos/ 和 content_sources/english-clean-photos.json。15 张实景，room 房间、desk 书桌、shelf 书架、laundry 洗衣、dishes 洗碗、hands 洗手、car 洗车、window 擦窗、table 擦桌、floor 扫地、leaves 落叶、toys 玩具、shoes 鞋、cloth 抹布或毛巾、broom 扫帚。逐张核对实景、原始页、作者、许可，允许复用站内已署名照片。
3. 句型组负责 grammar/clean_methods.py、grammar/test_clean_methods.py、content_sources/english-clean-methods.json、templates/english_clean/_methods.html、static/english_clean/methods.js 和 methods.css。prepare_methods(photos) 返回 methods。#methods 用实景听读工具和动作，练习说清怎么做，三组双句，wash、wipe、sweep 分别搭配水、布、扫帚，区分 with + 工具和 by + 动名词。保留键盘、深链接、反馈重试和无脚本阅读。
4. 练习组只维护 grammar/clean_quiz.py、grammar/test_clean_quiz.py、content_sources/english-clean-quiz.json 及 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz。15 填空、8 实景改错、7 听辨，五词各六题，覆盖 20 个词形、15 张实景、5 词卡和 6 对照的回看。

## 风险与验收

避免强行互斥。clean 作总称可与具体方法同时成立。tidy 和 clean 都可作形容词。图示只演示可见的摆放和污迹。教材原话按说话人和原文核对，wipe 为拓展。静态素材本地保存。结构校验先行，不改共用校验和数据结构。撤回新增文件、入口及文档可回退。用隔离库、课程源校验、桌面竖屏 1080×1920 与宽屏 1920×1080 及独立只读验收，覆盖四处入口、两项活动、原文定位、深链接、图片、点读失败回退、无脚本、主题、大字、错题回看和重练。新专题先留工作区。

## 实施和验收

- 新专题在工作区。五词速查放在目录和正文开头，tidy 和 clean 同时标出动词、形容词。配套五张词卡、六组对照、二十条搭配、三篇教材原文中的七句、两组进阶对照及三十道练习。十五张实拍含三张复用，逐张核对照片内容、作者、原始页与许可，JPEG 完整解码和去重通过。书桌图单独绘制，用物品位置和杯印分别呈现两种变化。
- 书桌的两步操作按实际先后顺序复述，两种顺序都能完成。误选后可直接用键盘还原，连续操作时焦点移到另一个动作。实景问答中，两个句尾都能成句，读者要根据提问选择更贴切的回答。单选练习把清洁总称与具体方法中容易混淆的同类词形分开。
- 隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，387 项中通过 384 项，因场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。四个脚本的 JavaScript 语法检查、图标解析、文件空白检查通过。升级记录快照与已提交历史共 312 条一致。
- 独立会话在本机通过局域网服务只读验收通过，覆盖英语分类、语法总览、语法初认识、英语口诀四个入口，桌面竖屏和宽屏、大字与三种阅读配色，两项活动的键盘操作、两种先后顺序、图片及署名、教材原句定位、全部十一个错题回看目标、返回焦点、重练和无脚本阅读。另用 Chromium 实测课末四个相关链接及原有十个动词专题共 246 道题。
- Chromium、WebKit、Firefox 通过 `scripts/test_english_clean_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs` 的整课流程及十五课速查、拓展、主题和目录检查。服务重载期间中断的 Firefox 检查已完整重跑。书桌检查等待渲染完成后核对污迹透明度，另在三种引擎正常动效下验证书本归位、污迹清除、还原各自独立。
- 点读、听辨及语音失败回退用模拟接口核对文本和响应，未试听设备音色。按约定未测手机和极窄屏。新专题未提交，未推送或部署。
