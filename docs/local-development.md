# 本地开发与数据准备

所有命令在仓库根目录执行。Python 3.12+，本地学习服务默认监听 `127.0.0.1:8012`，项目不自动读取 `.env`。

## 新机完整运行

```sh
python3.12 bootstrap.py --serve
```

脚本按 `requirements.txt` 准备虚拟环境，校验基础包，迁移空库，离线恢复基础内容与资料文件，导入 6 个题库批次（296 道可练题），建立必要权限组并预建飞花令索引。内容恢复不访问网络，不需要 Node、历史 `output/` 或人工逐个启用词库；首次安装 Python 依赖可能联网。已有依赖可加 `--skip-install`。只有完整校验成功才启动服务，不会在只准备了半份内容时显示“就绪”。

默认数据库为 `db.sqlite3`。不创建默认账号或密码；管理账号需运行 `.venv/bin/python manage.py createsuperuser`。后台登录与普通学习登录分开，学习账号由管理员创建。

- 前台：<http://127.0.0.1:8012/>
- 资料探索：<http://127.0.0.1:8012/references/>
- 查字查词：<http://127.0.0.1:8012/dictionary/>
- 场景单词：<http://127.0.0.1:8012/words/>
- 场景成语：<http://127.0.0.1:8012/idioms/>
- 管理后台：<http://127.0.0.1:8012/admin/>

指定独立数据库验证新机效果：

```sh
python3.12 bootstrap.py --skip-install --database "$PWD/db.baseline.sqlite3" --serve --port 8013
```

后续命令都应使用相同的绝对路径，例如：

```sh
PRIMARY_SQLITE_PATH="$PWD/db.baseline.sqlite3" PRIMARY_DEBUG=1 \
  .venv/bin/python manage.py runserver 127.0.0.1:8013
```

`--skip-content` 只用于创建空结构的开发测试，不是可学习的完整初始化；不能与 `--refresh-data` 组合，也不会用于修改已有数据库。

## 局域网访问与服务重启

需要让局域网内其他设备访问时，使用 Django 的 `runserver` 绑定本机当前的局域网地址和端口 `8012`，并将该地址加入 `PRIMARY_ALLOWED_HOSTS`。重启已有服务前，核对监听进程、绑定地址和数据库配置，沿用原配置启动后，从实际访问地址打开本次改动的入口，确认已加载新版。

## 已有数据库

默认运行 `bootstrap.py` 只校验已有数据库、资料文件和题库批次回执，不自动迁移、补写资料或重置数据。内容完全匹配时即使已有账号、学习记录、会话与游戏回合也不改动数据。部分旧初始化只导入教材并暂存少量词库，校验会明确报告差异与修复命令。

已有题库可通过 [题库批次说明](../questionbank/data/README.md) 中的 `import_questions` 命令补题，保留学习记录。

四上英语第 6 单元补词同时修正了 straight 的记忆提示。保存旧提示的库与新版存在同一 UUID 的内容差异，不能按缺行自动补齐。有学习记录时应保留原库，单独备份并按来源键核对补词和提示，避免重置。

**刷新前先停止目标数据库对应的本地服务**，避免备份后又产生新的学习记录。需要修复没有个人学习历史的旧开发库时：

```sh
python3.12 bootstrap.py --skip-install --refresh-data
```

有独立数据库时同样传 `--database "$PWD/你的库.sqlite3"`。需要迁移、修复基础数据或补齐题库批次时，刷新在迁移前使用 SQLite backup API 创建权限 0600、唯一命名的 `.backups/base-data/*.sqlite3` 恢复点；不能只复制可能正在写入的主文件。备份保留，不覆盖上一恢复点。

日常升级使用 `make local-upgrade`。命令先检查端口（默认 8012），打印目标绝对路径，检查迁移是否已齐备。数据库路径依次取 `bootstrap.py --database`、`PRIMARY_SQLITE_PATH`、仓库下的 `db.sqlite3`。独立库示例为 `PRIMARY_SQLITE_PATH="$PWD/你的库.sqlite3" make local-upgrade`。文件不存在、为空或有待迁移项时退出。命令不导题、不刷新资料、不重建基础表。核对基础包发现缺行时，在写入前建立恢复点，保留个人记录。基础包已齐时跳过写入和备份，题库批次单独维护。

