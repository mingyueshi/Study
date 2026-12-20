"""用门、门锁和电器的变化分清操作、动作和结果。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-open.json'
PHOTO_PATH = DATA_PATH.with_name('english-open-photos.json')
FORMS = {
    'open': ('open', 'opens', 'opened', 'opening'),
    'close': ('close', 'closes', 'closed', 'closing'),
    'lock': ('lock', 'locks', 'locked', 'locking'),
    'turn-on': ('turn on', 'turns on', 'turned on', 'turning on'),
    'turn-off': ('turn off', 'turns off', 'turned off', 'turning off'),
}
PAIRS = {
    'door': ('open', 'close'), 'key': ('close', 'lock'), 'laptop': ('open', 'turn-on'),
    'evening': ('close', 'turn-off'), 'power': ('turn-on', 'turn-off'), 'shop': ('open', 'close'),
}
TOPIC = VerbTopic('关上门就锁好了吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    'turn on': ('4a-u3', 'turn on the light'),
    'bang': ('4b-u2', 'Bang! The door closes.'),
    'off': ('4b-u5', 'turn off the light'),
}
OBJECTS = {'door': 'door', 'lamp': 'lamp', 'tv': 'TV'}
STATES = {'door': ('open', 'closed', 'locked'), 'lamp': ('off', 'on'), 'tv': ('off', 'on')}
# 这扇门用独立门锁，关门不会自动上锁。解锁后门仍合着。
MOVES = {
    'open': ('door', 'closed', 'open'), 'close': ('door', 'open', 'closed'),
    'lock': ('door', 'closed', 'locked'), 'unlock': ('door', 'locked', 'closed'),
    **{f'{key}-{end}': (key, start, end) for key in ('lamp', 'tv')
       for start, end in [('off', 'on'), ('on', 'off')]},
}


def _action(key, row, states):
    device, start, end = MOVES[key]
    target = OBJECTS[device]
    word = key if device == 'door' else 'turn-' + end
    base, _, past, _ = FORMS[word] if word != 'unlock' else ('unlock', 'unlocks', 'unlocked', 'unlocking')
    TOPIC.require(TOPIC.fields(row, 'label', 'command', 'past', 'tip'), f'{key} 缺少指令或动作说明')
    command = {'before': '', 'word': base.capitalize(), 'after': f' the {target}.', 'zh': row['command']}
    reported = {'before': 'I ', 'word': past, 'after': f' the {target}.', 'zh': row['past']}
    return {'id': key, 'device': device, 'start': start, 'end': end, 'label': row['label'], 'tip': row['tip'],
            'family': 'lock' if word == 'unlock' else word, 'result': states[device][end],
            'command': {**command, 'en': command['word'] + command['after']},
            'reported': {**reported, 'en': 'I ' + past + reported['after']}}


def _room(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '房间缺少操作说明')
    states = data.get('states')
    TOPIC.require(isinstance(states, dict) and set(states) == set(OBJECTS), '房间需要门、台灯和电视')
    prepared = {}
    for device, values in STATES.items():
        rows = states[device]
        TOPIC.require(isinstance(rows, dict) and set(rows) == set(values), f'{device} 缺少状态')
        prepared[device] = {}
        for value in values:
            row = rows[value]
            TOPIC.require(TOPIC.fields(row, 'label', 'zh'), f'{device} 缺少状态说明')
            before = f'The {OBJECTS[device]} is '
            prepared[device][value] = {**row, 'before': before, 'word': value, 'after': '.', 'en': before + value + '.'}
    actions = data.get('actions')
    TOPIC.require(isinstance(actions, dict) and set(actions) == set(MOVES), '缺少开关动作')
    actions = {key: _action(key, actions[key], prepared) for key in MOVES}
    tasks = TOPIC.list(data.get('tasks'), '听指令')
    TOPIC.require(tuple(task.get('id') for task in tasks) == ('read', 'leave', 'return'), '需要三组听指令任务')
    seen = set()
    for task in tasks:
        start, steps = task.get('start'), task.get('steps')
        TOPIC.require(TOPIC.fields(task, 'title', 'done') and isinstance(start, dict) and set(start) == set(STATES)
                      and all(start[k] in states for k, states in STATES.items()), '任务的初始状态不符')
        TOPIC.require(isinstance(steps, list) and steps and all(TOPIC.text(k) and k in MOVES for k in steps),
                      '任务引用了未知指令')
        current = start.copy()
        for key in steps:
            device, required, result = MOVES[key]
            TOPIC.require(current[device] == required, f'{task["title"]} 无法按顺序执行 {key}')
            current[device] = result
            seen.add(key)
    TOPIC.require(seen == set(MOVES), '听指令任务需要覆盖全部动作')
    initial = {'door': 'closed', 'lamp': 'off', 'tv': 'on'}
    return {'intro': data['intro'], 'tip': data['tip'], 'initial': initial, 'tasks': tasks,
            'actions': list(actions.values()), 'example': actions['close'],
            'model': {'actions': actions, 'states': prepared, 'tasks': tasks}}


def _reading(data):
    rows = TOPIC.list(data, '词卡')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '需要 turn on、bang 和 off 三张词卡')
    prepared = []
    for row in rows:
        key = row['id']
        unit, text = BOOKS[key]
        TOPIC.require(TOPIC.fields(row, 'title', 'anchor', 'question', 'tip')
                      and row['anchor'].startswith('w-'), f'{key} 缺少词卡定位或提示')
        example = TOPIC.sentence(row.get('example'), key)
        TOPIC.require(example['en'] == text, f'{key} 需要保留词卡原句')
        term = 'first' if unit.startswith('4a') else 'second'
        url = reverse('collection', kwargs={'code': 'primary-english-' + term}, fragment=row['anchor'],
                      query={'unit': unit, 'tab': 'words'})
        prepared.append({**row, 'example': example, 'url': url})
    return prepared


def prepare_topic(data):
    from .open_order import prepare_order
    from .open_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'open-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'room': _room(data.get('room')), 'order': prepare_order(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_open/index.html', {**load_topic(), 'study_area': 'english'})
