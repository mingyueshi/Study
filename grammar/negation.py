"""don't、didn't、not、no 都是「不」：说「不」的词怎么分工，直接读取内容源，只讲解、点读和页面内即时反馈。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-negation.json'
# 四个主角的卡片和画面 ID 不带撇号，写法单独列。
WORDS = ('dont', 'didnt', 'not', 'no')
SPELLING = {'dont': "don't", 'didnt': "didn't", 'not': 'not', 'no': 'no'}
VIEWS = ('not', 'dont', 'didnt', 'no')
# 句子里算作「说不」的词形，以及它属于哪个主角；缩写的完整形式。
FAMILY = {
    "don't": 'dont', "doesn't": 'dont', "didn't": 'didnt',
    'not': 'not', "isn't": 'not', "aren't": 'not', "wasn't": 'not', "weren't": 'not', "can't": 'not', 'cannot': 'not',
    'no': 'no',
}
FULL = {"don't": 'do not', "doesn't": 'does not', "didn't": 'did not', "isn't": 'is not', "aren't": 'are not',
        "wasn't": 'was not', "weren't": 'were not', "can't": 'cannot'}
NEGATION = re.compile(r"(?<![A-Za-z])(?:" + '|'.join(re.escape(form) for form in FAMILY) + r")(?![A-Za-z])",
                      re.IGNORECASE)


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「不」专题数据异常：{message}')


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
        raise ImproperlyConfigured(f'「不」专题数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _negators(text):
    """一句话里说「不」的词形，按整词计：know 里的 no、note 里的 not 都不算。"""
    return [match.group(0).lower() for match in NEGATION.finditer(text)]


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，整句只出现高亮的这一个说「不」的词形。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _text(item.get('word')) and _text(item.get('zh')), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    form = item['word'].lower()
    _require(sentence.isascii() and sentence == sentence.strip() and '  ' not in sentence
             and sentence.count(item['word']) == 1 and form in FAMILY and _negators(sentence) == [form],
             f'{location}的例句有误：整句只能出现高亮的这一个说「不」的词形')
    return {**item, 'en': sentence, 'family': FAMILY[form]}


def _card(card, word_id):
    location = f'四个词的 {SPELLING[word_id]} 卡'
    _require(isinstance(card, dict) and card.get('id') == word_id and card.get('word') == SPELLING[word_id]
             and _fields(card, 'label', 'rule') and _fields(card.get('wrong'), 'bad', 'good'),
             f'{location}缺提法、规则或常见错误')
    examples = [_sentence(item, f'{location} 第 {index} 句')
                for index, item in enumerate(_list(card.get('examples'), location, 3), 1)]
    _require(all(example['family'] == word_id for example in examples)
             and [FAMILY[form] for form in _negators(card['wrong']['good'])] == [word_id],
             f'{location}的例句和正确说法都应用 {SPELLING[word_id]}')
    return {**card, 'examples': examples}


def _cards(items):
    cards = _list(items, '四个词', len(WORDS))
    _require([card.get('id') for card in cards] == list(WORDS),
             f'四个词的几张卡需依次是 {"、".join(SPELLING.values())}')
    return [_card(card, word_id) for card, word_id in zip(cards, WORDS)]


def _phrase(item, location):
    _require(_fields(item, 'id', 'en', 'zh') and item['id'] in WORDS and item['en'].isascii()
             and item['en'] == item['en'].strip() and [FAMILY[form] for form in _negators(item['en'])] == [item['id']],
             f'{location}的说法应只用它自己这一个说「不」的词形')
    return item


def _pair(item, used):
    _require(_fields(item, 'id', 'title', 'tip'), '对照缺 ID、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    _require(sides[0]['id'] != sides[1]['id'] and all(side['sentence']['family'] == side['id'] for side in sides),
             f'{location}两边应是不同的词，例句和短语用同一个词')
    return {**item, 'sides': sides}


def _question(item, index):
    location = f'选一选第 {index} 题'
    options = item.get('options') if isinstance(item, dict) else None
    _require(_fields(item, 'en', 'clue', 'why') and isinstance(options, list) and len(options) >= 2
             and all(isinstance(option, str) and option.isascii() and option.strip() == option and option
                     for option in options)
             and len(options) == len(set(options)) and item.get('answer') in options
             and re.search(r'[\u4e00-\u9fff]', item['clue']),
             f'{location}缺题干、提示或解析，或选项重复、答案不在选项里')
    _require(item['en'].count('___') == 1, f'{location}应只有一个空')
    before, after = item['en'].split('___')
    sentence = before + item['answer'] + after
    # 空可以填说「不」的词，也可以填它后面的动词原形；填好后整句恰好有一个。
    _require(sentence.isascii() and sentence == sentence.strip() and len(_negators(sentence)) == 1,
             f'{location}填上答案后，整句应只有一个说「不」的词')
    return {**item, 'sentence': sentence, 'blank': (before, after)}


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    query = item.get('query', {})
    _require(isinstance(query, dict)
             and all(isinstance(key, str) and key and isinstance(value, str) and value for key, value in query.items())
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    try:
        url = reverse(item['route'], query=query)
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'「不」专题数据异常：{location}的路由不存在') from error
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
             and [example['family'] for example in examples] == list(VIEWS)
             and all(_text(example.get('gist')) and _text(example.get('caption')) for example in examples),
             "观察的四句需依次用 not、don't、didn't、no，画面也依次对应，并配有提示和图的说明")
    words = data.get('words')
    _require(_fields(words, 'title', 'intro'), '四个词一节缺标题或说明')
    forms = data.get('forms')
    _require(_fields(forms, 'title', 'intro', 'note'), '拆开看一节缺标题、说明或提醒')
    form_items = forms.get('items')
    _require(isinstance(form_items, list) and form_items and all(
        isinstance(item, dict) and item.get('short') in FULL and item.get('full') == FULL[item['short']]
        and _text(item.get('who')) for item in form_items
    ), '拆开看的说法应是一个缩写、它的完整形式和用在谁身上')
    _require([item['short'] for item in form_items] == list(FULL),
             f'拆开看的顺序需固定，依次是 {"、".join(FULL)}')
    phrases = data.get('phrases')
    _require(_fields(phrases, 'title', 'intro'), '常用说法缺标题或说明')
    phrase_items = [_phrase(item, f'常用说法 第 {index} 条')
                    for index, item in enumerate(_list(phrases.get('items'), '常用说法', len(WORDS)), 1)]
    _require({item['id'] for item in phrase_items} == set(WORDS), f'常用说法应覆盖 {"、".join(SPELLING.values())}')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    used = set()
    pair_items = [_pair(item, used) for item in _list(pairs.get('items'), '易混对照', 2)]
    quiz = data.get('quiz')
    _require(_fields(quiz, 'title', 'intro'), '选一选缺标题或说明')
    questions = [_question(item, index)
                 for index, item in enumerate(_list(quiz.get('questions'), '选一选', 4), 1)]
    _require({FAMILY[form] for question in questions for form in _negators(question['sentence'])} == set(WORDS),
             f'选一选应考到 {"、".join(SPELLING.values())}')
    notes = []
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        notes.append({**note, 'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    return {
        'sources': list(sources.values()),
        'observe': {**observe, 'examples': examples},
        'words': {**words, 'cards': _cards(words.get('cards'))},
        # stem 是缩写里 n't 前面的部分，页面把 n't 标出来，说明它都来自 not。
        'forms': {**forms, 'items': [{**item, 'family': FAMILY[item['short']], 'stem': item['short'][:-3]}
                                     for item in form_items]},
        'phrases': {**phrases, 'items': phrase_items},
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
    return render(request, 'english_negation/index.html', {**load_topic(), 'study_area': 'english'})
