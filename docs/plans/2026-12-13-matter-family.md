# 物质实验室亲子升级

## 基线与边界

mingyueshi/Study 的 main 在 d30d02a。保留工作区中之前的伟大工程和科学实验室改动。开始前 scripts/build_study_topics.py --check 核对 1391 个文件，无漂移。/science/matter/ 由 catalog.study_courses、templates/study_topics/course.html、content_sources/matter-* 和生成器组成。现有五室 21 课、物质速查、10 种材料 45 组配对、pH 卡和反应观察表。原先选第二种立即展示结果，例题直接给出答案，部分酸碱解释过度简化。

保留 mu1-1 至 mu5-4、#lesson- 深链接、分段播放器、搜索、侧栏、打印、元素资料卡和原有 matterbook_v1、matter_mix_records_v1、matter_reactions_v1。所有实验为屏幕模型。无新服务、权限、远程依赖或数据库变更，不要求孩子实际混合、点火、品尝、触摸化学品。旧版本可按本任务路径撤回源和对应生成物。

## 步骤、文件与接口

1. 先写结构校验再改数据。混合组独立处理 matter-mix-data.js、matter-mix.js、新 matter-mix.css，保留 MatterMix.html()/dispose() 和原自动挂载策略，新增可选 mount(cards)，加入预判、对照、任务与发现记录。三态组处理 matter-phase-data.js、matter-phase.js、matter-phase.css，覆盖第一室四课。元素组同样处理 matter-elements-* 和 matter-elements.js/.css，覆盖第五室四课。路径均在 content_sources，各组可各写 content_sources/test/test-matter-组名.js 与 scripts/test_matter_组名.cjs，组名 mix、phase、elements。各自核查示意依据，避免重复交叉写文件和写生成物。
2. 三态与元素脚本暴露 window.MatterPhase、window.MatterElements，html(lessonId) 返回一段独立的活动区域，不支持则空串；可选 mount(cards)、dispose()。主控在 pointCard 优先取新图，回退到旧图。主控负责其余三室、21 课亲子猜想与换位讲解、例题提示、入口、原文与图示纠偏、旧记录、模板、生成器、文档、搜索和集成。保留溶解、过滤、燃烧的共享分段观察。使用原生键盘控件，减少动态时可手动观察，切页终止演示。
3. 从 content_sources 统一生成。核对科学性、亲子操作与防提前揭晓、重复混合与清理、缺存储、旧记录恢复、缩放与打印、链接和窄屏。按真实入口做双引擎访客检查、源校验、前端与隔离 Django 测试。由未参与实施的独立会话只读验收，问题交回修复后再验。

## 进度

已整合到 main 的 d30d02a 工作区。生成物从 1391 增至 1403 个，新增 12 份物质专题资源。保留既有五室、21 课、三处共享播放器和记录键。新增 3 条亲子路线、21 组轮答与换位任务、4 课三态、11 个操作模型、pH 对照、反应观察表及 4 课元素活动。混合实验台支持自由留样和 4 个对照任务。同步课程入口、生成清单、校验、测试与维护文档。无待定业务决策，未提交或部署。

## 验收记录

- 主控自验通过。运行 `make study-topics-data` 后，`.venv/bin/python scripts/build_study_topics.py --check` 校验 1403 个文件，0 项漂移。`make test-content-sources`、`make test-frontend`（463 项，其中物质模块 22 项）、`make check`、`git diff --check` 均通过。独立 SQLite 路径下 `.venv/bin/python manage.py test catalog.test_study_topics science --noinput` 通过 59 项。
- 本地访客入口通过。Chromium 与 WebKit 按[回归命令](../local-development.md#回归检查)实测 21 课、亲子路线、互动、深链接、搜索、单课、打印切换、旧记录与禁止存储。另测默认动效、混合中离开、字号与窄屏。Chromium 输出测试 PDF，检查分栏笔记、提示和讲解。共享科学实验室与竖屏回归均通过。
- 独立只读验收通过。初验发现一票后可无提示揭晓，已改成显式跳过并结束当轮。双引擎复验单票隐藏、双票揭晓、重新猜、三条路线、窄屏、记录及禁用存储。Chromium 逐组完成 45 组，刷新后仍 45/45。另复验盐田、观察记录卡、熄灭三种情境、分段观察和放大图示。主控在并行回归发现快速搜索会被迟到的跳转事件清除，已修复并加入回归，独立复核两引擎均能保留搜索且可再次跳转。
- 未验证手机真机、实物打印和生产环境。窄屏放大区已测局部横滚，移动 WebKit 模拟下方向键响应不稳定，未验证真机触摸。科学说明依来源和模型逐项调整，独立验收仅抽查代表性内容。
