# 科学实验室亲子升级

## 基线、问题和边界

mingyueshi/Study 的 main、d30d02a 上已有未提交的伟大工程改动，按路径保留。/science/lab/ 由 catalog.study_courses 和模板 study_topics/course.html 加载，脚本从 content_sources 经 build_study_topics.py 生成。合并 connections-data.js 后有 8 个主题、39 课，其中 9 课没有卡内图示。原 su4-1 图孔心 (446,103)，两条边缘光线偏离孔心并向外发散。音调课只有波形，所有例题同时露出答案。

保留 39 个 ID、深链接、搜索、打印、速查、诊所、原 scibook_v1、单独电磁侧栏及其他专题的共用播放器。不改数据库、权限、生产或伟大工程的任务文件。不启用中文朗读，不自动播放声音。手动步进、按需揭晓、键盘可用，示意与实测分开。

## 顺序和分工

1. 先校验数据结构，再写内容与交互。光学组负责小孔、影子和静态回退，可改 sci-figures.js。观察组负责 su7-3、su7-4、su7-5 三种记录与对比。设计组负责 su3-1、su3-4、su8-3 的力、参照物和材料选择。各组只在 content_sources/sci-<组名>[-data].js 和 sci-<组名>.css、content_sources/test/test-sci-<组名>.js、scripts/test_sci_<组名>.cjs 内独立工作，光学组例外如上。组名依次为 optics、field、design。禁止各组写生成物。
2. 模块以经典脚本提供 window.SciOptics、SciField、SciDesign。html(lessonId) 返回独立 HTML 字符串，不支持的 ID 返回空串。optics 由 lightRay() 内调用，其他由主控 pointCard() 调用。每次换页前主控调用可选 dispose()，渲染后调用可选 mount(cards)。禁止共享全局命名冲突。所有模块使用原生按钮、表单和局部 class，静态图保留可读画纸。无自动循环。
3. 主控维护其他三个缺图点、声音对比、全部 39 课猜想与提示、换位、讲解、主题入口及目录、模板、生成器、Makefile、文档及集成测试。生成一次后逐路径核查。防范连续重绘丢记录、声音跨页、课堂提前泄题、侧栏或打印回归。若模块加载失败保留原卡片。回退仅撤本次源与相应生成物。
4. 验收覆盖几何不变量、八主题全部知识点、预测和讲解、旧链接、搜索、手动标记、窄屏、减弱动效、存储失败与打印。执行源校验、生成一致性、前端与隔离 Django 测试，并在真实浏览器回归后由独立会话只读验收。

## 进度

工作区基于 main 的 d30d02a，未提交。观察组另负责独立的 sci-listen.js、sci-listen.css 及对应 Node 测试，主控将试听嵌入原音调课并接入滑杆。光学组交付后由主控串行修改 sci-figures.js 中其他图示。源文件、生成器、课程模板、学习广场文案和维护说明已同步。试听为课内主动播放，观察手册按本机当前读者隔离，未写入日常数据库。没有待定业务决策。

## 集成与独立验收

- 主控从学习广场进入，实际验证 39 课、原 scibook_v1 标记、搜索和同锚点返回、脱离外网、单课及打印、原电磁侧栏、试听停播和记录恢复。浏览器脚本见 scripts/test_science_family_browser.cjs，覆盖 320、390、820、1360 像素宽度与禁用音频、存储、缺亲子数据。跨课链接已在测试中核对鲸歌和港珠澳大桥的地址。
- 独立会话在 Chromium 和 WebKit 的访客上下文巡检全部课程，检查 320、375、768、1366 像素、大字和深色模式。各自穷举 1170 组模拟小孔参数，光线过孔心、上下倒像和缩放关系通过。另查静态回退和触屏模拟、影长、试听启停、示例与实测隔离、单课及打印恢复、学习标记、速查、诊所、原电磁侧栏。Chromium 导出 A4 单课两页，已检查页文。
- 首轮发现摩擦力描述与起跑示例冲突、缺亲子数据时提示提前展示解析，已修复并独立复验。原 SVG 外的箭头定义无效，现改为图内箭头。修正探究流程、静电、光合等方向。动物分类图的重叠改为两组共十张翻卡。独立复核键盘翻卡、打印及还原、320 像素下放大图示局部横向滑动和恢复，均通过。
- 范围限本地。未使用登录账号、物理手机、扬声器或实体打印机验收，未提交、推送或部署。

## 最终本地检查

- make test-content-sources、make check、git diff --check 通过。scripts/build_study_topics.py --check 核对 1391 个文件，无待同步项。
- make test-frontend 共 441 项通过，0 失败，0 跳过。隔离 SQLite 环境运行 manage.py test catalog.test_study_topics science 共 59 项通过。
- scripts/test_science_family_browser.cjs 在 Chromium 和 WebKit 的轮答、光学、试听、动手操作、全课布局及失效回退六组检查全部通过。只使用新访客上下文和本地 GET 请求。
