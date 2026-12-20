# say、tell、speak、talk 都是「说」

## 范围与依据

本地 main 85ac799，已提交前四个专题和升级记录，新增前工作区干净。站内英语口诀有 say-tell 一张卡，四下第二单元《心情歌谣》含 say 和 talk，尚无集中辨析这四个词的专题。新建 /english-speaking/，借校运会的四个场景听懂句子，试着传话、换人称、回到课文，再做辨析。保留现有课程、口诀、深链接、阅读设置与学习记录。只读页面，不增加账号、学习记录、录音、奖励、依赖和数据库写入。

## 先后与分工

1. 主控核对词典和教材。负责 grammar/speaking.py、grammar/test_speaking.py、content_sources/english-speaking.json、templates/english_speaking/index.html 和课程模板、static/english_speaking/speaking.js 及 speaking.css、站内入口、图标、文档与整合测试。主课提供实景观察、词卡、搭配、易混对照、课文、朗读和照片查看。先补各模块结构校验，再录入内容。
2. 照片由素材分工独占 static/english_speaking/photos/、content_sources/english-speaking-photos.json。保留本地 JPG、说明、作者、来源与许可。按 ID 引用，photos[ID] 含 id、src、alt、caption。
3. 传话互动由独立分工维护 grammar/speaking_relay.py、grammar/test_speaking_relay.py、content_sources/english-speaking-relay.json、templates/english_speaking/_relay.html 与 static/english_speaking/relay.js、relay.css。在同一指令下比较原话和转达，键盘与触摸都可操作。
4. 练习由独立分工负责对应 speaking_quiz、english-speaking-quiz.json、_quiz.html 及 quiz.js、quiz.css。按错项反馈，有回看和错题轮。共用 data-sp-say 点读，所在最近的 data-sp-unit 或 .sp-section 内有 data-sp-audio，事件 sp:stop 与 sp:speecherror。
5. 入口在学习广场英语分类、语法总览、语法初认识和英语口诀易混组。验收重点是 speak 与 talk 的重叠用法、say 与 tell 的句型、实景裁切、课文匹配、回看和错题轮、朗读异常、无脚本和窄屏主题。隔离 SQLite、前端检查和真浏览器操作后请独立会话只读复验。回退仅撤销本次 speaking 文件和相关登记、文档段落。无待定事项。

## 实施与复验

- 已接入四个站内入口，主课包含校运会四个场景、四张词卡、六组对照、十六个搭配、课文接读和十二张有署名及许可的本地照片。传话有三种情境、三种听话人，练习含十二道填空、六道实景改错、六道听辨。
- 隔离 SQLite 下运行 `.venv/bin/python manage.py test grammar words catalog.tests learning.tests phrases --noinput`，259 项通过，场景词库为空跳过 1 项，需 PostgreSQL 并发环境跳过 2 项。`make test-frontend` 504 项和 `make test-content-sources` 649 项断言通过。`manage.py check` 和 `git diff --check` 通过。
- 在本机访问局域网开发服务，逐个打开入口，确认口诀卡定位和四下《心情歌谣》四句匹配。按[回归检查](../local-development.md#回归检查)运行 `test_english_speaking_browser.cjs`，Chromium、WebKit、Firefox 全部通过。检查点含 320 至 1440 像素、三种主题、无脚本、九组指令、二十四题和三题错题轮、回看焦点及朗读失败时的原文。验证朗读文本与回调，未实测设备出声和异机访问。
- 独立只读验收在隔离服务通过 16 项相关 Django 测试和三种浏览器整页检查。复查后，聊天图片改为保留人脸的裁切，足球场例句改用 the game，重试恢复编号并移除完成提示。独立复验覆盖这几处、实景改错和回看返回。无待修复项。
