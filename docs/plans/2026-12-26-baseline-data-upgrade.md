# 基础包新增数据的升级路径（本地开发机与已部署站点）

## 目标与边界

基础包 `data/baseline` 即将因 [Wiktionary 词库来源](2026-12-26-wiktionary-import.md)新增 10 张表共 105,799 行，全部是插入，没有旧行被改动或删除。现有部署升级记录只认三类变化（只追加迁移登记、加英语复习词卡、改记忆提示），这类数据新增会让 `export_base_data --replace` 报「表内容变化」而不登记，`make test-deploy` 随之失败，已部署站点拒绝新镜像。

目标：

1. 导出时自动登记「只增不改」的数据变化。
2. 已部署的 PostgreSQL 站点通过完整更新把新增行补进现有库：只插入登记过的主键，已有行一律不动；账号、学习记录、人工修订、题库和站点私有内容保持原样。
3. 旧备份用新镜像恢复时，在临时库中同样补齐。
4. 本地 SQLite 开发机用 `make local-upgrade` 补齐缺失行。

不做的事：修改或删除已有行（包括改来源公开准入、修订释义这类状态位）仍报未登记，见「待定问题」1；不改教材两张表的专用规则；不手填摘要，不绕过 `make test-deploy` 的检查；本次不操作生产环境。

## 基线与证据

- 2026-12-26，main `4e19050`，工作区含未提交的 Wiktionary 实现。当前基础包摘要 `c44b3ebd3eff…`，`deploy/baseline_upgrades.json` 有 1 步（`ba8cb5f54012…` → `c44b3ebd3eff…`）。
- 在外接盘副本上实测：副本由 `data/baseline` 恢复，导入并内部启用 Wiktionary，再用 `export_base_data` 导出到临时目录，与现包比对后删除。

  | 表 | 行数 | 压缩后增加 |
  |---|---|---|
  | `lexicon_sourcerecord` | 46,466 → 64,038 | +4.98MB |
  | `lexicon_sourcebinding` | 45,854 → 63,426 | +1.38MB |
  | `lexicon_entryform` | 52,816 → 79,233 | +1.29MB |
  | `lexicon_sense` | 45,514 → 63,086 | +0.67MB |
  | `lexicon_pronunciation` | 45,514 → 63,086 | +0.67MB |
  | `lexicon_lexicalentry` | 42,675 → 45,928 | +0.12MB |
  | `lexicon_entrymatch` | 1,781 → 7,619 | +0.12MB |
  | `lexicon_lexiconaudit`、`lexicon_lexiconsource`、`lexicon_sourcerelease` | 各 +1 | 可忽略 |

  其余 38 张表摘要一致。整包 249.18MB → 258.42MB（+9.23MB），行数 2,523,917 → 2,629,716。
- 逐行比对（SQLite `EXCEPT`）：上述 10 张表的原有行全部原样保留。
- 整数主键的表里本次有新增的只有 `lexicon_lexiconsource`（+1）和 `lexicon_entrymatch`（+5,838）；审计表主键是 UUID。有相应权限的后台用户可以新增来源。站点可能已占用编号，尤其要检查来源 ID 7 和候选主键。预检若发现同一主键内容不同，会在停服前拒绝升级。其它整数主键表本次没有变化。
- 现有完整更新的顺序（`deploy/compose.sh` 的 `deploy|update`）：构建镜像 → `runtime preflight`（应用仍在运行时做预检）→ 停应用 → `deploy-backup` → `runtime prepare`（迁移、权限、题库、资料、索引、`upgrade_textbook_baseline --apply`、写部署记录）→ 启动。`read_state` 只接受升级记录里有的起点摘要；`make update-app` 等快捷命令遇到基础包变化直接拒绝。恢复旧备份时 `validated_backup` 在临时库执行迁移和教材增量，成功才切换。
- 本地路径：`bootstrap.py --refresh-data` 对已是真子集的库走 `is_subset` 分支——先备份，再 `ON CONFLICT DO NOTHING` 补齐、重置自增序列、查外键、重算摘要，任一步不符整次回滚。这条路径已经能处理纯新增，只缺一个带前置检查的 make 入口。

## 设计

### 升级记录与主键清单

