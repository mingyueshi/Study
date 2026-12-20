"""用量杯实验分清倒水的动作、水的去向和容器里的变化。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-pour.json'
PHOTO_PATH = DATA_PATH.with_name('english-pour-photos.json')
FORMS = {
    'pour': ('pour', 'pours', 'poured', 'pouring'),
    'fill': ('fill', 'fills', 'filled', 'filling'),
    'spill': ('spill', 'spills', 'spilled', 'spilling'),
    'empty': ('empty', 'empties', 'emptied', 'emptying'),
    'flow': ('flow', 'flows', 'flowed', 'flowing'),
}
PAIRS = {
    'vessel': ('pour', 'fill'), 'accident': ('pour', 'spill'), 'amount': ('fill', 'empty'),
    'path': ('pour', 'flow'), 'edge': ('flow', 'spill'), 'contents': ('empty', 'pour'),
}
TOPIC = VerbTopic('倒了水，杯子就满了吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    'water': ('4a-u2', 'drink water'),
    'rain': ('4a-u3', 'heavy rain'),
    'raindrop': ('4b-u5', 'raindrops fall'),
}
JUG, GLASS = 600, 300
# fill 指令要求一步刚好到杯沿。100 和 200 则只指定从壶里倒出的量。
COMMANDS = {
    '100': 'Pour out one hundred milliliters of water.',
    '200': 'Pour out two hundred milliliters of water.',
    'fill': 'Fill the glass to the brim.',
    'empty': 'Empty the glass into the sink.',
}
REPORTS = {
    '100': 'poured', '200': 'poured', 'empty': 'emptied',
    'partial': 'flowed', 'brim': 'filled', 'over': 'spilled', 'sink': 'flowed',
}


def _lab(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'hint'), '量杯实验缺少说明')
    reports = data.get('reports')
    TOPIC.require(isinstance(reports, dict) and set(reports) == set(REPORTS), '缺少水量变化例句')
    lines = {}
    for key, word in REPORTS.items():
        row = TOPIC.sentence(reports[key], key)
        TOPIC.require(row['word'] == word and TOPIC.text(row.get('tip')), f'{key} 的动作或提示不符')
        lines[key] = row
    tasks = TOPIC.list(data.get('tasks'), '量杯指令')
    TOPIC.require(tuple(t.get('id') for t in tasks) == ('little', 'full', 'over'), '需要三组量杯指令')
    prepared = []
    for task, goal in zip(tasks, [(0, 0), (300, 0), (300, 100)]):
        steps = task.get('steps')
        TOPIC.require(TOPIC.fields(task, 'title', 'done') and isinstance(steps, list) and steps,
                      '缺少听指令步骤或说明')
        jug, glass, spilled = JUG, 0, 0
        commands = []
        for step in steps:
            TOPIC.require(TOPIC.text(step) and step in COMMANDS, '未知量杯指令')
            amount = GLASS - glass if step == 'fill' else step
            action = str(amount)
            if step == 'empty':
                TOPIC.require(glass > 0, '杯里没水，无法倒空')
                glass = 0
            else:
                TOPIC.require(action in ('100', '200') and jug >= int(amount), '无法一步倒出指定水量')
                jug -= int(amount)
                glass += int(amount)
                spilled += max(0, glass - GLASS)
                glass = min(glass, GLASS)
            commands.append({'action': action, 'en': COMMANDS[step]})
        TOPIC.require((glass, spilled) == goal, '任务结束水量与目标不符')
        prepared.append({**task, 'steps': commands})
    samples = [{'en': COMMANDS[key], 'word': COMMANDS[key], 'zh': f'从壶里倒出 {key} 毫升水。'}
               for key in ('100', '200')]
    return {**data, 'jug': JUG, 'glass': GLASS, 'reports': lines, 'tasks': prepared, 'samples': samples}


def _reading(data):
    rows = TOPIC.list(data, '词卡拓展')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '需要 water、rain 和 raindrop 词卡')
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
    from .pour_patterns import prepare_patterns
    from .pour_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'pour-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'lab': _lab(data.get('lab')), 'patterns': prepare_patterns(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_pour/index.html', {**load_topic(), 'study_area': 'english'})
