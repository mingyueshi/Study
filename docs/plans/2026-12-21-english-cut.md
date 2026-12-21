# 切片、切块、切丁都能说 cut 吗？

## 目标和基线

main 本地从 ebf355b 开始，上一课 english-melt 功能 c903081 与 321 条升级记录快照已分别提交。新课 /english-cut/ 演示同一种食材的不同处理方式。cut 范围广，slice 突出片，chop 可以粗切或切碎，dice 强调切成小方丁，peel 是去皮。不能把都说得通的表达互判为错。教材原搭配与自编拓展分开，覆盖动词和名词、过去式和拼写。页面使用虚拟操作，不要求实际动刀。

## 接口和分工

1. 主控负责 grammar/cutting.py、test_cutting.py、content_sources/english-cut.json、templates/english_cut/ 的 index、_board、_scene 和 _reading，static/english_cut/ 的 cut.css 和 board.js、图标、四个入口和浏览器回归。沿用 VerbTopic，导出 TOPIC, DATA_PATH, FORMS, FAMILY, VERB, PAIRS。词序 cut slice chop dice peel。对照 halves (cut,slice)、shape (slice,dice)、size (chop,dice)、skin (peel,cut)、thin (slice,chop)、prep (peel,dice)。#board 自由比较、三组听指令备菜、先猜再核对形状。#reading 已核对四上二单元 cut with scissors、pick apples，四下一单元 bake bread。
2. 照片组只写 static/english_cut/photos/ 和 content_sources/english-cut-photos.json，十五张本地实拍。ID 为 half 切成两半的水果、cucumber 黄瓜片、bread 切片面包、carrot 切块或切段的胡萝卜、cubes 切丁的食材、banana 剥皮香蕉、peel 削皮的蔬果、herbs 切碎的香草或葱、onion 洋葱、apple 苹果、lemon 柠檬片、cake 蛋糕、pizza 比萨、salad 沙拉、scissors 剪刀剪纸。核对图注、作者和许可，画面细节及时同步。
3. 数量表达组只写 grammar/cut_portions.py、test_cut_portions.py、content_sources/english-cut-portions.json、templates/english_cut/_portions.html 和 static/english_cut/portions.js、portions.css。prepare_portions(photos) 返回 portions。#portions 借四种实景（bread、cake、pizza、half）区分动作和份量，练习 in half、into ... pieces、a slice of、two slices of 等。四组各三句有明确答案，有线索和纠错。支持点读、键盘、重来、进度保留、深链接和无脚本阅读。
4. 练习组只写 grammar/cut_quiz.py、test_cut_quiz.py、content_sources/english-cut-quiz.json 和 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz。15 道填空、8 道实景改错、7 道听辨，每动词六题，共 19 个不同拼写（cut 原形和过去式相同）、15 张图、11 个回看目标。不同切法常有重叠，干扰项不能把也可以用的 cut 判错，按提示限定结果或搭配。

## 验收和回退

先补数据校验，再写内容，不改公共组件、学习记录和数据库。检查四处入口、教材定位、实景来源、切法与成品一致、纠错、重学和无脚本阅读。隔离测试和课程文件源校验，优先竖屏和宽屏，独立会话只读核对最终结果，记录证据、未验证项和修复后复验。回退限本课与对应入口、文档、测试。新课留工作区供预览。

## 实施与验收记录

2026-12-21，新课保留在本地工作区。主课、实景、份量和题库按上述接口接入。开篇速查展示美式音标、词性、本课意思、用法、搭配和过去式。四种切法可切换外皮，另可单独演示去皮。点读指令和过去式回述，还可比较五种成品及三份食谱。新收录 13 张照片，复用站内苹果和蛋糕两张照片，逐张核对画面、来源、作者和许可。词义及拓展在主课中附剑桥词典链接。

- 修复初验发现的两处可见性问题。听指令时隐藏猜结果模式的英文并清空该处文本，避免提前显示答案和重复显示。竖屏模式下按组排列菜单，禁用脚本时隐藏不可用的任务按钮。浏览器回归新增听题前隐藏、答对后只显示一处英文指令、无脚本时隐藏操作控件的检查。
- 隔离 SQLite 下运行 `.venv/bin/python manage.py test grammar catalog.tests learning.tests words phrases --noinput`。511 项中 508 项通过，场景词库为空跳过 1 项，需 PostgreSQL 并发环境跳过 2 项。`make test-content-sources` 649 项断言通过。JS 语法、SVG 解析、图片解码与去重、差异格式和升级记录 321 条校验通过。
- `scripts/test_english_cut_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs` 在 Chromium、Firefox、WebKit 通过。速查表覆盖 24 个专题、109 行及三种主题。WebKit 首轮在旧买卖专题的目录跳转超时，单独重跑 24 个专题全部通过。用共用 `verb_quiz_browser.cjs` 在 Chromium 回归其余 19 个专题共 516 道练习。
- 独立会话使用全新浏览器上下文复验，1080×1920、1920×1080 均通过。覆盖 5 个动作、皮与形状组合、5 道预测、3 组 7 步听指令、4 组 12 句份量表达、30 题逐题试错订正与错题重练、11 个回看目标、4 入口和 4 个相关学习、3 张词卡原文原译、15 张图片、深链接和无脚本阅读。两处可见性问题复验通过，无横向溢出或页面报错。点读用模拟语音核对 109 处内容及失败回退，未实听设备。独立验收未逐一访问外链。按约定未测移动端和极窄屏幕。
