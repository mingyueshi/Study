# 回来时还在这里左转吗？

## 基线和目标

main 已提交整理和清洁专题 3d231e0 和升级记录快照 78bc595，工作区干净。新增 /english-directions/「walk、turn、cross、pass、stop，听懂路线，学会指路」。四上第六单元出现直走、左转、右转、过马路、停下等表达。通过一条能往返的自编路线，从行进者的朝向理解左右，比较沿着走、横穿、经过和停下，学习把口令变成叙述。以五词速查开篇，不设年级上限。保留原有目录、教材链接、点读、阅读设置与学习记录。

## 分工和接口

1. 主控负责 grammar/directions.py、content_sources/english-directions.json、主模板、样式、#route 往返指路地图、#reading 四上三篇教材原文、四处目录和入口、整页及浏览器测试。复用 VerbTopic，导出 TOPIC、DATA_PATH、FORMS、FAMILY、VERB、PAIRS。动词顺序 walk turn cross pass stop，每词 4 个词形。六组对照 along (walk, cross) 沿着和横穿、bridge (cross, walk) cross 和 walk across、corner (turn, turn) 左右、past (pass, walk) pass 和 walk past、pause (pass, stop) 经过和停下、purpose (stop, stop) 停下做另一件事和停止原先动作。
2. 实景组只维护 static/english_directions/photos/ 和 content_sources/english-directions-photos.json。15 张实拍，path 步行小路、corner 路口、crossing 斑马线、bridge 桥、river 河流、park 公园、school 学校、library 图书馆、museum 博物馆、bakery 面包店、fountain 喷泉、bus 公交站或公交车、station 火车站、gate 大门、sign 指路牌。核对实景、原始页、作者和许可，可复用站内已署名素材。建筑优先外景。
3. 句型组负责 grammar/directions_report.py、grammar/test_directions_report.py、content_sources/english-directions-report.json、templates/english_directions/_report.html、static/english_directions/report.js 和 report.css。prepare_report(photos) 返回 report。#report 把英文指路口令转为第三人称一般现在时介绍和过去式回述。选取 cross、pass、stop 三个动词，三张实景分别用 crossing、bakery、fountain。每组两句可操作共六句，关注 -es 和 stopped。支持深链接、切换、重试、点读、键盘、无脚本。
4. 练习组负责 grammar/directions_quiz.py、grammar/test_directions_quiz.py、content_sources/english-directions-quiz.json，另负责 README.md、content_sources/README.md、docs/local-development.md、docs/sidebar-layout.md、docs/system-design.md。prepare_quiz(photos) 复用 verb_quiz，15 填空、8 实景改错、7 听辨。五词各六题，覆盖二十种词形、十五张图、五词卡与六对照复习。

## 风险与验收

图片展示词义，地图为自编示意图，独立于教材原文。turn 依行走方向，不能固定为屏幕左右。保留课文含两个目标词的原句。注意动词、介词用法和多解情境，单选不能把可接受答案当错项。不提供现实交通导航。结构校验先行，不改公用校验和数据库，撤回新文件和上述入口、测试与文档可回退。隔离库、内容检查、桌面 1080×1920 和 1920×1080 及独立只读检查，覆盖四处入口、地图路线、句型活动、教材深链接、主题与大字、照片、无脚本阅读、语音回退、错题回看和重练。新课暂不提交。

## 完成和验收

- 新专题已接入四个入口，目录和正文以五词速查开篇。含五张词卡、六组辨析、二十条搭配、三篇课文中的七句原文、两组拓展和三十道练习。十五张实景照片有十张新增、五张复用，均附出处、作者和许可，JPEG 解码和去重通过。两条路线共用一张自编示意图，转弯口令依行进方向计算。
- 隔离 SQLite 执行 `manage.py test grammar catalog.tests learning.tests words phrases --noinput`，399 项中通过 396 项，因场景词库为空跳过一项，依赖 PostgreSQL 行锁跳过两项。`make test-content-sources` 通过 649 项断言。四个脚本的语法、图标、文件空白及 313 条已提交升级记录检查通过。
- Chromium、WebKit、Firefox 通过 `scripts/test_english_directions_browser.cjs` 和 `scripts/test_english_overviews_browser.cjs`，覆盖整课流程及十六课速查和拓展。Firefox 对根 SVG 缩放的处理不同，改为从屏幕坐标换算回地图坐标后复测，逐步核对箭头朝向、落点和轨迹。三种引擎另在正常动效下验证往返转弯和过桥。Chromium 还实测了四个相关链接和含新课在内的十二个动词专题共 276 道题。
- 独立会话在本机通过局域网服务只读验收通过，覆盖英语分类、语法总览、语法初认识、英语口诀四个入口，桌面竖屏和宽屏、三种阅读配色和大字，往返各七步、误选、回退、中途切换和重走，三图六句复述、照片放大与署名、课文定位、三十题及十一个错题回看目标、返回焦点和无脚本阅读。提亮暗色选项并调整到达后的焦点后独立复验通过，两种屏幕下均可从第一句起按顺序点读七句。
- 语音接口用模拟回调核对口令、复述、听辨和不可用时的文字回退，未实听设备发音。按约定未测手机或极窄屏。新专题留在工作区，未提交，未推送或部署。
