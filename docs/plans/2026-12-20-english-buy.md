# 同一笔买卖，五种说法

## 基线与目标

main 已提交赶车专题 3c8ce9d 和升级记录 d0e3a1a，工作区干净。英语小商店已教点单和量词。四下 farmer、fair 词卡的拓展对话提到买草莓和校园摆摊，日常用语购物场景里拿十元买六元的笔记本。新增 /english-buy/「buy、sell、pay、cost、spend，同一笔买卖怎么说？」。让学习者从商品和钱各走向谁来选动词，能分清给出去的钱、找回的钱、商品价格、实际支出和花费的时间。开篇保留美式音标、词性、释义、用法、点读与过去式。教材相关、站内自编和进阶拓展分开，不设年级限制。

## 分工和约定

1. 主控负责 grammar/buying.py、grammar/test_buying.py、content_sources/english-buy.json、templates/english_buy/index.html、_trade.html、_reading.html、static/english_buy/trade.js、buy.css、图标、四个入口、整页和浏览器脚本。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。词序 buy sell pay cost spend。cost 在价格义下原形和过去式同形，costing 用正在持续的开销。六组对照 trade (buy,sell)、for (buy,pay)、price (pay,cost)、money (pay,spend)、subject (cost,spend)、time (spend,spend)。#trade 校园小摊换买卖双方、物品和数量，商品和钱双向传递，五句点读同步变化。#reading 链接站内原例。保留共用模板、路由、学习记录和权限。
2. 实景组只负责 static/english_buy/photos/ 和 content_sources/english-buy-photos.json。15 张真实照片 ID 为 notebook 纸质笔记本、pencil 铅笔、apple 苹果、market 市场或摊位、pay 付款或钱币、wallet 钱包、strawberries 草莓、bread 面包、books 书、shoes 鞋、bike 自行车、cake 蛋糕、bag 书包、clock 时钟、piano 钢琴。保留说明、署名、来源和许可。照片不标实际商品价格。
3. 小票组负责 grammar/buy_receipt.py、grammar/test_buy_receipt.py、content_sources/english-buy-receipt.json、templates/english_buy/_receipt.html、static/english_buy/receipt.js 和 receipt.css。prepare_receipt(photos) 返回 receipt。#receipt 读一张自编购物小票。十元买六元笔记本，找四元，另选了十分钟。第二张换成买苹果，换数字。每张四问，分辨标价、交给店员多少钱、实际支付或花费、找零或时间。可重试，逐项提示和点读，有键盘和无脚本版本。
4. 练习组负责 grammar/buy_quiz.py、grammar/test_buy_quiz.py、content_sources/english-buy-quiz.json，另同步 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 改错、7 听辨，覆盖全部词形、15 图、11 个回看位置，每词六题。浏览器脚本 scripts/test_english_buy_browser.cjs。

## 验收和回退

先校验结构再填内容。检查换手和数量变化后中英文与流向、单复数、价格一致。避免 paid 和 handed 的金额混淆，不能引导误用 costed。验证两项互动、错题回看和订正、朗读失败、来源、教材定位与四个入口，运行隔离数据库测试、课程文件源校验和桌面竖屏与宽屏检查，交独立会话只读验收。只在工作区新增本课，不提交。回退本课文件及文档、导航和测试增量即可。

## 实施与验收结果

- 新课可从学习广场英语分类、语法总览、「语法初认识」和英语口诀打开。三件商品按不同单价、数量和角色编成 18 笔交易。两张小票都交 10 元，笔记本花 6 元，两个苹果花 4 元。15 张本地实拍均保留原图页、说明、作者与许可，9 张首次用于站内英语专题。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，440 项中 437 项通过。场景词库为空跳过 1 项，需 PostgreSQL 行锁跳过 2 项。新课和导航的 20 项复验通过，`make test-content-sources` 的 649 项断言通过。
- Chromium、Firefox、WebKit 运行 `scripts/test_english_overviews_browser.cjs`，19 个专题的速查、三种主题和点读通过。`scripts/test_english_buy_browser.cjs` 通过，覆盖交易、听句、两张小票、词卡与购物对话定位、30 题与错题重练、无脚本阅读。Chromium 另实点四个入口，回归其余 14 个动词专题的 366 道题、图片放大、点读和错题操作。
- 独立会话在 Chromium 以 1080×1920 和 1920×1080 复核 18 笔交易的 90 句英文和双向箭头、3 个听句任务、8 句小票题和 16 个干扰项、图片和署名、键盘与焦点、答错回看和重练。针对深色金额偏暗，去掉重复变色并调整基础色，三种主题下对比度复验最低 5.02。听句先听后看、失败回退、词卡「亲子对话」展开引导和草莓摊场景均已复核。朗读通过模拟回调检查内容和错误处理，未试听设备音频。独立验收未逐一访问外站。
