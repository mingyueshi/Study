# 看起来、听起来、闻起来、尝起来和摸起来

## 基线和目标

main 本地提交 a275a47 为穿戴专题，32ad0d3 为升级记录。工作区已核对干净。四上 4a-u3-d3 问 Does it taste like ice cream?，四下 4b-u2-d2 说 I'm feeling better now. 新增 /english-senses/，用同一物品的不同线索选择 look、sound、smell、taste、feel，区分描述性质、打比方和实际动作。把体感、心情、提议和进阶语法也纳入，教材原句单列。只读页面，保留既有 ID、学习记录、点读和回看。

## 实施顺序与分工

1. 主控维护 grammar/senses.py、主课 JSON、入口和模板、观察互动、课文、主样式、共用组件和测试。共用动词专题可接纳五个词，四词页保持原样。先校验后录入。词形顺序为原形、三单、过去式和现在分词，smell 过去式用 smelled。六组对照的 ID 和词族为 evidence (look, taste)、aroma (smell, taste)、voice (look, sound)、touch (look, feel)、sample (taste, taste)、mood (sound, feel)。
2. 实景分工只写 static/english_senses/photos 和 content_sources/english-senses-photos.json。12 个 ID 为 apple、bread、cloud、bell、rose、soup、scarf、lemon、piano、stone、snow、ice-cream。照片需实际核对，附来源、许可和图注。
3. 句型互动分工只写 grammar/senses_like.py、grammar/test_senses_like.py、content_sources/english-senses-like.json、templates/english_senses/_like.html 和 static/english_senses/like.js、like.css。prepare_like(photos) 返回上下文 like，锚点 #like。五组对照直接接形容词或加 like 接名词短语。按词序用 cloud、bell、rose、soup、scarf。
4. 练习分工只写 grammar/senses_quiz.py、grammar/test_senses_quiz.py、content_sources/english-senses-quiz.json。prepare_quiz(photos) 复用 verb_quiz，主控按动词数配置 15、8、7 题，各词六题。词卡和六组对照均能回看。其余文档与浏览器测试主控跟进。以上三项按接口并行。
5. 接入学习广场、语法总览和相关章节、英语口诀。作答不依赖外网。共用代码回归旧版，避免错误归因或暗示仅凭照片能听见、闻到或尝出味道。

## 验收和回退

隔离库测试，实访桌面竖屏 1080×1920 与宽屏 1920×1080。核对速查、交互、照片、课文、听辨、回看、无脚本和旧专题。由独立会话进行只读验收，记录实测结果和未覆盖项。回退只需移除新课及本次共享改动，无迁移。

## 交付与验收

- 课程、12 张署名实景、两组五感观察、五组成对句型、六组对照、20 条搭配、两处教材原句与两组拓展、30 道练习已接通。学习广场、语法总览、语法初认识、形容词与副词、英语口诀均可进入。声音实验复用科学课 su4-5，原有四词课保留 24 题。新专题留在工作区。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，314 项中 311 项通过，空场景词库跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。升级记录 306 条与当前提交同步。
- Chromium、Firefox、WebKit 通过 `scripts/test_english_senses_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs`。在桌面宽屏与竖屏验证新课选择、误选提示、切组重试、照片、30 道练习与回看、无脚本阅读，逐句核对教材第一、二册的原文和声音实验落点。首轮脚本在课文尚未渲染完时读取列表，改为等待目标原句后，三引擎复验通过。九份速查、拓展、目录与三种阅读主题通过。Chromium 还实访五个入口，完成说话、拿取、借还、穿戴四个旧专题各 24 题和错题重练。
- 独立会话通过 Chromium 只读实测两种桌面布局、三种配色、大字号、键盘、深链接、无脚本、点读与语音失败回退、错题重练、科学实验和既有专题。首轮发现首题下方讲解透露答案、面包图注时序不清、键盘焦点贴近解析。改用独立例句，澄清观察顺序并增加留白。三处均在本地 8012 服务复验通过。
- 语音使用模拟接口核对英文与失败提示，未试听设备发声。按约定未测移动端或极窄屏。未推送或部署。
