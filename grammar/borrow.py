"""同一件物品，借用人和出借人怎样描述？借到手、留用、归还各用什么词？"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-borrow.json'
PHOTO_PATH = DATA_PATH.with_name('english-borrow-photos.json')
FORMS = {
    'borrow': ('borrow', 'borrows', 'borrowed', 'borrowing'),
    'lend': ('lend', 'lends', 'lent', 'lending'),
    'keep': ('keep', 'keeps', 'kept', 'keeping'),
    'return': ('return', 'returns', 'returned', 'returning'),
}
PAIRS = {
    'roles': ('borrow', 'lend'), 'request': ('borrow', 'lend'), 'period': ('borrow', 'keep'),
    'due': ('keep', 'return'), 'past': ('lend', 'borrow'), 'back': ('return', 'return'),
}
TOPIC = VerbTopic('借', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb


def _exchanges(items, photos):
    """借用人问两次，再从两个人的视角回述同一笔借用。方向始终由参与者决定。"""
    rows = TOPIC.list(items, '借用情境')
    TOPIC.require(tuple(row.get('id') for row in rows) == ('ruler', 'umbrella', 'pencil'),
                  '借用情境要有直尺、雨伞和铅笔')
    exchanges = []
    for row in rows:
        key = row['id']
        TOPIC.require(TOPIC.fields(row, 'owner', 'user', 'item', 'scene', 'label')
                      and row['owner'] != row['user'] and row['item'].endswith(' ' + key),
                      f'{key} 的物品或借还双方有误')
        owner, user, item = row['owner'], row['user'], row['item']
        patterns = [
            ('Can I ', 'borrow', f' your {key}?'),
            ('Can you ', 'lend', f' me your {key}?'),
            (f'{user} ', 'borrowed', f' {item} from {owner}.'),
            (f'{owner} ', 'lent', f' {item} to {user}.'),
        ]
        translations = row.get('translations')
        TOPIC.require(isinstance(translations, list) and len(translations) == len(patterns),
                      f'{key} 的请求和回述都需要两句中文')
        lines = [TOPIC.sentence({'before': before, 'word': word, 'after': after, 'zh': zh}, key)
                 for (before, word, after), zh in zip(patterns, translations)]
        exchanges.append({**row, 'photo': TOPIC.photo(key, photos, '借用情境'),
                          'requests': lines[:2], 'reports': lines[2:]})
    return exchanges


def _reading(row, photos):
    TOPIC.require(TOPIC.fields(row, 'title', 'tip'), '缺少课文标题或讲解')
    original = TOPIC.sentence(row.get('original'), '泰瑞的长跑')
    parallel = TOPIC.sentence(row.get('parallel'), '留用实物')
    TOPIC.require(original['en'] == 'I keep running for five months.' and original['zh'] == '我坚持跑了五个月。',
                  '泰瑞的长跑要保留教材原句')
    TOPIC.require(parallel['word'] == 'keep' and parallel['after'].startswith(' the book '),
                  '自编对照句要用 keep 表示留用这本书')
    return {**row, 'original': original, 'parallel': parallel,
            'photo': TOPIC.photo('run', photos, '长跑')}


def prepare_topic(data):
    from .borrow_quiz import prepare_quiz
    from .borrow_time import prepare_time

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    photos = topic['photos']
    topic['quiz']['key'] = 'borrow-quiz'
    return {**topic, 'exchanges': _exchanges(data.get('exchanges'), photos),
            'reading': _reading(data.get('reading'), photos), 'timeline': prepare_time(photos)}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_borrow/index.html', {**load_topic(), 'study_area': 'english'})
