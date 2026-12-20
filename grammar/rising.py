"""从运动场上的同一件事，分清人做了什么、物体怎样变化。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-rise.json'
PHOTO_PATH = DATA_PATH.with_name('english-rise-photos.json')
FORMS = {
    'rise': ('rise', 'rises', 'rose', 'rising'),
    'raise': ('raise', 'raises', 'raised', 'raising'),
    'fall': ('fall', 'falls', 'fell', 'falling'),
    'lower': ('lower', 'lowers', 'lowered', 'lowering'),
    'drop': ('drop', 'drops', 'dropped', 'dropping'),
}
PAIRS = {
    'flag': ('rise', 'raise'), 'weather': ('rise', 'fall'), 'hand': ('raise', 'lower'),
    'ball': ('drop', 'fall'), 'prices': ('lower', 'drop'), 'level': ('fall', 'drop'),
}
TOPIC = VerbTopic('太阳升起和升旗都用 rise 吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    'shine': ('4b-u3', 'the sun shines'),
    'leaf': ('4b-u4', 'a leaf falls'),
    'fall': ('4b-u5', 'leaves fall'),
}
# 两个装置各自的状态和合法动作。放低球时机械爪仍抓着球，松开才落到垫子上。
STATES = {'flag': ('bottom', 'middle', 'top'), 'ball': ('mat', 'low', 'high')}
MOVES = {
    'raise-flag': ('flag', {'bottom': 'middle', 'middle': 'top'}, 'Raise the flag.'),
    'lower-flag': ('flag', {'top': 'middle', 'middle': 'bottom'}, 'Lower the flag.'),
    'pick': ('ball', {'mat': 'low'}, 'Pick up the ball.'),
    'raise-ball': ('ball', {'low': 'high'}, 'Raise the ball.'),
    'lower-ball': ('ball', {'high': 'low'}, 'Lower the ball.'),
    'drop': ('ball', {'high': 'mat', 'low': 'mat'}, 'Drop the ball.'),
}


def _field(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'hint'), '运动场缺少操作说明')
    labels = data.get('states')
    TOPIC.require(isinstance(labels, dict) and all(TOPIC.fields(labels.get(key), *states)
                  for key, states in STATES.items()), '缺少旗子或球的位置')
    actions = data.get('actions')
    TOPIC.require(isinstance(actions, dict) and set(actions) == set(MOVES), '缺少运动场动作')
    results = {'raise-flag': 'rose', 'lower-flag': 'came down', 'pick': 'rose',
               'raise-ball': 'rose', 'lower-ball': 'moved down', 'drop': 'fell'}
    prepared = {}
    for key, (device, moves, command) in MOVES.items():
        row = actions[key]
        TOPIC.require(TOPIC.fields(row, 'label', 'tip', 'blocked', 'actor', 'change'), f'{key} 缺少操作或反馈')
        # 同一事件的两句话分别以操作者和物体为主语，come down、pick up 也可用于描述。
        subject = 'The ' + device + ' '
        verb, rest = command.split(' ', 1)
        past = 'picked' if key == 'pick' else FORMS[verb.lower()][2]
        change = row.get('result')
        TOPIC.require(TOPIC.fields(change, 'word') and isinstance(change.get('after'), str)
                      and change['word'] == results[key]
                      and change['after'].endswith('.'), f'{key} 缺少物体变化')
        actor = {'before': 'I ', 'word': past, 'after': ' ' + rest, 'zh': row['actor']}
        result = {**change, 'before': subject, 'zh': row['change']}
        for line in (actor, result):
            line['en'] = line['before'] + line['word'] + line['after']
        prepared[key] = {**row, 'id': key, 'device': device, 'moves': moves, 'command': command,
                         'actor': actor, 'result': result}
    tasks = TOPIC.list(data.get('tasks'), '运动场听指令')
    TOPIC.require(tuple(t.get('id') for t in tasks) == ('start', 'control', 'finish'), '需要三组运动场指令')
    covered = set()
    for task in tasks:
        start, steps = task.get('start'), task.get('steps')
        TOPIC.require(TOPIC.fields(task, 'title', 'done') and isinstance(start, dict) and set(start) == set(STATES)
                      and all(start[k] in states for k, states in STATES.items()), '任务的起点不符')
        TOPIC.require(isinstance(steps, list) and steps and all(TOPIC.text(k) and k in MOVES for k in steps),
                      '任务引用了未知动作')
        state = start.copy()
        for key in steps:
            device, moves, _ = MOVES[key]
            TOPIC.require(state[device] in moves, f'{task["title"]} 无法执行 {key}')
            covered.add((key, state[device]))
            state[device] = moves[state[device]]
    TOPIC.require(covered == {(k, pos) for k, (_, moves, _) in MOVES.items() for pos in moves},
                  '听指令任务需要覆盖各位置的动作')
    return {**data, 'actions': list(prepared.values()), 'initial': {'flag': 'middle', 'ball': 'high'},
            'model': {'states': labels, 'tasks': tasks, 'actions': {
                k: {name: row[name] for name in ('device', 'moves', 'command', 'blocked')}
                for k, row in prepared.items()}}}


def _reading(data):
    rows = TOPIC.list(data, '词卡拓展')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '需要 shine、leaf 和 fall 词卡')
    prepared = []
    for row in rows:
        key = row['id']
        unit, text = BOOKS[key]
        TOPIC.require(TOPIC.fields(row, 'title', 'anchor', 'zh', 'question', 'tip')
                      and row['anchor'].startswith('w-'), f'{key} 缺少词卡定位或说明')
        url = reverse('collection', kwargs={'code': 'primary-english-second'}, fragment=row['anchor'],
                      query={'unit': unit, 'tab': 'words'})
        prepared.append({**row, 'phrase': {'en': text, 'word': text, 'zh': row['zh']},
                         'example': TOPIC.sentence(row.get('example'), key), 'url': url})
    return prepared


def prepare_topic(data):
    from .rise_changes import prepare_changes
    from .rise_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'rise-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'field': _field(data.get('field')), 'changes': prepare_changes(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_rise/index.html', {**load_topic(), 'study_area': 'english'})
