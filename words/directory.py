"""场景目录只编排入口，词卡及学习身份仍由场景和教材各自维护。"""
from django.urls import reverse

from catalog.english_word_links import english_word_expressions
from catalog.models import published_items
from lexicon.chinese import LessonResolver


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

# 场景引用固定目标，教材引用发布源键，避免按拼写选中同形异义词。
TIME_ENTRIES = {
    '年': 'primary:english:4a-u1:4a-u1:year',
    '月': '03781c89-d8eb-4acc-8932-05ef4351a0dc',
    '今天': '4b33a5ef-112d-4bc1-83ac-bee44d0c5d09',
    '明天': 'primary:english:4a-u6:4a-u6:tomorrow',
}


def textbook_entries():
    items = published_items().filter(kind='word', source_key__in=TIME_ENTRIES.values())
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


def scene_directory(state, books):
    by_code = {scene['code']: scene for scene in state['scenarios']}
    entries = {word['target_id']: word for word in state['words'] if word['zh']}
    entries.update(books)
    shortcuts = [
        {'label': label, 'word': entries[key]}
        for label, key in TIME_ENTRIES.items() if key in entries
    ]
    topics = []
    for label, codes in SCENE_TOPICS.items():
        scenes = [by_code.pop(f'u-{code}') for code in codes if f'u-{code}' in by_code]
        words = shortcuts if label == '时间' else []
        if scenes or words:
            topics.append({'label': label, 'scenes': scenes, 'shortcuts': words})
    if by_code:
        topics.append({'label': '其他场景', 'scenes': list(by_code.values())})
    return topics
