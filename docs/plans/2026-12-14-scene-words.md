# 场景单词的分级与常用搭配

基线 main 2babc70。工作区已有英语教材扩展和人体专题变更，保留。只读核对 46 个场景的 577 个词位与 words-data.js 原词一致。/words/ 由 words.services 读取固定词义和掌握记录，教材另有两个时间入口。现有英文词典来源限已导入词形。新内容为自编分级学习材料，按场景从生活用语过渡到学科及抽象表达，不宣称覆盖指定教材或考试词表。

1. 先补内容校验。content_sources/scene-english/ 每个 u-*.json 有 primary、junior、senior。primary 以原词为键，值为两组 [英文, 中文]。后两组各六行，每行 [英文, 英式音标, 词性及场景中文, 图示, 搭配一, 搭配二]。按 words-data.js 从 1 开始编号，第 1～13、14～26、27～39 个场景分别独立编写，主控负责 40～46、固定目标清单与跨文件查重。新增词形不重用原词。
2. 在原场景页按场景及已核对的固定目标和中文版本关联小学搭配，失效时隐藏。教材快捷入口沿用教材搭配。初高中拓展直接读取同一批文件，复用点读、连读、跟练与搜索。提供分级切换和遮挡练习。保持原掌握接口、学习目标和深链接，拓展练习不向正式词典、学习进度和奖励写入数据。日常库只校验，回退可移除文件和对应代码。
3. 验收覆盖数据与搭配、搜索与级别切换、播放队列与亲子跟练、撤回和同形词保护、链接定位、竖屏大字及手机适配。用隔离环境回归、浏览器截图，另由独立会话复验。无生产变更及待决事项。

## 完成与验收

- 已覆盖 46 个场景。新增初中、高中各 276 个词。小学及拓展合计 1,129 个词、2,258 条不同的双语搭配。新词含音标、词性、中文和图示。年和明天另取教材扩展，不重复计数。跨组查重后独立核对搭配，修订了空座问法、梨的品种、郁金香种球等译法。
- 页面默认小学，支持学段切换、中英文搭配搜索、点读与「练搭配」。原词按固定目标和中文版本过滤，复核失败时不提供搭配。新词参与共读、听拼和留练，练习限当轮，不写原进度或积分。未修改基础包和日常库。
- 通过 `node content_sources/test/test-words.js`、`node content_sources/test/test-scene-english.js`、`manage.py check` 与 `git diff --check`。并发跑浏览器时首次 `make test-frontend` 有一次文件级失败，单测文件单跑 72 项和全量重跑通过。隔离 SQLite 跑 `manage.py test words catalog.tests learning.tests phrases --noinput` 共 136 项，跳过两项 PostgreSQL 行锁和一项需真实词库的词树深链。单独在恢复基础包的临时库补测后者，发现老测试只取首个场景词 classroom，该词未入词树。改取词树与场景共有词并断言实际选中，补测通过。使用两名隔离账号真实保存小学掌握状态，验证刷新及跨账号隔离。
- Chromium、WebKit 的 1080×1920、1440×2560 和 390×844 通过 `scripts/test_english_family_browser.cjs`。独立验收逐场景遍历四档并核对全部词头、搭配与高亮。复验修复了手选搭配被深链接抢占以及窄屏学段栏被遮住的问题，WebKit 320 大字也通过。语音以模拟回调检查文本与顺序，未实听设备。截图存放在本机 `output/playwright/scene-words-20261214/`。
- 本批保留在工作区，未提交、推送或部署。

## 高中以上学段与居家物品（2026-12-19）

基线 main bb6e280，工作区保留对应词与时间分块的未提交改动。只读核对：小学 577 个词只能来自已导入的 primary-words 词典，自编词只能放在文件拓展学段；初中、高中每场景固定 6 词；居家物品只有床、沙发、冰箱、镜子、毛巾等少数词。

