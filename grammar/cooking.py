"""从厨师和做饭，到同一种食材的四种做法。"""
import json
from functools import lru_cache
from pathlib import Path

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .verb_topic import VerbTopic

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-cook.json'
PHOTO_PATH = DATA_PATH.with_name('english-cook-photos.json')
FORMS = {
    'cook': ('cook', 'cooks', 'cooked', 'cooking'),
    'boil': ('boil', 'boils', 'boiled', 'boiling'),
    'steam': ('steam', 'steams', 'steamed', 'steaming'),
    'fry': ('fry', 'fries', 'fried', 'frying'),
    'bake': ('bake', 'bakes', 'baked', 'baking'),
}
PAIRS = {
    'job': ('cook', 'cook'), 'method': ('cook', 'bake'), 'water': ('boil', 'steam'),
    'eggs': ('boil', 'fry'), 'bread': ('steam', 'bake'), 'heat': ('boil', 'boil'),
}
TOPIC = VerbTopic('厨房里的英语', DATA_PATH, FORMS, PAIRS)
WORDS, FAMILY, VERB = tuple(FORMS), TOPIC.family, TOPIC.verb
BOOKS = {
    '4b-u1-d1': ('职业歌谣', "I'm a cook."),
    '4b-u3-d1': ('才艺歌谣', 'I can cook.'),
    'bake': ('单词卡', 'bake a potato'),
}


def _kitchen(data):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '厨房需要引导和小结')
    question = TOPIC.sentence(data.get('question'), '追问做法')
    TOPIC.require(question['word'] == 'cook' and question['en'].endswith('?'), '追问做法需要 cook 问句')
    items = TOPIC.list(data.get('items'), '做土豆')
    TOPIC.require(tuple(row.get('word') for row in items) == WORDS, '需要烹饪总称和四种做法')
    rows = []
    for item in items:
        word = item['word']
        TOPIC.require(TOPIC.fields(item, 'label', 'clue', 'zh', 'hint') and item['clue'] != item['hint'],
                      f'{word} 的图示、译文或提示不完整')
        # 五句只替换动词。观察、点读和听辨都使用这一句。
        example = TOPIC.sentence({'before': 'I ', 'word': word, 'after': ' potatoes.', 'zh': item['zh']}, word)
        rows.append({**item, 'example': example})
    return {**data, 'items': rows, 'general': rows[0], 'methods': rows[1:], 'question': question}


def _reading(data):
    entries = TOPIC.list(data, '教材')
    TOPIC.require(tuple(row.get('id') for row in entries) == tuple(BOOKS), '需要两首歌谣与 bake 词卡')
    prepared = []
    for entry in entries:
        key = entry['id']
        title, original = BOOKS[key]
        card = key == 'bake'
        unit = '4b-u1' if card else key.rsplit('-', 1)[0]
        TOPIC.require(TOPIC.fields(entry, 'anchor', 'question', 'tip')
                      and entry['anchor'].startswith('w-' if card else 'dialogue-'), f'{title} 缺少原文定位或思考题')
        example = TOPIC.sentence(entry.get('example'), title)
        TOPIC.require(example['en'] == original, f'{title} 需要保留教材原文')
        url = reverse('collection', kwargs={'code': 'primary-english-second'}, fragment=entry['anchor'],
                      query={'unit': unit, 'tab': 'words' if card else 'texts'})
        prepared.append({**entry, 'title': title, 'url': url, 'example': example, 'card': card,
                         'unit': '第三单元' if unit == '4b-u3' else '第一单元'})
    return prepared


def prepare_topic(data):
    from .cook_menu import prepare_menu
    from .cook_quiz import prepare_quiz

    topic = TOPIC.prepare(data, PHOTO_PATH, prepare_quiz)
    topic['quiz']['key'] = 'cook-quiz'
    for row in topic['overview']:
        if row['id'] in ('cook', 'steam'):
            row['pos'] = 'v. 动词\nn. 名词'
    return {**topic, 'overview_title': '五词速查', 'words_title': '五个词的用法',
            'kitchen': _kitchen(data.get('kitchen')), 'menu': prepare_menu(topic['photos']),
            'reading': _reading(data.get('reading'))}


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_cook/index.html', {**load_topic(), 'study_area': 'english'})
