"""玩法入口注册表：模块挂载入口 + 首页专题卡，全部代码注册。

教材内容走固定的目录编排，落地在「目录中转页 + 学习册列表」；玩法模块
（接龙 / 场景单词 / 音标 / 作文坊）挂在学习模块上，``ENTRIES`` 登记每个
模块的落地页说明、卡片徽标与「学习摘要」口径。不挂模块的专题玩法（飞花令、
成语小游戏、多音字等）由 ``SPECIAL_ENTRIES`` 登记成首页专题卡。新增一个
玩法只改这里的注册行，模板不再出现逐卡硬编码。

学习摘要只汇总各自含义明确的指标——掌握单词数、完成对局数、草稿数、本周
新增——不把不同类型的玩法合成一个百分比。每个玩法另配一个 recent 收集器，
输出统一形状的「最近学习行」，由 ``catalog.learning_digest`` 与教材、成语
小游戏、飞花令、多音字的适配函数合并成学习动态流。音标精讲只读浏览，暂无
专属进度模型，摘要返回 None、无 recent。
"""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone


def _chain_summary(user):
    from chain.models import GameRound
    rounds = GameRound.objects.filter(user=user)
    finished = rounds.filter(status=GameRound.Status.FINISHED)
    return {'games': rounds.count(), 'finished': finished.count(),
            'best_score': finished.order_by('-score').values_list('score', flat=True).first() or 0,
            'week': finished.filter(finished_at__gte=timezone.now() - timedelta(days=7)).count()}


def _chain_recent(user, limit=8):
    from chain.models import GameRound
    rows = GameRound.objects.filter(user=user, status=GameRound.Status.FINISHED)[:limit]
    items = []
    for row in rows:
        if row.mode == GameRound.Mode.DUEL:
            result = '获胜' if row.ended_reason == GameRound.EndedReason.P2_STUCK else '惜败'
            note = f'对决家长{result} · {row.score}:{row.p2_score}'
        else:
            note = ('战胜小龙 · ' if row.ended_reason == GameRound.EndedReason.PARTNER_STUCK else '本局结束 · ') + f'{row.score} 分'
        items.append({'title': '成语接龙', 'note': note,
                      'when': row.finished_at or row.updated_at, 'url': reverse('chain')})
    return items


def _words_summary(user):
    from words.models import WordProgress
    rows = WordProgress.objects.filter(user=user)
    return {'learned': rows.filter(learned=True).count(), 'seen': rows.count(),
            'week': rows.filter(learned=True, updated_at__gte=timezone.now() - timedelta(days=7)).count()}


def _words_recent(user, limit=8):
    from words.models import WordProgress
    rows = WordProgress.objects.filter(user=user).select_related('target')[:limit]
    return [{'title': row.target.label,
             'note': '场景单词 · 已掌握' if row.learned else '场景单词 · 学过',
             'when': row.updated_at, 'url': reverse('scenario-words', query={'target': row.target_id})}
            for row in rows]


def _writing_summary(user):
    from writing.models import WritingDraft
    rows = WritingDraft.objects.filter(user=user)
    return {'drafts': rows.count(),
            'week': rows.filter(updated_at__gte=timezone.now() - timedelta(days=7)).count()}


def _writing_recent(user, limit=8):
    from writing.models import WritingDraft
    rows = WritingDraft.objects.filter(user=user)[:limit]
    return [{'title': row.title or row.topic_title or '无题草稿',
             'note': '作文坊 · 草稿', 'when': row.updated_at,
             'url': reverse('writing', query={'draft': row.pk}, fragment='notebook')}
            for row in rows]


def _phonetics_summary(user):
    return None


def _grammar_summary(user):
    return None


def _mathbook_summary(user):
    from mathbook.records import learning_summary

    return learning_summary(user)


def _chinesebook_summary(user):
    return None


ENTRIES = {
    'chain': {
        'route_name': 'chain',
        'tag': '去接龙 →',
        'headline': '成语接龙已开始',
        'blurb': '和小龙轮流接龙，也可以开一局家长对决、同屏轮流比一比谁接不上。对局、计分和提示都保存在你的账号下。',
        'button': '进入接龙',
        'learning_summary': _chain_summary,
        'recent': _chain_recent,
    },
    'words': {
        'route_name': 'scenario-words',
        'tag': '开始认词 →',
        'headline': '场景单词已开始',
        'blurb': '46 个生活场景，从小学到高中以上选学 2,644 个词。点读常用搭配，轮流看中文说英语，还能标记已掌握的小学词。',
        'button': '进入场景单词',
        'learning_summary': _words_summary,
        'recent': _words_recent,
    },
    'phonetics': {
        'route_name': 'phonetics',
        'tag': '开始学音标 →',
        'headline': '音标学习已开始',
        'blurb': '看发音要领、听 44 个音，跟读例词，再做易混音对比与小挑战。自测结果保存在当前浏览器。',
        'button': '进入音标',
        'learning_summary': _phonetics_summary,
    },
    'grammar': {
        'route_name': 'grammar',
        'tag': '查语法和专题 →',
        'headline': '语法学习已开始',
        'blurb': '按 8 章查阅语法规则和拓展提示，也能直达对应的互动专题。页内巩固题即时判分，挑战题库保留分章练习与错题。',
        'button': '进入语法',
        'learning_summary': _grammar_summary,
    },
    'writing': {
        'route_name': 'writing',
        'tag': '打开作文坊 →',
        'headline': '作文坊已开始',
        'blurb': '打开写作锦囊，写自己的故事。写到一半会暂存在这台设备，点保存才会放进作文本。',
        'button': '进入作文坊',
        'learning_summary': _writing_summary,
        'recent': _writing_recent,
    },
    # 教材模块里的文件编排例外：语文/数学教材直接走静态编排的教材册页，
    # 内容源头在 content_sources/（scripts/build_chinesebook.cjs / build_mathbook.cjs 同步）。
    'math': {
        'route_name': 'mathbook',
        'tag': '打开知识点 →',
        'headline': '数学教材已开始',
        'blurb': '北师大版四上知识点：图示开路，要点、例题、易错一卡一卡看明白，公式速查和易错诊所考前过一遍，同款例题已进挑战题库。',
        'button': '进入数学教材',
        'learning_summary': _mathbook_summary,
    },
    'knowledge': {
        'route_name': 'chinesebook',
        'tag': '打开课文 →',
        'headline': '语文教材已开始',
        'blurb': '统编版四上 8 个单元 27 篇课文：课文卡配作者小传、原文金句、真实百科，必背古诗文、日积月累和字词复习单独成页，支持搜索和打印。',
        'button': '进入语文教材',
        'learning_summary': _chinesebook_summary,
    },
}