- 目标与边界：新增「高中以上」学段，46 个场景各 6 词。居家生活的我的家、卫生间与洗漱、服装、家务小帮手补充常见物品，常见的进初中，较少见的进高中以上，两个学段各 12–18 词。新词仍是自编场景拓展，只供共读、点读和练习，不建词典义项、不记掌握，不改基础包和日常库。
- 保留行为：小学词与掌握记录、学段切换保留场景、`?stage=` 与 `?word=` 深链接、时间分块、对应词、亲子共学与连读。
- 步骤：先改内容源校验，再改 u-*.json；后端读取新学段；模板学段栏、页面脚本与窄屏样式；更新回归脚本的词数和文档。
- 风险与回退：新词的音标、释义和搭配为自编，可能有用词或读音错误，需人工复核。回退时移除 college 数组、居家的扩展行和对应代码即可。
- 验收：内容源校验、words 等测试、前端脚本、亲子共学浏览器回归，多宽度截图检查学段栏。
- 结果（仅自验，2026-12-19）：新增 344 行，其中高中以上 308 词（含居家物品 32）、初中居家物品 36。初中 312、高中 276、高中以上 308，合计 1,473 词、2,946 条搭配。内容源校验拦下并修正了三处用不规则变化、一处与已有搭配重复、一处与旅行场景词头重复的行。`manage.py test words catalog.tests learning.tests phrases` 153 项通过，3 项 PostgreSQL 跳过；前端脚本 76 项、`make test-content-sources` 通过。
- Chromium 1080×1920、1440×2560、390×844 的 `scripts/test_english_family_browser.cjs` 通过，新增高中以上 6 词的断言，教室「全部」改为 34 词。无头 Chromium 在 1440、1074、390、320 宽检查：学段栏桌面一行、窄屏三加二，无横向溢出和页面错误；我的家初中 18、高中以上 18、全部 53 词，`?stage=college` 可直达。
- 未验证：本机未装 WebKit，Safari 内核未测；语音未实听；未做独立验收。未提交、推送或部署。

## 校园学习补常见词（2026-12-19）

基线同上，承接上一节的做法。用户要求给校园生活多补常见词，按同一规则处理校园学习的教室、书包与文具、学校场所、课程表：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 边界：只改这四个场景的 u-*.json、内容源校验和文档；学段栏、后端读取和页面脚本沿用上一节，不改基础包和日常库。新词仍是自编拓展，不记掌握。
- 分配：教室放班级生活词（班级、问题、举手、值日、成绩、课间、班长、贴纸、讲台、点名册），书包放文具和随身物品（卷笔刀、橡皮、回形针、午餐盒、雨伞、圆珠笔、活页夹、笔袋），学校场所放场所和人物（洗手间、旗杆、布告栏、跑道、校长、校训、奖学金），课程表放学科和学习用语（代数、书写、语法、词汇、加减乘除、背诵、听写、方程）。
- 风险与回退：同上一节，音标、释义和搭配为自编，需人工复核。回退时删掉这四个场景里追加的行即可。
- 结果（仅自验，2026-12-19）：新增 96 行。初中 360、高中 276、高中以上 356，合计 1,569 词、3,138 条搭配。内容源校验拦下一处用复数、一处与已有搭配重复的行。Django `words catalog.tests learning.tests phrases` 153 项通过，3 项 PostgreSQL 跳过；前端脚本 76 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过，教室「全部」为 58 词。无头 Chromium 在 1440、390、320 宽检查四个场景，无横向溢出和页面错误。未验证项同上一节，仍未提交、推送或部署。

## 默认学段改为全部与动物与自然补常见词（2026-12-31、2027-01-01）

基线 main 253ca13，工作区干净。用户要求场景单词默认显示「全部」，评估后要求先补动物与自然，承接前两节的做法。

