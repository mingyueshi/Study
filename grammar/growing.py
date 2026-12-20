"""从种下到收获，读懂种植和生长、采摘和收成。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-grow.json'
PHOTO_PATH = DATA_PATH.with_name('english-grow-photos.json')
FORMS = {
    'plant': ('plant', 'plants', 'planted', 'planting'),
    'grow': ('grow', 'grows', 'grew', 'growing'),
    'pick': ('pick', 'picks', 'picked', 'picking'),
    'harvest': ('harvest', 'harvests', 'harvested', 'harvesting'),
}
PAIRS = {
    'start': ('plant', 'grow'), 'subject': ('grow', 'grow'), 'fruit': ('pick', 'harvest'),
    'field': ('plant', 'harvest'), 'choice': ('pick', 'pick'), 'change': ('grow', 'grow'),
}
TOPIC = VerbTopic('从种下到收获', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb

# 图中五个果实分两轮采摘，按位置记录哪一轮可摘。总数、各轮的目标和复述保持一致。
ROUNDS = (1, 2, 1, 1, 2)
STEPS = {
    'plant': ('planted', 'seedling'),
    'grow': ('grew', 'vine'),
    'first': ('picked', None),
    'second': ('picked', None),
    'harvest': ('harvested', 'basket'),
}
BOOKS = {
    '4b-u4-d1': ('四下第四单元', '小种子之歌', ('grow',)),
    '4b-u4-d2': ('四下第四单元', 'Sam 的种子', ('growing', 'plant')),
    '4b-u4-d3': ('四下第四单元', '花花和袁爷爷', ('grow',)),
    '4b-u6-d1': ('四下第六单元', '穿衣歌谣', ('pick',)),
}


def _crop(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '番茄日记缺少引导或小结')
    steps = TOPIC.list(data.get('steps'), '番茄日记')
    TOPIC.require(tuple(item.get('id') for item in steps) == tuple(STEPS), '番茄日记需包含五个阶段')
    counts = [ROUNDS.count(1), ROUNDS.count(2), len(ROUNDS)]
    numbers = ('zero', 'one', 'two', 'three', 'four', 'five')
    items = []
    for index, item in enumerate(steps):
        key = item['id']
        word, photo = STEPS[key]
        line = TOPIC.sentence(item.get('example'), key)
        TOPIC.require(TOPIC.fields(item, 'label', 'prompt', 'tip') and line['word'] == word, f'{key} 缺少日记说明或词形不对')
        choices = []
        if index < 2:
            wrong = item.get('wrong')
            TOPIC.require(TOPIC.fields(item, 'wrong', 'hint') and wrong in FAMILY and FAMILY[wrong] != line['family'],
                          f'{key} 缺少有效的干扰项或提示')
            choices = [word, wrong] if index == 0 else [wrong, word]
        else:
            count = counts[index - 2]
            quantity = numbers[count] + (' more' if key == 'second' else '')
            TOPIC.require(line['after'].startswith(f' {quantity} tomatoes') and f'{count} 个' in line['zh'],
                          f'{key} 的数量和采摘图不符')
            if key == 'harvest':
                TOPIC.require(TOPIC.fields(item, 'hint'), '需要总数提示')
                choices = [numbers[n] for n in sorted(counts)]
        answer = numbers[counts[-1]] if key == 'harvest' else word
        before, _, after = line['en'].partition(answer)
        items.append({**item, 'example': line, 'choices': choices,
                      'answer': answer, 'before': before, 'after': after,
                      'photo': TOPIC.photo(photo, photos, key) if photo else None})
    return {**data, 'steps': items, 'rounds': ROUNDS, 'counts': counts}


def _reading(items):
    entries = TOPIC.list(items, '教材原文')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '四篇课文编号不全')
    prepared = []
    for entry in entries:
        unit, title, words = BOOKS[entry['id']]
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip') and entry['anchor'].startswith('dialogue-'),
                      f'{title} 缺少原文定位或思考题')
        lines = TOPIC.list(entry.get('lines'), title)
        TOPIC.require(tuple(line.get('word') for line in lines) == words
                      and all(TOPIC.fields(line, 'speaker', 'zh') for line in lines), f'{title} 的说话人或重点词不符')
        examples = []
        for line in lines:
            if entry['id'] == '4b-u4-d3':
                # 原文中的 plants 是名词，不能把它当作本句的第二个动词。
                TOPIC.require(line.get('before') == 'He wants to ' and line.get('after') == ' tall rice plants.',
                              '水稻原句需要保留动词 grow 和名词 plants')
                examples.append({**line, 'family': 'grow', 'en': line['before'] + line['word'] + line['after']})
            else:
                examples.append(TOPIC.sentence(line, title))
        url = reverse('collection', kwargs={'code': 'primary-english-second'}, fragment=entry['anchor'],
                      query={'unit': entry['id'].rsplit('-', 1)[0], 'tab': 'texts'})
        prepared.append({**entry, 'unit': unit, 'title': title, 'lines': examples, 'url': url})
    return prepared


def prepare_topic(data):
    from .grow_quiz import prepare_quiz
    from .grow_subjects import prepare_subjects

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'grow-quiz'
    photos = topic['photos']
    return {**topic, 'crop': _crop(data.get('crop'), photos), 'subjects': prepare_subjects(photos),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_grow/index.html', {**load_topic(), 'study_area': 'english'})
