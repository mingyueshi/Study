# 日常用语数据说明

`phrases.json` 由 `scripts/build_phrases.cjs` 确定性生成。
`content_sources/english-data.js` 的 `ENGLISH_PHRASES` 提供 597 条教材词卡表达。
`content_sources/english-daily-phrases.json` 提供借物、购物和问路各 10 条自编口语。
每组指定场景码、关联词头和有序的双语台词，每句指定句式。

```sh
node scripts/build_phrases.cjs        # 重新生成（输出分布统计）
manage.py test phrases                # 契约测试
```

## schema（schema_version: 1）

- 顶层：`schema_version`、`source{name,references,method}`、`patterns[]`、
  `scenarios[]`、`items[]`
- pattern：`{code, name, formula}`——句式组（Let's… / Can… / There be /
  日常套语…），formula 是给孩子的一句中文口诀
- scenario：`{code, zh}`——情景码**只取 words 应用既有的 46 个 `u-*` 子集**
  （13 个话题）。自编口语的场景码和关联词头由生成器对照场景单词源文件校验
- item：`{id(ph-+md5 前 10 位), en, zh, head, heads[], unit_id, scenario,
  pattern, tier}`——自编口语的 `unit_id` 为 null。`tier: core` 为句子形态（171 句，进「看中文选英文」
  练习池，必有句式分组）；`tier: extended` 为搭配类（456 条，如 play
  volleyball，pattern 为空、只浏览）

## 组织口径（一份数据两个视图）

- **句式视图**：core 句子按 pattern 分组，组头带 formula
- **话题视图**：全部条目按 scenario 分组，组头挂「去场景单词学词 →」
- 教材表达按词头所属单元由 `UNIT_SCENARIO` 映射话题，句式按句首功能与
  `PATTERN_OVERRIDES` 覆盖表归类。自编口语在对应话题中优先展示，保留对话顺序。
  规模基线为 **627 条**（core 171 + extended 456）。

## 练习的干扰项

「看中文选英文」的选项集在加载期确定性生成：正确句 + 两个同句式干扰 +
一个同话题干扰（不足时回退同话题、再回退任意）。话题或句式与搜索词共同限定出题范围，
`q_seed` 和 `step` 决定本轮顺序与当前位置。筛选不改变单题选项，report 端点按原选项集复核。
「轮流说」只取当前范围内的整句，按浏览顺序展示，不上报作答。

## 修订流程

1. 在对应内容源修改教材词卡或自编口语
2. 重跑生成脚本，核对输出统计（627 / core 171 / misc=0）
3. `manage.py test phrases` + 打开 `/phrases/` 目检双视图与练习
4. 学习记录、总览卡与游客清理不依赖本文件内容，无需额外操作
