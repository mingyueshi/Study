"""出门小挑战。题干、整句点读和改错答案共享同一处搭配。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-go-practice.json'
KINDS = ('look', 'listen', 'fix')

# 检查本练习中使用的句型，目的地、活动和交通方式分别回到相应的一条路。
FORMS = {
    'adverb': r'(?:go|goes|went) (?:home|there|abroad|upstairs|downstairs)',
    'purpose': r'(?:go|goes|went) to (?:school|work|bed|class|church|hospital|town)',
    'place': r'(?:go|goes|went) to (?:(?:the|a|an|my|our) [a-z]+|[A-Z][a-z]+)',
    'ing': r'(?:go|goes|went) [a-z]+ing',
    'for-on': r'(?:go|goes|went) (?:for|on) a [a-z]+',
    'by': r'(?:by [a-z]+|on foot)',
}


def _check(value, message):
    if not value:
        raise ImproperlyConfigured(f'出门小挑战：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _english(value):
    return _text(value) and value.isascii() and value.isprintable() and '  ' not in value and bool(re.search('[A-Za-z]', value))


def _chinese(value):
    return _text(value) and bool(re.search(r'[\u4e00-\u9fff]', value))


def _question(item, kind, photos, routes, ids):
    _check(isinstance(item, dict) and _text(item.get('id')) and re.fullmatch(r'[a-z][a-z0-9-]*', item['id']),
           '题目缺少有效 ID')
    key = item['id']
    _check(key not in ids, f'{key} 题目 ID 重复')
    ids.add(key)
    route = item.get('route')
    _check(_text(route) and route in routes and route in FORMS, f'{key} 的路线不存在')
    _check(_chinese(item.get('prompt')) and _chinese(item.get('why')), f'{key} 缺中文情境或解析')
    en, phrase = item.get('en'), item.get('phrase')
    _check(_english(en) and en.count('___') == 1 and re.search(r'(?<!\S)___(?=[ .?!,])', en),
           f'{key} 的英文题干须有一个独立空位')
    _check(_english(phrase) and re.fullmatch(FORMS[route], phrase), f'{key} 的搭配与路线不符')
    before, after = en.split('___')
    sentence = before + phrase + after
    _check(sentence.count(phrase) == 1, f'{key} 的搭配重复')
    image = None
    if kind == 'look' or 'photo' in item:
        photo = item.get('photo')
        _check(_text(photo) and photo in photos, f'{key} 的实景照片不存在')
        image = photos[photo]
    if kind == 'fix':
        _check(_english(item.get('wrong')) and item['wrong'] != phrase, f'{key} 原句的错误搭配无效')
    answer = item.get('meaning') if kind == 'listen' else phrase
    valid = _chinese if kind == 'listen' else _english
    hints = item.get('hints')
    _check(valid(answer) and isinstance(hints, dict) and len(hints) == 2 and answer not in hints
           and (kind != 'fix' or item['wrong'] not in hints)
           and all(valid(k) and _chinese(v) for k, v in hints.items()) and len(set(hints.values())) == 2,
           f'{key} 要有唯一答案和两个各带不同线索的选项')
    choices = [{'value': answer, 'hint': ''}, *({'value': k, 'hint': v} for k, v in hints.items())]
    return {**item, 'kind': kind, 'image': image, 'review': routes[route], 'sentence': sentence,
            'before': before, 'after': after, 'answer': answer, 'choices': choices}


def validate_practice(data, photos, routes):
    _check(isinstance(data, dict) and _chinese(data.get('intro')), '缺少导语')
    groups = data.get('groups')
    _check(isinstance(groups, list) and all(isinstance(g, dict) for g in groups)
           and tuple(g.get('kind') for g in groups) == KINDS, '需要看图、听辨、改错三组练习')
    review = {route['id']: route for route in routes}
    prepared, questions, ids = [], [], set()
    for group in groups:
        kind, items = group['kind'], group.get('questions')
        _check(_chinese(group.get('label')) and isinstance(items, list), f'{kind} 缺标题或题目')
        batch = [_question(item, kind, photos, review, ids) for item in items]
        _check(len(batch) == len(review) and {q['route'] for q in batch} == set(review),
               f'{kind} 应为六条路各出一道题')
        prepared.append({**group, 'questions': batch})
        questions.extend(batch)
    _check(len({q['sentence'] for q in questions}) == len(questions), '请勿重复使用同一例句')
    return {**data, 'groups': prepared, 'questions': questions}


def prepare_practice(photos, routes):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_practice(json.load(source), photos, routes)