`deploy/baseline_upgrades.json` 每一步仍是 `from`、`to`、`add`、`memo`，有数据新增时多一个可选键：

```json
"data": {
  "file": "baseline_data_<to 的前 12 位>.json",
  "sha256": "<清单文件摘要>",
  "tables": {"lexicon_sense": 17572, "lexicon_entrymatch": 5838}
}
```

清单文件 `deploy/baseline_data_<to 前 12 位>.json` 保存每张表新增行的主键，按包内顺序排列，另带完整的 `to` 摘要。本次约 10 万个主键，约 3.5MB；不放进历史文件是为了让升级记录保持可读。

运行时只需要新镜像：清单说明「哪些主键是这次新增的」，行内容从校验过的新包读取，不依赖旧包。站点上这些主键要么不存在（插入），要么已存在且与新包逐列一致（上次中断后的重试），要么已存在但内容不同（主键被站点私有行占用，拒绝）。

### 导出登记（`config/baseline_diff.py`）

`compare_packages` 对教材两张表以外的每张表：摘要和行数都相同则无变化；否则两份包按主键归并比较，旧行必须在新包中原样存在，新包多出的行是新增；出现旧行缺失或内容不同，报 `UnsupportedUpgrade('删除或修改了原有数据：…')`。结构变化照旧不支持。新增行写入 `step['data']`，主键列表交给 `record_upgrade`。

`record_upgrade` 先原子写出清单文件，再追加历史。清单文件已存在且内容相同视为重试；内容不同则报错。历史写入失败时移除本次新建的清单文件。

### 合并多步（`config/baseline_upgrades.py`）

- `validate_history`：键是四个基本键，或四个基本键加 `data`；`data` 含且仅含 `file`、`sha256`、`tables`；文件名与 `to` 对应；表名在 `base_data.TABLES` 内且不是教材两张表；值为正整数。这一步不读清单文件，`runtime.py` 导入时的 `load_history()` 保持轻量。
- `data_changes(source, target, steps)`：与 `textbook_changes` 同样的区间规则，取各步同表主键的并集。加载时核对文件摘要、`to` 和每表数量；同表各步主键必须不相交。

### PostgreSQL 执行

新模块 `config/postgres_upgrade.py`，新命令 `manage.py upgrade_baseline_data --from-digest <部署摘要> [--apply]`，只支持 PostgreSQL，与教材升级命令并列。

- 读取：只校验涉及表的分片摘要；按包要求的迁移取历史模型做字段映射（同 `restore_postgres_package`），插入时写明包里的列，其余列用数据库默认值。
- 计划（只读，预检和写入前各做一次）：清单主键必须都在包里；分批查出现库已有的主键；已存在的逐列比较（`normalized` 后比较），不一致即报「主键已被占用」；其余为待插入。
- `--apply`：单事务，`LOCK TABLE … IN SHARE ROW EXCLUSIVE MODE`，`SET CONSTRAINTS ALL DEFERRED`，按包的表顺序 COPY 待插入行，读回全部清单主键核对语义摘要与行数，`SET CONSTRAINTS ALL IMMEDIATE` 立即触发外键检查，重置整数主键表的自增序列，最后重做一次计划必须为空。任何一步失败整次回滚，部署记录的摘要不变。
- 输出：`基础数据已补齐|预检通过，待同步：N 张表，新增 X 行，已存在 Y 行。`再次运行新增为 0。

### 运行时接线（`deploy/runtime.py`）

- `upgrade_data(state, *, apply=False, database=None)`，与 `upgrade_textbook` 并列。
- `preflight()`：教材预检之后做数据预检，冲突在停应用之前暴露。
- `prepare()`：`upgrade_textbook(apply=True)` 之后执行 `upgrade_data(apply=True)`，仍在 `write_state` 之前。
- `validated_backup()`：临时库里教材增量之后执行数据增量。
- 新动作 `upgrade-plan`（只读）：打印「部署摘要 → 镜像摘要」、教材新增与修正数量、各表新增行数和合计；没有待升级时返回非零。

### 入口命令