现有基础记录须逐列匹配发布包。仅 `5524e2d9e44d…` 的 Wiktionary 内部版本可按登记切换为修正版，须匹配原版身份、来源策略和旧证据。补行与切换在同一事务内完成，保留旧版。遇到人工释义、读音、同形判定或其他差异会拒绝并保留原库，请核对本地记录或用独立路径初始化。不要借整库刷新绕过冲突。

单独使用 `--refresh-data` 时适用以下规则。

- 已与基础包完全一致：不重置，包括已有个人记录的情况。
- 现有基础记录是同 UUID、每个字段都一致的真子集：只补缺失，不改已有引用；可保留个人记录。
- 需要替换旧环境随机 UUID：仅无个人记录且无受保护人工内容／释义／读音修订、额外中文版本／核对／采用历史时允许。旧教材自动初始关联必须与当前固定选择、初始快照和来源证据一致，且按内容来源键与词位位置等价于基线；额外词位或人工改选不能被当成初始化记录。
- 教材进度、词卡掌握、作答、草稿、游戏回合或激励记录任一非空，且需要替换基础身份：拒绝，原库保留，并给出新 `--database` 路径。
- 存在待应用迁移且有以上个人记录：迁移前只读拒绝，避免历史退役迁移先清理记录。请用独立新库运行；需要保留旧专题阅读的库也不要直接迁移。

允许替换时保留账号、权限组、会话与其他非基础表；账号年级按稳定 `code` 对应到基线，无法对应则拒绝。恢复事务内检查外键与逐表摘要，失败回滚。此工具限本地 SQLite，不是生产部署或跨数据库同步工具。

## 基础包范围

`data/baseline/manifest.json` 固定 48 张表的列定义、迁移状态、记录数、文件大小、分片 SHA256、解压内容摘要及总摘要。77 个有序 JSONL gzip 分片共 2,673,623 行。当前总压缩约 264 MiB，最大单文件约 11.09 MiB，每片必须小于 40 MiB。压缩时间戳固定为零，同一源内容重复导出字节一致。

基础包包含：

- 当前学段／年级／学科、4 本数据库教材册（含已下架的语文和数学册）、单元编排、内容及稳定 UUID。四上英语第 6 单元的 5 张教师补充词卡使用独立教学释义，未绑定词典版本。
- 七个词库来源、十一个版本、来源证据、词条／义项／读音、审核与公开准入、生效指针、教材词义关联、同形候选和审计记录。
- 46 个场景、577 个在用词卡目标及编排，以及中文版本、核对、采用历史和批次回执。全部在用场景词卡及 310 个教材词卡均有已核对的中文采用记录。纠音替换的旧词卡目标保留历史。
- 接龙词池及九个资料数据集的完整领域记录、包／来源文件登记与导入回执。

排除账号、密码、权限与账号关联、会话、验证码、后台操作日志、教材学习记录、词卡掌握和游戏回合；词库审计中的 `actor_id` 置空，业务证据与历史保留。

本目录的 `data/reference-archives/` 保留七个固定 ZIP，完整验证外包及成员后恢复 354 个当前文件到 `.reference-assets/`。三份已退役 03 科学教材 ZIP 已删除；混合 02a 原包保持原字节，`math_seed/` 七个文件只校验、不解压入运行存储。恢复只补资产，不运行会生成新 UUID 的领域导入器。

`data/lexicon/` 跟踪 `unihan-18.0.0.zip`、`CJKRadicals-18.0.0.txt`、`english-wordnet-2025.xml.gz` 和 `wiktionary-en-scope-v1-20261001.jsonl.gz`，许可原文和摘要索引保留在 `lexicon/notices/`。这些来源用于明确的后续维护；日常恢复使用完整基础包，不现场重建已发布状态。

日常数据库、私有数据、密钥、虚拟环境、`.backups/` 和 `.reference-assets/` 缓存不进 Git。

场景成语编排独立保存在 `idioms/data/scenarios.json`，随代码同步；词条、义项和原始词典证据已包含在完整基础包中。它不需要新增导入命令或迁移，也不依赖审计用的 `output/`。例句与用法提示的维护、来源变化后的复核见 [场景清单说明](../idioms/data/README.md)。

