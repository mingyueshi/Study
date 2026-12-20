"""按 ID 为选词题补上错因，生成改错与听辨题的可读版本。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .negation import FAMILY, WORDS, _negators

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-negation-quiz.json'
GROUPS = (('fill', '选词填空'), ('fix', '句子改错'), ('listen', '听句辨意'))
REVIEWS = {
    'pair-no-not': ('no', 'not'), 'pair-dont-not': ('dont', 'not'),
    'pair-dont-didnt': ('dont', 'didnt'), 'pair-no-any': ('no', 'dont'),
    'pair-person': ('dont',), 'pair-be-past': ('not', 'didnt'), 'pair-sign': ('no', 'dont'),
}


def _check(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'否定句练习：{message}')


def _english(text):
    return (isinstance(text, str) and text.isascii() and text.isprintable() and text == text.strip()
            and '  ' not in text and bool(text))


def _chinese(text):
    return isinstance(text, str) and re.search(r'[\u4e00-\u9fff]', text)


def _question(q, kind, extra, photos, position):
    name = q['id']
    hints = extra.get('hints')
    answer = q.get('answer')
    _check(isinstance(hints, dict) and len(hints) == 2 and all(map(_chinese, hints.values()))
           and len(set(hints.values())) == 2, f'{name} 需要两条不同的错项提示')
    options = list(hints)
    options.insert(position % 3, answer)
    check_choice = _chinese if kind == 'listen' else _english
    _check(all(map(check_choice, options)) and len({opt.lower() for opt in options}) == 3,
           f'{name} 的三个选项应使用相应语言且互不重复')
    if kind == 'fill':
        _check(set(options) == set(q['options']), f'{name} 的提示与原题选项不符')
        options = q['options']
    if kind == 'fix':
        en = q.get('en')
        _check(_english(en) and en.count('___') == 1 and re.search(r'(?<!\S)___(?!\w)', en),
               f'{name} 应只标出一处待改的内容')
        _check(isinstance(q.get('wrong'), str) and q['wrong'] in hints, f'{name} 错处应有对应的提示')
        q = {**q, 'blank': tuple(en.split('___')), 'sentence': en.replace('___', answer)}
    sentence = q.get('sentence')
    _check(_english(sentence) and '_' not in sentence and len(_negators(sentence)) == 1
           and _chinese(q.get('clue')) and _chinese(q.get('why')),
           f'{name} 需要含一个否定词的完整英文句子、中文提示和解析')
    family = FAMILY[_negators(sentence)[0]]
    target = extra.get('target', 'word-' + family)
    _check(isinstance(target, str) and (target == 'word-' + family or family in REVIEWS.get(target, ())),
           f'{name} 回看内容与考点不符')
    photo = extra.get('photo')
    _check((kind == 'fill' and photo is None) or (isinstance(photo, str) and photo in photos),
           f'{name} 找不到照片')
    choices = [{'word': option, 'hint': hints.get(option, '')} for option in options]
    return {**q, 'kind': kind, 'family': family, 'choices': choices, 'target': target,
            'photo': photo, 'image': photos.get(photo)}


def validate_quiz(quiz, photos, data):
    _check(isinstance(data, dict) and isinstance(data.get('fill'), dict), '缺少原题反馈')
    groups, questions, used = [], [], set()
    for kind, label in GROUPS:
        rows = quiz['questions'] if kind == 'fill' else data.get(kind)
        _check(isinstance(rows, list) and len(rows) == (12 if kind == 'fill' else 6), f'{label} 题数有误')
        batch = []
        for position, q in enumerate(rows):
            name = q.get('id') if isinstance(q, dict) else None
            _check(isinstance(name, str) and re.fullmatch(r'[a-z][a-z0-9-]*', name) and name not in used,
                   f'{label} 的 ID 缺失或重复')
            used.add(name)
            extra = data['fill'].get(name) if kind == 'fill' else q
            _check(isinstance(extra, dict), f'{name} 缺少原题反馈')
            batch.append(_question(q, kind, extra, photos, position))
        if kind == 'fill':
            _check(set(data['fill']) == used, '有无法对应原题的反馈')
        _check({item['family'] for item in batch} == set(WORDS), f'{label} 应覆盖四类否定词')
        groups.append({'kind': kind, 'label': label, 'questions': batch})
        questions.extend(batch)
    _check(len({q['sentence'] for q in questions}) == len(questions), '出现重复例句')
    return {**quiz, 'groups': groups, 'questions': questions}


def prepare_quiz(quiz, photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(quiz, photos, json.load(source))
