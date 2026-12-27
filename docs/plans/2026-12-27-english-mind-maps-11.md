# 英语单词思维导图第十一批

## 起点与范围

main 的 `f9945c3` 已有[三十张导图](2026-12-27-english-mind-maps-10.md)和 226 个分支。由学习广场英语入口进入 `/words/maps/`，服务端读取并检查课程与照片，页面管理各轮练习。沿用稳定链接、阅读设置、分支音标、学习进度边界和两版打印。只做本地开发与验收。

- double 通过相邻的相同字母配对，再从英文里点出这一对的起点。关注少写一个字母的常见错误。
- sport 从运动员的动作、场地或目标联想到相应器材，也从特写猜运动。
- cook 形状和用途一起记。先看器具，想象把食材放进去可以做出什么，再根据成品反推工具。

## 顺序与分工

1. 三位素材协作者分别在独立临时目录挑选实拍，核实许可、作者和来源。主控核对图文、裁切与重复情况。
2. 主控先扩展 `words/mind_maps.py` 的配置与校验，再整合课程、照片、模板、练习、回归脚本和入口说明。每图 8 个分支、4 对搭档，复用回忆、拼词、补句、听音、盖图连线、拼写与口述。与 hidden 共用点击字母的反馈，保留原玩法。
3. 隔离 SQLite 和 Chrome 验证，含桌面宽屏、竖屏、大字、完整和填空打印。交由未参与开发的独立会话分别验收内容照片与实际操作，反馈问题后修复及复验。

## 风险与回退

留意多处双写、照片中同时出现器材和人物、器具可以做多种食物等情况，题干须限定线索，确保正反向可唯一判断。无需导入词库，不改表结构、积分或掌握状态。回退只还原本批课程、图片、相关程序、测试与文档。暂无待定问题。

## 完成情况

- double 把 sheep 和 wheel、moon 和 spoon、apple 和 pepper、doll 和 pillow 各连成一对。每个词只有一处相邻双写，同一列的四对字母各不相同。选对英文后可以点出所选词中的双写起点。比如 pepper 共有三个 p，点最前面的 p 显示 pe，点第四个字母会提示往左移，点第三个字母则标出 pp。点错会加入本页重练。服务端从原词计算双写片段，客户端与 hidden 共用定位、标记和恢复逻辑。
- sport 把网球、冰球、高尔夫球和射箭的动作照与球拍、冰球圆盘、球杆和箭靶特写配对。听音找图提示区分运动员和器材。cook 把烤面包机、搅拌机、烤箱和平底锅与各自的成品配对。用顶部的长槽和弹出动作区分烤面包机与烤箱，用做法限制联想题的答案。
- 三张图共 24 个分支，均有实拍、音标、双语例句和双向问题。现有 33 张图、250 个分支，228 道补句、188 道双向搭档、168 道拼写、144 道听音找图、60 对照片连线（其中 48 对可盖图）、72 道听音配对。入口、说明和延伸阅读已同步。
- 分支与中心词的音标按 Cambridge 的美式读音核对，例如 [wheel](https://dictionary.cambridge.org/pronunciation/english/wheel)、[pepper](https://dictionary.cambridge.org/pronunciation/english/pepper)、[archery](https://dictionary.cambridge.org/pronunciation/english/archery)、[smoothie](https://dictionary.cambridge.org/pronunciation/english/smoothie)。冰球运动和圆盘参见 [puck](https://dictionary.cambridge.org/dictionary/english/puck?topic=hockey)，烤面包的计量说法参见 [toast](https://dictionary.cambridge.org/dictionary/learner-english/toast)。
- [补充照片清单](../../content_sources/english-mindmaps-photos.json)增加 23 张实拍，原站提供的 960 像素 JPEG 共 3,886,026 字节，另复用 [win/hockey](../../content_sources/english-win-photos.json) 的 1280 像素冰球比赛照。全部核对原站 HTML、文件哈希、署名及许可。照片未做本地改绘。[青苹果](https://commons.wikimedia.org/wiki/File:AppleGreen.JPG)和[烤面包机](https://commons.wikimedia.org/wiki/File:ToasterElectric.JPG)原图宽 630 和 672 像素，站点提供的是放大版。[红甜椒](https://commons.wikimedia.org/wiki/File:RedBellPepper.jpg)的摄影者及公有领域标识依据 Commons，未能访问其引用的 NCI 旧图库。与基线比对确认旧 30 图和 173 条补充照片登记未改。全库 250 个分支的英文、来源链接和文件哈希分别不重复。

## 主控复核

- 隔离 SQLite 的 `.venv/bin/python manage.py test words catalog --noinput` 共 355 项，354 项通过，1 项 PostgreSQL 行锁测试跳过。`manage.py check`、`make test-content-sources`、两份 JS 语法与 `git diff --check` 通过。在隔离副本中用有词卡进度的游客和登录账号逐个访问深链，500 次访问、750 条查询，无数据写入，进度、积分与徽章不变。
- Chrome 分组执行 `scripts/test_english_mind_maps_browser.cjs`，1920×1080、1080×1920 各 33 图，66 组均通过。另用 7 种窗口与字号组合检查新图的布局、音标和读音按钮。实际操作 pepper，分别点过三个 p，反馈和正确标记均符合预期。
- 72 次搜索和 9 个关联入口通过。切换字号和窗口后，三图的目录选中项均在可视区域内。静音核对 15 次英语语音合成的开始和结束事件。三图完整与填空版各导出三页横向 A4，查看图片和链接、答案与例句的显隐，合并 PDF 留在本机输出目录。
- 本地预览 18569 已核对学习广场、三张导图、24 处音标和照片、样式及脚本。验收建议采纳后，double 的拓展题指向 wear 的 foot 词卡，点开可看到 one foot 与 two feet 的对照。两个本地预览服务的链接、全部 23 项专项测试及搜索和关联入口复验通过。
- 最终课程、照片清单、脚本、样式和模板 SHA-256 前缀依次为 `e40666a16895`、`175eb919426c`、`e61bdb23c5e0`、`1439b977df16`、`b0ad4a2b5ad2`。

## 独立验收

两位未参与实施的验收者分别检查课程素材与实际操作。内容建议已落实并由页面验收者复验。未发现阻断问题。

| 检查项 | 结论 | 证据 |
|---|---|---|
| 课程与实拍 | 通过 | 核对三个中心词和 24 个分支的中英、音标、译文、照片及 24 处补句。12 对联想题正反向可唯一判断，8 个双写词各有唯一的点击起点。逐张对照图片、来源页快照、哈希、作者及许可。 |
| 入口与关联 | 通过 | 从学习广场依次进入第 31 至 33 图，核对 24 张词卡、分支音标、搜索深链、键盘浏览。实点修订后的 foot 链接，打开了复数讲解。 |
| 双写与互动 | 通过 | 三图各完成 8 题双向选英文、8 题听音配对、8 题拼写、4 对盖图连线。点第二个字母、点其他错误位置、配错英文分别进入重练。8 词各漏写一个字母时，提示和光标均正确。切换、重练、按键和语音失败提示正常。 |
| 旧图与版式 | 通过 | 回归 hidden 全轮和 take 的回忆、拼词、口述。1600×1000 和 1080×1920 大字无重叠或横向溢出。六份打印样张均为单页横向 A4，填空版无答案或例句。 |
| 边界 | 未实测 | 已核对朗读请求与合成事件，未人工试听设备出声，未使用实体打印机。未测手机或生产环境。 |
