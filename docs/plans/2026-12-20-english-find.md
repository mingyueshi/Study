# 正在找、找到了、查清了和搜过哪里

## 基线、目标与边界

main 已提交五感专题 fd39ec2 和升级记录 2813892，工作区干净。四下 4b-u6-d2 有 looking for my blue dress，4b-u5-d3 有 find the teacher，四上 4a-u6-d2 有 Let's find out tomorrow. 新增 /english-find/。用三张实景让读者自己从寻找走到发现，再看资料查明信息。区分目标与搜索范围、过程与结果，避免把 find 的所有句子都解释成已经找到。用法可拓展到课本以外，保留独立的教材原话。只读，保留已有 ID、链接、点读和回看，不改数据表或学习记录。

## 分工与接口

1. 主控负责 grammar/finding.py、主课 content_sources/english-find.json、主模板、找动物互动、课文、入口、共用调整和整页测试。先校验再录入。四词 ID 依次为 look-for、find、find-out、search。识别 find out 等词形时先匹配长短语。六组对照的 ID 与词族依次是 result (look-for, find)、answer (find, find-out)、place (search, search)、effort (look-for, search)、question (find, find-out)、chance (find, look-for)。
2. 实景分工仅写 static/english_find/photos/*.jpg 和 content_sources/english-find-photos.json。12 张照片 ID 为 cat、bird、frog、bag、keys、drawer、glasses、field、ball、blue-dress、timetable、library。前三张适于找动物，原图不裁切，定位以图像百分比提供给主控。保留清单格式及许可。
3. 搜索句型分工仅写 grammar/find_search.py、grammar/test_find_search.py、content_sources/english-find-search.json、templates/english_find/_search.html、static/english_find/search.css、search.js。prepare_search(photos) 返回上下文 search、锚点 #search。用 bag/keys、drawer/glasses、field/ball 三组练习 search + 范围、search for + 目标、search + 范围 + for + 目标。
4. 练习分工仅写 grammar/find_quiz.py、grammar/test_find_quiz.py、content_sources/english-find-quiz.json。prepare_quiz(photos) 使用 verb_quiz，12 填空、6 改错、6 听辨，四词各 6 题，回看四卡及六组对照。注意 search for 与 look for 可以都成立，不让学习者猜出题意图。
5. 上述三项并行，主控集成。接入学习广场、语法总览、语法初认识、英语口诀。支持键盘操作和关闭脚本阅读，目标真实坐标和图注逐一核对。旧专题不改变用户可见操作。

## 验收和回退

隔离 SQLite 下回归；在 1080×1920 桌面竖屏和 1920×1080 宽屏实访入口、实景、句型、课文、错题回看、无脚本和共用组件的既有专题。安排独立会话只读验收。风险在短语前缀、点击定位和教材册次。撤回本次文件及共享适配即可回退，无需处理数据库。

## 交付和验收

- 新课留在本地工作区。开头是四词速查，配有 12 张注明来源与许可的实景照片。找到动物后再读自编观察记录，分清找到实物和查明信息。书包、抽屉和球场共九句可以拼读。另有六组对照、16 条搭配、三处教材原话、两组进阶用法和 24 道练习。长短语优先匹配，选项避免让两种都说得通的表达互斥。
- 隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，327 项中 324 项通过，场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。升级记录脚本校验 307 条与当前提交同步。
- 本机 8012 服务上，Chromium、WebKit、Firefox 均通过 `scripts/test_english_find_browser.cjs` 及 `scripts/test_english_overviews_browser.cjs`。用桌面宽屏和竖屏核对实景点击、键盘九宫格、提示及重置、三组拼句、24 题与错题重练、无脚本阅读，以及十份速查表与拓展、三种主题和目录。Chromium 实访学习广场英语分类、语法总览、语法初认识与英语口诀入口，完成说、拿、借还、穿戴和五感专题共 126 道旧题与回看重练。
- 独立会话在 1080×1920 和 1920×1080 只读验收。入口、深链接、三种阅读主题与大字、十二张图片、选错和纠正、键盘、查记录、拼句、24 题回看与重做、无脚本和既有专题通过。调整宽屏答前提示后在 8012 复验了提示显示、找到后隐藏、重置恢复，以及照常使用九宫格、放大和提示。竖屏不额外占用阅读高度。三处课文逐一实访，册次、单元与原句一致。
- 使用模拟朗读接口核对发送的英文和失败回退，未实听设备语音。按约定未测手机或极窄屏。未推送或部署。