def entry_for(code):
    """玩法模块入口；教材模块（english）返回 None，走目录中转页。
    knowledge/math 是文件编排例外，直接指向静态编排的语文/数学教材册。"""
    return ENTRIES.get(code)


# 首页专题卡：不挂学习模块的玩法入口，注册顺序即展示顺序。
# 字段：route（URL 名）、subject（卡片角标学科）、area（筛选分组键）、icon、
# color（卡片配色）、name、tag（徽标）、blurb（一句话介绍）。
# 例外：挑战题库跨学科、内部再按领域分卡，不进本网格——由首页专题区标题
# 右侧的特殊入口直达（见 catalog/home.html 的 section-aside）。
SPECIAL_ENTRIES = (
    {'route': 'history-timeline-timeline', 'subject': '历史', 'area': 'history', 'icon': 'history-timeline', 'color': 'history',
     'name': '历史双轨时间轴', 'tag': '对照中外大事 →',
     'blurb': '沿时间对照 213 件中外大事，追踪因果连线、查看朝代疆域与人物名片。'},
    {'route': 'history-timeline-territory', 'subject': '历史', 'area': 'history', 'icon': 'history-territory', 'color': 'history',
     'name': '历史疆域地图', 'tag': '在同一底图上比较疆域 →',
     'blurb': '观察夏到清 16 个朝代、22 个阶段的范围变化，自动播放、暂停查看，用不同颜色比较新增、减少与并立政权。'},
    {'route': 'history-timeline-people', 'subject': '历史', 'area': 'history', 'icon': 'history-people', 'color': 'history',
     'name': '历史人物馆', 'tag': '沿人物关系读历史 →',
     'blurb': '认识帝王将相、科学家、文学家与艺术家。看人物名片、查关系出处，再讨论关键决策的背景与影响。'},
    {'route': 'history-timeline-civilizations', 'subject': '历史', 'area': 'history', 'icon': 'history', 'color': 'history',
     'name': '世界文明巡礼', 'tag': '从建筑与文字走进文明 →',
     'blurb': '走访古埃及、古希腊、古罗马、玛雅、波斯等八座文明站，从建筑、文字、制度和成就比较不同社会的选择。'},
    {'route': 'history-timeline-ancient-science', 'subject': '历史', 'area': 'history', 'icon': 'ancient-technology', 'color': 'history',
     'name': '中国古代科技', 'tag': '从实物理解技术原理 →',
     'blurb': '探索四大发明、天文历法、数学、本草、水利与建筑，读 12 个科技档案，操作排印、割圆和都江堰原理演示。'},
    {'route': 'history-timeline-silk-road', 'subject': '历史', 'area': 'history', 'icon': 'silk-road', 'color': 'history',
     'name': '丝绸之路', 'tag': '沿陆路与海路读交流 →',
     'blurb': '在路线地图上认识 12 座城市，追踪 6 类贸易品与 4 组文化交流，连接既有精讲、听读和中外时间轴。'},
    {'route': 'geography-atlas-china', 'subject': '地理', 'area': 'geography', 'icon': 'globe', 'color': 'geography',
     'name': '地理图谱', 'tag': '在地图上找一找 →',
     'blurb': '在中国地图和世界地图上认识省份、大洲、山河与邻国，按地点索引查档案。'},
    {'route': 'geography-china-terrain', 'subject': '地理', 'area': 'geography', 'icon': 'china-landscapes', 'color': 'geography',
     'name': '3D 中国地形', 'tag': '转动地形，找山河高低 →',
     'blurb': '在真实高程地图上点亮省份、画地形剖面，沿长江黄河漫游。'},
    {'route': 'geography-globe', 'subject': '地理', 'area': 'geography', 'icon': 'globe', 'color': 'geography',
     'name': '世界地球仪', 'tag': '转一转，看七大洲 →',
     'blurb': '在球面上认大洲和大洋，找经纬度、测距离，观察昼夜四季和历史航线。'},
    {'route': 'geography-map-skills', 'subject': '地理', 'area': 'geography', 'icon': 'map-skills', 'color': 'geography',
     'name': '地图技能', 'tag': '在同一张地图上练习读图 →',
     'blurb': '选地标测距、旋转地图辨方向、点击图例找地物。切换等高距，亲手给地形画一条剖面。'},
    {'route': 'geography-life-maps', 'subject': '地理', 'area': 'geography', 'icon': 'life-maps', 'color': 'geography',
     'name': '动植物地图', 'tag': '按栖息地寻找物种 →',
     'blurb': '在中国和世界地图上找动物与植物，看实景照片和生境档案，记录已观察的物种，再试试小侦探挑战。'},
    {'route': 'geography-province-culture', 'subject': '地理', 'area': 'geography', 'icon': 'province-culture', 'color': 'geography',
     'name': '中国省份文化', 'tag': '从家乡认识中国 →',
     'blurb': '在地图上走访 34 个省级行政区，认识简称、省会与行政中心，读特产、民俗和代表景观。'},
    {'route': 'geography-china-landscapes', 'subject': '地理', 'area': 'geography', 'icon': 'china-landscapes', 'color': 'geography',
     'name': '中国山河', 'tag': '从高原走到入海口 →',
     'blurb': '用地形剖面读三级阶梯，辨认山脉和高原，再跟着长江观察流域、湖泊和河口。'},
    {'route': 'geography-voyages', 'subject': '地理', 'area': 'geography', 'icon': 'voyages', 'color': 'geography',
     'name': '航海与世界探索', 'tag': '对照两条历史航线 →',
     'blurb': '比较郑和下西洋与麦哲伦—埃尔卡诺环球航行，认港口、海峡和大洋，再到地球仪逐站漫游。'},
    {'route': 'geography-earth', 'subject': '地理', 'area': 'geography', 'icon': 'earth-layers', 'color': 'geography',
     'name': '地球内部', 'tag': '打开脚下的地球 →',
     'blurb': '从地球剖面出发，看岩石矿物、地震火山与板块构造，用半衰期模型和地球一天时间线理解 45.4 亿年。'},
    {'route': 'geography-ocean', 'subject': '地理', 'area': 'geography', 'icon': 'ocean-world', 'color': 'geography',
     'name': '海洋世界', 'tag': '沿洋流探索海面与海底 →',
     'blurb': '沿地图追踪暖流与寒流，比较大潮和小潮，下潜观察海洋生物，读懂洋中脊与海沟。'},
    {'route': 'geography-climate', 'subject': '地理', 'area': 'geography', 'icon': 'weather-climate', 'color': 'geography',
     'name': '气象与气候', 'tag': '从今天的天气读到多年气候 →',
     'blurb': '看云、雾、冰雹和彩虹怎样形成，比较 11 个站点的气温降水图，在中国地图上读气候分区。'},
    {'route': 'astronomy-explore', 'subject': '地理', 'area': 'geography', 'icon': 'astro', 'color': 'geography',
     'name': '天文探索', 'tag': '出发看星空 →',
     'blurb': '从 9 个主题、46 个问题出发。看月相变化、找北极星，追踪探测器的足迹。'},
    {'route': 'solar-terms', 'subject': '地理', 'area': 'geography', 'icon': 'solar-terms', 'color': 'geography',
     'name': '二十四节气馆', 'tag': '沿着四季走一圈 →',
     'blurb': '翻开 24 张节气卡，认三候、看习俗、读诗词和农谚，找找家乡的四季变化。'},
    {'route': 'literature-study', 'subject': '语文', 'area': 'chinese', 'icon': 'literature', 'color': 'chinese',
     'name': '文学常识', 'tag': '打开阅读册 →',
     'blurb': '8 个阅读主题。从诗歌、四大名著到名家名篇，边读边练习找线索。'},
    {'route': 'classical', 'subject': '语文', 'area': 'chinese', 'icon': 'classical', 'color': 'chinese',
     'name': '古文精读馆', 'tag': '一句一句读懂 →',
     'blurb': '按体裁选古文，逐句精读《黄鹤楼送孟浩然之广陵》，查阅《论语》《道德经》全书。配词句译解、背诵和自测。'},
    {'route': 'couplets', 'subject': '语文', 'area': 'chinese', 'icon': 'couplets', 'color': 'chinese',
     'name': '对联工坊', 'tag': '来对一对 →',
     'blurb': '数一数有几个字，对照句尾的拼音，给上联找搭档。再写一副自己的对联，看看贴上门的样子。'},
    {'route': 'punctuation-lab', 'subject': '语文', 'area': 'chinese', 'icon': 'punctuation', 'color': 'chinese',
     'name': '标点符号实验室', 'tag': '给句子加标点 →',
     'blurb': '认识 12 种常见标点，比较 12 组易错用法，动手做 24 道加标点练习，让停顿、语气和层次更清楚。'},
    {'route': 'rhetoric-gallery', 'subject': '语文', 'area': 'chinese', 'icon': 'rhetoric-gallery', 'color': 'chinese',
     'name': '修辞手法馆', 'tag': '比较两种写法 →',
     'blurb': '认识比喻、拟人、排比、夸张等 8 种手法。做 16 组例句辨析，看看关键词、句式和语气怎样改变表达。'},
    {'route': 'word-maze', 'subject': '语文', 'area': 'chinese', 'icon': 'word-maze', 'color': 'chinese',
     'name': '近反义词迷宫', 'tag': '读句子，开词语门 →',
     'blurb': '走近义词、反义词和多义词三条路线。联系上下文闯 18 关，看看词语能不能换、在哪个意思上相反。'},
    {'route': 'science-lab', 'subject': '科学', 'area': 'science', 'icon': 'science', 'color': 'science',
     'name': '科学实验室', 'tag': '看看怎么做 →',
     'blurb': '8 个主题，39 道亲子猜想。追一束光，听两个音，画出一周的天气。'},
    {'route': 'science-matter', 'subject': '科学', 'area': 'science', 'icon': 'matter-lab', 'color': 'science',
     'name': '物质实验室', 'tag': '开混合实验台 →',
     'blurb': '5 室 21 课，亲子轮流猜。试试 45 组模拟混合，留两杯比颜色，追踪消失的盐，再动手拼分子。'},
    {'route': 'science-microbes', 'subject': '科学', 'area': 'science', 'icon': 'microbe', 'color': 'science',
     'name': '微生物·看不见的世界', 'tag': '探索一滴水 →',
     'blurb': '5 室 21 课。找水滴里的小住客，放大到水分子，跟着面包孔找线索，再用虚拟亮片练习公平比较。'},
    {'route': 'science-body', 'subject': '科学', 'area': 'science', 'icon': 'body', 'color': 'science',
     'name': '人体奥秘站', 'tag': '走进身体地图 →',
     'blurb': '三条亲子路线，12 课一起猜。追踪一口空气、看汗液怎样散热、读懂一夜的睡眠图，再玩身体接力赛。'},
    {'route': 'human-origins', 'subject': '科学', 'area': 'science', 'icon': 'footprints', 'color': 'science',
     'name': '人类起源', 'tag': '追踪远古脚印 →',
     'blurb': '从火山灰里的脚印出发，读懂人类家谱、远古生活和中国遗址里的线索。'},
    {'route': 'mysteries', 'subject': '科学', 'area': 'science', 'icon': 'mysteries', 'color': 'science',
     'name': '未解之谜研究所', 'tag': '打开案卷 →',
     'blurb': '36 份案卷，追问 72 个未解问题。从外星生命到土星云带、乳海和金字塔，看看还缺哪条线索。'},
    {'route': 'science-rumors', 'subject': '科学', 'area': 'science', 'icon': 'rumors', 'color': 'science',
     'name': '科学流言粉碎机', 'tag': '开始查证 →',
     'blurb': '翻实拍、看实验，给 24 条说法盖判断章。再练五题，把找反例、公平比较用到生活里。'},
    {'route': 'time-story', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'time-story', 'color': 'history',
     'name': '时间的故事', 'tag': '跟着时间走五站 →',
     'blurb': '从月亮、日影走到原子钟：看懂历法与节气，动手换算时差、年号和世纪。'},
    {'route': 'great-works', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'great-works', 'color': 'geography',
     'name': '伟大工程', 'tag': '一起做工程实验 →',
     'blurb': '送粮船过闸，追一场故宫的雨，再给大桥选路线。六个亲子实验，一起猜、动手试、换位讲。'},
    {'route': 'heritages', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'heritages', 'color': 'history',
     'name': '世界文化遗产', 'tag': '转地球，找遗产 →',
     'blurb': '在地球仪上走访中国 61 处世界遗产与世界精选，读名录看点与保护故事，再猜一猜这是哪处遗产。'},
    {'route': 'money-trade', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'math', 'color': 'math',
     'name': '货币与贸易', 'tag': '去逛模拟市集 →',
     'blurb': '从物物交换、半两钱和交子学到单价与预算，动手看看苹果摊的供需，再沿着瓷器读懂分工与贸易。'},
    {'route': 'energy-environment', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'weather-climate', 'color': 'science',
     'name': '能源与环境', 'tag': '转风机，算用电 →',
     'blurb': '看能源怎样变成电，转动三维风机，比较节电方案，读三峡卫星图并算一笔碳中和账。'},
    {'route': 'food-journey', 'subject': '跨学科', 'area': 'interdisciplinary', 'icon': 'food', 'color': 'science',
     'name': '食物的旅行', 'tag': '追踪一餐的来路 →',
     'blurb': '从农场到餐桌追一餐的来路，拖时间线看四大作物环游世界，搭一餐看营养评价，再读节日食俗和厨房里的化学反应。'},
    {'route': 'computing-lab', 'subject': '信息科技', 'area': 'computing', 'icon': 'computing', 'color': 'math',
     'name': '电脑与 AI 怎样工作', 'tag': '拨开关，训模型 →',
     'blurb': '拨 8 个比特开关摆出目标数，看二分猜数砍半、排序走步比次数，亲手调分界线训练一个分类器，再把查证四招用到网上消息。'},
    {'route': 'phrases', 'subject': '英语', 'area': 'english', 'icon': 'phrases', 'color': 'english',
     'name': '日常用语', 'tag': '开口说 →',
     'blurb': '怎样借一支铅笔、问一本笔记本的价钱，或打听去图书馆的路？按话题跟读，也可以看中文选英文。'},
    {'route': 'plurals', 'subject': '英语', 'area': 'english', 'icon': 'plurals', 'color': 'english',
     'name': '不规则复数', 'tag': '认一认 →',
     'blurb': 'man 变 men、foot 变 feet、knife 变 knives——不按规矩变的复数一张表看全，再来几道「给单数选复数」。'},
    {'route': 'pronouns', 'subject': '英语', 'area': 'english', 'icon': 'grammar', 'color': 'english',
     'name': '英语代词', 'tag': '点读和跟读 →',
     'blurb': 'I 和 me 怎么选？从人称、物主等八类代词入手，看音标和双语例句，跟着家长一起开口练。'},
    {'route': 'word-mind-maps', 'subject': '英语', 'area': 'english', 'icon': 'pairs', 'color': 'english',
     'name': '英语单词思维导图', 'tag': '看图想单词 →',
     'blurb': 'ear 和 ring 拼起来是什么？用四十二张实拍导图练拼写和听音配对，从羽毛猜动物，给四季找搭档。'},
    {'route': 'english-mnemonics', 'subject': '英语', 'area': 'english', 'icon': 'phrases', 'color': 'english',
     'name': '英语口诀', 'tag': '记一句，试一题 →',
     'blurb': 'a 还是 an？借入用 borrow 还是 lend？用中文短口诀记住区别，对照英文例句，再换一道题试试。'},
    {'route': 'english-timeline', 'subject': '英语', 'area': 'english', 'icon': 'time-story', 'color': 'english',
     'name': '英语时间线', 'tag': '换个时间说 →',
     'blurb': '选画画、踢足球、看书等动作，在平时、正在、昨天和明天之间切换，听动词和整句怎么变。'},
    {'route': 'english-sentence-lab', 'subject': '英语', 'area': 'english', 'icon': 'grammar', 'color': 'english',
     'name': '英语造句实验室', 'tag': '换个句型说 →',
     'blurb': '把同一句话改成肯定、否定或问句。听 do、does、did 和主要动词怎么变。'},
    {'route': 'english-comparison', 'subject': '英语', 'area': 'english', 'icon': 'measurement', 'color': 'english',
     'name': '比一比', 'tag': '摆两样或三样 →',
     'blurb': '摆铅笔比长短、摆球比大小。听 long、longer than 和 the longest 怎么用。'},
    {'route': 'english-shop', 'subject': '英语', 'area': 'english', 'icon': 'food', 'color': 'english',
     'name': '英语小商店', 'tag': '选商品去点单 →',
     'blurb': '挑苹果、牛奶等商品，换数量再点单。听 a、an、the 和 some 怎么用。'},
    {'route': 'english-go', 'subject': '英语', 'area': 'english', 'icon': 'footprints', 'color': 'english',
     'name': 'go 出门指南', 'tag': '看清再出门 →',
     'blurb': 'go home、go to school、go to the school 有什么不同？再看 go swimming、go for a walk、go by bus 怎么说。'},
    {'route': 'english-prepositions', 'subject': '英语', 'area': 'english', 'icon': 'map-skills', 'color': 'english',
     'name': 'in、on、at 时空指南', 'tag': '看清再选词 →',
     'blurb': 'in the box、on the table、at the door 有什么不同？in the morning、on Monday、at seven 又该怎么选？'},
    {'route': 'english-looking', 'subject': '英语', 'area': 'english', 'icon': 'eye', 'color': 'english',
     'name': 'look、see、watch 都是「看」', 'tag': '分清再开口 →',
     'blurb': '看书用 read，看电视用 watch，看见用 see，朝它看用 look at。中文都是「看」，英文怎么分？'},
    {'route': 'english-good', 'subject': '英语', 'area': 'english', 'icon': 'praise', 'color': 'english',
     'name': 'good、nice、well、fine、great，英语里的「好」怎么说？', 'tag': '换个说法夸一夸 →',
     'blurb': '好手和做得好，哪句用 well？看游泳照片拼三句话，再听一句 I’m good, thanks. 是在报平安还是谢绝添汤。'},
    {'route': 'english-cut', 'subject': '英语', 'area': 'english', 'icon': 'cutting-board', 'color': 'english',
     'name': 'cut、slice、chop、dice、peel，切片、切块、切丁都能说 cut 吗？', 'tag': '换种切法看形状 →',
     'blurb': '同一根黄瓜，三明治里要薄片，沙拉里要方丁。听厨房指令，看看哪个词能说清切完的样子。'},
    {'route': 'english-melt', 'subject': '英语', 'area': 'english', 'icon': 'ice-cube', 'color': 'english',
     'name': 'melt、freeze、dissolve、evaporate、condense，冰和盐「化了」都用 melt 吗？', 'tag': '动手找回盐粒 →',
     'blurb': '冰化成水，盐溶进水里。让水慢慢蒸发，看看盘底留下了什么，再听听英语怎么说。'},
    {'route': 'english-rise', 'subject': '英语', 'area': 'english', 'icon': 'flagpole', 'color': 'english',
     'name': 'rise、raise、fall、lower、drop，太阳升起和升旗都用 rise 吗？', 'tag': '升旗，听指令放球 →',
     'blurb': '我升起旗子，旗子升了起来。换个主语，动词怎么变？试试把球放低或松开，再看图说出气温升了多少。'},
    {'route': 'english-pour', 'subject': '英语', 'area': 'english', 'icon': 'measuring-jug', 'color': 'english',
     'name': 'pour、fill、spill、empty、flow，倒了水，杯子就满了吗？', 'tag': '听指令，动手倒水 →',
     'blurb': '杯子只能装 300 毫升。倒两次，每次 200 毫升，会怎样？看水位、找洒出的水，再把倒水和装满说清楚。'},
    {'route': 'english-open', 'subject': '英语', 'area': 'english', 'icon': 'desk-lamp', 'color': 'english',
     'name': 'open、close、lock、turn on、turn off，关上门就锁好了吗？', 'tag': '听指令，开门开灯 →',
     'blurb': '关门和锁门差哪一步？开门和开灯又有什么不同？听指令操作门锁、台灯和电视，再把 it 和 them 放进句子里。'},
    {'route': 'english-buy', 'subject': '英语', 'area': 'english', 'icon': 'price-tag', 'color': 'english',
     'name': 'buy、sell、pay、cost、spend，同一笔买卖怎么说？', 'tag': '换个角色摆摊 →',
     'blurb': '在校园集市换一换买家和卖家，听同一笔交易的五种说法。再对照两张小票，算清花了多少钱、用了多少时间。'},
    {'route': 'english-catch', 'subject': '英语', 'area': 'english', 'icon': 'city-bus', 'color': 'english',
     'name': 'leave、arrive、wait、catch、miss，赶上这班车了吗？', 'tag': '调时间，赶公交 →',
     'blurb': '同一班车，晚一分钟出门会怎样？调一调出门时间，听懂赶上和错过，再读往返车票，分清出发地和目的地。'},
    {'route': 'english-cook', 'subject': '英语', 'area': 'english', 'icon': 'stockpot', 'color': 'english',
     'name': 'cook、boil、steam、fry、bake，厨房里的英语', 'tag': '听做法，选厨具 →',
     'blurb': '土豆在水里还是水面上？看四幅剖面图，听出煮、蒸、煎、烤的区别。再把厨房里的动作变成菜单上的菜名。'},
    {'route': 'english-directions', 'subject': '英语', 'area': 'english', 'icon': 'signpost', 'color': 'english',
     'name': 'walk、turn、cross、pass、stop，听懂路线，学会指路', 'tag': '听口令走地图 →',
     'blurb': '从学校走到公园，回来时还在喷泉旁右转吗？看清箭头朝哪边，听口令过桥、经过面包店，再用英语讲讲走过的路。'},
    {'route': 'english-clean', 'subject': '英语', 'area': 'english', 'icon': 'broom', 'color': 'english',
     'name': 'tidy、clean、wash、wipe、sweep，整理和清洁', 'tag': '试着收拾书桌 →',
     'blurb': '书本摆整齐了，桌上还留着杯印。该用 tidy 还是 clean？试着把洗碗、擦桌、扫地的方法也说清楚。'},
    {'route': 'english-grow', 'subject': '英语', 'area': 'english', 'icon': 'tomatoes', 'color': 'english',
     'name': 'plant、grow、pick、harvest，从种下到收获', 'tag': '去摘番茄 →',
     'blurb': '人种番茄，番茄自己长。跟着日记摘两次番茄，算算收成，再换个主语讲讲谁在种、什么在长。'},
    {'route': 'english-win', 'subject': '英语', 'area': 'english', 'icon': 'scoreboard', 'color': 'english',
     'name': 'win、beat、lose、tie，谁赢了谁？', 'tag': '去改一改比分 →',
     'blurb': '一场球赛，两种视角。改动记分牌，让蓝队从落后到反超，再听六场英文战报，找出正确的比分。'},
    {'route': 'english-make', 'subject': '英语', 'area': 'english', 'icon': 'flower-bed', 'color': 'english',
     'name': 'do、make、build、create，都是「做」吗？', 'tag': '去设计花坛 →',
     'blurb': '从算花苗数量到搭围栏、设计图案，亲手布置班级花园。再看同一副拼图，拼好它和制作它各怎么说？'},
    {'route': 'english-learn', 'subject': '英语', 'area': 'english', 'icon': 'piano-keys', 'color': 'english',
     'name': 'learn、study、teach、practice，学会了吗？', 'tag': '试着认琴键 →',
     'blurb': '看过一遍就算学会了吗？从钢琴的黑白键里找出 C，再说说谁在教、自己练了什么、学会了什么。'},
    {'route': 'english-find', 'subject': '英语', 'area': 'english', 'icon': 'find-animal', 'color': 'english',
     'name': 'look for、find、find out、search，找到了吗？', 'tag': '去照片里找一找 →',
     'blurb': '树叶里藏着一只猫。正在找、找到了、查清了，英文分别怎么说？再试试把搜过的地方和要找的东西放进同一句话。'},
    {'route': 'english-senses', 'subject': '英语', 'area': 'english', 'icon': 'senses', 'color': 'english',
     'name': 'look、sound、smell、taste、feel，五感怎么说？', 'tag': '找出感官线索 →',
     'blurb': '只看照片，能确定苹果甜吗？试着用五个词描述同一个苹果，再看看“尝起来甜”和“尝起来像蜂蜜”怎么说。'},
    {'route': 'english-wear', 'subject': '英语', 'area': 'english', 'icon': 'jacket', 'color': 'english',
     'name': 'put on、wear、take off、dress，穿衣怎么说？', 'tag': '看动作选词 →',
     'blurb': '帽子正往头上戴、已经戴着、正往下摘，动词怎么换？再把外套换成 it，看看它应该站在哪里。'},
    {'route': 'english-borrow', 'subject': '英语', 'area': 'english', 'icon': 'loan', 'color': 'english',
     'name': 'borrow、lend、keep、return，借和还怎么说？', 'tag': '试着借一把尺 →',
     'blurb': '向同桌借直尺，为什么能用两种问法？换个主语说一说，再沿时间线算出借了多久、最晚哪天还。'},
    {'route': 'english-bring', 'subject': '英语', 'area': 'english', 'icon': 'parcel', 'color': 'english',
     'name': 'bring、take、carry、fetch 都是「拿」吗？', 'tag': '换个位置看 →',
     'blurb': '同一本书，从教室送到图书馆。谁说“带来”，谁说“带去”？再跟小狗去捡球，分清拿着走和去取回来。'},
    {'route': 'english-speaking', 'subject': '英语', 'area': 'english', 'icon': 'conversation', 'color': 'english',
     'name': 'say、tell、speak、talk 都是「说」', 'tag': '试试传话 →',
     'blurb': '喊一声加油，告诉队友开赛时间，用英语发言，赛后聊比赛。都要开口，英文该用哪个词？'},
    {'route': 'english-negation', 'subject': '英语', 'area': 'english', 'icon': 'no-entry', 'color': 'english',
     'name': "don't、didn't、not、no 都是「不」", 'tag': '看后面是什么 →',
     'blurb': "I don't like fish. 还是 I not like fish.？没有水说 no water 还是 not water？中文的「不」和「没」，英文怎么选？"},
    {'route': 'feihualing', 'subject': '古诗词', 'area': 'poetry', 'icon': 'feihualing', 'color': 'chinese',
     'name': '飞花令', 'tag': '开始练诗 →',
     'blurb': '选一个令字，想一句含这个字的诗，集满五句写成自己的诗单。'},
    {'route': 'poetry-map', 'subject': '古诗词', 'area': 'poetry', 'icon': 'poetry-map', 'color': 'chinese',
     'name': '诗词地图', 'tag': '看看这里有什么诗 →',
     'blurb': '黄鹤楼、庐山、西湖、玉门关……背过的诗按地点摆上中国地图，去哪儿玩先查查。'},
    {'route': 'poetry-seasons', 'subject': '古诗词', 'area': 'poetry', 'icon': 'seasons', 'color': 'chinese',
     'name': '诗词四季', 'tag': '跟着季节读诗 →',
     'blurb': '春风、夏蝉、秋月、冬雪——按季节读诗，也按思乡、送别、边塞这些心情找。'},
    {'route': 'words-tree', 'subject': '英语', 'area': 'english', 'icon': 'tree', 'color': 'english',
     'name': '词以类聚', 'tag': '看单词的结构 →',
     'blurb': '查一个词，逛拼写家族、词根词缀树和单词家谱，听拼读辨析。去构词实验室试词缀，到复合词工坊拼词，再做专项练习。'},
    {'route': 'idiom-scenes', 'subject': '语文', 'area': 'chinese', 'icon': 'idioms', 'color': 'chinese',
     'name': '场景成语', 'tag': '看看生活里的成语 →',
     'blurb': '从学习、心情和身边的小事出发，读懂成语，学会在一句话里用它。'},
    {'route': 'idiom-stories', 'subject': '语文', 'area': 'chinese', 'icon': 'idiom-stories', 'color': 'chinese',
     'name': '成语典故馆', 'tag': '读成语故事 →',
     'blurb': '负荆请罪、三顾茅庐、望梅止渴——按典籍翻看有人物故事的成语，顺着人物线索把典故串起来。'},
    {'route': 'idiom-quiz', 'subject': '语文', 'area': 'chinese', 'icon': 'idiom-guess', 'color': 'chinese',
     'name': '看释义猜成语', 'tag': '来猜一猜 →',
     'blurb': '读意思，把成语缺的字补出来。难度就是亮出的提示字数——从亮 3 个字到全部藏起来。'},
    {'route': 'idiom-emoji', 'subject': '语文', 'area': 'chinese', 'icon': 'emoji', 'color': 'chinese',
     'name': '成语表情猜猜看', 'tag': '看表情猜成语 →',
     'blurb': '看 emoji 猜成语：🐍➕🦶 是哪个？四选一点一点，猜对一个收一个。'},
    {'route': 'idiom-pairs', 'subject': '语文', 'area': 'chinese', 'icon': 'pairs', 'color': 'chinese',
     'name': '成语配对', 'tag': '连线配对 →',
     'blurb': '左边找一个成语，右边配它的近义或反义。画蛇添足配谁？雪中送炭又配谁？'},
    {'route': 'hanzi-polyphones', 'subject': '语文', 'area': 'chinese', 'icon': 'polyphone', 'color': 'chinese',
     'name': '多音字', 'tag': '认一认多音字 →',
     'blurb': '乐读 yuè 还是 lè？1,010 个多音字按读音看组词，再来几道「给词选读音」。'},
    {'route': 'sentence-hospital', 'subject': '语文', 'area': 'chinese', 'icon': 'sentence-hospital', 'color': 'chinese',
     'name': '病句医院', 'tag': '挂号接诊 →',
     'blurb': '四年级修改病句。先判断句子哪里出了毛病，再开一张保留原意的处方。'},
    {'route': 'typo-clinic', 'subject': '语文', 'area': 'chinese', 'icon': 'typo-clinic', 'color': 'chinese',
     'name': '错别字诊所', 'tag': '给字词做检查 →',
     'blurb': '给「江提」换个字，给「系鞋带」选个音。用四上教材的形近字和多音字练一练。'},
    {'route': 'hanzi-evolution', 'subject': '语文', 'area': 'chinese', 'icon': 'hanzi-evolution', 'color': 'chinese',
     'name': '汉字演变馆', 'tag': '看汉字长大 →',
     'blurb': '100 个常用字的四段成长史：先猜甲骨文，再看金文小篆，读字理小故事，顺手查笔顺。'},
    {'route': 'geometry-lab', 'subject': '数学', 'area': 'math', 'icon': 'geometry-motion', 'color': 'math',
     'name': '图形运动实验室', 'tag': '上方格纸试一试 →',
     'blurb': '拖一拖、转一转、折一折。在方格纸上做三个小实验，看看图形哪些地方变了。'},
    {'route': 'questionbank-olympiad', 'subject': '数学', 'area': 'math', 'icon': 'trophy', 'color': 'math',
     'name': '奥数挑战', 'tag': '来挑战 →',
     'blurb': '四年级奥数思维题：速算巧算、鸡兔同笼、盈亏还原、行程与逻辑推理，每题带思路解析，答错自动进错题本。'},
    {'route': 'probability-lab', 'subject': '数学', 'area': 'math', 'icon': 'probability', 'color': 'math',
     'name': '概率与统计乐园', 'tag': '掷一千次试试 →',
     'blurb': '掷骰上千次看频率压出 7 号小山，做小调查自动生成图表，再撒点估出 π——用实验推翻直觉。'},
    {'route': 'math-beauty', 'subject': '数学', 'area': 'math', 'icon': 'math-beauty', 'color': 'math',
     'name': '数学之美', 'tag': '动手发现规律 →',
     'blurb': '调黄金分点、拼斐波那契方格，看对称与分形，沿莫比乌斯环追踪朝向，再用橡皮变形走进拓扑。'},
    {'route': 'math-stories', 'subject': '数学', 'area': 'math', 'icon': 'history-people', 'color': 'math',
     'name': '数学家的故事', 'tag': '跟着数学家解题 →',
     'blurb': '读中外数学家的生平，试试他们解决的问题：从割圆、余数和七座桥，走到质数与守恒规律。'},
    {'route': 'triangle-angles', 'subject': '数学', 'area': 'math', 'icon': 'triangle-angles', 'color': 'math',
     'name': '三角形内角和', 'tag': '拼一拼，找未知角 →',
     'blurb': '从三条边和三个顶点开始，把三个角拼成平角，再解外角、组合图和多边形里的问号。'},
    {'route': 'arithmetic', 'subject': '数学', 'area': 'math', 'icon': 'math', 'color': 'math',
     'name': '简便运算', 'tag': '找伙伴，练巧算 →',
     'blurb': '从四年级讲义学凑整、配对和乘法分配律，再试试连除、小数和生活题。每课都能动笔练，也可以混合抽题。'},
    {'route': 'math-camp', 'subject': '数学', 'area': 'math', 'icon': 'math-camp', 'color': 'math',
     'name': '数学思维训练营', 'tag': '练方法，讲理由 →',
     'blurb': '逻辑推理、数独、幻方、找规律、巧算速算五条路线，先学方法，再闯入门、进阶与挑战，卡住时逐步看提示。'},
    {'route': 'measurement', 'subject': '数学', 'area': 'math', 'icon': 'measurement', 'color': 'math',
     'name': '单位与测量', 'tag': '换一换，估一估 →',
     'blurb': '练习长度、面积、体积与容量、重量和时间的单位换算，再用步数、量杯和计时器验证生活估算。'},
    {'route': 'math-formulas', 'subject': '数学', 'area': 'math', 'icon': 'formula', 'color': 'math',
     'name': '数学公式', 'tag': '查公式 →',
     'blurb': '小学一到六年级的公式速查手册：运算律、周长面积体积、行程植树鸡兔同笼、单位换算，初中高中在整理中。'},
)


