"""物品移向哪里、说话人在哪里、怎样搬运、是否去取再回来。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-bring.json'
PHOTO_PATH = DATA_PATH.with_name('english-bring-photos.json')
FORMS = {
    'bring': ('bring', 'brings', 'brought', 'bringing'),
    'take': ('take', 'takes', 'took', 'taking'),
    'carry': ('carry', 'carries', 'carried', 'carrying'),
    'fetch': ('fetch', 'fetches', 'fetched', 'fetching'),
}
PAIRS = {
    'direction': ('bring', 'take'), 'meeting': ('bring', 'take'), 'hands': ('carry', 'take'),
    'roundtrip': ('fetch', 'bring'), 'load': ('fetch', 'carry'), 'past': ('bring', 'take'),
}
TOPIC = VerbTopic('拿', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb

# 每条路线的物品和两处实景共用一个数据源。换说话人不能调换出发点和终点。
TRIPS = {
    'book': ('the book', 'classroom', 'library'),
    'cake': ('the cake', 'kitchen', 'party'),
}


def _trips(rows, photos):
    TOPIC.require(tuple(row.get('id') for row in TOPIC.list(rows, '换位思考')) == tuple(TRIPS),
                  '保留送书、送蛋糕两条路线')
    trips = []
    for row in rows:
        item, start, end = TRIPS[row['id']]
        TOPIC.require(TOPIC.fields(row, 'label', 'object', 'plan'), '路线缺物品或说明')
        sides = TOPIC.list(row.get('sides'), row['label'], 2)
        TOPIC.require(len(sides) == 2, '每条路线都要有两位说话人')
        views = []
        for side, photo, verb in zip(sides, (start, end), ('take', 'bring')):
            TOPIC.require(TOPIC.fields(side, 'place', 'person', 'hint', 'why'), '缺地点、说话人或提示')
            example = TOPIC.sentence(side.get('sentence'), row['label'])
            TOPIC.require(example['word'] == verb and example['after'].startswith(f' {item} ')
                          and (' here' in example['after']) == (verb == 'bring'), '方向、物品或说话位置不匹配')
            views.append({**side, 'photo': TOPIC.photo(photo, photos, row['label']), 'example': example})
        trips.append({**row, 'sides': views})
    return trips


def _reading(data, photos):
    TOPIC.require(TOPIC.fields(data, 'title', 'tip'), '课文缺说明')
    lines = TOPIC.list(data.get('lines'), '雪天课文', 3)
    TOPIC.require(len(lines) == 3 and all(TOPIC.fields(line, 'en', 'zh', 'role') and line['en'].isascii()
                                          for line in lines)
                  and [VERB.findall(line['en']) for line in lines] == [[], ['takes'], []],
                  '课文保留收箱子、送雪、见到雪的三句原文')
    new_line = TOPIC.sentence(data.get('reply'), '换成孩子来说')
    TOPIC.require(new_line['word'] == 'brings' and 'the snow' in new_line['en'], '补写要从孩子的角度说带来雪')
    return {**data, 'lines': [{**row, 'photo': TOPIC.photo(photo, photos, '课文')}
                               for row, photo in zip(lines, ('parcel', 'boxes', 'snow'))], 'reply': new_line}


def prepare_topic(data):
    from .bring_quiz import prepare_quiz
    from .bring_route import prepare_route

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'bring-quiz'
    photos = topic['photos']
    return {**topic, 'trips': _trips(data.get('trips'), photos),
            'reading': _reading(data.get('reading'), photos), 'route': prepare_route(photos)}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_bring/index.html', {**load_topic(), 'study_area': 'english'})
