"""在同一块虚拟砧板上比较去皮、对半切、切片、切块和切丁。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-cut.json'
PHOTO_PATH = DATA_PATH.with_name('english-cut-photos.json')
FORMS = {
    'cut': ('cut', 'cuts', 'cut', 'cutting'),
    'slice': ('slice', 'slices', 'sliced', 'slicing'),
    'chop': ('chop', 'chops', 'chopped', 'chopping'),
    'dice': ('dice', 'dices', 'diced', 'dicing'),
    'peel': ('peel', 'peels', 'peeled', 'peeling'),
}
PAIRS = {
    'halves': ('cut', 'slice'), 'shape': ('slice', 'dice'), 'size': ('chop', 'dice'),
    'skin': ('peel', 'cut'), 'thin': ('slice', 'chop'), 'prep': ('peel', 'dice'),
}
TOPIC = VerbTopic('切片、切块、切丁都能说 cut 吗', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    'cut': ('4a-u2', 'cut with scissors'),
    'pick': ('4a-u2', 'pick apples'),
    'bake': ('4b-u1', 'bake bread'),
}
# 皮和形状分开。自由比较时可以换一根，听指令时只许继续处理手头这根。
SHAPES = {'cut': 'halves', 'slice': 'rounds', 'chop': 'chunks', 'dice': 'cubes', 'peel': 'whole'}
GOALS = {'sandwich': ('rounds', True), 'salad': ('cubes', False), 'soup': ('chunks', True)}


def _board(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'hint', 'predict'), '砧板缺少引导')
    actions = TOPIC.list(data.get('actions'), '备菜动作')
    TOPIC.require(tuple(a.get('id') for a in actions) == WORDS, '每个动词需要一个操作')
    prepared = []
    for item in actions:
        key = item['id']
        TOPIC.require(TOPIC.fields(item, 'label', 'shape', 'tip', 'clue'), f'{key} 缺少结果或提示')
        command = TOPIC.sentence(item.get('command'), key)
        result = TOPIC.sentence(item.get('result'), key)
        TOPIC.require(command['word'].lower() == key and result['word'].lower() == FORMS[key][2],
                      f'{key} 需要用原形发指令、过去式描述结果')
        prepared.append({**item, 'command': command, 'result': result})
    tests = data.get('order')
    TOPIC.require(isinstance(tests, list) and all(TOPIC.text(k) for k in tests)
                  and sorted(tests) == sorted(WORDS), '看英文猜结果需覆盖五个动作各一次')
    tasks = TOPIC.list(data.get('tasks'), '听指令备菜')
    TOPIC.require(tuple(t.get('id') for t in tasks) == tuple(GOALS), '需要三组备菜任务')
    used = set()
    for task in tasks:
        TOPIC.require(TOPIC.fields(task, 'title', 'done'), '任务缺少名称或总结')
        steps = task.get('steps')
        TOPIC.require(isinstance(steps, list) and 2 <= len(steps) <= 3
                      and all(TOPIC.text(k) and k in SHAPES for k in steps), '需要两到三条有效的备菜指令')
        shape, peeled = 'whole', False
        for key in steps:
            TOPIC.require(shape in ('whole', 'halves') and (key not in ('peel', 'cut') or shape == 'whole')
                          and not (peeled and key == 'peel'), f'{task["title"]} 无法继续执行 {key}')
            shape = SHAPES[key]
            peeled = peeled or key == 'peel'
            used.add(key)
        TOPIC.require((shape, peeled) == GOALS[task['id']], f'{task["title"]} 成品与要求不符')
    TOPIC.require(used == set(WORDS), '听指令需覆盖五个动作')
    return {**data, 'actions': prepared, 'model': {'shapes': SHAPES, 'tasks': tasks, 'order': tests}}


def _reading(data):
    rows = TOPIC.list(data, '词卡拓展')
    TOPIC.require(tuple(row.get('id') for row in rows) == tuple(BOOKS), '需要 cut、pick 和 bake 词卡')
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
    from .cut_portions import prepare_portions
    from .cut_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'cut-quiz'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'board': _board(data.get('board')), 'portions': prepare_portions(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    return prepare_topic(json.loads(DATA_PATH.read_text(encoding='utf-8')))


@require_safe
def index(request):
    return render(request, 'english_cut/index.html', {**load_topic(), 'study_area': 'english'})
