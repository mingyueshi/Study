"""整理与清洁。区分物件的摆放、表面的状态和做事的方法。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-clean.json'
PHOTO_PATH = DATA_PATH.with_name('english-clean-photos.json')
FORMS = {
    'tidy': ('tidy', 'tidies', 'tidied', 'tidying'),
    'clean': ('clean', 'cleans', 'cleaned', 'cleaning'),
    'wash': ('wash', 'washes', 'washed', 'washing'),
    'wipe': ('wipe', 'wipes', 'wiped', 'wiping'),
    'sweep': ('sweep', 'sweeps', 'swept', 'sweeping'),
}
PAIRS = {
    'room': ('tidy', 'clean'), 'dishes': ('clean', 'wash'), 'table': ('clean', 'wipe'),
    'floor': ('clean', 'sweep'), 'hands': ('wash', 'wipe'), 'away': ('wipe', 'sweep'),
}
TOPIC = VerbTopic('整理和清洁', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4a-u2-d1': ('做家务歌谣', ('Wash', 'Wash', 'Sweep')),
    '4a-u2-d2': ('你能帮我吗，Bobby？', ('tidy', 'clean')),
    '4a-u2-d3': ('全家的阳光', ('clean', 'wash')),
}


def _desk(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '书桌实验缺少引导或小结')
    actions = TOPIC.list(data.get('actions'), '书桌动作')
    TOPIC.require(tuple(action.get('word') for action in actions) == ('tidy', 'clean'), '书桌需要整理、清洁两个动作')
    buttons = []
    for action in actions:
        key = action['word']
        sentence = TOPIC.sentence(action.get('example'), key)
        TOPIC.require(sentence['word'] == FORMS[key][2], '书桌动作需要过去式复述')
        buttons.append({**action, 'example': sentence})
    # 两个动作各改变一个条件。形容词可以在同一句里并列，单独校验状态句。
    states = TOPIC.list(data.get('states'), '书桌状态')
    labels = {'start': ('messy', 'dirty'), 'tidy': ('tidy', 'dirty'),
              'clean': ('clean', 'messy'), 'both': ('clean', 'tidy')}
    TOPIC.require(tuple(s.get('id') for s in states) == tuple(labels), '书桌需要四种状态')
    for state in states:
        key = state['id']
        expr = state.get('en', '')
        TOPIC.require(TOPIC.fields(state, 'en', 'zh', 'alt', 'tip') and expr.isascii()
                      and expr.startswith('The desk is ') and expr.endswith('.')
                      and tuple(w for w in expr[:-1].split() if w in ('dirty', 'messy', 'tidy', 'clean')) == labels[key],
                      f'{key} 的书桌状态与图示不符')
        if key != 'start':
            TOPIC.require(TOPIC.fields(state, 'task', 'label', 'hint'), f'{key} 缺少任务和提示')
    return {**data, 'actions': buttons, 'tasks': states[1:]}


def _reading(items):
    entries = TOPIC.list(items, '教材原文')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '三篇课文编号不全')
    prepared = []
    for entry in entries:
        title, words = BOOKS[entry['id']]
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip') and entry['anchor'].startswith('dialogue-'),
                      f'{title} 缺少原文定位或思考题')
        lines = TOPIC.list(entry.get('lines'), title)
        TOPIC.require(tuple(line.get('word') for line in lines) == words
                      and all(TOPIC.fields(line, 'speaker') for line in lines), f'{title} 的说话人或重点词不符')
        url = reverse('collection', kwargs={'code': 'primary-english-first'}, fragment=entry['anchor'],
                      query={'unit': '4a-u2', 'tab': 'texts'})
        prepared.append({**entry, 'title': title, 'lines': [TOPIC.sentence(line, title) for line in lines], 'url': url})
    return prepared


def prepare_topic(data):
    from .clean_methods import prepare_methods
    from .clean_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'clean-quiz'
    for row in topic['overview']:
        if row['id'] in ('tidy', 'clean'):
            row['pos'] = 'v. 动词\nadj. 形容词'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'desk': _desk(data.get('desk')), 'methods': prepare_methods(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_clean/index.html', {**load_topic(), 'study_area': 'english'})
