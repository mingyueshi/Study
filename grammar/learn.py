"""从看琴键到认出 C，分清学、教、练和学会。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-learn.json'
PHOTO_PATH = DATA_PATH.with_name('english-learn-photos.json')
FORMS = {
    'learn': ('learn', 'learns', 'learned', 'learning'),
    'study': ('study', 'studies', 'studied', 'studying'),
    'teach': ('teach', 'teaches', 'taught', 'teaching'),
    'practice': ('practice', 'practices', 'practiced', 'practicing'),
}
PAIRS = {
    'subject': ('learn', 'study'), 'result': ('study', 'learn'), 'roles': ('teach', 'learn'),
    'skill': ('learn', 'practice'), 'coach': ('teach', 'practice'), 'news': ('learn', 'study'),
}
TOPIC = VerbTopic('学与教', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4a-u1-d2': ('primary-english-first', '四上第一单元', '你能做到吗', 'learn'),
    '4b-u3-d3': ('primary-english-second', '四下第三单元', '小鸡学本领', 'teach'),
    '4b-u5-d2': ('primary-english-second', '四下第五单元', '艺术节上的古老文字', 'learn'),
}


def _keyboard(notes):
    """白键右沿是否有黑键。每段从分组边界开始和结束，不把三连黑键截成两连。"""
    return [{'name': name, 'black': name in 'CDFGA'} for name in notes]


def _keys(data, photos):
    steps = TOPIC.list(data, '认琴键')
    layouts = {'study': '', 'teach': 'CDEFGAB', 'practice': 'FGABCDE', 'learn': 'BCDEFGABCDE'}
    TOPIC.require(tuple(step.get('id') for step in steps) == tuple(layouts), '琴键需要观察、示范、练习和检验')
    result = []
    for step in steps:
        key = step['id']
        example = TOPIC.sentence(step.get('example'), key)
        TOPIC.require(TOPIC.fields(step, 'title', 'prompt') and example['family'] == key,
                      f'{key} 琴键提示或动词不符')
        if key == 'study':
            present = TOPIC.sentence(step.get('present'), key)
            TOPIC.require(present['word'] == 'studying' and example['word'] == 'studied'
                          and present['after'] == example['after'], '观察前后应对照同一件事的两种时态')
            step = {**step, 'present': present}
        result.append({**step, 'example': example, 'notes': _keyboard(layouts[key])})
    return {'steps': result, 'photo': TOPIC.photo('piano', photos, '认琴键')}


def _reading(items):
    entries = TOPIC.list(items, '教材原文')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '三处课文编号不全')
    result = []
    for row in entries:
        code, unit, title, word = BOOKS[row['id']]
        example = TOPIC.sentence(row, title)
        TOPIC.require(example['word'] == word and TOPIC.fields(row, 'speaker', 'question', 'tip', 'anchor')
                      and row['anchor'].startswith('dialogue-'), f'{title} 的词形、说话人、思考题或课文定位不全')
        url = reverse('collection', kwargs={'code': code}, fragment=row['anchor'],
                      query={'unit': row['id'].rsplit('-', 1)[0], 'tab': 'texts'})
        result.append({**row, 'unit': unit, 'title': title, 'example': example, 'url': url})
    return result


def prepare_topic(data):
    from .learn_quiz import prepare_quiz
    from .learn_skills import prepare_skills

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'learn-quiz'
    spelling = data.get('spelling')
    TOPIC.require(TOPIC.fields(spelling, 'text', 'anchor') and spelling['anchor'].startswith('w-')
                  and all(word in spelling['text'] for word in ('practice', 'practise')), '需要对照教材的英美拼写')
    url = reverse('collection', kwargs={'code': 'primary-english-second'},
                  query={'unit': '4b-u2', 'tab': 'words'}, fragment=spelling['anchor'])
    return {**topic, 'keys': _keys(data.get('keys'), topic['photos']), 'skills': prepare_skills(topic['photos']),
            'reading': _reading(data.get('reading')), 'spelling': {**spelling, 'url': url}}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_learn/index.html', {**load_topic(), 'study_area': 'english'})