## 基础包维护

内容经当前后台或合法维护流程核对后，从当前 SQLite 库导出：

```sh
.venv/bin/python manage.py export_base_data --output data/baseline-candidate
.venv/bin/python manage.py verify_base_data --input data/baseline-candidate
```

导出先通过只读源连接调用 SQLite backup，再从临时快照读取固定白名单表；不改日常数据库。先审查候选差异、规模与来源状态，再决定是否替换基线。更新现有包必须显式：

```sh
.venv/bin/python manage.py export_base_data --replace
.venv/bin/python manage.py verify_base_data
make test-deploy
```

`--replace` 只允许替换格式与文件白名单均通过的既有基础包，拒绝普通文件夹和符号链接。分片、清单或来源文件缺失／损坏会中止，不会跳过检查继续启动。导出的新目录可能包含内部业务证据，提交前应自行核对范围；本项目按个人自用保存这些基础内容。

正式替换 `data/baseline` 时，导出命令会对比前后两份发布包。以下三类变化会自动追加 [部署升级记录](../deploy/baseline_upgrades.json)：

- 仅追加迁移登记。
- 向既有单元添加英语复习词卡（`tag=review`）及一一对应的编排，或只改已有英语词卡的记忆提示。纠正提示时允许后台自动更新修改时间，更新已有站点时只合并提示。
- 教材以外的表只新增行，旧行一个字段都不变。导出同时写出新增主键清单 `deploy/baseline_data_<新摘要前 12 位>.json`，升级记录多一个 `data` 键，记下清单文件名、摘要和每张表的新增行数。

记录包含前后完整摘要，教材类另有新词卡 UUID 和被替换的旧提示。部署从校验过的新包读取实际内容。导出到其他目录或同一内容重复导出不会追加记录。新增单元不能同时挂新复习卡，也不能在后续步骤为升级链中新加的单元自动登记复习卡，以免跨版时先校验词卡却找不到对应单元。

本次另有一项限定例外。`5524e2d9e44d…` 到 `f03a2a83a2ac…` 除补行外，只允许来源 7 的内部生效版本从登记的原版切到修正版。发布包摘要、两个版本 ID 和来源策略都受校验，其他版本无法沿用该例外。