- 默认学段：地址没有 `?stage=` 时由小学改为「全部」，`?stage=`、`?word=`、`?target=` 深链接仍按指定学段进入。只改 `static/words/words.js` 的默认值（脚本版本升到 13），学段栏顺序、「全部」下的页头与侧栏计数沿用原有呈现。浏览器回归的 `sceneStages` 改为先断言默认「全部」，再经 `?stage=primary` 走原有流程。
- 分配（八个场景各补初中 12、高中以上 12，都是 18 词，高中保持 6 词）：动物放 fox、wolf、bear、deer、snake 等常见野生动物和 cheetah、chimpanzee、cobra 等较少见的动物；宠物放 nest、treat、wag、hiss 等养宠用语和 aviary、muzzle、neuter 等；农场放 hen、rooster、goose、donkey、scarecrow 和 silo、manure、fallow 等；昆虫放 beetle、wasp、moth、cricket（板球）和 thorax、chrysalis、gossamer 等；海洋放 shore、seagull、seahorse、anchor、harbour 和 undertow、barnacle、tidal 等；花草与树木放 pine、oak、orchid、moss、fern 和 stamen、chlorophyll、foliage 等；大自然与山河放 cliff、pond、meadow、mud、breeze 和 geyser、ravine、tundra 等；天空与太空放 moonlight、sunrise、meteor、launch、alien 和 aurora、zenith、quasar、light-year 等。
- 边界：只改八个 u-*.json、内容源校验、文档和入口简介里的词数；不改基础包和日常库，新词仍是自编拓展，不记掌握。
- 风险与回退：音标、释义和搭配为自编，需人工复核；豪猪、雪貂、镰刀等没有专属图示的词借用相近图示。回退时删掉八个场景里追加的行，把 words.js 的默认值改回 primary 并降回脚本版本。
- 结果（仅自验，2027-01-01）：新增 192 行、384 条搭配。初中 456、高中 276、高中以上 452，合计 1,761 词、3,522 条搭配。写入前的查重拦下一处用 -ing 形式的搭配（crawl 写成了 crawling）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。改默认学段后 Chromium、WebKit 三种屏宽的亲子共学回归通过，扩充后 Chromium 三种屏宽通过。8012 上逐个检查八个场景：动物 55 词，其余 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，搜索中文、英文和搭配都能找到新词，无页面错误。其余 30 个场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 人物与健康补常见词（2027-01-01）

基线同上，承接上一节。用户回复「继续补人物与健康」，按同一规则处理家庭、朋友与外貌、问候与礼貌、心情与感受、身体、生病与看病、职业与工作：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 分配：身体放 toe、heel、lip、cheek、chest、waist、tongue、throat 等部位和 armpit、nostril、knuckle、thigh、molar 等较少见的部位；生病放 flu、pill、dizzy、sneeze、injection、x-ray、bruise、bleed 等看病用语和 ointment、nausea、fracture、sprain、pneumonia 等；心情放 surprised、sleepy、glad、afraid、brave、cheerful、disappointed 等常见情绪和 furious、miserable、guilty、ashamed、awkward 等；家庭放 son、daughter、husband、wife、grandmother、parent、couple、divorce 等称谓和 spouse、widow、custody、kinship、genealogy 等；朋友放 trust、helpful、funny、clever、active、modest、hardworking、buddy、teammate 等和 chatty、easygoing、trustworthy、reserved、dependable 等；问候放 pardon、hug、nod、cheer、bless、congrats、mention、bow、salute 等和 handshake、courteous、amiable、convivial、deference 等；职业放 worker、scientist、writer、lawyer、soldier、firefighter、cleaner、gardener 等和 mechanic、plumber、carpenter、electrician、librarian、interpreter、veterinarian 等。上一轮评估时朋友、问候候选不足 12，这次补拟了 buddy、teammate、forgive、greeting、visit、formality、deference 等，七个场景都补满。
- 边界、风险与回退：同上一节。回退时删掉这七个场景里追加的行。
- 结果（仅自验，2027-01-01）：新增 168 行、336 条搭配。初中 540、高中 276、高中以上 536，合计 1,929 词、3,858 条搭配。写入前的查重拦下三处与已有搭配重复的行（a sore throat、nod your head、visit a friend in hospital）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上逐个检查七个场景：身体 58 词，朋友与外貌、心情与感受各 55 词，其余 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误。搜索中文、英文和搭配都能找到新词；x-ray 的释义写作「X 光片」，搜索框会把输入转成小写，输入「X光片」搜不到，输入「光片」或「x-ray」可以。其余 23 个场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 食物与饮品补常见词（2027-01-01）

