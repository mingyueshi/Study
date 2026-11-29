# 世界文化遗产数据源 · sites.json

本目录是「世界文化遗产」专题的唯一内容源（`heritages/heritage.py::load_data` 加载，
加载期 `validate()` 校验，坏数据 `ImproperlyConfigured` 拒绝上线）。模板、地球仪与竞猜
共用这一份数据，没有第二副本。

## 收录口径

- 名录信息以 UNESCO《世界遗产名录》官方页面为准（whc.unesco.org/en/statesparties/cn，
  查证于 2026-11-29）：中国 61 处 = 42 文化 + 15 自然 + 4 双重，含 2025 西夏陵（编号
  1736）与 2026 景德镇手工瓷业遗址（编号 1765）；另收世界精选 12 处，共 73 处。
- `unesco_ref` 是 UNESCO 名录编号，详情页据此生成档案页链接（需联网 ↗）。
- **图片口径（经用户确认，2026-11-29）**：本站为个人自用，`image` 直接外链 UNESCO 官方
  图床的实景照（`whc.unesco.org/uploads/sites/site_<编号>.jpg`，已逐一验证 73 张可达），
  页面标注「需联网 ↗」并链接遗产档案页作为出处。图库扩图用维基共享资源 960px 缩略图
  （`thumb.wikimedia.org/wikipedia/commons/thumb/…/960px-…`），2026-11-29 实测本机网络
  对 thumb.wikimedia.org、upload.wikimedia.org、zh.wikipedia.org、commons.wikimedia.org
  均可直连（早前「不可直连」的记录已过时）；详情页图库由 heritage.js 在加载失败时静默
  隐藏、降级到 emoji 与文字。扩图一律先下载小图目验内容再写图注，960px 源逐一 curl 验证
  200 后入库。
- **坐标口径**：UNESCO 序列/跨国遗产只提供一个代表坐标，本数据取该遗产最具代表性
  的组成点（如故宫=北京故宫 39.9169/116.3906、明清皇家陵寝=明十三陵），仅供地球仪
  定位展示；非序列遗产用 UNESCO 官方坐标。重新核对坐标时以 UNESCO 名录页为准。
- `depth: featured` 是深读卡（看点 ≥3、保护、竞猜线索、emoji 视觉），`brief` 是名录
  轻卡（名称/类型/年份/坐标/一句话）。竞猜题池只从 featured 里抽。

## 字段

| 字段 | 说明 |
|---|---|
| `id` | 稳定 slug，已发布后不得改动（深链接与记录依赖） |
| `name` / `country` / `province` | 展示名与地区；`province` 仅中国遗产填写 |
| `kind` | `culture` 文化 / `nature` 自然 / `mixed` 双重 |
| `depth` | `featured` 深读卡 / `brief` 名录轻卡 |
| `lat` / `lng` | 地球仪坐标，中国遗产须落在 15–55°N、70–140°E |
| `years` | 入选年份列表（扩展批次数组，如苏州 [1997, 2000]） |
| `emoji` / `blurb` | 视觉主体与简介；featured 必填 emoji，brief blurb 须两句话左右 |
| `image` | UNESCO 官方实景照 URL（`https://whc.unesco.org/uploads/sites/site_<编号>.jpg`，外链需联网），全部遗产必填；加载失败由 heritage.js 静默隐藏、降级到 emoji |
| `images` | 影像图库（`{src, caption, page}` 列表）：首条通常与 `image` 相同，详情页展示时跳过重复；`src` 限 UNESCO 图床与维基共享缩略图，`page` 指向出处页；全部遗产必填。规模口径：featured ≥6 张、brief ≥5 张，确实凑不到合格图的组合遗产下限 4 张（2026-11 现状：仅土司遗址 4 张，Commons 候选均带作者水印） |
| `resources` | 可选：延伸资料（`{label, url, note}` 列表，≤4 条）。组成口径：首条 zh.wikipedia 词条，第二、三条依次为遗产官网（能验证 https+200 才收，宁缺毋滥，不收 OTA/攻略站）与维基共享图库分类（更多图片入口，成员 ≥10 且对题）；有官网无分类的收两条，都没找到的仅一条（2026-11 现状：仅可可西里）。域名白名单见 `heritage.py::RESOURCE_HOSTS`（UNESCO / 维基系 / 遗产官网，均已逐一验证可达），新增先登记白名单再写数据 |
| `points` / `protect` / `clue` | 仅 featured：看点、保护要点、竞猜线索（线索不得出现名字） |
| `story` | 仅 featured：2–3 段成段讲解（历史/建造/发现与保护），每段 ≥40 字 |
| `facts` | 仅 featured：3–4 条硬核数字与事实，详情页「数字与事实」网格展示 |
| `timeline` | 仅 featured：≥3 行 `[年代, 事件]`，详情页竖向时间线 |
| `question` / `answer` | 仅 featured：「停下来想一想」问题与思路，answer 折叠展示 |
| `civ` | 可选：文明巡礼 civ id（详见 content_sources/history-timeline/civilizations-data.js） |
| `poetry_place` | 可选：诗词地图地点 id（加载期对照 poetry/map_data/places.json 校验） |
| `unesco_ref` | 可选：UNESCO 名录编号 |

## 修改流程

1. 改 `sites.json`（新增字段先在 `heritages/heritage.py::validate` 与
   `heritages/tests.py` 补结构校验，再动数据）；
2. `.venv/bin/python manage.py test heritages`；
3. 打开 `/heritages/`、`/heritages/sites/<id>/`、`/heritages/globe/`、`/heritages/quiz/`
   目检；
4. 文本里不得出现英文双引号、裸换行或 HTML 标签形态（validate 会拦）；
5. 新增外链图片：加入前逐一验证可达（HTTP 200），优先 UNESCO 图床与维基共享
   960px 缩略图；新增官网链接先 curl 验证 200 且 https，再登记 RESOURCE_HOSTS。

## 版本与缓存

- 本专题静态资源（css/js）引用带手工 `?v=N`，改文件后手动递增。
- 地球仪引用的 geo-map 共享文件（three-map.js、world-geo.js）的 `?v=` 由视图按内容
  sha256 前 8 位现算；geo-map 再生成这两个文件时无需改本专题，但需目检地球仪页。