发布时将基础包、升级记录和主键清单一起核对、提交。遇到删项、改义、移动原编排、修改或删除已有行、表结构变化时，导出会提示无法自动登记。此时 `make test-deploy` 会报缺少升级路径，发布前需单独实现并验证相应升级。不要手填摘要跳过检查。已有站点的执行步骤见[一键更新](docker-deployment.md#一键更新)，本地开发机用 `make local-upgrade`。设计说明见[基础包新增数据的升级路径](plans/2026-12-26-baseline-data-upgrade.md)。

现有已迁移数据库可只读核对内容：

```sh
.venv/bin/python manage.py verify_base_data --database
```

包内迁移状态与运行代码须配套；新增迁移后应重新导出并在新库验证，不能手改清单摘要绕过兼容检查。

## 可选领域维护

以下命令保留维护用途，不参与启动：词库导入、审核、发布、回退与中文批次命令；`import_reference_library`；`cleanup_retired_references`；场景导入与接龙建池。先查各领域说明和 `--help`，不要把阶段报告中的历史导入序列当成初始化清单。

`import_scenarios` 必须显式提供 `--input INPUT_JSON`；输入不是随 Git 保存的旧 `words-scenario.json`。场景原名称、顺序、词位标注与目标身份按领域导入规则保护；同形多义不能省略选择。词库 primary 适配器默认仅教材英语。可选教材导出命令 `scripts/export_primary.cjs` 从 `content_sources/` 读取语文、数学和英语教材源。场景单词快照可用 `scripts/export_words_scenario.cjs` 从同目录的 `words-data.js` 生成。全部文件生成命令见 [课程文件源](../content_sources/README.md)。

- [场景学习对象与迁移](scenario-learning.md)
- [词库维护与历史阶段记录](lexicon-operations.md)
- [固定公开词典来源与可选来源维护](public-dictionaries.md)
- [中文义项版本保护](chinese-sense-implementation.md)、[首批39条采用](chinese-batch-01-implementation.md)
- [资料退役范围与精确清理](reference-library-removal-implementation.md)

## 回归检查

按本次改动选取相关检查。先从日常入口走通一次，再覆盖最可能出错的条件。

| 改动 | 怎样确认结果 |
|---|---|
| 课程与素材 | 按[课程文件源](../content_sources/README.md)或应用的维护说明运行对应校验和生成命令，核对引用、素材与旧链接。跨专题时可用 `make test-content-sources`。 |
| 页面与共享组件 | 在浏览器打开实际使用该组件的页面，用真实长度的中文内容按[界面验收范围](../AGENTS.md#验证与交付)检查布局。先看元素尺寸、溢出和遮挡，需要判断构图、裁切或还原度时再截图。按改动试用键盘、筛选、详情返回、表单和批量操作，检查加载、空结果与失败后的恢复。 |
| 账号与权限 | 用普通测试账号操作自己的记录，再访问另一个账号的受限记录。对涉及的列表、详情、下载、导出和批量操作分别核对可见范围、拒绝结果和数据是否被改动。 |
| 作答、进度与积分 | 用目标数据库引擎和普通权限验证成功、失败及安全重试。按风险模拟重复提交、并发写入或过期版本，核对实际作答记录、进度和积分流水。 |
| 导入与迁移 | 在隔离库用有代表性的旧数据演练升级和失败恢复，检查锁表影响、人工修订与历史记录。批量任务核对中断续跑后的缺漏和重复。涉及备份时分别验证数据库与资料文件能恢复。 |

局部后端改动可用 `.venv/bin/python manage.py test <应用或测试模块>`。涉及部署流程或 PostgreSQL 并发时，参照[隔离部署演练](docker-deployment.md#失败处理与验证)。以下命令可按需扩大覆盖范围。

```sh
.venv/bin/python -m unittest config.test_base_data
.venv/bin/python manage.py test --noinput
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
make test-frontend
```

在已恢复课程和诗词资料的本地服务上，设置 `PLAYWRIGHT_MODULE` 指向本机 Playwright 模块（已在模块搜索路径时可省略）。同时检查桌面竖屏下的目录、翻页按钮和地图标注。回归英语速查、英语里的「好」、切法与份量、冰和盐、升降、倒水、开关、买卖、赶车、厨房、指路、整理和清洁、从种下到收获、比赛胜负、做和创造、学与教、寻找、五感或穿戴专题时，用下方对应脚本检查桌面竖屏和宽屏。

```sh
node scripts/test_sidebar_layout_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_overviews_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_overviews_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_overviews_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_good_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_good_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_good_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_cut_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_cut_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_cut_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_melt_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_melt_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_melt_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_rise_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_rise_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_rise_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_pour_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_pour_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_pour_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_open_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_open_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_open_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_buy_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_buy_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_buy_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_catch_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_catch_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_catch_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_cook_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_cook_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_cook_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_directions_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_directions_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_directions_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_clean_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_clean_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_clean_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_grow_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_grow_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_grow_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_win_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_win_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_win_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_make_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_make_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_make_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_learn_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_learn_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_learn_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_find_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_find_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_find_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_senses_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_senses_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_senses_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_wear_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_wear_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_wear_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_borrow_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_borrow_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_borrow_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_bring_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_bring_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_bring_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_speaking_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_speaking_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_speaking_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_negation_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_negation_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_negation_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_looking_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_looking_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_looking_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_go_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_go_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_english_go_browser.cjs http://127.0.0.1:8012 firefox
node scripts/test_english_prepositions_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_english_prepositions_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_science_family_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_science_family_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_matter_family_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_matter_family_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_microbe_family_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_microbe_family_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_microbe_rooms_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_microbe_rooms_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_body_family_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_body_family_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_body_activities_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_body_activities_browser.cjs http://127.0.0.1:8012 webkit
node scripts/test_portrait_learning_browser.cjs http://127.0.0.1:8012 chromium
node scripts/test_portrait_learning_browser.cjs http://127.0.0.1:8012 webkit
```

Node 仅供可选前端测试／历史教材导出，完整初始化不依赖它。SQLite 跳过 PostgreSQL 专用并发用例，不能据此声称生产并发通过。浏览器／设备语音和实际页面验收独立于这些检查。