- `make prod-upgrade`：`sh deploy/update.sh upgrade`。`update.sh` 的 `upgrade` 与 `deploy` 同样校验 `PULL` 并快进拉取，再交给 `compose.sh upgrade`；后者与 `deploy|update` 同一流程，只在 `ensure_db` 之后先跑 `runtime upgrade-plan`，没有待升级就提示改用 `make update-app` 并退出，不停服。
- `make local-upgrade`：先检查 `$(PORT)` 没有服务在监听（没有 `lsof` 时跳过检查），再执行 `bootstrap.py --skip-install --refresh-data`。已有的 `repair-data` 保留不动。
- `Makefile` 的 `.PHONY` 与帮助同步。

### 保留的行为

- 教材词卡规则、`textbook_changes`、 LEGACY 摘要及其测试不变。
- 快捷更新遇到基础包变化仍然拒绝；未登记的摘要仍然拒绝启动。
- 导出到 `data/baseline` 以外的目录不登记历史。
- 部署站点从不全量重导基础包，不调用 `bootstrap.py`。

## 相关模块

| 文件 | 改动 |
|---|---|
| `config/baseline_diff.py` | 归并比较、`step['data']`、写清单文件 |
| `config/baseline_upgrades.py` | `validate_history` 扩展、`data_changes` 与清单加载 |
| `config/postgres_upgrade.py`（新） | 计划、写入、核对 |
| `catalog/management/commands/upgrade_baseline_data.py`（新） | 命令入口 |
| `deploy/runtime.py` | `upgrade_data`、三处接线、`upgrade-plan` |
| `deploy/update.sh`、`deploy/compose.sh` | `upgrade` 动作 |
| `Makefile` | `prod-upgrade`、`local-upgrade` |
| `config/test_baseline_diff.py`、`deploy/tests/test_runtime.py`、`deploy/tests/test_compose.py`、`config/test_postgres_upgrade.py`（新，仅 PostgreSQL） | 测试 |
| `docs/local-development.md`、`docs/docker-deployment.md`、`README.md` | 文档 |

## 入口和分工

- 主控：本会话。维护计划，准备候选包和演练库，在本机 PostgreSQL 上做全量演练，复核实现后整合汇报。
- 实施：独立会话。按「设计」写代码和测试；不写日常库，不改 `data/baseline` 和 `deploy/baseline_upgrades.json`，不提交。
- 验收：独立会话。只读核对整合后的版本。

演练环境：本机 PostgreSQL 18.7（`/tmp` 套接字，超级用户 `ming`）。临时库 `study_rehearsal_site` 模拟旧版本站点（由现包恢复，1084MB，带站点私有数据），候选包 `4077777885c8…` 和候选历史放在仓库外的临时目录，Django 测试运行器自建自删 `test_study_rehearsal_test`。服务器上原有的 `hejiang_dev`、`multisite_management_system`、`postgres` 不碰。

## 步骤与依赖

1. 实施者按设计实现导出登记、历史合并、PostgreSQL 执行、运行时接线、入口命令和测试。测试用小型合成包，不读日常库。先跑 `make test-deploy` 确认现有用例全部通过。
2. 主控在外接盘副本的导出上做候选包和候选历史（临时目录，不动 `data/baseline`），在本机 PostgreSQL 18 的临时库上演练：建旧站点并放入站点私有数据 → 预检 → 写入 → 核对 → 重跑 → 主键冲突。只建和删一个临时库，不碰服务器上其它库。
3. 主控复核实现，另开独立会话只读验收。
4. 日常库导入 Wiktionary（已授权，待词库实现的独立验收通过）。
5. 重导基础包 `export_base_data --replace`，确认历史自动追加第 2 步和清单文件；`verify_base_data`、`make test-deploy`。
6. 用正式的包和历史重复步骤 2，并用导入前日常库副本实测 `local-upgrade` 路径。
7. 文档写入正式摘要和行数。

步骤 1、2 不依赖步骤 4、5。步骤 5 必须在步骤 1 之后，否则导出不会登记。

## 风险与回退

- **主键撞号**：站点私有行占用了清单里的主键时预检拒绝，零写入，服务不停。本次涉及的两张整数主键表站点不会本地写入，风险低；出现时需人工处理，见「待定问题」3。
- **唯一约束冲突**：站点私有行与新增行在非主键的唯一约束上相撞（例如同形候选的 `(left, right)`），预检发现不了，写入时整次回滚。此时应用已停，服务保持停止，按部署文档用升级前的备份恢复或处理后重跑。
- **停服时间**：约 10.6 万行的 COPY 和核对预计在秒级，停服时长仍由备份和索引重建决定。
- **Git 体积**：清单文件约 3.5MB 进入历史，每次带数据新增的重导各一份。
- **回退**：升级前的 `deploy-backup` 配旧镜像 `make restore`；新镜像也能恢复并升级这份旧备份。

