# 微生物·看不见的世界亲子升级

## 基线与目标

mingyueshi/Study 根目录 main d30d02a，工作区保留已完成的伟大工程、科学实验室、物质实验室改动。启动前专题 1403 项无漂移，8012 的 /science/microbes/ 返回 200。课程来自 catalog.study_courses、templates/study_topics/course.html、content_sources/microb* 和 scripts/build_study_topics.py。5 室 21 课，已有五级缩放、6 道挑战及洗手三组记录。原图为主，答案随课文直接展示，洗手引导涉及家庭培养，部分尺度和免疫表述过于绝对。

保留课程与图示 ID、#lesson-mmX-Y、速查、侧栏、搜索、资料入口、学习标记 microbebook_v1、缩放挑战 microbe_scale_v1 与洗手笔记 microbe_handwash_v1。升级为可以轮流猜、看图验证、复述、拓展的亲子活动。只提供成图、概念和虚拟观察，不提供取样、培养、发酵制作、微生物操作或疗法指导。无新远程运行依赖、数据库或权限变化。回退按本任务源与对应产物或共享文件片段撤回，保留本地记录。

## 分工与验收

1. 主控维护计划、模板、课程入口、生成器、微生物课文及原图、亲子轮答与路线、第一室和第三室互动、集成测试和文档。内容和交互分离，先补结构校验再写新数据。第一室从一滴水的虚拟视野到分类证据，第三室由食物成品和变化线索解释现象。
2. 并行分工仅操作各自源文件。第二室组负责 content_sources/microbe-scale-data.js、microbe-scale.js 和新增 microbe-optics-data.js、microbe-optics.js、microbe-optics.css。第四室组负责 microbe-defense-data.js、microbe-defense.js、microbe-defense.css。第五室组负责 microbe-habits-data.js、microbe-habits.js、microbe-habits.css。三组各自维护 content_sources/test/test-microbe-组名.js 与 scripts/test_microbe_组名.cjs。组名为 optics、defense、habits。接口为 window.MicrobeOptics、MicrobeDefense、MicrobeHabits 的 html(lessonId) 和 mount(cards)，可选 dispose()。无对应活动时返回空串。mm2-4 继续由原缩放图示挂载。主控去掉旧洗手脚本分支，只留静态后备。
3. 生成后从实际课程入口检查所有课、按钮与键盘、首次和订正、跨室跳转、旧记录恢复、禁用存储、窄屏和打印。使用隔离访客、隔离 SQLite、内容源与 Node 测试。由未实施的独立会话只读验收，问题交回再验。未实测设备和生产边界单独报告。

## 进度

已完成整合。第五室组另交付 microbe-art.js 的 12 种插画，第四室组另交付 microbe-food.js 和 scripts/test_microbe_food.cjs，第二室组负责 scripts/test_microbe_rooms_browser.cjs。主控维护图鉴、家庭活动及全课测试、模板、学习广场入口、源与生成清单。独立验收人员未参与实现。同期其他专题与英语的修改留在工作区。

- 5 室 21 课均有亲子猜想、互动图解、证据、换位任务、分级提示、家长讲解和两栏观察手册。三条路线各三站，可继续到五室接力赛。已同步[课程文件源](../../content_sources/README.md#微生物的亲子活动)、README、动效及[浏览器回归命令](../local-development.md#回归检查)。
- 新增本浏览器 microbe_notebook_v1，原三类记录继续使用原键。洗手比较改用预绘亮片，区分旧猜想和亮片猜想。缩放图按代表值计算标尺，支持固定一站对照。身体防御课家长讲解可直达人体奥秘站免疫课。

## 验收

基于 main d30d02a 的本地工作区，未提交和发布。

- 通过。make study-topics-data 后由 scripts/build_study_topics.py --check 核对 1417 个文件，需同步 0 个。微生物源、脚本和生成 JS 均经 node --check。make test-content-sources 通过，make test-frontend 共 484 项通过，无失败或跳过。git diff --check 通过。
- 通过。隔离 SQLite 配置下 make check、manage.py test catalog.test_study_topics science --noinput 共 59 项测试通过。未写入日常学习库。
- 通过。本机 8012 的 Chromium、WebKit 临时访客均跑通 test_microbe_family_browser.cjs、test_microbe_rooms_browser.cjs 和 test_portrait_learning_browser.cjs。覆盖从学习广场进入、21 课操作、三路线与接力、键盘、只看本课、搜索、速查、手册、打印前后状态、旧记录和禁用存储。含 320、390、768 宽度检查，另抽看深色大字号。
- 独立验收通过。对方在双引擎从实际页面走查路线、轮答、手册、标记和窄屏，另在 Chromium 核查旧记录和其他互动。键盘焦点泄露首票、食品判断题印出后容易误读、速查文案与实际操作不符三项均已修复并复验。已从 A4 PDF 核对食品安全提示先于判断问题。最后增量的入口说明、免疫课直达链接和禁存储标记另经独立 Chromium 复验。
- 未验证真机、实体打印、生产环境及全部外部参考资料的可达性。课程和互动不依赖外站。无待定问题。
