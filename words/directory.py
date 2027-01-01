"""场景目录只编排入口，词卡及学习身份仍由场景和教材各自维护。"""
from django.urls import reverse

from catalog.english_word_links import english_word_expressions
from catalog.models import published_items
from lexicon.chinese import LessonResolver

from .crosslinks import tree_link


SCENE_TOPICS = {
    '校园学习': ('classroom', 'schoolbag', 'school', 'subjects'),
    '时间': ('months', 'week', 'time', 'seasons', 'festivals'),
    '人物与健康': ('family', 'friends', 'greetings', 'feelings', 'body', 'illness', 'jobs'),
    '居家生活': ('home', 'bathroom', 'clothes', 'housework'),
    '食物与饮品': ('food', 'fruit', 'vegetables', 'snacks'),
    '动物与自然': ('animals', 'pets', 'farm', 'insects', 'sea', 'plants', 'nature', 'sky'),
    '社区与出行': ('town', 'shopping', 'directions', 'transport', 'travel'),
    '活动与爱好': ('actions', 'sports', 'instruments', 'toys', 'camping'),
    '观察与比较': ('colours', 'numbers', 'shapes', 'opposites'),
}

# 教材另有的两个时间词按发布源键取，避免按拼写选中同形异义词；场景里已有的词不重复取。
TEXTBOOK_TIME_KEYS = (
    'primary:english:4a-u1:4a-u1:year',
    'primary:english:4a-u6:4a-u6:tomorrow',
)

# 场景里只给搭配，讲解放在专题页。按拼写挂链接，进专题后直接落到对应的那条路。
TOPIC_LINKS = {
    'go to school': ('english-go', 'purpose'),
    'go to bed': ('english-go', 'purpose'),
}

# 时间分块只给一句提示，选词的讲解放在专题页的时间一节。按分块 ID 挂链接。
BLOCK_TOPIC_LINKS = frozenset({'time-year-month-day', 'time-week', 'time-day-parts', 'time-expressions'})


def add_topic_links(state):
    urls = {target: reverse(target[0], query={'route': target[1]}) for target in set(TOPIC_LINKS.values())}
    for word in state['words']:
        target = TOPIC_LINKS.get(word['en'].lower())
        if target:
            word['topic'] = {'url': urls[target], 'label': 'go 出门指南'}
    # 词头在词以类聚里有讲解时再给一个入口，已有的专题链接优先。拓展词没有掌握目标，同样按词头匹配。
    for word in [*state['words'], *state.get('extensions', ())]:
        if 'topic' not in word and (link := tree_link(word['en'])):
            word['topic'] = link
    url = reverse('english-prepositions') + '#time'
    for topic in state.get('blocks', []):
        for block in topic['blocks']:
            # 分块的 topic 字段留给所属主题名（搜索用），讲解链接另起名字。
            if block['id'] in BLOCK_TOPIC_LINKS:
                block['topic_link'] = {'url': url, 'label': 'in、on、at 时空指南'}


def textbook_entries():
    items = published_items().filter(kind='word', source_key__in=TEXTBOOK_TIME_KEYS)
    resolver = LessonResolver(items)
    entries = {}
    for item in items:
        resolver.project(item)
        selection = getattr(item, 'word_selection', {})
        if not selection.get('available'):
            continue
        expressions = english_word_expressions(item)
        entries[item.source_key] = {
            'id': f'book-{item.pk}', 'en': selection['headword'], 'zh': selection['definition'],
            'ipa': (selection.get('pronunciation') or {}).get('value', ''),
            'chinese_example': selection.get('chinese_example', ''),
            'phrases': expressions['phrases'] if expressions else [],
            'emoji': item.source_payload.get('emoji', ''), 'segments': item.source_payload.get('parts', []),
            'memo': item.source_payload.get('memo', ''), 'textbook_url': reverse('item', args=[item.pk]),
        }
    return entries


def scene_directory(state, blocks=None, hidden=()):
    """blocks 按主题名提供分块入口；hidden 里的场景由分块页进入，不在侧栏重复列出。
    同时给每个场景标上所属主题，搜索按主题匹配时不依赖侧栏里有没有它的按钮。"""
    blocks = blocks or {}
    by_code = {scene['code']: scene for scene in state['scenarios']}
    topic_of = {f'u-{code}': label for label, codes in SCENE_TOPICS.items() for code in codes}
    for scene in state['scenarios']:
        scene['topic'] = topic_of.get(scene['code'], '其他场景')
    topics = []
    for label, codes in SCENE_TOPICS.items():
        scenes = []
        for code in codes:
            scene = by_code.pop(f'u-{code}', None)
            if scene and f'u-{code}' not in hidden:
                scenes.append(scene)
        entries = blocks.get(label, [])
        if scenes or entries:
            topics.append({'label': label, 'scenes': scenes, 'blocks': entries})
    if by_code:
        topics.append({'label': '其他场景', 'scenes': list(by_code.values()), 'blocks': []})
    return topics
