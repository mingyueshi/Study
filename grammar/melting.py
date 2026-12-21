"""用同一个浅盘比较融化、溶解与水的状态变化。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-melt.json'
PHOTO_PATH = DATA_PATH.with_name('english-melt-photos.json')
FORMS = {
    'melt': ('melt', 'melts', 'melted', 'melting'),
    'freeze': ('freeze', 'freezes', 'froze', 'freezing'),
    'dissolve': ('dissolve', 'dissolves', 'dissolved', 'dissolving'),
    'evaporate': ('evaporate', 'evaporates', 'evaporated', 'evaporating'),
    'condense': ('condense', 'condenses', 'condensed', 'condensing'),
}
PAIRS = {
    'mix': ('melt', 'dissolve'), 'ice': ('melt', 'freeze'), 'air': ('evaporate', 'condense'),
    'salt': ('dissolve', 'evaporate'), 'cold': ('condense', 'freeze'), 'puddle': ('melt', 'evaporate'),
}
TOPIC = VerbTopic('冰和盐「化了」都用 melt 吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    'snow': ('4a-u3', 'play in the snow'),
    'ice cream': ('4a-u3', 'eat ice cream'),
    'raindrop': ('4b-u5', 'raindrops fall'),
}
# 每一步只展示变化结束后的观察结果。冷板上的水珠与盘里的物质分开记录。
STATES = {
    'ice': ('ice', False), 'water': ('water', False), 'brine': ('brine', False),
    'dry': ('dry', False), 'crystals': ('crystals', False),
    'dew': ('dry', True), 'salt-dew': ('crystals', True),
}
MOVES = {
    'melt': {'ice': 'water'},
    'freeze': {'water': 'ice'},
    'dissolve': {'water': 'brine'},
    'evaporate': {'water': 'dry', 'brine': 'crystals'},
    'condense': {'dry': 'dew', 'crystals': 'salt-dew'},
}


def _lab(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'zoom'), '实验缺少说明')
    predictions = TOPIC.list(data.get('predictions'), '盐水预测')
    TOPIC.require(len(predictions) == 2 and all(TOPIC.fields(row, 'guess', 'feedback') for row in predictions)
                  and len({row['guess'] for row in predictions}) == 2, '需要两种不同的预测和验证反馈')
    actions, notes = data.get('actions'), data.get('observations')
    TOPIC.require(isinstance(actions, dict) and set(actions) == set(WORDS), '需要五个实验动作')
    TOPIC.require(isinstance(notes, dict) and set(notes) == set(STATES), '缺少实验现象')
    states = {}
    prepared = []
    for key, moves in MOVES.items():
        action = actions[key]
        TOPIC.require(TOPIC.fields(action, 'label', 'blocked'), f'{key} 缺少操作提示')
        command = TOPIC.sentence(action.get('command'), key)
        TOPIC.require(command['word'].lower() == key, f'{key} 指令需要对应的动词原形')
        prepared.append({**action, 'id': key, 'command': command})
        for target in moves.values():
            note = notes[target]
            TOPIC.require(TOPIC.fields(note, 'label', 'tip', 'hint'), f'{target} 缺少现象说明')
            result = TOPIC.sentence(note.get('result'), target)
            TOPIC.require(result['word'].lower() == FORMS[key][2], f'{target} 需用对应的过去式描述变化')
            dish, wet = STATES[target]
            states[target] = {**note, 'dish': dish, 'wet': wet, 'result': result, 'command': command, 'id': target}
    tasks = TOPIC.list(data.get('tasks'), '实验听指令')
    TOPIC.require(tuple(row.get('id') for row in tasks) == ('again', 'salt', 'drops'), '需要三组听指令任务')
    visited = set()
    for task, goal in zip(tasks, ('ice', 'salt-dew', 'dew')):
        start, steps = task.get('start'), task.get('steps')
        TOPIC.require(TOPIC.fields(task, 'title', 'done') and start in ('ice', 'water'), '任务起点或说明不符')
        TOPIC.require(isinstance(steps, list) and steps and all(TOPIC.text(k) and k in MOVES for k in steps),
                      '听指令任务引用了未知动作')
        current = start
        for key in steps:
            TOPIC.require(current in MOVES[key], f'{task["title"]} 无法执行 {key}')
            current = MOVES[key][current]
            visited.add(current)
        TOPIC.require(current == goal, '实验结束状态和任务不符')
    TOPIC.require(visited == set(STATES), '听指令任务需要覆盖全部实验现象')
    return {**data, 'actions': prepared, 'states': states,
            'model': {'tasks': tasks, 'moves': MOVES, 'states': {
                key: {k: row[k] for k in ('dish', 'wet', 'label', 'hint')} for key, row in states.items()}}}


def _reading(data):
    rows = TOPIC.list(data, '词卡拓展')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '需要 snow、ice cream 和 raindrop 词卡')
    prepared = []
    for row in rows:
        key = row['id']
        unit, text = BOOKS[key]
        TOPIC.require(TOPIC.fields(row, 'title', 'anchor', 'zh', 'question', 'tip')
                      and row['anchor'].startswith('w-'), f'{key} 缺少词卡定位或说明')
        term = 'first' if unit.startswith('4a') else 'second'
        url = reverse('collection', kwargs={'code': 'primary-english-' + term}, fragment=row['anchor'],
                      query={'unit': unit, 'tab': 'words'})
        prepared.append({**row, 'phrase': {'en': text, 'word': text, 'zh': row['zh']},
                         'example': TOPIC.sentence(row.get('example'), key), 'url': url})
    return prepared


def prepare_topic(data):
    from .melt_reports import prepare_reports
    from .melt_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'melt-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'lab': _lab(data.get('lab')), 'reports': prepare_reports(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_melt/index.html', {**load_topic(), 'study_area': 'english'})
