"""找东西、找到了、查明信息与搜索范围。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-find.json'
PHOTO_PATH = DATA_PATH.with_name('english-find-photos.json')
FORMS = {
    'look-for': ('look for', 'looks for', 'looked for', 'looking for'),
    'find': ('find', 'finds', 'found', 'finding'),
    'find-out': ('find out', 'finds out', 'found out', 'finding out'),
    'search': ('search', 'searches', 'searched', 'searching'),
}
PAIRS = {
    'result': ('look-for', 'find'), 'answer': ('find', 'find-out'), 'place': ('search', 'search'),
    'effort': ('look-for', 'search'), 'question': ('find', 'find-out'), 'chance': ('find', 'look-for'),
}
TOPIC = VerbTopic('寻找', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4b-u6-d2': ('primary-english-second', '四下第六单元', '我穿着它呢', 'looking for'),
    '4b-u5-d3': ('primary-english-second', '四下第五单元', '一次特别的郊游', 'find'),
    '4a-u6-d2': ('primary-english-first', '四上第六单元', '猫咪苏苏去哪儿', 'find out'),
}


def _trail(items, photos):
    scenes = TOPIC.list(items, '实景寻踪')
    TOPIC.require(tuple(item.get('id') for item in scenes) == ('cat', 'frog', 'bird'), '需要猫、青蛙和鸟三处实景')
    result = []
    for item in scenes:
        key = item['id']
        TOPIC.require(TOPIC.fields(item, 'label', 'hint', 'location', 'question', 'note'), f'{key} 缺少线索或记录')
        options = item.get('options')
        TOPIC.require(isinstance(options, list) and len(options) == 2 and all(map(TOPIC.text, options))
                      and len(set(options)) == 2 and item.get('answer') in options
                      and item['answer'] in item['note'], f'{key} 两个选项中要有一项可从记录中读出')
        # 原图不裁切。定位框依次为左、上、宽、高，单位为图片百分比。
        box = item.get('box')
        TOPIC.require(isinstance(box, list) and len(box) == 4 and all(type(n) in (int, float) and 0 <= n <= 100 for n in box),
                      f'{key} 定位框需要四个百分数')
        x, y, w, h = box
        TOPIC.require(0 < w <= 100 - x and 0 < h <= 100 - y, f'{key} 定位框必须在原图内')
        label = item['label']
        seek = TOPIC.sentence({'before': "I'm ", 'word': 'looking for', 'after': f' a {key}.',
                               'zh': f'我正在找一只{label}。'}, key)
        found = TOPIC.sentence({'before': 'I ', 'word': 'found', 'after': f' the {key}!',
                                'zh': f'我找到那只{label}了！'}, key)
        fact = TOPIC.sentence(item.get('fact'), key)
        TOPIC.require(fact['word'] == 'found out', f'{key} 需要用 found out 说出查明的信息')
        result.append({**item, 'photo': TOPIC.photo(key, photos, key), 'seek': seek, 'found': found, 'fact': fact})
    return result


def _reading(items):
    excerpts = TOPIC.list(items, '教材原文')
    TOPIC.require(tuple(item.get('id') for item in excerpts) == tuple(BOOKS), '三处教材原文编号不全')
    result = []
    for item in excerpts:
        code, unit, title, word = BOOKS[item['id']]
        line = TOPIC.sentence(item, title)
        TOPIC.require(line['word'] == word and TOPIC.fields(item, 'speaker', 'question', 'tip'),
                      f'{title} 缺少教材词形、说话人或思考题')
        url = reverse('collection', kwargs={'code': code},
                      query={'unit': item['id'].rsplit('-', 1)[0], 'tab': 'texts'})
        result.append({**item, 'unit': unit, 'title': title, 'example': line, 'url': url})
    return result


def prepare_topic(data):
    from .find_quiz import prepare_quiz
    from .find_search import prepare_search

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'find-quiz'
    return {**topic, 'trail': _trail(data.get('trail'), topic['photos']),
            'reading': _reading(data.get('reading')), 'search': prepare_search(topic['photos'])}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_find/index.html', {**load_topic(), 'study_area': 'english'})
