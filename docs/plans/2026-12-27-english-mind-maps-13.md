# 英语单词思维导图第十三批

## 基线与目标

从 main 的 `cc32ab7` 继续。[上一批](2026-12-27-english-mind-maps-12.md)后有 36 张图和 274 个分支。沿用学习广场英语入口、自有分支 ID、点读与页面内进度，保留原图深链和两版打印。

- silent 从膝盖和小刀等实物入手，找一对词里相同的不发音辅音字母。提示限定辅音，避免与词尾的 e 混淆。
- group 对照动物单照与群像，练习一群大象、鹅、狼、海豚的常用英文搭配，注意 goose 与 geese。
- visit 看博物馆、水族馆、机场和天文台，联想场所内的展品、动物、设施和仪器。明确题目指向照片所举的例子。

## 分工、实施与风险

1. 三位素材协作者各在自己的临时目录收集上述一图的实拍、作者和来源证据。主控复核画面、许可与重复，按照片编写课程。每图 8 个分支，4 组双向联想。
2. 主控先在 `words/mind_maps.py` 增加结构校验，再整合内容、照片、交互、测试、入口和文档。沿用看图回忆、拼词、听音、找搭档、盖图连线、补句、拼写与口述。新增点出不发音辅音的练习。保持音标显示范围和已有记录。
3. 隔离 SQLite 回归，检查桌面竖屏、宽屏、大字、键盘、发音调用及打印。整合后由未参与开发的独立会话分别只读验收内容实拍与页面操作，失败项修复后复验。
4. 注意复数搭配、场所和局部辨认、长词裁切、同词可能有多个不发音字母。本批只改导图相关文件，不动库表或基础包。回退时只撤销本批素材与相关差异。仅限本地，暂无待定事项。

## 完成情况

- silent 让 knee 与 knife、lamb 与 thumb、castle 与 whistle、island 与 aisle 成对出现。课程逐词标注 `silent_letter`，校验目标是辅音字母、只出现一次、同行一致且不同行不同。选对搭档后可在目标词里点出这个字母。点到元音时会提示回到辅音上，选错会加入重练，点「听一对」可比较读音。与上一批一样，这一步可跳过。读音对照 Cambridge 的美式读法，例见 [knee](https://dictionary.cambridge.org/pronunciation/english/knee)、[whistle](https://dictionary.cambridge.org/pronunciation/english/whistle)、[aisle](https://dictionary.cambridge.org/pronunciation/english/aisle)。
- group 按动物单照与群像练习 a herd of elephants、a flock of geese、a pack of wolves、a pod of dolphins。每行展示一个常见搭配。以 [flock](https://dictionary.cambridge.org/dictionary/english/flock) 和 [pod](https://dictionary.cambridge.org/dictionary/english/pod) 为例，词卡还举了羊群和鲸群。左列标注复数 `plural`，右列例句必须包含完整搭配。正反两向都能点读从单只到一群的对照，特别留意 goose 变成 geese、wolf 变成 wolves。
- visit 从自然史博物馆到剑龙骨架，从水族馆到鲨鱼，从机场到跑道，从天文台到望远镜。用场景与局部区分听本词找图、听本词找搭档。较长词的美式读音见 [aquarium](https://dictionary.cambridge.org/pronunciation/english/aquarium)、[observatory](https://dictionary.cambridge.org/pronunciation/english/observatory)。
- [课程](../../content_sources/english-mind-maps.json)现有 39 张图和 298 个分支。276 道补句，236 道双向搭档，216 道拼写，192 道听音找图，84 对照片连线（其中 72 对可盖图），120 道听音配对。旧 36 张图的数据不变。已更新学习广场、目录、延伸阅读和课程维护说明。
- [补充清单](../../content_sources/english-mindmaps-photos.json)新增 24 张原站提供的 960 像素宽 JPEG，共 4,246,825 字节。全套 298 个分支的英文、实拍来源网址与文件 SHA-256 分别查重，均无重复。[水族馆隧道](https://commons.wikimedia.org/wiki/File:Georgia_Aquarium_-_Ocean_Voyager_Tunnel_Jan_2006.jpg)使用摄影师以三帧实拍拼成的全景。为避免原备选图文件备注与公开许可的表述差异，改用 Daniel Lu 拍摄的[伦敦自然史博物馆正面](https://commons.wikimedia.org/wiki/File:Natural_History_Museum_London_front_facade_2025_dllu.jpg)。不改原专题登记。

## 主控复核

- 隔离 SQLite 运行 `.venv/bin/python manage.py test words catalog --noinput` 共 358 项，357 项通过、1 项 PostgreSQL 行锁测试跳过。导图专项 26 项通过。两份 JS 语法检查、`manage.py check`、`make test-content-sources` 的 649 项断言、`git diff --check` 通过。游客和登录测试账号各带词卡进度，在隔离副本访问每个分支，596 次请求、894 条查询、0 条写入，学习进度、积分与徽章不变。
- Chrome 分组运行 [浏览器回归脚本](../../scripts/test_english_mind_maps_browser.cjs)，1920×1080、1080×1920 各 39 图，共 78 组通过。修订后重跑新图 6 组。三图另测 7 种窗口和字号组合、4 种窗口下的目录定位，以及 72 次搜索和 9 条关联链接。实际点选 lamb 的 a 和 b，分别出现元音提示与正确反馈。静音核对 15 次听音练习和 16 次连读的 en-US 合成起止事件。
- 从连线模式调用打印，导出完整与填空两份各三页横向 A4 PDF，核查照片、英文与例句显隐、署名及许可链接。打印稿仅留本机输出目录。预览端口 18569 的学习广场、三图、24 张实拍、音标、样式和脚本已逐项核对。
- 基于 `cc32ab7` 的工作区，最终课程、照片清单、脚本、样式及模板的 SHA-256 前缀依次为 `128470126e0a`、`856dcaa58058`、`bbd4fe2497d2`、`ab6c16a8c993`、`4e4e7996262a`。

## 独立验收

两位未参与实施的验收者只读检查课程素材与实际页面。完成修正后复验，未留待修复项。

| 检查项 | 结论 | 证据 |
|---|---|---|
| 课程与实拍 | 修复后通过 | 亲核 27 个词的词义、音标，24 张照片、出处、作者、许可和哈希，24 道补句及 12 对双向搭档。把刀柄上的三枚圆钉改为实拍中的四枚。lamb 和 thumb 两向都明确找相同的不发音辅音。pod 题目限定本图搭配，换掉有歧义的干扰项。 |
| 路径与互动 | 通过 | 从英语广场进入导图，逐一检查 24 张词卡、分支音标、深链、键盘切换和延伸阅读。完成 24 道英文配对、24 道听音配对、12 对盖图连线和 24 道补句。检查元音及辅音误选、配对连读文本、错题重练、切换保留和语音失败提示。 |
| 版式与回归 | 通过 | 1600×950 及 1366×768、1080×1920 大字无横向溢出或裁切。vowel、rhyme、double 各完成 8 题及一次重练。三图两种打印各为一页横向 A4。 |
| 最终博物馆照片 | 复验通过 | 来源、作者及许可和原站下载文件一致。已重查导图、词卡、连线和两版打印。独立转图工具提示字体边界警告，目检未见文字或照片截断。 |
| 未实测 | 保留说明 | 未人工试听设备声音，未用实体打印机，未测手机与生产环境。 |
