"""穿上、穿着、脱下与给人穿衣。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-wear.json'
PHOTO_PATH = DATA_PATH.with_name('english-wear-photos.json')
FORMS = {
    'put-on': ('put on', 'puts on', 'put on', 'putting on'),
    'wear': ('wear', 'wears', 'wore', 'wearing'),
    'take-off': ('take off', 'takes off', 'took off', 'taking off'),
    'dress': ('dress', 'dresses', 'dressed', 'dressing'),
}
PAIRS = {
    'action': ('put-on', 'wear'), 'opposite': ('put-on', 'take-off'), 'person': ('dress', 'put-on'),
    'ready': ('dress', 'wear'), 'past': ('put-on', 'take-off'), 'accessory': ('wear', 'take-off'),
}
TOPIC = VerbTopic('穿', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb


def _stages(rows, photos):
    """每件物品都经历三个时刻，练习和讲解共用一句话。"""
    items = TOPIC.list(rows, '穿戴观察')
    TOPIC.require(tuple(item.get('id') for item in items) == ('hat', 'glasses', 'scarf'),
                  '穿戴观察要依次使用帽子、眼镜和围巾')
    prepared = []
    for item in items:
        key = item['id']
        TOPIC.require(TOPIC.fields(item, 'label', 'subject'), f'{key} 缺物品或人物')
        steps = TOPIC.list(item.get('steps'), key)
        TOPIC.require(len(steps) == 3, f'{key} 需要三个时刻')
        lines = []
        for family, step in zip(('put-on', 'wear', 'take-off'), steps):
            TOPIC.require(TOPIC.fields(step, 'moment', 'clue', 'zh', 'tip'), f'{key} 缺时刻、观察提示或解释')
            line = TOPIC.sentence({'before': item['subject'] + ' is ', 'word': FORMS[family][3],
                                   'after': f' her {key}.', 'zh': step['zh']}, key)
            lines.append({**step, 'example': line})
        prepared.append({**item, 'photo': TOPIC.photo(key, photos, '穿戴观察'), 'steps': lines})
    return prepared


def _reading(reading, photos):
    TOPIC.require(TOPIC.fields(reading, 'question', 'tip'), '课文需要思考题和解释')
    lines = TOPIC.list(reading.get('lines'), '我穿着它呢')
    TOPIC.require(len(lines) == 4 and all(TOPIC.fields(line, 'who', 'en', 'zh') for line in lines)
                  and [line['who'] for line in lines] == ['Amy', 'Lingling', 'Amy', 'Lingling']
                  and 'blue dress' in lines[1]['en'] and "I'm wearing it!" in lines[3]['en'],
                  '保留两组课文原句和 it 指代的蓝裙子')
    return {**reading, 'photo': TOPIC.photo('blue-dress', photos, '蓝裙子')}


def prepare_topic(data):
    from .wear_order import prepare_order
    from .wear_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    photos = topic['photos']
    topic['quiz']['key'] = 'wear-quiz'
    return {**topic, 'stages': _stages(data.get('stages'), photos),
            'reading': _reading(data.get('reading'), photos), 'order': prepare_order(photos)}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_wear/index.html', {**load_topic(), 'study_area': 'english'})
