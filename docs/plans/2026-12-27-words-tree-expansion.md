# 词以类聚第一阶段扩充

## 基线和范围

本地 mingyueshi/Study 的 main 起点为 2fd52cd，工作区干净。/words/tree/ 的两个入口分别从 word-families.json、word-morphology.json 直接读课程，现有 16 组 80 词、24 家族 96 条构词例词（94 个单词）。两个数据源的计数经 words/families.py 和 words/morphology.py 复核。教材与场景词卡中已初筛 10 组 38 词。

目标为 50 个拼写家族、250 个单词和 60 个构词家族、300 条例词。优先教材和生活例词，再拓展到科学与自然。保留原家族、例词 ID、深链接、搜索、翻卡、听音拼词、拆解、双语例句及朗读。沿用拼写和构词两种入口，场景单词、教材、学习记录和数据库不变。

## 实施与交接

1. 主控补 34 个拼写家族，核对共同字母和英式读音。前后缀组交付 16 个前缀和 18 个后缀家族共 170 条，词根组交付 26 个词根及组合成分家族共 130 条。两组在各自临时文件独立编写原有结构的分类和新增出处，主控串行合入唯一课程源。prediction 分别从 pre-、dict、-ion 学习。
2. 复核重复词的拆分、构词成分含义和出处，防止同形异义误连。补充数据、深链接、同形词和搜索回归测试，更新规模及维护说明。涉及关联行为时仅修正本专题误连，保持原来查询优先顺序。
3. 在隔离 SQLite 跑 words.test_tree 和 words.test_morphology，桌面竖屏和宽屏实测新旧家族、翻卡、拼词、搜索、拆词及朗读调用，核对无脚本入口。由独立会话只读复验整合结果并记录结论。

误分组、读音例外及同形词跳错是主要风险。回退时按本次差异恢复课程、测试及说明，无需数据迁移。暂无待决事项，不含提交和部署。

## 完成情况

- 拼写新增 34 组、170 词，其中 79 词在教材或场景词卡中可找到。合计 50 组、250 词。与两套已有词卡重合的 103 词音标全部相符。用 [IPA Dict 英式音标表](https://github.com/open-dict-data/ipa-dict) 比对，统一重音与符号写法后 246 词匹配，余下 pan、nice、fine、quite 经 [Cambridge Dictionary](https://dictionary.cambridge.org/pronunciation/english/nice) 和教材复核。
- 构词新增 36 个家族、204 条例词。总计 60 个家族、300 条独立双语例句，覆盖 283 个单词。16 词可从多个家族进入。沿用现有数据结构，将 biography 中的 -graphy 作为组合成分，与形容词 -y 区分。action 中的 act 可关联新词根家族。
- 英文拼写查询沿用课程顺序。仅按单词打开时，predict 和 prediction 首先显示 pre-，autograph 显示 auto-，inspector 显示 -or，telegraph 显示 graph 家族。指定家族或 entry 可直达原来的讲解。

## 验收

- 主控在隔离 SQLite、Django 6.1.4 下执行 `manage.py check`、`manage.py test words.test_tree words.test_morphology --noinput`（24 项）、`make test-content-sources`、`git diff --check`，全部通过。逐条请求原来的 80 个拼写词和 96 个构词词条链接，全部定位正确。
- Chromium 和 WebKit 在 1080×1920、1920×1080 逐组翻卡和拼词，核对 300 条构词卡的高亮、构词式、例句、地址和页面宽度，禁用脚本复核新词链接。WebKit 一次性脚本连点触发浏览器每 10 秒 100 次历史记录更新的限制，分批和每次间隔 140 毫秒连续 300 次复测均通过。
- 未参与实施的独立会话核验课程 SHA-256 前缀 `adc86a12a112`、`60ddc5a92526`，复跑 24 项测试和旧链接定位，两个浏览器的两种布局通过 -air 五题听音、翻卡、搜索、prediction 三个入口、biography 关联、长词排版及无脚本抽查。无失败项。
- 朗读通过模拟回调核对发音文本和调用，未实听音色。新增 22 个构词参考链接可读取，原有 British Council 和 Khan Academy 链接在自动访问时有访问限制，相关家族还提供其他参考资料。未做生产验收。