基线同上，承接上一节。用户回复「继续做『食物与饮品』」，按同一规则处理食物、水果、蔬菜园、零食与饮品：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 分配：食物放 pork、mutton、meat、shrimp、tofu、dumpling、porridge、sugar、salt、oil、sauce、delicious 和 steam、bake、roast、grill、broth、stew、mince、seasoning 等烹饪做法；水果放 melon、coconut、plum、apricot、berry、core、grapefruit、tangerine、lime、papaya、fig、flesh 和 persimmon、mulberry、nectarine、pulp、ripen、pomelo、durian、kumquat 等；蔬菜园放 leek、herb、raw、ginger、chilli、mint 和 dice、stalk、shred、grate、mash、crunchy 等切配说法，以及 asparagus、kale、beetroot、cauliflower、courgette、aubergine、lentil、chickpea、turnip 等；零食与饮品放 chips、donut、pie、toast、jam、cream、straw、lollipop、cola、lemonade、cheese、nut 和 croissant、muesli、toffee、fudge、sorbet、decaf、caramel、shortbread、macaron、pastry、granola、liquorice。上一轮评估时水果、蔬菜候选不足，这次补拟后四个场景都补满；常见蔬菜名（potato、tomato、carrot 等）已在农场场景的小学档。
- 边界、风险与回退：同上。回退时删掉这四个场景里追加的行。
- 结果（仅自验，2027-01-01）：新增 96 行、192 条搭配。初中 588、高中 276、高中以上 584，合计 2,025 词、4,050 条搭配。写入前的查重拦下两处与已有搭配重复的行（salt and pepper、fish and chips）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上逐个检查四个场景：食物、水果各 55 词，蔬菜园、零食与饮品各 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误；搜索中文、英文和搭配都能找到新词。其余 19 个场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 社区与出行补常见词（2027-01-01）

基线同上，承接上一节。用户回复「继续补充」，按推荐顺序做社区与出行的社区场所、购物与超市、方位与问路、交通出行、旅行与出行：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 分配：社区场所放 village、city、neighbourhood、street、cafe、church、temple、castle、crowd、block 和 municipality、metropolis、boulevard、plaza、promenade、bazaar、skyscraper、waterfront、outskirts 等；购物与超市放 shop、store、brand、bag、coin、bill、checkout、online、spend、save、seller、item 和 instalment、markup、boutique、haggle、reimbursement、counterfeit、clearance、wholesale、retail、barter 等；方位与问路放 east、west、north、south、across、past、ahead、cross、forward、direction、follow、reach 和 perpendicular、diagonal、clockwise、anticlockwise、bearing、backtrack、meander、orientation 等；交通出行放 truck、van、helmet、engine、motorbike、scooter、motorway、lorry、arrive、depart、petrol、electric 和 tanker、hovercraft、convertible、hitchhike、odometer、jet、dock、cargo、freight、locomotive、gondola、rickshaw 等；旅行与出行放 customs、boarding、baggage、shuttle、tour、traveller、cruise、resort、sightseeing、pack、arrival、vacation 和 excursion、layover、transit、jet-lag、couchette、sojourn、outbound、wanderlust、globetrotter、embark、disembark、homestay。上一轮评估时城镇、购物、旅行候选不足，这次补拟了 village、city、neighbourhood、coin、bill、online、checkout、pack、arrival、vacation 等后补满。英式和美式叫法都收了（lorry／truck、motorway、petrol、sidewalk／crosswalk、store、vacation），释义里注明。
- 边界、风险与回退：同上。回退时删掉这五个场景里追加的行。
- 结果（仅自验，2027-01-01）：新增 120 行、240 条搭配。初中 648、高中 276、高中以上 644，合计 2,145 词、4,290 条搭配。写入前的查重拦下四处与本场景已有搭配重复的行（the checkout counter、spend money on books、cross the road、ask for directions）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上逐个检查五个场景：社区场所、交通出行各 55 词，其余各 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误；搜索中文和英文都能找到新词。其余 14 个场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 观察与比较补常见词（2027-01-01）

基线同上，承接上一节。用户回复「继续补」，按推荐顺序做观察与比较的颜色、数字、形状与图形、反义词大比拼：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 分配：颜色放 dark、colourful、dye、shiny、dull、tone、blend、tint、stripe、ink、faint、glossy 和 maroon、magenta、ochre、lavender、lilac、teal、amber、indigo、metallic、fluorescent、luminous、matte；数字的初中放小学档缺的十二个数词 fourteen、sixteen～nineteen、thirty、forty～ninety（小学词只能来自已导入词典，所以放在初中），高中以上放 trillion、numeral、integer、numerator、denominator、multiple、divisible、infinity、percentile、myriad、finite、sequential；形状与图形放 point、dot、curve、arch、arc、ring、arrow、zigzag、spiral、semicircle、degree、edge 和 ellipse、trapezium、helix、rhombus、vertex、octagon、hexagon、pentagon、prism、crescent、lozenge、concentric；反义词按成对来放，初中的 clean／dirty、rich／poor、easy／difficult、same／different、safe／dangerous、true／false，高中以上的 abundant／scarce、cautious／reckless、reluctant／eager、explicit／implicit、superior／inferior、intact／flawed。数词没有专属图示，用了算盘、骰子等通用图示。
- 边界、风险与回退：同上。回退时删掉这四个场景里追加的行。
- 结果（仅自验，2027-01-01）：新增 96 行、192 条搭配。初中 696、高中 276、高中以上 692，合计 2,241 词、4,482 条搭配。写入前的查重拦下一处词头已被占用（pattern）、一处与本批数字场景重复的搭配（ninety degrees）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上逐个检查四个场景：颜色 53 词，数字 58 词，形状与图形、反义词大比拼各 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误；搜索中文和英文都能找到新词。其余 10 个场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 活动与爱好补常见词（2027-01-01）

