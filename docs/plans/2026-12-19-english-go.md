# go 出门指南专题

## 核查与范围

mingyueshi/Study 的 main 基线 bb6e280。工作区另有场景单词的对应词、时间分块、高中以上学段和居家、校园补词等未提交改动，保留。场景单词有 go to school、go to bed 两张词卡，只给搭配；语法速查的零冠词只讲球类、三餐、节日；go swimming、go for a walk、go by bus 全站没有讲过。

新增只读专题 `/english-go/`，讲清 go、go to、go to the 这一系列：先看三句话，再换人演示 go to school 和 go to the school 的区别，路线图分六条路（直接跟、to 加正事地点、to the 加那个地方、动词 ing、for 和 on、by 和 on foot），末尾两句提醒。只讲解和点读，不做题、不做亲子共学、不写任何记录。入口是学习广场的英语分类卡、语法总览卡、冠词章页和场景单词的两张词卡。不改基础包、日常库、权限和奖励。

## 分工与次序

1. 先写计划文档，再用浏览器确认参考资料链接。
2. 内容与后端：`content_sources/english-go.json`、`grammar/go.py`，结构校验先于源文件。
3. 页面：`templates/english_go/index.html`、`static/english_go/go.css`、`static/english_go/go.js`。演示切换和页签切换带深链接，点读沿用 tts.js 的 `[data-say]`。
4. 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`、`grammar/test_navigation.py`。
5. 场景单词回链：`words/directory.py`、`words/views.py`、`static/words/words.js`、`static/words/words.css`，并升模板里的版本号。
6. 测试与文档：`grammar/test_go.py`、`words/tests.py`、`scripts/test_frontend.cjs`，README、课程文件源、阅读侧栏和数据与服务约定。

例句与规则为自编，读音和释义可能有误，需人工复核；参考资料需联网。回退时移除新文件和登记行，无数据需要回滚。

## 进度

已实施（2026-12-19），仅自验。

- 内容与后端：`content_sources/english-go.json`、`grammar/go.py`。校验先于内容：例句拆 before、word、after，目标词只出现一次、以 go、goes、went 或 by 开头、整句为 ASCII；对照表两列固定为 go to + 地方和 go to the + 地方；六条路的 ID 和顺序写死；链接路由必须能反向解析。
- 页面：`templates/english_go/`、`static/english_go/go.css`、`go.js`。演示切换和页签带 `?demo=`、`?route=` 深链接，页签支持左右方向键和 Home、End；无脚本时两种说法和六条路全部展开，切换按钮不出现。
- 登记：`config/urls.py`、`catalog/entry_registry.py`、`content_sources/grammar/topic-links.json`（总览卡和冠词章交接）、`grammar/test_navigation.py`。
- 场景单词回链：`words/directory.py` 的 `TOPIC_LINKS` 给 go to school、go to bed 两张词卡挂链接，落到专题的 purpose 页签；`static/words/words.js`、`words.css`，模板版本升到 css v10、js v11。
- 测试与文档：`grammar/test_go.py`、`words/tests.py`、`scripts/test_frontend.cjs`；README、课程文件源、阅读侧栏、数据与服务约定。

与计划不同之处：

- 参考资料改用牛津高阶词典的四个词条（go 动词、school 名词、home 副词、foot 名词）。Cambridge 被机器人验证拦下，British Council 猜的地址是「页面不存在」，两者都没能打开核对；牛津四个页面在内置浏览器里逐个打开，原文对得上 go home、go to school/church、go for a walk、go swimming、by bus、used without the or a、on foot。
- 点读没有走 tts.js 的 `[data-say]`，而是和英语口诀页一样在 `go.js` 里处理（`data-go-say`），只加载 speech.js。原因是 tts.js 的委托在朗读失败时没有任何提示，本页以点读为主，需要失败提示和朗读高亮。
- 对照表多了一列「地方」，把两列短语的写法校验得更严。
- 900 像素以下隐藏右侧悬浮的翻页按钮。实测 621～760 宽时它会压住「返回英语语法」和「展开本页目录」；英语口诀页只在 620 以下隐藏，同样的重叠可能还在，本次未动。

## 验证

仅自验（2026-12-19），待独立验收。

- `.venv/bin/python manage.py test grammar words catalog.tests learning.tests phrases --noinput`：201 项通过，3 项 PostgreSQL 跳过。内容校验拦下并按预期报错的情况：六条路顺序颠倒或缺一条、演示和对照表加错 the、目标词重复或高亮的不是 go 的说法、链接路由不存在或参数冲突、常用说法带 the、来源不是 https、例句混入中文。
- `node --test scripts/test_frontend.cjs`：77 项通过，新增词卡专题链接一项。
- 无头 Chromium 在 1440×900、1074×768、390×844 逐项通过：初始停在「我去上学」和第一条路；切换后句子、朗读文本、原因和地址一起变；六个页签逐个可开，左右方向键循环，Home、End 可用；当时可见的 17 个句子和说法各自朗读自己的文本，朗读期间高亮、结束后取消；朗读失败给出提示，取消或被打断不提示；`?demo=visit&route=ing` 等深链接刷新后停在原处，不认识的值回到第一项；无脚本时两种说法和六条路全部展开；学习广场英语分类、语法总览、冠词章页各有一处入口；无横向溢出、无页面错误。
- 600～875 宽逐档检查，悬浮按钮不再遮挡页面元素；900 以上无遮挡；320 宽无溢出。
- 场景单词：577 张词卡里只有 go to school、go to bed 带链接，1440 和 390 宽点击后落到 `/english-go/?route=purpose` 并选中对应页签。
- `scripts/test_english_family_browser.cjs`（chromium）1080×1920、1440×2560、390×844 通过。`git diff --check` 无问题。
- 未验证：本机未装 WebKit，Safari 内核未测；语音用测试桩捕获文本，未实听；未做独立验收；未提交、推送或部署。
- 待人工复核：例句和规则为自编。go to hospital 标了英式说法并注明美式多说 go to the hospital；go to town、go to the cinema 在美式语境下另有更常见的说法，页面上按教材常见搭配保留。

## 第二轮 · 看实景，换目的，自己说出行计划

基线为 main 482ec30。已核对入口、内容源、模板、脚本和原测试。首版有三句观察、两种演示、六个页签和两条提醒，整页没有场景图。换人、换目的同时发生，容易把 the 误记成看主语；「办正事」会让人把省冠词的用法推广到公园、图书馆等普通地点。页面初始化时还会丢失定位锚点。本轮延续上一专题的实景教学与即时练习，保留上一轮介词专题的所有工作区差异。

1. 主控先补结构校验，再改 english-go.json、grammar/go.py、原页面、样式与脚本、课程测试、浏览器回归和说明。用照片并排观察、同一人去同一所学校的两种目的、六组搭配辨析及课内原文迁移，保留原路由、目录锚点、demo 与 route 参数、各入口和点读。先核对词典资料。
2. 素材独立维护 static/english_go/photos/ 下的实拍照片与 content_sources/english-go-photos.json，按词条存 file、alt、caption、author、url、license、license_url，页面使用统一解析的 src。核对画面、来源和署名。
3. 造句独立维护 grammar/go_builder.py、grammar/test_go_builder.py、content_sources/english-go-builder.json、templates/english_go/_builder.html、static/english_go/builder.js 与 builder.css。校验先行，按人称、时间、去处与出行方式拼句并能点读。
4. 自测独立维护同名的 go_practice 模块、测试、english-go-practice.json、_practice.html 及 practice.js、practice.css。校验先行，覆盖六条路，错题有解释和回看入口。练习状态只在当前页面，不写库、账号或浏览器存储。
5. 整合后用隔离 SQLite、Django 测试、前端回归、桌面和手机浏览器验证。验收含无脚本、读音失败、键盘、深链接和窄屏无横向溢出。另请独立会话只读复验。风险是图文错配、题意多解及组件切换丢失状态，逐图查看并检查所有分支。回退只撤销本轮 go 文件和文档相应段落，不改公共服务、历史记录或权限。无待定数据变更。

### 第二轮交付与复验（2026-12-20）

已在本地工作区完成。课程把上学与约在学校集合放到同一位说话者、同一时间下比较，补了图书馆反例、hospital 英美差异、地点与活动、交通方式和 going to 的成对点读。词法参考英国文化教育协会的冠词说明和剑桥英语语法的 Go、By、Going to，链接在主课来源中。通过四上第六单元《A big step》的两句原话回到教材。10 张本地实景来自 Wikimedia Commons，清单逐项保留观察提示、作者、原图页和许可。课堂照片与校门照片分别示意日常场景，不表示拍摄自同一学校。

- 首屏可遮住英文逐图说话，全部揭开后可以直接再遮。切换演示或六组搭配保留锚点和其他参数。拼句含 6 个人称、3 种时间、4 个地点和 4 项活动，地点可选 3 种出行方式或省略，合计 360 种英文句子。18 道情境题包括看图、听句、改错各 6 道，支持回看规则、逐项提示、订正与错题重练。无脚本时保留讲解、4 个拼句示范与 18 道自查题。
- 隔离 SQLite 执行 `.venv/bin/python manage.py test grammar words catalog.tests learning.tests phrases --noinput` 共 235 项，232 项通过，2 项因依赖 PostgreSQL 行锁跳过，1 项因隔离测试库中的场景词库为空跳过。专题 11 项全过。`make test-frontend` 504 项通过。`node --check` 与 `git diff --check` 通过。
- `node scripts/test_english_go_browser.cjs http://127.0.0.1:8029 <引擎>` 在 Chromium、WebKit、Firefox 上均通过。覆盖键盘与刷新、各路点读、照片解码、拼句、18 道题、错题回看与重练、语音不可用时的原文、无脚本，以及 320 至 1440 像素下的三种阅读主题。造句模块另在三内核逐句核对 360 种组合。
- 独立会话按计划只读验收。发现单题重新练习时首答数可能超过完成数，已统一为只统计完成题的首答，并加入自动回归。独立复验三内核通过，包含 15 档深色大字号、逐图核对、错题往返和订正统计。最后微调了三张照片全部揭开时的按钮复位，主控重新跑三内核全页通过。
- 主控按原有绑定和配置刷新本机开发服务，只读核对学习广场、语法总览、冠词章、两个词卡回链、教材原句与介词专题交通场景。日常库未做迁移或写入。尚未实听系统发音和使用实体手机，独立验收未再次联网核验每张图的许可。本轮未提交、推送或部署。
