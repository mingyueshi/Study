"""用观察依据区分五个感官系动词。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-senses.json'
PHOTO_PATH = DATA_PATH.with_name('english-senses-photos.json')
FORMS = {
    'look': ('look', 'looks', 'looked', 'looking'),
    'sound': ('sound', 'sounds', 'sounded', 'sounding'),
    'smell': ('smell', 'smells', 'smelled', 'smelling'),
    'taste': ('taste', 'tastes', 'tasted', 'tasting'),
    'feel': ('feel', 'feels', 'felt', 'feeling'),
}
PAIRS = {
    'evidence': ('look', 'taste'), 'aroma': ('smell', 'taste'), 'voice': ('look', 'sound'),
    'touch': ('look', 'feel'), 'sample': ('taste', 'taste'), 'mood': ('sound', 'feel'),
}
TOPIC = VerbTopic('五感', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4a-u3-d3': ('primary-english-first', '四上第三单元', '三亚的「雪天」', 'taste'),
    '4b-u2-d2': ('primary-english-second', '四下第二单元', 'Amy 的京剧之约', 'feeling'),
}


def _observe(items, photos):
    scenes = TOPIC.list(items, '观察记录')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == ('apple', 'bread'), '需要苹果和面包两组观察')
    result = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption'), f'{key} 需要观察任务')
        steps = []
        for row in TOPIC.list(scene.get('steps'), key):
            TOPIC.require(TOPIC.fields(row, 'label', 'clue', 'why'), f'{key} 缺少感官线索或解释')
            sentence = TOPIC.sentence(row, key)
            family = sentence['family']
            TOPIC.require(sentence['word'] == FORMS[family][1], f'{key} 例句主语为单数，动词用第三人称单数')
            steps.append({**row, 'example': sentence})
        families = [item['example']['family'] for item in steps]
        TOPIC.require(len(steps) == len(WORDS) and set(families) == set(WORDS) and families[0] == 'look',
                      f'{key} 从看图开始，每种感官各一次')
        photo = {**TOPIC.photo(key, photos, key), 'caption': scene['caption']}
        result.append({**scene, 'photo': photo, 'steps': steps})
    return result


def _reading(items):
    excerpts = TOPIC.list(items, '两处课文')
    TOPIC.require(tuple(item.get('id') for item in excerpts) == tuple(BOOKS), '需要两处课文的原始编号')
    prepared = []
    for item in excerpts:
        code, unit, title, word = BOOKS[item['id']]
        line = TOPIC.sentence(item, title)
        TOPIC.require(line['word'] == word and TOPIC.fields(item, 'speaker', 'question', 'tip'),
                      f'{title} 需保留课文词形、说话人和思考题')
        url = reverse('collection', kwargs={'code': code},
                      query={'unit': item['id'].rsplit('-', 1)[0], 'tab': 'texts'})
        prepared.append({**item, 'unit': unit, 'title': title, 'example': line, 'url': url})
    return prepared


def prepare_topic(data):
    from .senses_like import prepare_like
    from .senses_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    photos = topic['photos']
    topic['quiz']['key'] = 'senses-quiz'
    for card in topic['words']['cards']:
        TOPIC.require(TOPIC.fields(card, 'hint'), f'{card["id"]} 需要误选提示')
    labs = [link for link in topic['links'] if link['route'] == 'science-lab']
    TOPIC.require(len(labs) == 1 and labs[0].get('anchor') == 'lesson-su4-5', '声音实验链接应指向音调与响度')
    for row in topic['overview']:
        row['pos'] = '系动词'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'scenes': _observe(data.get('scenes'), photos), 'reading': _reading(data.get('reading')),
            'reading_photos': [TOPIC.photo(key, photos, '课文') for key in ('snow', 'ice-cream')],
            'like': prepare_like(photos), 'sound_lab': labs[0]}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_senses/index.html', {**load_topic(), 'study_area': 'english'})