基线同上，承接上一节。用户回复「继续补」，按推荐顺序做活动与爱好的常用动作、运动、乐器与音乐、玩具与游乐场、野餐与露营：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 分配：常用动作的初中放 hop、skip、kick、clap、dig、pour、fix、shake、yawn、sit、stand、draw，高中以上放 waddle、hobble、twirl、flick、squat、wring、pirouette、shudder、trudge、saunter、lurch、slither 等走法和动作；运动的初中放 swimming、running、boxing、yoga、golf、rugby、ski、rowing、gymnastics、marathon、sprint、lose，高中以上放 judo、taekwondo、aerobics、pentathlon、relay、knockout、dribble、offside、triathlon、semifinal、scoreboard、umpire；乐器与音乐的初中放 cello、harp、keyboard、accordion、saxophone、harmonica、microphone、pitch、string、ukulele、tambourine、recorder，高中以上放 sonata、prelude、crescendo、timbre、falsetto、vibrato、maestro、orchestral、virtuoso、clarinet、oboe、xylophone；玩具与游乐场的初中放 teddy、yo-yo、top、ball、clay、frisbee、puppet、chess、bubble、seesaw、stack、domino，高中以上放 marionette、kaleidoscope、boomerang、pinwheel、skateboard、catapult、robotics、whirligig、automaton、playset、slingshot、puppeteer；野餐与露营的初中放 stove、axe、wood、fire、rucksack、canoe、fishing、hiking、knot、whistle、footpath、trek，高中以上放 kindling、bivouac、carabiner、bushcraft、waypoint、backcountry、trekking、windbreak、orienteer、kayak、binoculars、paracord。露营和玩具评估时候选不足，补拟了 lantern、chalk、canteen、waterproof 等时发现都已是别的场景的词头，最后用 rucksack、stack 等补满。
- 边界、风险与回退：同上。回退时删掉这五个场景里追加的行，并把 words/tests.py 里拓展词总数的断言改回 18。
- 结果（仅自验，2027-01-01）：新增 120 行、240 条搭配。初中 756、高中 276、高中以上 752，合计 2,361 词、4,722 条搭配。写入前的查重拦下三处词头已被占用（chalk、lantern、canteen）和五处与已有搭配重复的行。Django `words` 247 项有一项先失败：`test_page_renders_state_and_csrf_path` 的测试库只建了常用动作场景，断言写死拓展词共 18 个，补词后是 42 个，已把断言和高中以上词表更新后通过；`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项。前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上逐个检查五个场景：运动 55 词，其余各 54 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误；搜索中文和英文都能找到新词。其余 5 个时间场景仍是 6 词。未做独立验收，未提交、推送或部署。

## 时间补常见词（2027-01-01）

基线同上，承接上一节，是推荐顺序里的最后一个主题。用户回复「继续」，处理月份与日历、星期、时间作息、季节与天气、节日：初中和高中以上各补 12 词，两个学段都是 18 词，高中保持 6 词。

- 先核对的两件事：时间分块 `time-blocks.json` 自带 yesterday、date、hour、minute、second 等新词并已有词卡，这些词不收进场景词头，免得同一页出现两张同词卡；Django 测试里只有 `words/test_time_blocks.py` 和目录测试用到这五个场景的代码，没有写死拓展词数。
- 分配：月份与日历的初中放 leap、upcoming、following、recently、earlier、due、earliest、timely、yearly、century、half-term、year-end，高中以上放 timeline、retrospect、periodic、interim、centenary、inception、yesteryear、biannual、almanac、chronicle、millennial、annals；星期的初中放 tonight、once、everyday、sometime、spare、errand、hobby、sleepover、someday、outing、afterwards、volunteer，高中以上放 fortnightly、midweek、habitual、recurrent、sporadic、biweekly、intermittent、hectic、mundane、monotonous、relentless、leisure；时间作息的初中放 moment、while、soon、watch、now、ago、instant、timer、nap、bedtime、lunchtime、midday，高中以上放 fleeting、momentary、transient、temporal、instantaneous、sundial、hourglass、pendulum、chronometer、punctuality、timekeeping、timeless；季节与天气的初中放 ice、frost、mist、lightning、mild、chilly、freeze、melt、damp、puddle、stormy、icy，高中以上放 gust、gale、flurry、sleet、sweltering、humid、hazy、torrential、scorching、frosty、muggy、blustery；节日的初中放 mooncake、envelope、couplet、fireworks、candle、ribbon、present、celebration、wreath、cracker、pudding、reindeer，高中以上放 jubilee、gala、bonfire、customary、ritual、observance、merriment、revelry、jubilant、commemoration、eve、centennial。这一批评估时候选最少，wet、dry、homework 等想用的词已是别的场景的词头，多拟了 puddle、stormy、icy、bedtime、lunchtime、midday、sleepover、volunteer、century、half-term 等后补满。
- 边界、风险与回退：同上。回退时删掉这五个场景里追加的行。
- 结果（仅自验，2027-01-01）：新增 120 行、240 条搭配。初中 816、高中 276、高中以上 812，合计 2,481 词、4,962 条搭配。写入前的查重拦下两处搭配问题（sooner or later 不含原形 soon，once a week 与星期场景已有搭配重复）。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上用深链接进入再切到「全部」逐个检查：季节与天气 58 词，月份与日历 55 词，时间作息、节日各 54 词，星期 53 词，学段标签为小学、初中 18、高中 6、高中以上 18，每卡两条搭配高亮，无页面错误；从「星期」分块页的相关入口能进入场景，搜索中文和英文都能找到新词。至此 46 个场景都做过扩充，只有 2026-12-19 那批的卫生间与洗漱、服装、家务小帮手不足 18（初中 12、14、16，高中以上 14、12、12）。未做独立验收，未提交、推送或部署。

## 居家三个场景补齐（2027-01-01）

基线同上，承接上一节。用户回复「继续补」，把 2026-12-19 那批不足 18 的三个场景补到 18/6/18：卫生间与洗漱初中补 6、高中以上补 4，服装初中补 4、高中以上补 6，家务小帮手初中补 2、高中以上补 6。

- 分配：卫生间与洗漱放 bathtub、gargle、cotton、mat、hook、scale 和 loofah、bidet、exfoliate、swab；服装放 jeans、vest、blouse、sew 和 linen、velvet、corduroy、seam、stitch、embroidery；家务小帮手放 recycle、apron 和 sanitise、housekeeping、spotless、drudgery、biodegradable、cobweb。想用的 pocket、button、sleeve、uniform、laundry、dust、polish 等已是这三个场景原有的词。
- 结果（仅自验，2027-01-01）：新增 28 行、56 条搭配，查重一次通过。初中 828、高中 276、高中以上 828，合计 2,509 词、5,018 条搭配，46 个场景都是初中 18、高中 6、高中以上 18。Django `words` 247 项、`catalog.tests learning.tests phrases` 88 项通过，各跳过 1 项；前端脚本 78 项、`make test-content-sources` 通过。Chromium 三种屏宽的亲子共学回归通过。8012 上检查居家生活四个场景：服装 59 词，卫生间与洗漱、家务小帮手各 54 词，我的家 53 词，学段标签为小学、初中 18、高中 6、高中以上 18，无页面错误；搜索中文都能找到新词。未做独立验收，未提交、推送或部署。

## 去掉 18 词上限（2027-01-01）

基线同上。用户要求去掉每场景 18 词的上限。

- 改动：`content_sources/test/test-scene-english.js` 和 `words/test_scene_materials.py` 里，初中和高中以上改为只要求每场景至少 6 词，不再限最多 18 词，也不再有「哪些场景可以超过 6 词」的名单（46 个场景都已补过）；高中仍是每场景恰好 6 词。`content_sources/README.md` 的说明同步改了。没有加词，现有数据不变。
- 结果（仅自验，2027-01-01）：把动物场景临时加到 19 个初中词后，文件源测试和 Django 的 `words.test_scene_materials` 都通过，随后原样恢复文件并核对了字节一致。恢复后文件源测试、`make test-content-sources`、Django `words` 247 项和 `catalog.tests learning.tests phrases` 88 项通过（各跳过 1 项）。未提交。

## 补回因上限没放进去的词（2027-01-01）

基线同上，承接上一节。上限去掉后用户回复「好的，继续补」，把此前各批评估时因为 18 词上限没放进去的词补回各自场景，共 34 个场景、135 词（初中 101、高中以上 34）。

- 范围：教室 screen、laptop、wall、floor、ceiling（2026-12-19 那批留下的）。动物 ostrich、tortoise、lizard、leopard、gorilla 和 buffalo、hyena；宠物小伙伴 tame；农场 tool、cowshed；昆虫世界 chirp；花草与树木 rake、prune；天空与太空 gleam、shimmer、daylight、nightfall。身体 hip、forehead；生病与看病 tablet；心情与感受 frightened；家庭 single、marriage；朋友与外貌 loyal、quarrel；职业与工作 fisherman、sailor 和 chemist。食物 spicy、bitter、tasty 和 greasy；水果 crisp、pit 和 guava、quince；蔬菜园 chop 和 okra、taro、fibrous、starchy；零食与饮品 soda、crisps、pretzel、muffin、waffle、smoothie。社区场所 bench、mall、avenue 和 edifice、townhouse；购物与超市 purse、borrow、list、wrap、clerk、deliver、shopkeeper；方位与问路 backward、miss；交通出行 seat、speed、traffic、helicopter；旅行与出行 voyage、direct、overnight、one-way。颜色 colouring、deepen、muddy、pastel；数字 zero、count、number、first、third、fourth；反义词大比拼 long、thick、loud、closed、weak、up、down、inside、outside、wrong 和 bold、obsolete、rigid、vague、blunt。常用动作 lie、kneel、bounce；运动 bowling、athletics、skateboarding；乐器与音乐 cacophony；野餐与露营 stick、wander、pebble 和 guyline、portage。季节与天气 snowflake、thunderstorm、fog；月份与日历 annually。卫生间与洗漱 drip、foam、spit 和 mildew、grime、toner、serum；服装 jumper、cardigan、leggings 和 wool、satin、pleat、knit、patch；家务小帮手 landfill、declutter、upholstery、menial、immaculate。每个场景里「和」前面是初中档的词，后面是高中以上档，没写「和」的只补了初中档。
- 查重：动手前对全书重新查重，去掉已是词头的 observatory、pudding、hall、gate 和时间分块自带的 second。写入前查出 8 条与现有数据重复的搭配（如 sweep the floor、a direct flight、heavy traffic）和 3 个不符合图示规则的按键符号（0️⃣、4️⃣、#️⃣ 不算图像符号），都当场改掉。
- 同步：README.md 的学段词数、`catalog/entry_registry.py` 简介的总词数、`content_sources/README.md` 的每场景词数（顺手删掉一句重复的时间分块说明）。教室从 58 张到 63 张（初中 23），`scripts/test_english_family_browser.cjs` 的数字跟着改；常用动作从 42 个到 45 个拓展词，`words/tests.py` 跟着改。
- 结果（仅自验，2027-01-01）：初中 929、高中 276、高中以上 862，合计 2,644 词、5,288 条搭配；初中每场景 18 到 28 词，高中以上 18 到 23 词，反义词大比拼最多（全部 69 词）。文件源测试、`make test-content-sources`（649 项断言）、前端脚本 78 项、Django `words` 247 项和 `catalog.tests learning.tests phrases` 88 项通过（各跳过 1 项）。Chromium 三种屏宽的亲子共学回归通过（退出码 0）。8012 上用深链接抽查 ostrich、hyena、screen、up、kneel、landfill、one-way、snowflake 八张卡片，学段正确、两条搭配和释义齐全，竖屏和宽屏截图排版正常，侧栏显示 46 个场景、2644 词。未做独立验收，未提交、推送或部署。