## 验收条件

- `make test-deploy` 通过：`digest()` 等于历史末步的 `to`，历史 2 步，第 2 步的 `data` 列出 10 张表共 105,799 个主键，清单文件摘要一致。
- PostgreSQL 临时库演练：旧站点（`c44b3ebd3eff…`）带站点私有的账号、学习记录、人工判定的同形候选和一条私有词条；预检通过；写入后新增行数与清单一致，原有行逐列不变，私有行不变，外键满足，`lexicon_entrymatch` 的序列大于最大编号；重跑新增 0；预先占用一个清单主键时预检拒绝且零写入。
- 运行时测试：预检调用不带 `--apply` 的命令，`prepare` 在 `write_state` 之前带 `--apply`，备份恢复在临时库执行，失败时保留旧摘要可重试，`upgrade-plan` 无升级时返回非零。
- 本地：导入前日常库的副本在 `local-upgrade` 后报告 `completed_missing`，个人记录保留，`verify_base_data --database` 通过。
- 独立验收通过；Docker PostgreSQL 16 完整演练在发布前完成。

## 待定问题

1. 修改已有行的部署升级（例如来源公开准入、修订释义）不在本次范围，需要时按同样思路另加「旧值 → 新值」的三方比较。
2. 整数主键被站点私有行占用时没有自动改号工具，保持拒绝。
3. 预检在 `migrate` 之前运行，按包要求的迁移取模型。若某次发布同时新增一张表（新迁移）并往里补行，预检会因表还不存在而中止；这种发布需要另做安排。本次没有新迁移。
4. **待用户决定**：`make local-upgrade` 只适用于现有基础记录是新基础包真子集的库。在后台改过释义、读音或判定过同形候选的库不满足条件，命令保留原库并拒绝，不会覆盖人工修订。要不要给这类库也做一条「按升级记录只补新增行」的本地路径（做法同 PostgreSQL 侧），是新的数据处理方式，没有擅自实现；文档已按现状写准。

## 实施中的补充

- `COPY` 直接跑在驱动的游标上，唯一键冲突时抛的是驱动的异常类。给 `COPY` 包上 Django 的错误转换层后变成 `IntegrityError`，命令报「新增数据与站点现有数据在外键或唯一约束上冲突，未写入任何行」。这是在 PostgreSQL 实测时发现的，单测里用一个占用了新增词形代码的站点行覆盖。
- 清单文件先于历史落盘；若导出中断后换了内容再导，旧摘要的清单会变成无人引用的文件。测试核对 `deploy/` 里每个 `baseline_data_*.json` 都被升级记录引用，内容摘要和每表数量与记录一致。
- 数字都是「本次发布新增的行」：命令输出的「已存在」指清单里已经写入的主键，不是表里原有的行数。
- 本地目标 `make local-upgrade` 的测试用覆盖 `BOOTSTRAP` 变量的方式执行，不接触任何数据库。

## 决定与进度

