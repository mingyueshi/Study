"""中文英语口诀、对照例子和练习直接读取内容源。"""
import json
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-mnemonics.json'


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'英语口诀数据异常：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(item, *keys):
    return isinstance(item, dict) and all(_text(item.get(key)) for key in keys)


def _claim_id(item_id, used):
    try:
        validate_slug(item_id)
    except ValidationError as error:
        raise ImproperlyConfigured(f'英语口诀数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _practice(quiz, location):
    _require(_fields(quiz, 'en', 'clue', 'answer', 'why'), f'{location} 缺题干、答案或解析')
    options = quiz.get('options')
    _require(isinstance(options, list) and len(options) in (2, 3) and all(map(_text, options))
             and len(set(options)) == len(options) and quiz['answer'] in options,
             f'{location} 的选项或答案无效')
    blanks = quiz['en'].count('___')
    listening = blanks == 0 and all(option.startswith('/') and option.endswith('/') for option in options)
    _require(blanks == 1 or listening, f'{location} 的题干缺填空或听辨选项')
    return {**quiz, 'sentence': quiz['en'].replace('___', quiz['answer']), 'listen': listening}


def _card(item, sources, anchors):
    _require(_fields(item, 'id', 'title', 'rhyme', 'scope', 'source'), '口诀缺 ID、标题、适用范围或来源')
    location = item['id']
    _claim_id(location, anchors)
    _require(item['source'] in sources, f'{location} 引用了不存在的来源')
    pairs = item.get('pairs')
    _require(isinstance(pairs, list) and len(pairs) == 2 and all(
        isinstance(pair, list) and len(pair) == 2 and all(
            _fields(example, 'word', 'zh') and isinstance(example.get('before'), str)
            and isinstance(example.get('after'), str) for example in pair
        ) for pair in pairs
    ), f'{location} 需要两组完整的中英对照')
    examples = [[{**example, 'en': example['before'] + example['word'] + example['after']}
                 for example in pair] for pair in pairs]
    return {**item, 'pairs': examples, 'source': sources[item['source']],
            'quiz': _practice(item.get('quiz'), location)}


def prepare_topic(data):
    _require(isinstance(data, dict), '内容文件必须是对象')
    sources = data.get('sources')
    _require(isinstance(sources, dict) and sources and all(
        _fields(source, 'label', 'url') and source['url'].startswith('https://') for source in sources.values()
    ), '来源资料或链接无效')
    groups = data.get('groups')
    _require(isinstance(groups, list) and groups, '缺专题分组')
    anchors = set()
    prepared = []
    for group in groups:
        _require(_fields(group, 'id', 'title'), '分组缺 ID 或名称')
        _claim_id(group['id'], anchors)
        cards = group.get('cards')
        _require(isinstance(cards, list) and cards, f'{group["id"]} 缺口诀')
        links = group.get('links')
        _require(isinstance(links, list) and all(_fields(link, 'route', 'label') for link in links),
                 f'{group["id"]} 的专题链接无效')
        try:
            related = [{**link, 'url': reverse(link['route'])} for link in links]
        except NoReverseMatch as error:
            raise ImproperlyConfigured(f'英语口诀数据异常：{group["id"]} 的专题路由不存在') from error
        prepared.append({**group, 'cards': [_card(item, sources, anchors) for item in cards], 'links': related})
    return prepared


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    groups = load_topic()
    return render(request, 'english_mnemonics/index.html', {
        'groups': groups,
        'card_total': sum(len(group['cards']) for group in groups),
        'study_area': 'english',
    })
