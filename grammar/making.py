"""从班级花园分清 do、make、build 和 create。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-make.json'
PHOTO_PATH = DATA_PATH.with_name('english-make-photos.json')
FORMS = {
    'do': ('do', 'does', 'did', 'doing'),
    'make': ('make', 'makes', 'made', 'making'),
    'build': ('build', 'builds', 'built', 'building'),
    'create': ('create', 'creates', 'created', 'creating'),
}
PAIRS = {
    'chores': ('do', 'make'), 'puzzle': ('do', 'make'), 'model': ('make', 'build'),
    'design': ('build', 'create'), 'change': ('make', 'create'), 'habits': ('do', 'build'),
}
TOPIC = VerbTopic('做和创造', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4b-u4-d2': ('primary-english-second', '四下第四单元', 'Sam 的种子', ('doing', 'making')),
    '4a-u2-d3': ('primary-english-first', '四上第二单元', '全家的阳光', ('make',)),
    '4b-u2-d3': ('primary-english-second', '四下第二单元', 'Jay 的生日礼物', ('making',)),
    '4b-u1-d2': ('primary-english-second', '四下第一单元', '他是做什么的？', ('does he do',)),
}


def _garden(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '花园缺少引导或总结')
    steps = TOPIC.list(data.get('steps'), '花园步骤')
    TOPIC.require(tuple(step.get('id') for step in steps) == WORDS, '花园步骤应依次覆盖四个动词')
    prepared = []
    for step in steps:
        key = step['id']
        cue = TOPIC.sentence(step.get('cue'), key)
        example = TOPIC.sentence(step.get('example'), key)
        TOPIC.require(TOPIC.fields(step, 'title', 'prompt', 'note') and cue['word'] == key
                      and example['word'] == FORMS[key][2], f'{key} 需要活动说明、原形和过去式例句')
        prepared.append({**step, 'cue': cue, 'example': example})
    plans = TOPIC.list(data.get('plans'), '种植方案')
    TOPIC.require(tuple(plan.get('id') for plan in plans) == ('rows', 'columns', 'alternate')
                  and all(TOPIC.fields(plan, 'label') for plan in plans), '需要横排、竖排和交错三套种植方案')
    # 从同一张 3×4 花坛图生成计算题和所有可编辑花位。0、1、2 分别代表三种花。
    rows, columns = 3, 4
    for plan in plans:
        types = plan.get('flowers')
        TOPIC.require(isinstance(types, list) and len(types) == rows * columns
                      and all(type(t) is int and t in (0, 1, 2) for t in types), '花位数量或花种不符')
    TOPIC.require(len({tuple(p['flowers']) for p in plans}) == len(plans), '花园方案不能重复')
    return {**data, 'steps': prepared, 'plots': range(rows * columns),
            'choices': [rows + columns, rows * columns, (rows + columns) * 2],
            'photo': TOPIC.photo('garden', photos, '班级花园')}


def _reading(items):
    entries = TOPIC.list(items, '教材选句')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '四处课文编号不全')
    result = []
    for entry in entries:
        code, unit, title, words = BOOKS[entry['id']]
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip') and entry['anchor'].startswith('dialogue-'),
                      f'{title} 缺少课文定位或思考题')
        lines = TOPIC.list(entry.get('lines'), title)
        TOPIC.require(tuple(line.get('word') for line in lines) == words
                      and all(TOPIC.fields(line, 'speaker', 'zh') for line in lines), f'{title} 的词形或说话人不符')
        examples = []
        for line in lines:
            if line['word'] == 'does he do':
                # 这一句同时有助动词和实义动词，保留整段高亮；其余例句仍只匹配一个词形。
                TOPIC.require(line.get('before') == 'What ' and line.get('after') == '?', '双 do 问句应与教材一致')
                examples.append({**line, 'en': 'What does he do?', 'family': 'do'})
            else:
                examples.append(TOPIC.sentence(line, title))
        url = reverse('collection', kwargs={'code': code}, fragment=entry['anchor'],
                      query={'unit': entry['id'].rsplit('-', 1)[0], 'tab': 'texts'})
        result.append({**entry, 'unit': unit, 'title': title, 'lines': examples, 'url': url})
    return result


def prepare_topic(data):
    from .make_quiz import prepare_quiz
    from .make_tasks import prepare_tasks

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'make-quiz'
    photos = topic['photos']
    return {**topic, 'garden': _garden(data.get('garden'), photos), 'tasks': prepare_tasks(photos),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_make/index.html', {**load_topic(), 'study_area': 'english'})
