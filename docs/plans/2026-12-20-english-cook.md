# 同样是做土豆，英语怎么说？

## 基线和目标

main 已本地提交 1a69dbc 指路专题、f8fdcd7 升级记录，工作区干净。四下第一单元《职业歌谣》与第三单元《才艺歌谣》都有 cook，前者说职业，后者说本领。第一单元词卡还有 bake。新增 /english-cook/「cook、boil、steam、fry、bake，厨房里的英语」。开篇五词速查，区分厨师和烹饪，观察同一种食材用水煮、隔水蒸、油煎或进烤箱的区别，延伸到点菜、词形与句法。保留已有专题、学习记录和阅读设置。示意图和自编例句区别于课文，知识不设年级上限。

## 接口与分工

1. 主控负责 grammar/cooking.py、content_sources/english-cook.json、主模板与样式、#kitchen 土豆的四种做法剖面互动、#reading 两首课文原句和教材词卡，四处入口、整页与浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。五词顺序 cook boil steam fry bake，每词四种词形。六组辨析 job (cook, cook) 人与动作、method (cook, bake) 统称与具体做法、water (boil, steam) 水里和水上、eggs (boil, fry) 煮蛋煎蛋、bread (steam, bake) 蒸馒头和烤面包、heat (boil, boil) 人烧水和水沸腾。
2. 实景组只维护 static/english_cook/photos/ 和 content_sources/english-cook-photos.json。十五张真实照片，ID 为 cook 厨师在工作、pot 锅中水煮食物、steamer 蒸具中有食物、pan 油煎或炸食物、oven 食物在烤箱中、eggs 水煮蛋、fried 煎蛋、buns 蒸包子或馒头、bread 烤面包、potatoes 生土豆、baked 带皮烤土豆、water 沸水、soup 汤、dumplings 饺子、cake 蛋糕。核对实景、原始页、作者和许可，可复用已署名照片。
3. 菜单组负责 grammar/cook_menu.py、grammar/test_cook_menu.py、content_sources/english-cook-menu.json、templates/english_cook/_menu.html、static/english_cook/menu.js 和 menu.css。prepare_menu(photos) 返回 menu。#menu 从厨房动作到菜单，通过 eggs、fried、buns、baked 四张实景，把动作与菜名对应起来，注意过去分词放在食物前，覆盖 boiled egg、fried egg、steamed buns、baked potato。动词原形和菜单词形每组各一次选择共八次。支持深链、重试、键盘、点读、无脚本。
4. 练习组负责 grammar/cook_quiz.py、grammar/test_cook_quiz.py、content_sources/english-cook-quiz.json，以及 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 实景改错、7 听辨。五词各六题，覆盖二十种词形、十五张图、五词卡和六组对照。

## 风险与验收

烹饪总称和具体做法在同一句都可能成立，单选要明确需要哪层信息。区别厨师和厨具。照片仅提供语境，不能通过成品猜未必看得出的做法。讲语言，不安排实际操作。只改本课文件、入口、测试与文档，可按路径回退。不改共享校验、数据结构和权限。先校验后填充内容，隔离数据库回归、课程文件源检查、桌面竖屏和宽屏独立只读验收。覆盖四处入口、两项互动、图片与署名、主题和大字、原文定位、语音回退、无脚本、错题回看与订正。新专题留在工作区。

## 交付与验证

- 厨房专题已接入英语分类、语法总览、语法初认识和英语口诀。首屏五词速查，cook 与 steam 标明动词和名词。五张词卡、六组对照、二十条搭配、两组拓展。两首歌谣保留教材原句，bake a potato 标明是系统给教材单词配的拓展短语。十五张实拍中十一张新增、四张复用，均已核对署名、来源和许可，JPEG 完整解码与像素去重通过。
- 两项互动进度只保留在本页。用同样的土豆比较四幅剖面图，听辨另设“没说具体做法”，允许重听和显示英文。菜单八句完成后可以任选两道菜，点单句随菜名顺序改变，十二种有序搭配的英文、数量、中文和朗读文本均已实测。
- 隔离 SQLite 运行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，412 项中通过 409 项，因场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。四个脚本语法、文件空白、图标解析通过，升级记录快照与已提交历史共 314 条一致。
- Chromium、WebKit、Firefox 实测两种桌面布局及十七课速查、点读、拓展和三种主题。Chromium 额外实点四个入口，回归原有十二个动词专题 306 道题。独立会话在局域网服务上只读验收，竖屏和宽屏下的图示和听辨、菜单和点单、照片放大与署名、教材原文和相关链接、语音回退、三十题及十一个错题回看位置、返回焦点、订正、只练错题与无脚本阅读通过。
- 根据实拍将蒸、煎、烤的词卡首句分别调整为虾饺、香肠与小圆面包。缩短 cook 的速查释义，增加可点读的追问 How do you cook them?。更新后独立复验通过，三种引擎通过 `scripts/test_english_cook_browser.cjs` 的整课测试与 `scripts/test_english_overviews_browser.cjs`。末次仅调整本课速查释义的换行，三种引擎均单独复测本课速查。
- 点读与听辨使用模拟语音回调核对文本和不可用时的回退，未试听设备发音。按约定未测手机和极窄屏。新课未提交，未推送、未部署。
