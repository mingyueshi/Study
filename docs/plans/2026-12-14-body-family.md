# 人体奥秘站亲子共学

## 基线与目标

mingyueshi/Study 根目录 main 2babc70，开始时工作区干净。学习广场科学入口经 science/urls.py、science/body.py 和 templates/science/body/ 读取 content_sources/human-body.json，静态资源直接从 static/science 加载。8012 的 /science/body/ 返回 200。test-human-body.js 基线通过。原有 12 课，前六课有过程播放器，后六课主要是三段文字与图库。已有四种图层、器官定位、18 幅图、36 道自测及脉搏手册。

在每课提供可轮流猜、操作、看证据、换位讲解的任务。用三条生活路线连起全部课程，家长可以按站走，也可以单独选课。保留原有 slug、题号、锚点、图示、无脚本讲解、学习足迹、阅读侧栏、动效设置和脉搏记录。屏幕示意只讲原理，避免诊断、身体数值采集、强迫活动和生物操作。保留本地资源与参考出处，无新远程依赖、后台写入或权限变更。回退按本任务源文件或片段撤回，不删除访客的浏览器记录。

## 分工与依赖

1. 主控负责结构校验后补主 JSON 的三条路线、每课轮答和家长引导。维护 Django、模板、导航、首页、body-family.js 与 CSS、课堂发现册、引导和测试、文档。保留原课名与实验链接。在主画面上方放精简的轮答，在操作区下方放证据和复述。后六课将画面前置，保留原文字图解、图像和自测。
2. 独立模块均在 static/science 下使用 body-组名-data.js、body-组名.js、body-组名.css，组名为 exchange、rhythm、frames。按组按需加载，只挂载本组的 [data-body-activity="课程slug"] 空容器，脚本 defer 自启动。组内先补 content_sources/test/test-body-组名.js 校验，再写数据与互动，各自维护 scripts/test_body_组名.cjs。画面内标注简化条件与观察反馈，用按钮及键盘可操作，按阅读栏宽度响应，无自动播放。其他文件由主控处理。
3. exchange 组完成内分泌、泌尿和营养课，rhythm 组完成免疫、皮肤和睡眠课，均以不同的互动插画展示因果或路径。frames 组负责前六课过程演示的定格取证和对照游戏，可改 static/science/body-process.js 并维护原过程测试，不改模板。主控把前六课的容器插入 interactive.html 播放器后，后六课插入 detail.html 的正文首部。整合后主控进行浏览器测试，独立验收由未实施的会话只读复查，失败交回修复再验。

## 验收条件

从学习广场、专题与详情访问，走完路线和实际操作，检查讲解、订正、记录与恢复、无存储、键盘、减少动效、打印以及窄屏和桌面。回归原播放器、图库、定位和自测。用隔离访客和隔离 SQLite；不改日常数据库，不提交或发布。无待定项。

## 进度

已完成只读核查及接口约定。
三组互动模块已接入。exchange 组增加 scripts/test_body_activities_browser.cjs，覆盖 12 课实际操作和窄屏。主控负责 scripts/test_body_family_browser.cjs 的路线、亲子轮答、手册和兼容性检查。

看图窗口打开后会覆盖原图的两条线索。主控在既有 body.js 和 detail.html 沿用每张图的 clues、原始链接和版权说明，在窗口内轮换观察任务、放大和还原，继续支持关闭后回到原图。

## 交付与验收

基于 2babc70 的本地工作区，三条路线、12 课、接力赛与发现册已整合。原感官课改用纸上苹果线索游戏。前六课的定格题对应原动画时刻，后六课的互动不收集个人健康数据。18 幅图可切换亲子线索和放大区域。同步了[课程文件源](../../content_sources/README.md#人体奥秘站的亲子活动)、README、学习动效及[回归命令](../local-development.md#回归检查)。

- 通过。make test-content-sources、make test-frontend（498 项通过，零失败、零跳过）、脚本 node --check、git diff --check 及新增文件空白检查。Django 直接读取主 JSON，无专题生成物。
- 通过。隔离 SQLite 下 make check 与 manage.py test catalog.test_study_topics science --noinput，60 项通过。
- 通过。本机 8012 的 Chromium、WebKit 临时访客分别执行 test_body_family_browser.cjs、test_body_activities_browser.cjs、test_portrait_learning_browser.cjs。覆盖广场入口、三条路线全程、接力订正、轮答、12 课互动、24 个定格及回原图、18 幅看图任务、旧自测与脉搏记录、发现册、禁用存储、无脚本、深色大字和 320 至 1280 像素。用屏幕打印样式检查卡片内容，独立验收另核对实际 PDF。
- 独立验收通过。复查中新发现无脚本时部分入口指向空容器，现已隐藏不可用项并在末站保留静态复述和返回路径。减少动态模式下放大可能先读到旧尺寸，已取消这处尺寸过渡。修复后独立访客复测 12 课及三条路线、四种图层、七道定位、36 道题、原播放器、反应和盲点活动，复核 PDF 不带出脉搏记录。大屏和 320 像素模拟触屏逐幅核对 18 幅图的比例、两条线索、放大定位、还原和切换，无遗留失败。
- 未验证实体手机、实体打印、全部外部链接和生产环境，未做独立医学审校。未提交、推送或部署。
