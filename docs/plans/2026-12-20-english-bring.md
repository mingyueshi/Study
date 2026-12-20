# bring、take、carry、fetch 都是「拿」吗？

## 基线与范围

本地 main 已提交说话动词专题 3ea258b 和升级记录 9bc0fca，开始新专题前工作区干净。站内英语口诀已有 bring-take 卡，四上第三单元 4a-u3-d3《三亚的「雪天」》用 takes 描述刘飞把雪带到儿童之家。新建 /english-bring/，在同一条送书路线上换说话人，比较方向、搬运方式和去取再回来。对照 Cambridge Grammar 的 bring、take、fetch 和词典 carry 释义，避免用一个地点生硬限定一个词。保留原专题网址、布局、互动、学习记录和朗读设置。新专题只读，页面内反馈不写数据库，不增加依赖。

## 分工与步骤

1. 主控负责 grammar/bring.py、grammar/test_bring.py、content_sources/english-bring.json、templates/english_bring/ 主课、static/english_bring/ 主课、共用词卡与练习组件、站内入口、图标、浏览器检查与文档。先补校验再录入。复用说话动词已有的词卡、对照、听读和错题交互，不改变原专题用法。比对两页的深链接与交互。
2. 照片分工仅写 static/english_bring/photos/ 和 content_sources/english-bring-photos.json。按稳定 ID 保留本地实拍、作者、观察说明、来源和许可。主课传入 photos[id] 的 src、id、alt 和 caption。
3. 路线分工仅写 grammar/bring_route.py、grammar/test_bring_route.py、content_sources/english-bring-route.json、templates/english_bring/_route.html、static/english_bring/route.js 和 route.css。用分步操作对照拿着走与去取回来。先校验，再写内容。
4. 练习分工仅写 grammar/bring_quiz.py、grammar/test_bring_quiz.py 和 content_sources/english-bring-quiz.json。先校验再维护填空、实景改错和听辨，每题两条独立提示，输出与说话动词练习相同的上下文。各模块使用 data-sp-say、data-sp-unit、data-sp-audio 及冒泡事件 sp:stop、sp:speecherror。
5. 入口包括学习广场英语分类、英语语法总览、语法初认识、英语口诀。验收覆盖图片与情境、移动方向、说话人与约定地点、词形、教材和补写区分、九种操作组合、错题往返、朗读异常和无脚本。用隔离 SQLite、前端测试、浏览器和独立只读复验。回退时一并撤销新专题文件、登记、共用组件改动与文档段落。无待定问题。

## 实施与验收

- 已完成四个入口、十二张有署名及许可的实拍照片、两条送物路线和四个说话位置、四张词卡、三组各三步的取物活动、六组对照、十六条搭配、课文续写及二十四道题。共用的课程与练习校验在 `grammar/verb_topic.py`、`grammar/verb_quiz.py`，两页继承 `templates/grammar/_verb_topic.html`，据各自的数据加载活动和练习。
- 独立只读会话在隔离 SQLite 下验证 27 项专项测试，Chromium、WebKit、Firefox 分别跑完两页的 24 道题、错题往返重练、图片、三种主题、无脚本和语音失败。发现直接打开子任务时默认显示捡球。已修复子任务定位，独立复验三种引擎的 320 和 1366 像素宽度，直接打开、切换和后退都恢复对应任务。
- 主控在本机访问局域网开发服务，核对学习广场、语法总览、语法初认识、英语口诀和四上课文。两页按[回归检查](../local-development.md#回归检查)执行三种浏览器脚本，核对点读文本与失败事件。未测试另一台设备访问和实际扬声器发声。
- 隔离 SQLite 运行 `.venv/bin/python manage.py test grammar words catalog.tests learning.tests phrases --noinput`，270 项通过，1 项因场景词库为空、2 项因需要 PostgreSQL 并发环境而跳过。最终复跑新旧专题和导航的 27 项专项测试全过。`make test-frontend` 504 项、`make test-content-sources` 649 项断言、脚本语法与 `git diff --check` 均通过。

## 补充 · 首屏单词概览

按用户补充要求，在标题下、送书互动之前加 `#overview`，只调整本专题。主控先补四张词卡的美式音标、释义、用法和搭配引用校验，再录入并渲染。词性按本课动词义标注，过去式和示例搭配沿用词形表与常用说法，复用点读。保留目录、练习和深链接。检查桌面、窄屏大字、三种主题、无脚本和语音异常，由独立会话复验。回退时仅撤回本节及对应的校验、数据、模板样式和测试。

- 已在目录首项和第一组活动之前加入四词速查。四个美式音标的剑桥词典出处列在课末。桌面展示六列，较窄的阅读区按每词两栏或三栏排列。
- 隔离 SQLite 下运行 `manage.py test grammar.test_bring grammar.test_bring_quiz grammar.test_bring_route grammar.test_navigation --noinput`，17 项通过。局域网开发服务上的 Chromium、WebKit、Firefox 回归均通过，覆盖 12 处点读、语音错误恢复、320 至 1440 像素、三种主题、无脚本、课文与练习。独立会话另外验证了目录返回、文字显示、点读参数和后续互动。点读用模拟接口检查英文文本与语种，未实测手机或扬声器。
