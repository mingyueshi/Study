# 阅读侧栏布局

正文与目录、筛选或辅助资料组成左右布局时，统一默认右侧，通过顶部按钮切换左右，选择沿用教材与场景页的浏览器位置偏好。宽屏顶部提供「收起侧栏」，收起后保留窄条「展开侧栏」按钮，正文使用腾出的宽度；各类侧栏的折叠状态单独保存在当前浏览器。目录使用窗口剩余高度，搜索、筛选和进度等固定工具可以置于目录上方。窄屏默认收起并提供展开／收起入口，与宽屏折叠偏好相互独立；打印时隐藏侧栏。

## 已接入的页面

| 页面组 | 入口与侧栏 |
|---|---|
| 教材与英语基础 | 语文教材、数学教材、音标、语法速查章节页、非英语教材目录、知识内容页学习记录 |
| 英语专题 | 日常用语、不规则复数、英语代词各课、英语时间线、英语造句实验室、比一比、英语小商店、英语口诀、go 出门指南、in、on、at 时空指南、look、see、watch 都是「看」、good、nice、well、fine、great 的用法、cut、slice、chop、dice、peel 的用法、melt、freeze、dissolve、evaporate、condense 的用法、rise、raise、fall、lower、drop 的用法、pour、fill、spill、empty、flow 的用法、open、close、lock、turn on、turn off 的用法、buy、sell、pay、cost、spend 的用法、leave、arrive、wait、catch、miss 的用法、cook、boil、steam、fry、bake 的用法、walk、turn、cross、pass、stop 的用法、tidy、clean、wash、wipe、sweep 的用法、plant、grow、pick、harvest 的用法、win、beat、lose、tie 的用法、do、make、build、create 的用法、learn、study、teach、practice 的用法、look for、find、find out、search 的用法、look、sound、smell、taste、feel 的用法、put on、wear、take off、dress 的用法、borrow、lend、keep、return 的用法、bring、take、carry、fetch 的用法、say、tell、speak、talk 都是「说」、don't、didn't、not、no 都是「不」、词以类聚（拼写家族、词根词缀树）、英语单词思维导图 |
| 数学与语文 | 数学公式、图形运动实验室、三角形内角和各课、数学家的故事详情、病句医院、错别字诊所、题库练习设置、奥数挑战首页、错题本、作文坊、对联工坊、标点符号实验室、修辞手法馆、近反义词迷宫 |
| 成语 | 典故馆、词典详情关联场景、看释义猜成语、表情猜猜看、成语配对、成语接龙 |
| 古诗词 | 主题首页与详情、四季、地图、飞花令（令字与诗单集中在同一侧） |
| 历史与地理 | 知识目录、知识卡辅助资料、历史双轨时间轴、地理图谱各站、中国与世界动植物地图工具 |
| 查证与跨学科 | 未解之谜研究所和科学流言粉碎机的查找入口、二十四节气馆、时间的故事、货币与贸易、伟大工程、能源与环境、世界文化遗产遗产详情与猜遗产 |
| 其他专题 | 天文、文学、科学与汉字演变课程目录，人类起源学习站、人体奥秘站、多音字目录 |

人类起源首页和五个学习站共用阅读侧栏，将考察路线、本页目录和相关专题分别折叠。侧栏默认在右，可切到左侧。宽屏的折叠状态在首页与五站间共享，小于 900 像素时默认收起，选择本页小节后将焦点交给正文。正文采用单列，迁徙地图与年代说明上下排列。

英语教材、场景单词和场景成语共用侧栏与位置偏好；三类页面各自保存折叠状态，教材的单词和课文视图共用同一状态。折叠和展开保留搜索及设置。英语教材和场景单词同时保留朗读进度。收起侧栏后，正文工具条复用原播放器的连读、暂停和停止操作。词卡和篇目锚点根据工具条实际高度留出顶部间距。指向侧栏内部的锚点会自动展开侧栏。双栏正文、概念对照、地图内浮动地点卡、示意图与编辑预览按原有内容编排呈现。

## 接入与维护

共用资源在 `static/sidebar-layout.js` 与 `static/sidebar-layout.css`，由 `base.html` 加载。注册表明确指定布局容器、直接子级侧栏、适合阅读的宽度、切换为窄屏的宽度和需要固定在上方的工具；生成页面使用注册表接入，无须修改生成物。

新页面也可以声明 `data-sidebar-layout=".my-sidebar"`，通过 `data-sidebar-width`、`data-sidebar-breakpoint` 和 `data-sidebar-fixed` 指定宽度、窄屏断点和固定工具选择器。侧栏与正文须为该容器的直接子级。组件只移动已有 DOM 节点，保留事件与表单值；动态生成或替换的侧栏会自动接入。节点移除时释放尺寸监听。

注册的侧栏默认支持宽屏折叠，按侧栏选择器生成独立的浏览器存储键。可用 `data-sidebar-collapse-key` 指定稳定的折叠状态存储键，并用 `data-sidebar-label` 指定按钮中的名称；有特殊需要时可显式设置 `data-sidebar-collapsible="false"`。隐藏侧栏时会把其中的键盘焦点移回操作按钮，按钮使用 `aria-expanded` 和 `aria-controls` 说明状态。页面动态重绘时恢复同类侧栏的折叠状态。

侧栏按钮的最小高度为 44 CSS px。屏幕宽度跨过布局断点时，若聚焦的侧栏按钮或内容随布局隐藏，焦点会移动到当前可见的侧栏按钮。侧栏内的书签会展开当前布局的侧栏，保留另一种布局的折叠状态。

首页、主导航各页和专题页共用窗口页边距，页头、正文工作区与页脚在宽屏下对齐。正文段落和演示图仍可按内容设置合适的行长和比例。

启动本地服务后，可运行 `node scripts/test_sidebar_layout_browser.cjs http://127.0.0.1:8012 chromium` 验证这些行为和跨专题的位置偏好。测试需要 Playwright 和对应的浏览器。可将浏览器参数改为 `webkit`，也可通过 `PLAYWRIGHT_MODULE` 指定本机已有的 Playwright 模块。

验证时检查首页、详情、带参数深链接，以及左右切换后的目录滚动与输入状态，覆盖约 390、820、1920 和 3440 像素宽度。