# 学习广场的英语分类。教材和学习模块使用模块 code，专题使用注册路由名。
ENGLISH_TOPIC_GROUPS = (
    ('basics', '教材与发音', ('english', 'phonetics')),
    ('words', '单词与构词', ('words', 'word-mind-maps', 'words-tree', 'plurals')),
    ('grammar', '语法与句型', (
        'grammar', 'pronouns', 'english-mnemonics', 'english-timeline', 'english-sentence-lab',
        'english-comparison', 'english-prepositions', 'english-negation',
    )),
    ('talk', '日常交流', (
        'phrases', 'english-speaking', 'english-borrow', 'english-bring', 'english-good',
    )),
    ('travel', '出行与购物', (
        'english-go', 'english-directions', 'english-catch', 'english-shop', 'english-buy',
    )),
    ('life', '生活与动作', (
        'english-cut', 'english-melt', 'english-rise', 'english-pour', 'english-open',
        'english-cook', 'english-clean', 'english-grow', 'english-wear',
    )),
    ('learning', '学习与比赛', ('english-learn', 'english-make', 'english-win')),
    ('senses', '观察与感受', ('english-looking', 'english-find', 'english-senses')),
)


def special_entries():
    """解析好的首页专题卡列表，字段与模块卡完全同形，模板一个循环渲染。"""
    return [{'key': spec['route'], 'url': reverse(spec['route']), 'icon': spec['icon'], 'color_code': spec['color'],
             'subject_label': spec['subject'], 'area': spec['area'],
             'name': spec['name'], 'blurb': spec['blurb'], 'badge': spec['tag']}
            for spec in SPECIAL_ENTRIES]


def learning_overview(user):
    """登录用户的玩法学习摘要；没有专属进度口径的玩法（音标）不出现。"""
    overview = {}
    for code, entry in ENTRIES.items():
        summary = entry['learning_summary'](user)
        if summary is not None:
            overview[code] = summary
    return overview


def recent_activity(user, limit=8):
    """各玩法的最近学习行，供总览「最近学了什么」与教材等行合并。"""
    rows = []
    for entry in ENTRIES.values():
        collector = entry.get('recent')
        if collector:
            rows.extend(collector(user, limit))
    return rows
