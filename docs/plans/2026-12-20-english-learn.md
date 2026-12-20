# 学、教、练和学会

## 基线和范围

main 已提交寻找专题 23eebdf 及升级记录 b783bbc，基线干净。在 /english-learn/ 比较 learn、study、teach、practice。四上 4a-u1-d2 谈学游泳，四下 4b-u3-d3 有公鸡教小鸡唱歌，4b-u5-d2 谈学写汉字，4b-u2 词表收 practise。开篇速查，教材与自编材料分开，补充英美拼写、学科与技能、得知消息和教自己等用法。保留原有路由、教材、点读、阅读设置和学习记录，只读无迁移。

## 协作与接口

1. 主控维护 grammar/learn.py、主课 english-learn.json、入口、模板、实景钢琴与可操作琴键 #keys、课文和整页测试。复用 VerbTopic，依次为 learn、study、teach、practice，过去式 learned、studied、taught、practiced。六组对照按顺序是 subject (learn, study)、result (study, learn)、roles (teach, learn)、skill (learn, practice)、coach (teach, practice)、news (learn, study)。主控先建立校验再写源。
2. 照片分工只写 static/english_learn/photos 与 content_sources/english-learn-photos.json，沿用实景及署名约定。12 个 ID 为 piano 钢琴键、swim 游泳、bike 骑车、guitar 吉他、teacher 老师授课、books 看书学习、map 地图、writing 书写汉字、basketball 篮球、chess 国际象棋、classroom 教室、bird 鸟。优先清晰、适合主题的实景，核对图注、来源和许可，尽量能看到钢琴上两黑键和三黑键的规律。
3. 句型分工只写 grammar/learn_skills.py、grammar/test_learn_skills.py、content_sources/english-learn-skills.json、templates/english_learn/_skills.html、static/english_learn/skills.css 和 skills.js。以 swim、bike、guitar 为三种本领，三种句型 learn to swim、teach me to swim、practice swimming 等。prepare_skills(photos) 提供 skills，#skills。可点读、拼句或选择，避免语意两可、无脚本可读。
4. 练习分工只写 grammar/learn_quiz.py、grammar/test_learn_quiz.py 与 content_sources/english-learn-quiz.json。prepare_quiz(photos) 使用 verb_quiz，12 填空、6 实景改错、6 听辨，每词六题。覆盖四卡、六组回看与十二张图。避免语境里不同答案都成立，不能把英式拼写当错项。
5. 以上三项分工可并行。练习分工在完成校验后同步五份既有说明文档。主控维护学习广场、语法总览、语法初认识与英语口诀入口。不修改共享组件的已有行为。

## 风险、验收与回退

不把 study 与 learn 分成绝对的过程与结果，明确课程示例使用美式拼写。实景支持观察，琴键按实际黑白键关系绘制，展示不同八度并检验迁移。隔离 SQLite 测试和内容校验，桌面竖屏 1080×1920 和宽屏 1920×1080 实访入口、琴键、句型、课文、错题回看与无脚本。独立会话只读验收。撤回本次文件和入口即可回退，无待定项。

## 交付和验收

- 新专题留在工作区。学习广场、英语分类、语法总览、语法初认识和英语口诀均可进入。开篇四词速查之后，用真实钢琴照片、不同起点的琴键示意图和五句英文完成观察、示范、练习与独立辨认。观察时先读 I'm studying，核对后再读 I studied。游泳、骑车、弹吉他共九句，再读六组对照、16 条搭配、三篇原课文和一张教材词卡。附两组拓展和 24 道练习。十二张照片逐张核对作者、许可、画面及图注。
- 隔离 SQLite 下执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，339 项中 336 项通过。场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。当前 308 条升级记录与已提交版本一致。
- 本机局域网开发服务使用 Chromium、WebKit、Firefox 跑通 `scripts/test_english_learn_browser.cjs` 与 `scripts/test_english_overviews_browser.cjs`。验证 1080×1920 和 1920×1080 两种桌面布局、十一份速查与拓展、照片、键盘和鼠标操作、误选、重置、词组筛选、深链接、三处课文原句及词卡定位、24 题与错题回看、关闭脚本阅读。Chromium 另实访四处入口，完成既有说、拿、借还、穿戴、五感和寻找六课共 150 道练习及错题重练。
- 独立会话在两种桌面尺寸下通过三个主题、入口、图文、两组互动、教材、错误回退及错题订正的只读检查。按反馈把自学例句扩为 I taught myself 和 he taught himself 对照，再核对观察时态。主控另查深色截图时发现通用配色会将示意图黑白键反转，已将教学图原色固定在本课，并加入三主题计算样式回归。三浏览器复测通过。独立会话再按两种桌面尺寸、三个主题逐一复查示范和练习截图，黑白键颜色、定位、误选提示和重置均正确。
- 点读由模拟接口核对英文文本、朗读失败与听力稿回退，未试听设备音频。按约定未测试手机和极窄屏。未推送或部署。
