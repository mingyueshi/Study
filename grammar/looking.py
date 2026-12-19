"""look、see、watch 都是「看」：六个「看」的动词直接读取内容源，只讲解、点读和页面内即时反馈。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-looking.json'
# 每个「看」的动词及其词形；read 的过去式和原形同形，不重复列。
VERBS = {
    'look': ('look', 'looks', 'looked', 'looking'),
    'see': ('see', 'sees', 'saw', 'seen', 'seeing'),
    'watch': ('watch', 'watches', 'watched', 'watching'),
    'read': ('read', 'reads', 'reading'),
    'visit': ('visit', 'visits', 'visited', 'visiting'),
    'stare': ('stare', 'stares', 'stared', 'staring'),
}
MAIN_VERBS = ('look', 'see', 'watch')
MORE_VERBS = ('read', 'visit', 'stare')
VIEWS = ('look', 'see', 'watch', 'stare')
FORM_OF = {form: verb for verb, forms in VERBS.items() for form in forms}
WORD = re.compile(r'[a-z]+', re.IGNORECASE)


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「看」专题数据异常：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(item, *keys):
    return isinstance(item, dict) and all(_text(item.get(key)) for key in keys)


def _list(value, location, minimum=1):
    _require(isinstance(value, list) and len(value) >= minimum and all(isinstance(item, dict) for item in value),
             f'{location} 缺内容')
    return value


def _claim_id(item_id, used):
    try:
        validate_slug(item_id)
    except ValidationError as error:
        raise ImproperlyConfigured(f'「看」专题数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _mentions(text):
    """一句话里出现的「看」，按整词计：返回 (动词, 词形)。"""
    return [(FORM_OF[word.lower()], word.lower()) for word in WORD.findall(text) if word.lower() in FORM_OF]


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，整句只出现高亮的这一个「看」的词形。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _text(item.get('word')) and _text(item.get('zh')), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    mentions = _mentions(sentence)
    highlighted = [form for _, form in mentions if re.search(rf'\b{form}\b', item['word'], re.IGNORECASE)]
    _require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
             and sentence.count(item['word']) == 1 and len(mentions) == 1 and len(highlighted) == 1,
             f'{location}的例句有误：整句只能出现高亮的这一个「看」的词形')
    return {**item, 'en': sentence, 'verb': mentions[0][0]}


def _card(card, verb, section):
    location = f'{section}的 {verb} 卡'
    _require(isinstance(card, dict) and card.get('verb') == verb and _fields(card, 'label', 'rule')
             and _fields(card.get('wrong'), 'bad', 'good'), f'{location}缺提法、规则或常见错误')
    examples = [_sentence(item, f'{location} 第 {index} 句')
                for index, item in enumerate(_list(card.get('examples'), location, 3), 1)]
    _require(all(example['verb'] == verb for example in examples)
             and [owner for owner, _ in _mentions(card['wrong']['good']) if owner == verb],
             f'{location}的例句和正确说法都应用 {verb}')
    return {**card, 'examples': examples}


def _cards(items, section, expected):
    cards = _list(items, section, len(expected))
    _require([card.get('verb') for card in cards] == list(expected),
             f'{section}的几张卡需依次是 {"、".join(expected)}')
    return [_card(card, verb, section) for card, verb in zip(cards, expected)]


def _phrase(item, location):
    _require(_fields(item, 'verb', 'en', 'zh') and item['verb'] in VERBS and item['en'].isascii()
             and item['en'] == item['en'].strip() and [owner for owner, _ in _mentions(item['en'])] == [item['verb']],
             f'{location}的说法应只含它自己这个「看」的词形')
    return item


def _pair(item, used):
    _require(_fields(item, 'id', 'title', 'tip'), '对照缺 ID、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    _require(sides[0]['verb'] != sides[1]['verb'] and all(side['sentence']['verb'] == side['verb'] for side in sides),
             f'{location}两边应是不同的词，例句和短语用同一个词')
    return {**item, 'sides': sides}


def _question(item, index):
    location = f'选一选第 {index} 题'
    options = item.get('options') if isinstance(item, dict) else None
    _require(_fields(item, 'en', 'clue', 'why') and isinstance(options, list) and options
             and all(isinstance(option, str) and option.lower() in FORM_OF for option in options)
             and len(options) == len(set(options)) and item.get('answer') in options,
             f'{location}缺题干、提示或解析，或选项不是「看」的词形、答案不在选项里')
    _require(item['en'].count('___') == 1, f'{location}应只有一个空')
    before, after = item['en'].split('___')
    answer = item['answer'].lower()
    sentence = before + item['answer'] + after
    _require(sentence.isascii() and _mentions(sentence) == [(FORM_OF[answer], answer)]
             and re.search(r'[\u4e00-\u9fff]', item['clue']),
             f'{location}填上答案后，整句应只出现这一个「看」的词形，提示应为中文')
    return {**item, 'sentence': sentence, 'blank': (before, after)}


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    try:
        url = reverse(item['route'])
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'「看」专题数据异常：{location}的路由不存在') from error
    # 深链接只带一种参数；锚点可另加。
    keys = [key for key in ('chapter', 'word', 'block') if key in item]
    _require(len(keys) <= 1 and all(isinstance(item.get(key), str) and item[key] for key in keys)
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    if keys:
        url = reverse(item['route'], query={keys[0]: item[keys[0]]})
    if item.get('anchor'):
        url += '#' + item['anchor']
    return {**item, 'url': url}


def prepare_topic(data):
    _require(isinstance(data, dict), '内容文件必须是对象')
    sources = data.get('sources')
    _require(isinstance(sources, dict) and sources and all(
        _fields(source, 'label', 'url') and source['url'].startswith('https://') for source in sources.values()
    ), '来源资料或链接无效')
    observe = data.get('observe')
    _require(_fields(observe, 'title', 'prompt', 'takeaway'), '观察缺标题、提示或结论')
    examples = [_sentence(item, f'观察 第 {index} 句')
                for index, item in enumerate(_list(observe.get('examples'), '观察', len(VIEWS)), 1)]
    _require([example.get('view') for example in examples] == list(VIEWS)
             and [example['verb'] for example in examples] == list(VIEWS)
             and all(_text(example.get('gist')) and _text(example.get('caption')) for example in examples),
             '观察的四句需依次用 look、see、watch、stare，目光也依次对应，并配有提示和图的说明')
    verbs = data.get('verbs')
    _require(_fields(verbs, 'title', 'intro'), '三张卡一节缺标题或说明')
    more = data.get('more')
    _require(_fields(more, 'title', 'intro'), '另外几张卡一节缺标题或说明')
    phrases = data.get('phrases')
    _require(_fields(phrases, 'title', 'intro'), '常用说法缺标题或说明')
    items = [_phrase(item, f'常用说法 第 {index} 条')
             for index, item in enumerate(_list(phrases.get('items'), '常用说法', len(VERBS)), 1)]
    _require({item['verb'] for item in items} == set(VERBS), f'常用说法应覆盖 {"、".join(VERBS)}')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    used = set()
    pair_items = [_pair(item, used) for item in _list(pairs.get('items'), '易混对照', 2)]
    quiz = data.get('quiz')
    _require(_fields(quiz, 'title', 'intro'), '选一选缺标题或说明')
    questions = [_question(item, index)
                 for index, item in enumerate(_list(quiz.get('questions'), '选一选', 4), 1)]
    _require({FORM_OF[question['answer'].lower()] for question in questions} == set(VERBS),
             f'选一选的答案应覆盖 {"、".join(VERBS)}')
    notes = []
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        notes.append({**note, 'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    return {
        'sources': list(sources.values()),
        'observe': {**observe, 'examples': examples},
        'verbs': {**verbs, 'cards': _cards(verbs.get('cards'), '三张卡', MAIN_VERBS)},
        'more': {**more, 'cards': _cards(more.get('cards'), '另外三张卡', MORE_VERBS)},
        'phrases': {**phrases, 'items': items},
        'pairs': {**pairs, 'items': pair_items},
        'quiz': {**quiz, 'questions': questions},
        'notes': notes,
        'links': [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_looking/index.html', {**load_topic(), 'study_area': 'english'})