- 2026-12-26 用户授权重导基础数据包并要求增加方便其它机器升级的 make 命令，确认本地开发机和已部署站点两种都需要，命令用 `local-` 和 `prod-` 前缀；同意先用本机 PostgreSQL 18 的临时库演练部署升级路径。现有 `make update`、`make deploy` 不改名。
- 2026-12-26 实施会话完成源码和两份测试后因额度不足中断，余下的测试、文档和演练由主控接着完成。
- 测试：部署单元测试 66 项通过；Django 测试在 SQLite 上 29 项通过（3 项 PostgreSQL 专用跳过），在 PostgreSQL 18 上 29 项通过。连同词库和场景单词测试共 213 项通过。
- 候选包演练（PostgreSQL 18 临时库，外接盘副本导出的候选包 `4077777885c8…`）：预检 5 秒不写库；站点行占用 `lexicon_entrymatch` 的待新增编号时拒绝且零写入；写入 13 秒补齐 105,799 行；48 张表行数与候选包一致；原有 2,523,917 行逐字节不变；站点自己的账号、学习记录、人工判定都在；自增序列已越过最大编号；重跑新增 0。
- 正式包演练（从 Git 上一版包重建旧站点，用仓库里真实的 `data/baseline`、升级记录和清单文件）：预检 7 秒；写入 21 秒；同样全部通过。
- 日常库导入 Wiktionary 后重导基础包：`export_base_data --replace` 用时 108 秒，新摘要 `5524e2d9e44d…`，升级记录自动追加第 2 步 `c44b3ebd3eff… → 5524e2d9e44d…`，`data` 列出 10 张表共 105,799 个主键，清单文件 `deploy/baseline_data_5524e2d9e44d.json` 3.5MB。`verify_base_data --database`、`make test-deploy` 通过。
- 本地升级路径：导入前日常库的副本运行 `make local-upgrade`（用 `BOOTSTRAP` 变量把库指到副本），361 秒后报告 `completed_missing`，恢复点在 `.backups/base-data/`；逐表比对只有 10 张词库表新增，个人记录保留，`verify_base_data --database` 通过。
- 2026-12-26 02:50 主控会话和验收会话因额度不足中断；08:00 后继续。中断后核对：升级记录 2 步、清单摘要一致；基础包 77 个文件中 63 个与 HEAD 逐字节相同。
- 独立验收（未参与实施的会话，08:09–08:37）：结论为有条件通过。机制本身全部复现：纯新增属性与清单逐主键重算一致；`make test-deploy` 与 PostgreSQL 上的 29 项通过；在它自己的临时库上用 HEAD 的包重建旧站点，主键占用时拒绝且零写入，预检 4.5 秒，写入 12.1 秒补齐 105,799 行，清单外各行指纹不变，105,799 行逐列等于发布包，15 条外键零违规，重跑新增 0，唯一键冲突整批回滚；本地升级首次 214 秒 `completed_missing`，个人记录与备份相同。提出的条件和处理：
  - 本地路径对有人工修订的库会拒绝，文档说法过头。文档已改准，是否扩展本地路径列为「待定问题」4。
  - 库已是最新时仍生成恢复点。`bootstrap.py` 改为先用两条只读命令确认没有待执行迁移且内容与包一致，一致就跳过恢复点；补单元测试。
  - 回滚后输出里留着「新增 N 行」。改为事务提交之后才输出；测试断言回滚时不输出。
  - 部署文档补 `prod-upgrade` 支持 `PULL=0`，回滚措辞改准。
- Docker PostgreSQL 16 完整演练（用户 08:15 启动 Docker 后进行）：第一次运行通过了镜像构建、首次完整部署、页面检查和全部快捷命令场景，停在演练脚本新写的移除步骤——脚本把 UUID 主键按文本比对，一行没删到（主控的脚本缺陷，不是升级机制的缺陷）。修正后第二次运行 08:50 通过：演练库按升级记录移除 105,799 行；`make prod-upgrade` 列出计划（部署摘要 → 镜像摘要，10 张表），预检、停应用、备份后补齐，日志为「新增 105799 行，已存在 0 行」，在 1GB 内存上限的应用容器里完成；各表行数与发布包一致；再次运行该命令以「没有待执行的基础包升级」退出，应用容器和备份列表不变；恢复升级前的备份时在临时库补齐。升级命令在本机 PostgreSQL 18 上实测内存峰值：预检 278MB，写入 332MB。演练结束后 Docker 内没有残留的容器、卷和项目镜像。
- 修正之后复验：`make test-deploy` 通过（部署单元测试 66 项，SQLite 上 29 项，3 项 PostgreSQL 专用跳过）；PostgreSQL 18 上 39 项全部执行通过（含初始化脚本的 10 项）；全量测试 1,418 项通过（19 项跳过，均为需要 PostgreSQL 的专用测试）。复验会话两次因子会话额度不足未能运行，「库已是最新不再生成恢复点」由主控在导入前备份的克隆上实机复验（第一次 `completed_missing` 且建 1 个恢复点，第二次 `unchanged`、无新恢复点、库文件摘要不变），按仓库规范标「仅自验／待独立验收」。独立复验和全量测试结果见 VALIDATION.md。
