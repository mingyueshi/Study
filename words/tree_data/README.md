# 词以类聚数据维护说明

`/words/tree/` 默认打开拼写家族。侧栏还可选择词根词缀树、单词家谱、拼读辨析、构词实验室、复合词工坊和专项练习。
Django 直接读取并校验二十六份课程文件，课程数据无需生成或入库。登录后提交专项练习会保存[复习记录](#今日复习与薄弱点)，场景词卡的掌握记录仍由 `/words/` 管理。

## 搜索和定位

前四种学习方式可在侧栏输入英文或中文释义，搜索当前类型的所有例词，也可限定到当前枝干、家族、家谱或辨析组。
`q` 表示关键词，`within` 表示搜索范围。结果标注完整路径，同形词可分别进入各自词卡。
词卡和词墙共用同一份例词数据。浏览器按节点 ID 记住展开状态，深链接优先展开目标路径。
无 JavaScript 时仍可用原生 `details` 展开目录、浏览例词。

新建单词链接时，用 `root=spelling`、`root=morphology`、`root=family` 或 `root=contrast` 明确所属类型。
旧链接只指定单词时（如 `/words/tree/?word=cat`）会转到 `/words/?word=cat`。
旧分类链接带有单词时同样转到场景单词页，只保留 `word` 参数。未指定单词时回到拼写家族。

### 一词多学

「搜全部」进入 `/words/tree/?root=explore&q=write`。中英文均可，完整匹配排在前面，每页 12 项。
搜索结果和词卡「还可以这样学」共用 [课程索引](../tree_connections.py)，按词头归集原始课、实验室、工坊整词和组成词、练习目标词。
如 write 可以直达 -ite、单词家谱、right / write 和 write / wrist、重写实验和对应练习。练习答完可以回看原课，也可以查该词的其他学法。

新增例词会自动关联。核对新出现的同拼写词，义项不同的在 `SEPARATE` 按词头和来源分开，练习跟随原课义项。
例如拼写课的 train 是火车，家谱中的 train 是训练。工坊组成词标记为 `part`，如 earring 里的 ring 指环，与拼写课的响铃分开。
多家族构词例词保留各自的 `entry`。工坊按词头、实验室按前后缀和词基、练习按题型和题号定位。

## 朗读与发音人

点读、听辨和听写使用浏览器自带的英语语音。课程音标为英式，页面容器用 `data-speech-lang="en-GB"` 声明口音，
[朗读脚本](../../static/speech.js)在没有另选发音人时优先英国发音人，设备上没有时退回其他英语发音人。
学习者明确选过的发音人仍然优先，可在侧栏「朗读」里更换，选择保存在当前浏览器，与教材、场景单词和其他专题共用。
调用方传入带地区的 `lang`（如 `en-US`）时以传入为准。禁用脚本时不显示「朗读」设置，朗读失败时各练习照常显示文字提示。
听音题因朗读失败而自动显示提示的，作答记录另存来源 `speech`，与自己点开提示的 `click` 分开；成长页把这类次数单列说明，判分和复习间隔不变。

## 拼写家族

词族维护在[`content_sources/word-families.json`](../../content_sources/word-families.json)，
由 `words/families.py` 读取。现有 80 组，每组 5 词，共 400 个单词。例词自带简释和英式音标。
新增组时选至少三个例词，逐一核对末尾字母和共同读音。例如 snow 和 grow 可以同组，cow 的读音不同。
听音拼词时，同组各词的读音和中文提示都应能区分。词尾用于生成枝干 ID，修改时需考虑现有深链接。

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
前缀 25 个家族、后缀 30 个家族、词根及组合成分 50 个家族，共 105 个家族、525 条例词，覆盖 503 个不同单词。
21 个单词有多个入口。其中 prediction 可以从 pre-、dict 和 -ion 进入，microscope 可以从 micro- 和 -scope 进入。
同一个词的各个入口保留独立 ID、讲解和双语例句，拆分保持一致。每张例词卡需填两侧带斜线的整词英式音标 `ipa`，用于树上例词、词墙和详情。按本课词性与例句核对读音。例如 misread 和 reread 的例句都用一般现在时，词尾读 /riːd/。[misread 的词形与读音](https://www.oxfordlearnersdictionaries.co.uk/definition/english/misread)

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
组合成分均单独说明。词卡按 `kind` 和 `forms` 匹配关联家族。例如 biography 使用 bio- 和 -graphy，
避免将名词末尾的 y 链接到 sunny 的形容词后缀。新增词时先核对词典与构词资料，
不只检查字母能否拼合。页面用完整词与例句点读，不把构词切分当作音节或发音切分。

## 单词家谱

从 `/words/tree/?root=family&branch=family-care&word=carelessly` 可以直接查看从 careless 到 carelessly 的变化。
[`word-pedigrees.json`](../../content_sources/word-pedigrees.json) 按十个主题收录 100 棵家谱、614 个词。每个主题 10 棵，每棵都配有一道词形变换题。
`words/pedigrees.py` 校验每棵树的根词 ID 和父子关系。`nodes` 首词的 `parent` 留空，后续词指向已出现的父词。
每棵最多三层，单词拼写用于定位。每词配有英式音标、词性、释义、变化讲解和双语例句。
节点的 `ipa` 使用两侧带斜线的英式宽式音标，按例句中的词性与词义确定读音。家谱图与讲解卡共用此字段。例如 read 在本课的 “I like to read before bed.” 中读 /riːd/。use 和 reuse 按本课动词用法以 /z/ 收尾。可对照 [Cambridge 的 reuse 英式发音](https://dictionary.cambridge.org/pronunciation/english/reuse)。

完整保留父词时，页面标出两端增加的字母，如 dish + wash + er。涉及换字母或去掉词尾时，
在 `changes` 用方括号标出变化部分，例如 `happ[ily]`、`writ[er]`、`sp[o]k[en]`。
去掉括号后必须拼回原词。点节点可听单词并查看讲解，例句单独点读。多音词可用 `speech` 指定单独朗读的同音拼写。

## 拼读辨析

从 `/words/tree/?root=contrast&branch=contrast-right-write&word=write` 打开指定词对。
[`word-contrasts.json`](../../content_sources/word-contrasts.json) 按相同词尾、同音异拼、字母组合、词尾 e、易混元音和无声字母分成 6 类、40 组。
`words/contrasts.py` 校验词对 ID、英式音标、目标字母 `focus` 与对应读音 `sound`。词尾标全读音，无声字母的读音留空。
同音词用整句出题，两句各含一个选项，中文提示给出句意。其余组听单词或看释义。朗读失败时自动显示中文提示。
答错可重试，换组或重新练习时清空当题状态。

## 构词实验室

打开 `/words/tree/?root=lab`，选择前缀、词基和后缀，点「试着组合」。例如
`?root=lab&prefix=un&base=happy&suffix=ness` 展示 happy → unhappy → unhappiness。
前后缀留空表示不加。点「分步看」可从词基开始逐步揭晓，单词、例句可点读。也可从词基示范、推荐组合或误搭进入。

[`word-lab.json`](../../content_sources/word-lab.json) 覆盖全部 100 棵家谱，收录 10 个前缀、26 个后缀、417 种变化和 183 种误搭。变化数不含词基本身。

- `forms` 中有 376 种搭配，每项依次写前缀、后缀、结果词。
- `changes` 中有 41 种另列的变化，按家谱先后写结果词、步骤名称。例如 `?root=lab&base=strong&change=strengthen` 展示 strong → strength → strengthen。父词须已编排。只有这类变化时，`forms` 留空数组。
- `demo` 可指定词基示范的结果词，默认取第一条有效变化。

`words/tree_lab.py` 沿家谱的亲子关系决定先后顺序。例如 unreadable 先用 read 得到 readable，再加 un-。
构词步骤和字母变化演示从当前词的家谱节点读取音标。misread、reread 和 outgrow 引用词根词缀树的例词卡。`mistakes` 每项依次写前缀、后缀、建议改用的词和理由，建议必须指向本词基的已知结果。
其余组合仅提示暂未收录。无脚本时仍可用表单组合和链接查看结果。

[字母变化演示](../../content_sources/word-lab-demos.json)共 30 组、57 步。目录按组内最需留意的变化分为规则构词 8 组、拼写调整 12 组、特殊变化 10 组。可用 `?root=lab&base=know&demo=know#lab-demo` 定位。支持逐步观看、键盘操作、点读和减少动效，无脚本时完整显示各步。

每组写 `base`、观察问题 `question` 和 `steps`。每步写 `word`、`kind`、`parts`、`note`。`parts` 中用字符串表示保留，用 `[原片段, 新片段]` 表示替换，原片段或新片段留空分别表示增加或删除。[演示校验](../tree_lab_demos.py)逐步还原父词和结果词。比如 knew 和 known 都与 know 对照。

## 复合词工坊

打开 `/words/tree/?root=compound` 选左右两块拼词，如 `&left=sun&right=flower`。可以用 `&word=butterfly` 指定整词，加 `&mode=split` 练习拆分和选义。
自由配对仅对照已编排的完整组合，未收录的搭配给出换词建议。禁用脚本时可提交表单及展开答案。

[课程源](../../content_sources/word-compounds.json)有 10 个主题、128 个不同词块、100 个合写复合词。
`parts` 存词块释义，`part_ipa` 用相同的键存独立词块的英式音标，按课程中的意思取音。例如 rainbow 里的 bow 指弓。每个整词在 `groups` 的相应词条单独填写 `ipa`，体现整词重音。例如 snowman 可对照[英式整词读音](https://dictionary.cambridge.org/pronunciation/english/snowman)。拼好后可看整词和两块的读音。拆词练习在切对位置时显示词块读音，在展开答案时显示整词读音。词条也维护词义、说明和原创双语例句。按理解方式分为透明（classroom）、引申（rainbow）和特殊（butterfly）。
拆分用于帮助理解或记拼写，不能由此推断历史词源。每组至少 3 个词，供选义练习使用。
[校验和工坊逻辑](../compounds.py)检查左右拼写、全词和例句。插图按英文词头存入 `static/words/compounds/`。
修改[矢量插图源](../../scripts/build_word_compound_art.py)后运行 `.venv/bin/python scripts/build_word_compound_art.py`，加 `--check` 只核对。

## 专项练习

`/words/tree/?root=practice` 默认混合抽 10 题。`kind` 指定题型，`size` 可选 5、10、20 或 `all`。
`question` 可指定首题，如 `?root=practice&kind=build&question=build-prediction`。
[`word-practice.json`](../../content_sources/word-practice.json) 维护前八种题型。[出题器](../tree_practice.py)合并二十份题源，题号包含题型与目标词，语境写词另含来源。调整题序、提示或干扰项时保留题号。
练习页保留首题、分组、静态解析和下一题。互动练习从 [公共题库](../tree_bank.py) `GET /words/tree/bank/<version>.json` 读取题目、短文、抽题线索和换句配对。版本取 JSON 内容摘要，支持 gzip 和浏览器缓存。旧版本地址失效时重新加载练习页即可取得新地址。账号历史和个人清单仅随禁止缓存的练习页返回。禁用脚本或题库加载失败时，仍可逐题阅读和核对解析。

每棵家谱各有一道词形变换、一道综合应用和一道独立词形填空，三题的目标词互不相同。综合应用使用新场景，新增题的 `reason` 应解释正确用法及其余三个选项。

| 题型 | 数量 | 来源和校验 |
|---|---:|---|
| 找出不同类 `odd` | 32 | 16 道比较末尾字母，16 道比较从元音开始的韵脚 |
| 听音选词 `listen` | 32 | 各用一组读音不同的辨析词。朗读失败时显示释义 |
| 拖动构词 `build` | 56 | 取构词卡的实际拼写片段，打乱后拖放、点选或键盘排列 |
| 看词猜义 `meaning` | 57 | 使用构词卡释义和两个干扰项，解析说明各部分含义 |
| 看中文拼单词 `spell` | 80 | 给出语境、首字母和长度。输入忽略首尾空格及大小写 |
| 词形变换 `form` | 100 | 家谱例句挖去一个目标词，干扰词来自同一家谱 |
| 同音词辨析 `homophone` | 8 | 读或听完整语境，选一对同音词里的正确拼写 |
| 综合应用 `apply` | 100 | 在新句子里比较同一家谱的四个词，答后听完整句子 |
| 看图拼词 `picture` | 40 | 观察插图，把随机排列的两个词块拼成完整单词 |
| 拆分复合词 `split` | 30 | 在三种切分中选出工坊里的那一种，答后看图 |
| 语境选词 `context` | 30 | 根据生活场景选复合词，答后看图、听整句 |
| 举一反三 `transfer` | 120 | 60 组，每组换两个词。含语境选择 74 题、听辨 4 题、独立拼写 20 题、独立填空 6 题、拆词 6 题、猜义 10 题 |
| 独立词形填空 `fill` | 100 | 给出词基和新语境，自己写出单词，可分三步看提示 |
| 单词纠错 `correct` | 60 | 找错、改词、选原因，三项合计一题 |
| 短文里的单词家族 `reading` | 90 | 六个主题各五篇，每篇三个空，逐空提交 |
| 独立写词 `recall` | 1,028 | 听音 58 题、看图 91 题、看释义 557 题、家谱填词 322 题，全部输入完整英文单词 |
| 语境写词 `usage` | 1,037 | 跨课共用词 25 题、拼写家族 362 题、词根词缀 432 题、家谱词基 81 题、拼读辨析 46 题、复合词工坊 91 题，提交后高亮句中依据 |

专项练习共 17 类 3,000 题。每道题的 `ipa` 取自目标词对应的课程卡和义项，在答后反馈及可展开的静态解析中显示。猜义和拆分题都给出完整英文词的读音，纠错题给出改正后的读音。已有整词音标的解析和辨音对照卡沿用原处展示。拼写覆盖 80 组，构词与猜义合计覆盖 105 个家族，词形变换覆盖 100 棵家谱，听音与同音词辨析合计覆盖 40 组辨析词。

[复合词题源](../../content_sources/word-practice-compounds.json)按主题各选 4 道看图、3 道拆词、3 道语境题，工坊的 100 个复合词各出现一次。[复合词出题器](../tree_compound_practice.py)按词头取图、拆分和回课链接。拆词题的 `cuts` 只记录两个错误分界点的左段长度。

[举一反三题源](../../content_sources/word-transfer.json)每组用 `origins` 关联同一复习重点的原题，`questions` 放两个新词，`contrast` 对照例词。[分组校验](../tree_transfer.py)检查关联、词族、辨析组、例句和选项。刻意设置的错拼单列在 `misspelling`，只朗读正确答案。同组两题都尝试过后可看对照，当前轮尚未做到另一题时先隐藏对照。

[第二批换词题](../../content_sources/word-transfer-extra.json)含拼写家族 8 组、复合词 6 组、不规则变化 5 组、词根推义 5 组、多步构词 3 组、独立填空 3 组。[扩展校验](../tree_transfer_extra.py)从课程取卡片，核对原题和目标词跨组不重复、考查重点一致。新增不规则拼写的 `from` 与目标词须在对照中按“原词 → 变形”配对。用 `transfer_mode` 区分键入（`spell`、`fill`）和选择（`sentence`、`split`、`meaning`）。题号沿用 `transfer-目标词`。

普通练习每轮题目不重复，切换题型、题数或刷新会开始新一轮。答后可查看解析、听读和回看原课。答对后移出错题，可重练本轮错题或所有待重练题。禁用脚本时可逐题阅读并展开解析。专项练习不参与挑战题库、积分或教材掌握统计。

### 独立填空、纠错与短文

- [独立填空](../../content_sources/word-fill.json)从家谱取词基和变化过程。用 `sentence` 编排新句，`prompt` 给中文情境，`hint` 和 `hint2` 分别提供词性和构词线索。第三步显示完整变化和答案。查看任意层提示后答对都记为提示答对。[出题校验](../tree_fill.py)检查每棵家谱恰有一题。输入其他同族词时提示核对词形，其余情况建议核对拼写。
- [单词纠错](../../content_sources/word-correct.json)含 55 道实验室误搭和 5 道补充错拼。`typo` 存错拼，`parts` 沿用[字母演示](#构词实验室)分段。实验室已有解释时引用原说明，额外错拼用 `spelling` 补充。`reasons` 首项为正确理由，前端随机排列。[校验与定位](../tree_correct.py)由分段计算可选位置，漏字可点相邻字母。答后对照字母变化并可回到实验室。错拼只用于显示。
- [短文](../../content_sources/word-reading.json)按词基 `base` 定位，如 `?root=practice&kind=reading&passage=strong`。练习按篇出题，`passage=all` 连练全部 30 篇。指定 `question` 可从该空开始。原文每行写 `en` 和 `zh`，设空句另写 `word`、`gloss`、`hint`、`reason`、`skill`。[短文校验](../tree_reading.py)确保每篇三个不同目标词属于同一家谱，标题、其他句子和讲解不提前给出答案。
- [作答交互](../../static/words/tree_writing.js)支持隐藏或显示译文、逐句点读和整篇朗读。当前轮未提交的空只读 blank。混练和复习按题记录，可另开整篇。无脚本时可以切换文章、阅读译文并展开单题解析。
- 情境图以词基为文件名，保存在 `static/words/readings/`。修改[矢量图源](../../scripts/build_word_reading_art.py)后运行 `.venv/bin/python scripts/build_word_reading_art.py`，加 `--check` 核对 30 篇图文对应和静态文件同步。

### 独立写词

`/words/tree/?root=practice&kind=recall` 混合四种方式。用 `mode` 单练，默认 `all`。指定 `question=recall-won` 可直达一道题。题号按 `recall-目标词` 固定，修改题干或提示时保留。本题型每个义项只补一道。100 个复合词都可练书写。

- [听音写词](../../content_sources/word-recall-audio.json)用 `audio`。49 题取自拼读辨析，9 题取自拼写家族。`branch` 和 `word` 定位原课。13 道同音题播完整新句，其余 45 道播目标词。可重听，听不到可看文字提示。答后展示完整句子与音标。`notes` 按组补充适合新句的同音词辨析。见[听写校验及合并入口](../tree_recall.py)。
- [看图和看释义写词](../../content_sources/word-recall-clues.json)用 `image` 或 `definition`。按 `word` 复用复合词工坊插图，按 `entry` 定位构词卡。情境后给出中文意思、首字母和总字母数。词块、完整拼写和朗读留到提交后。拼写变体在题面标明。见[题面和提示校验](../tree_recall_clues.py)。
- [家谱填词](../../content_sources/word-recall-family.json)用 `family`，覆盖 90 棵家谱。沿用[独立填空的校验](../tree_fill.py)和三级提示。同一词基有多个合理答案时，在题干注明字母数、首字母或词形。[家谱写词](../tree_recall_family.py)可在同一棵树中选多个不同词，原有 `fill` 仍为每棵一题。
- [补充写词](../../content_sources/word-recall-extra.json)给原来只有拼块或纠错的 79 个义项各补一题。[出题校验](../tree_recall_extra.py)复用上述三种形式。`image` 30 题和 `definition` 39 题有两级提示，第二级只给构词或拼写线索。`family` 10 题沿用三级提示。答前不显示原词块或错拼。
- [掌握地图补题](../../content_sources/word-recall-gaps.json)覆盖原先无题的 581 个义项。195 个拼写词和 259 个构词条目各有一道看释义写词，配套新句放在对应的[语境写词](#语境写词)补充文件里。127 个家谱派生词各用一道家谱填词同时练拼写和运用。[补题校验](../tree_recall_gaps.py)按原课取词义和音标，检查情境、两级提示及目标词。

[判分](../tree_review.py)和[成长报告](../tree_growth.py)共用[作答方式](../tree_practice.py)。四种方式独立答对都记“会拼写”，其中家谱填词再记“会运用”。听写可听到目标词，即使播的是完整句子也只计拼写。提示后答对单列，朗读失败后自动显示的提示同样计入。自己敲出整个词的题答错后，页面把刚输入的词和正确答案逐字母对照，并说明少了、多了或写错了几个字母；对照只在本页显示，不随提交发送。无脚本时可按当前方式逐题阅读、查看提示和展开解析。

### 语境写词

`/words/tree/?root=practice&kind=usage` 默认混练。用 `mode=family`、`spelling`、`morphology`、`base`、`contrast` 或 `compound` 单练。题号固定为 `usage-来源-目标词`，例如 `question=usage-family-predict`。一题只记一个词义，同一义项在不同课程里共用成绩。名词“锁”用 `usage-spelling-lock`，动词“锁上”用 `usage-family-lock`，各自回课和计分。

- [跨课共用词](../../content_sources/word-usage-family.json)、[拼写家族](../../content_sources/word-usage-spelling.json)、[词根词缀](../../content_sources/word-usage-morphology.json) 的 `ref` 分别取家谱词基、拼写组 ID、构词卡 ID。[家谱词基](../../content_sources/word-usage-base.json)要求 `ref` 与 `word` 相同，沿用 `family` 题号。100 个词基中，跨课共用词已有 18 个，拼写家族已有 light，这里补齐其余 81 个。[出题器](../tree_usage.py)校验原课和 `word`，按义项补齐其他原课地址。仅在需要变形时显示词基。
- [拼写家族补充](../../content_sources/word-usage-spelling-extra.json)和[词根词缀补充](../../content_sources/word-usage-morphology-extra.json)分别沿用原分组和 `ref` 规则。[拼读辨析](../../content_sources/word-usage-contrast.json)的 `ref` 与听写原组一致。三份题源都放在已有语境题之后，须有同来源、同义项的拼写题。答后按同义项关联地图和辨析课。拼读辨析的两张对照卡从原课取读音、释义和双语例句，可分别点读，禁用脚本时在答案中展开。
- [复合词工坊](../../content_sources/word-usage-compound.json)的 `ref` 取完整的复合词，与 `word` 相同。要有对应的看图写词题，沿用该题的图、中文图注、拆词讲解和原课链接，不再填 `scene` 和 `alt`。例如 `usage-compound-toothbrush` 把牙刷放进讲刷毛的句子中，提交后拆看 tooth 和 brush。
- `sentence` 存新句，目标词小写、完整出现一次。`prompt` 用中文给场景和必要的词形、首字母或长度限制。`hint` 提供额外提示。可选的 `scene` 和 `alt` 一起提供，分别对应[本地场景图](../../static/words/usage)的文件名（不含扩展名）和中文替代文字。题面不出现答案或朗读示范。
- `cue` 为句中目标词以外唯一出现的一段原文，答后高亮。`reason` 解释语境和语法，再从课程卡补充用法、音标或构词式。提交后可听完整句子，禁用脚本时可展开解析和回课链接。
- [抽题](../../static/words/tree_review_plan.js)复用[个人清单的可见词检查](../tree_mastery.py)。小轮、今日复习和薄弱点避开会相互提示的语境题。重练错题时把冲突题留到下一轮。选「全部」保留所有题，优先完成会被其他题提示的语境题。明确指定的首题仍排在第一位。同形的语境题、被指定首题提前提示的题、解析互相给出答案的题会分轮。对照卡的例句和其他原课标签也纳入检查。点击继续后进入下一轮，全部完成后汇总。

### 今日复习与薄弱点

从「专项练习」点「开始复习」。按北京时间每天安排 5 至 10 题。优先到期的错题、提示题和独立答对的题，再从已改对原题的换词组、同一薄弱点和其他知识点依次补新题。新题用尽后才补尚未到期的题。当天的目标题数随第一次提交保存，中途刷新后继续未完成的数量，同一道题只计一次。切换设备后按该账号已保存的记录续练。

- 独立答对的间隔依次为 1、3、7、14、30 天。提前练对保留当前阶段和日期，答错或看过提示后答对则次日复习。朗读失败后自动展示提示的题同样算作看过提示。
- 展开「举一反三」可自选 60 组规律，或从 258 道已关联原题的纠错记录继续练习。从答后反馈点「重练原题」或「换词再试」会单独计分，可以返回原来的轮次。额外加练不占今日复习题数。
- [换词进度](../../static/words/tree_review_plan.js)根据每题最近 10 次记录和当天复习记录的先后关系判断。以最近一次答错为起点，首次改对原题后，分别看两个新词最近一次的作答结果。提示答对单列，重复独立答对同一题只计一次。原题再错则重新开始。若多道原题关联同一组，分别从各自改对的时间计算。原错误超出记录范围时不推算成绩。
- [复习重点](../tree_skills.py)依照题目考查的拼写、语音、词义或语法给出一项练习建议。每组用最近 10 次作答统计独立答对、提示答对和答错。可从待加强的组回看具体词卡或点「练这一组」。归类只反映题目涉及的知识点。
- 账号提交到 `POST /words/tree/api/attempt/`。请求携带 CSRF、当前页面的 `owner`、唯一 `event_id`、`question_id`、`answer`、`hinted`、`hint_source`（点开提示为 `click`，朗读失败自动显示为 `speech`，未用提示为空；旧页面可省略）与 `daily_size`（非今日复习为 0）。[服务端](../tree_review.py)依据当前登录账号、题库和日期判分并追加记录，来源与 `hinted` 矛盾时返回 400。独立填空、短文与语境写词的 `answer` 同拼写题，忽略首尾空格及大小写。纠错的 `answer` 为对象，`mark` 是从零起的字母位置，`word` 是改后单词，`reason` 是原始理由序号，从零起。三项全部正确才算答对。`TreeReviewAttempt` 不存输入原文。重试沿用原事件，内容不同或账号改变时返回冲突。网络中断时可在离开当前页面前重试；页面隐藏或离开时会把在途作答一并发出的请求，之后仍按原事件确认。服务端拒绝的单条（400、404、413）会丢弃并显示说明，其余继续保存；登录或账号状态改变（401、403、409）后本页不再发送。
- 游客答题记录使用本机 `words_tree_review_v1:guest`，不上传或转入账号。原 `words_tree_mistakes_v1:guest` 和 `words_tree_mistakes_v1:user-账号编号` 继续保留。只有旧错题 ID 时可重练，不推算历史成绩。该题有账号记录后优先采用账号最近一次结果。禁止存储时游客仍能在本页重练。

## 我的词汇成长

登录后从「我的学习」或词以类聚侧栏进入 `/words/tree/growth/`。[成长报告](../tree_growth.py)只读当前账号的记录。以北京时间为准，日历链接 `?day=2026-12-27#calendar` 只切换当天明细，近期对比仍以今天为终点。

- **浏览**。登录后，课程内容进入前台可见区域时，[浏览脚本](../../static/words/tree_visits.js)带 CSRF、`owner`、`root`、`reference` 请求 `POST /words/tree/api/visit/`。[服务端](../tree_visits.py)核对账号和 525 个单元的目录，按账号、日期、课程类型和单元标识去重，写入 `TreeStudyVisit`。不保存搜索词，不回填历史浏览。游客、禁用脚本及只查看目录不记录浏览。
- **练习与近期进步**。按现有题号读取账号的全部有效 `TreeReviewAttempt`。练过的题按题号去重。独立答对率以全部作答次数为分母，含答错和提示后答对。最近 7 天含今天，与此前 7 天用原始次数计算百分点差。任一时段无作答则不比较。
- **知识点**。色条和次数汇总近 14 天内的全部作答。标签按每道题最近一次结果判断，优先标出仍需重练的题，其次是提示后答对、独立答对。
- **家谱与错题**。100 棵家谱按练过、只浏览过、待探索区分。家谱和实验室按词基合并浏览，练习只计原课指向该家谱的题。曾经答错的题按最近一次结果分组。推荐优先给出一道从拼写到运用的练习，再从错题、提示题、换词练习或待练家谱中选取，附练习和讲解链接。

### 词汇掌握地图和个人复习

[按词汇总](../tree_mastery.py)沿用[一词多学的义项](../tree_connections.py)，例如“火车”和“训练”的 train 分开。用 `?map=family&unit=strong#word-map`、`?map=morphology&unit=morph-root-meter#word-map` 或 `?map=spelling&unit=spelling-at#word-map` 定位。地图的[查找和定位](../../static/words/tree_growth.js)只在当前页面筛选。

- “已认识”只表示浏览过本组课程。逐词查看最近的选择和独立输入记录。选对标“会辨认”，输入正确标“会拼写”，语境填词正确还标“会运用”。均须未用提示。拼块、纠错只展示实际作答。分别保留最近一次选择、专门拼写与语境运用的题型、日期和结果。只拼对词不能证明会运用，之后再做拼写题也不会覆盖运用记录。
- 全库 1,539 个可独立输入的义项都有语境运用题。三张地图包含 100 棵家谱、105 个构词单元和 80 个拼写组，去重后的 1,422 个义项全部可独立验证。可验证的义项分“可练，尚未作答”“已练，仍需独立答对”和已有能力标记。进度以可验证义项为分母，同一词义在单图和总览分别去重。
- “记得牢”要求同题相隔至少 7 天再次独立答对，答错或使用提示后重新计算。最近一次仍错，且与同题上次独立答对跨日，列为容易遗忘。独立选对后可验证书写，已有书写错答或使用提示的词与从未书写的词分开列出。
- 本周新掌握按北京时间周一至今天首次独立写对的词统计，要求最近一次书写仍独立答对。同词同义只计一次。选择日历中的其他日期不会改变本周范围。
- 806 个专门拼写入口对应 804 个能换句练习的义项。feet、sang 各有两个拼写入口，按同一词义接到一道语境题。train 的火车和训练各自记录，拼写题只推荐火车。独立拼对后可选「换个句子试试」，加练后回到原练习的下一题。已在加练、原轮已有该题或与余题互相提示时不再追加。
- 成长页「从拼写到运用」按最近一次专门拼写独立答对的词义，列出运用需再练、运用仍需提示、会拼写待运用和能独立运用四组。按最近一次运用结果更新，独立用对后移出待练清单。地图沿用相同推荐。
- 首次换句独立答对率按服务端提交顺序统计。每个词义从第一次无提示拼对起，取之后首次提交的对应语境写词题。分母为已有这次提交的词义数，分子为其中无提示答对的词义数。拼对之前的运用、后续重练和日历选中的日期均不改写首答。
- 登录后打开 `?root=practice&plan=personal#tree-workspace` 按当前账号的清单开始练习。先从已独立拼对的词义中依次选出语境错题、提示后答对的题和尚未做的题，再选隔天又错、书写待加强、错题和提示题，最后选隔天回测、待验证书写和七天复测。完成拼块或纠错后也可接着写词。每个义项一题，最多 10 题。检查题面、词基、选项、提示、短文和解析，避开会互相展示答案的题，冲突的候选留到后面再练。用 `step` 指定从第几题开始，旧清单的 `question` 链接仍可用。按通常规则保存作答和更新复习时间，`daily_size` 为 0，不占今日复习题数。再次打开清单时按最新记录重新选题。
- 同一天先见过同一词义的答案再独立写对，次日可自测。按服务端作答顺序判断，先写后选不会因此触发。隔天自测 `?root=practice&plan=retest#tree-workspace` 只取个人清单中今天还没作答过同一拼写的书写题。同一天先拼对再用对，即使又复习拼写，隔天也优先自测那道语境题。成长页有自测任务时先收起词名和详细记录，可主动展开。自测沿用原题号和判分，跨题型答对不能合并计算“记得牢”。

## 修改后检查

运行 `.venv/bin/python manage.py test words.test_morphology words.test_tree words.test_pedigrees words.test_tree_lessons words.test_tree_lab words.test_tree_lab_demos words.test_tree_growth words.test_tree_mastery words.test_tree_visits words.test_tree_practice words.test_tree_compound_practice words.test_tree_transfer words.test_tree_transfer_extra words.test_tree_fill words.test_tree_correct words.test_tree_reading words.test_tree_recall words.test_tree_recall_clues words.test_tree_recall_family words.test_tree_recall_extra words.test_tree_usage words.test_tree_connections words.test_compounds words.test_tree_review`。
账号复习需要 `words.0007_tree_review_attempt`，浏览与成长报告另需 `words.0008_tree_study_visit`，提示来源另需 `words.0009_tree_review_attempt_hint_source`。在隔离环境按[本地开发说明](../../docs/local-development.md)应用迁移。
更新课程文件后重启本地服务以刷新缓存，核对默认入口、家族、例词深链接和范围搜索。
家谱和辨析共用 `words/tree_lessons.py`、`tree_lessons.js` 和 `tree_lessons.css`。
使用装有 Playwright 的 Node 环境执行以下命令，再将引擎换成 `webkit`。脚本模拟朗读回调，验证两种桌面布局和无脚本阅读。
调整朗读脚本或发音人选择后另运行 `node --test scripts/test_speech_voice.cjs`（已含在 `make test-frontend`），并在页面试听英式发音人。

```sh
node --test scripts/test_word_tree_review.cjs
node scripts/test_word_tree_lab_demos_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_word_tree_lessons_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_word_tree_activities_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_word_tree_connections_browser.cjs http://127.0.0.1:8012 chromium
```
