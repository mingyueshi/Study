# 词以类聚数据维护说明

`/words/tree/` 默认打开拼写家族，在侧栏可切换到词根词缀树。两部分由 Django 直接读取
和校验各自的课程文件，不需要生成文件或导入数据库。专题只读，场景词卡的掌握记录仍由
`/words/` 管理。

## 搜索和定位

在侧栏输入英文或中文释义，可搜索当前类型的所有例词，也可勾选「只搜当前枝干或家族」。
`q` 表示关键词，`within` 表示搜索范围。结果标注完整路径，同形词可分别进入各自词卡。
词卡和词墙共用同一份例词数据。浏览器按节点 ID 记住展开状态，深链接优先展开目标路径。
无 JavaScript 时仍可用原生 `details` 展开目录、浏览例词。

新建单词链接时，用 `root=spelling` 或 `root=morphology` 明确所属类型。
旧链接只指定单词时（如 `/words/tree/?word=cat`）会转到 `/words/?word=cat`。
旧分类链接带有单词时同样转到场景单词页，只保留 `word` 参数。未指定单词时回到拼写家族。

## 拼写家族

词族维护在[`content_sources/word-families.json`](../../content_sources/word-families.json)，
由 `words/families.py` 读取。每组记录共同的词尾和音标，例词自带简释和英式音标。
新增组时选至少三个例词，逐一核对末尾字母和共同读音。词尾用于生成枝干 ID，修改时需考虑现有深链接。

- 拼写家族首页 `/words/tree/?root=spelling`
- 词尾深链接 `/words/tree/?branch=spelling-at`
- 例词深链接 `/words/tree/?root=spelling&word=cat`

拼写家族默认显示「翻卡记单词」，每次练一个词尾。正面显示英文与高亮词尾，背面
显示音标和释义，可逐张翻转、听读、看词卡、切换前后家族或全部翻回。翻看数只在
当前练习中计数，同一张反复翻转不会累加。切换家族或全部翻回后重新计数，不写学习记录。
选择「听音拼词」可以听单词或看中文提示，再选词头拼出整词。点击「看词卡」可读释义并定位到树上。
浏览器用 `words_family_view_v1` 记住「翻卡记单词」或「词尾目录」的选择。前端从服务端已渲染的例词读取数据，不维护第二份词表。

## 词根词缀树

构词学习入口为 `/words/tree/?root=morphology`。内容源为
[`content_sources/word-morphology.json`](../../content_sources/word-morphology.json)，
由 `words/morphology.py` 读取与校验。
前缀、后缀和词根各 8 个家族，共 24 个家族、96 条家族例词，覆盖 94 个不同单词。
telephone、biography 分别出现在两个家族中，各自用不同稳定 ID 保留所关注的构词成分。

- 分类深链接 `/words/tree/?root=morphology&branch=morph-prefix`
- 家族深链接 `/words/tree/?branch=morph-suffix-ness`
- 例词深链接 `/words/tree/?root=morphology&entry=root-tele-telephone`
- 普通拼写查询 `/words/tree/?root=morphology&word=happiness`，同形词默认命中源文件顺序中的第一个家族。要固定某个家族请用 `entry`。

源文件记录资料出处、学习步骤和使用边界，分类下维护 `families`。每个家族的
`forms` 指定本家族可识别的实际拼写（例如 phon、phone）。例词的 `parts` 分别记录
`text`、`kind`、`meaning`。`kind` 可为前缀、后缀、词根、词基或其他构词组成部分，
对应 `prefix`、`suffix`、`root`、`base`、`component`。各段必须恰好拼回整个单词。
前后缀位置、本家族成分、双语例句的目标词、稳定 ID 与出处引用均经过校验。

`build` 展示构词式，`note` 解释具体词义、拼写变化与不能机械套用的条件，`example`
记录自编双语例句。-ion 与拼写结尾 -tion、同形前缀的不同意思、连接元音和希腊语
组合成分均单独说明，不把相同字母自动认作同一个语素。新增词时先核对词典与构词资料，
不只检查字母能否拼合。页面用完整词与例句点读，不把构词切分当作音节或发音切分。

## 修改后检查

运行 `.venv/bin/python manage.py test words.test_morphology words.test_tree`。
更新课程文件后重启本地服务以刷新缓存，核对默认入口、家族、例词深链接和范围搜索。
新增交互复用 `tree.js`、`tree.css` 与共用侧栏。
