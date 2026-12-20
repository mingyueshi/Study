"""用同一班公交车的到站和发车时刻判断是否赶上。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-catch.json'
PHOTO_PATH = DATA_PATH.with_name('english-catch-photos.json')
FORMS = {
    'leave': ('leave', 'leaves', 'left', 'leaving'),
    'arrive': ('arrive', 'arrives', 'arrived', 'arriving'),
    'wait': ('wait', 'waits', 'waited', 'waiting'),
    'catch': ('catch', 'catches', 'caught', 'catching'),
    'miss': ('miss', 'misses', 'missed', 'missing'),
}
PAIRS = {
    'trip': ('leave', 'arrive'), 'for': ('leave', 'leave'), 'place': ('arrive', 'arrive'),
    'wait': ('wait', 'catch'), 'result': ('catch', 'miss'), 'meaning': ('miss', 'miss'),
}
TOPIC = VerbTopic('赶上这班车了吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4a-u4-d3': ('first', '四上', '李翰的苹果树', "Don't worry. Let's wait for spring."),
    '4b-u4-d3': ('second', '四下', '花花和袁爷爷', 'I miss Grandpa.'),
    'miss': ('second', '四下', 'miss 词卡', 'miss the train'),
}

# 自编时刻表，以午夜起算的整分钟表示。关门时刻到站，已不能上车。
FIRST, CLOSE, SECOND = 480, 482, 495
STARTS = range(468, 481)
WALKS = (5, 8, 12)
INITIAL = (473, 8)


def _clock(minutes):
    return f'{minutes // 60:02}:{minutes % 60:02}'


def _bus(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip', 'early', 'boarding', 'late'), '公交站缺少时刻说明或提示')
    lines = data.get('lines')
    TOPIC.require(isinstance(lines, dict), '需要公交复述句')
    for name, form in [('left', 'left'), ('arrived', 'arrived'), ('waited', 'waited'), ('now', 'wait'),
                       ('caught', 'caught'), ('missed', 'missed'), ('next', 'waited')]:
        row = lines.get(name)
        dynamic = name in ('left', 'arrived', 'waited', 'next')
        TOPIC.require(TOPIC.fields(row, 'before', 'word', 'after', 'zh') and row['word'] == form
                      and all(row[k].count('{}') == int(dynamic) for k in ('after', 'zh')),
                      f'{name} 的词形或中英文时间不符')

    def sentence(name, value=''):
        row = lines[name]
        amount = f'{value} minute' + ('' if value == 1 else 's') if isinstance(value, int) else value
        return TOPIC.sentence({**row, 'after': row['after'].replace('{}', str(amount)),
                               'zh': row['zh'].replace('{}', str(value))}, name)

    starts = {t: sentence('left', _clock(t)) for t in STARTS}
    arrivals = {}
    for t in range(min(STARTS) + min(WALKS), max(STARTS) + max(WALKS) + 1):
        when = _clock(t)
        if t < FIRST:
            state, wait = 'early', FIRST - t
            outcome = [sentence('waited', wait), sentence('caught')]
        elif t < CLOSE:
            state, wait = 'boarding', 0
            outcome = [sentence('now'), sentence('caught')]
        else:
            state, wait = 'late', SECOND - t
            outcome = [sentence('missed'), sentence('next', wait)]
        arrivals[t] = {'time': when, 'state': state, 'label': data[state], 'wait': wait,
                       'lines': [sentence('arrived', when), *outcome]}

    tasks = TOPIC.list(data.get('tasks'), '倒推时间')
    TOPIC.require(tuple(q.get('at') for q in tasks) == (FIRST - 3, CLOSE - 1, SECOND - 5)
                  and all(TOPIC.fields(q, 'label', 'hint', 'en', 'zh') and q['en'].isascii() for q in tasks),
                  '倒推时间需要三个目标和中英文提示')
    start, walk = INITIAL
    return {**data, 'first': _clock(FIRST), 'close': _clock(CLOSE), 'second': _clock(SECOND),
            'min': min(STARTS), 'max': max(STARTS), 'walks': WALKS, 'start': start, 'walk': walk,
            'time': _clock(start), 'initial': arrivals[start + walk],
            'lines': [starts[start], *arrivals[start + walk]['lines']],
            'cases': {'starts': starts, 'arrivals': arrivals},
            'samples': [[starts[t], *arrivals[t + walk]['lines']] for t in (469, 474)]}


def _reading(data):
    entries = TOPIC.list(data, '教材')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '需要两篇课文与 miss 词卡')
    prepared = []
    for entry in entries:
        key = entry['id']
        term, unit, title, original = BOOKS[key]
        card = key == 'miss'
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip')
                      and entry['anchor'].startswith('w-' if card else 'dialogue-'), f'{title} 缺少原文定位或思考题')
        example = TOPIC.sentence(entry.get('example'), title)
        TOPIC.require(example['en'] == original, f'{title} 需要保留原文')
        url = reverse('collection', kwargs={'code': 'primary-english-' + term}, fragment=entry['anchor'],
                      query={'unit': '4b-u4' if card else key.rsplit('-', 1)[0], 'tab': 'words' if card else 'texts'})
        prepared.append({**entry, 'title': title, 'url': url, 'example': example, 'card': card, 'unit': unit})
    return prepared


def prepare_topic(data):
    from .catch_tickets import prepare_tickets
    from .catch_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'catch-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'bus': _bus(data.get('bus')), 'tickets': prepare_tickets(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_catch/index.html', {**load_topic(), 'study_area': 'english'})
