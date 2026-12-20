"""「看」的三组练习。按题目 ID 给原题加错因，实景与听辨各覆盖六个动词。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-looking-quiz.json'
REVIEWS = {
    'look': 'verb-look', 'see': 'verb-see', 'watch': 'verb-watch',
    'read': 'more-read', 'visit': 'more-visit', 'stare': 'more-stare',
}
PAIRS = {
    'pair-look-see': ('look', 'see'), 'pair-tv-film': ('watch', 'see'),
    'pair-watch-stare': ('watch', 'stare'), 'pair-read-look': ('read', 'look'),
    'pair-map': ('read', 'see'), 'pair-visit-see': ('visit', 'see'),
}


def _check(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'「看」的练习：{message}')


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _enrich(question, kind, extra, forms, photos, position):
    name = question['id']
    answer = question.get('answer')
    hints = extra.get('hints')
    _check(isinstance(answer, str) and answer.lower() in forms and isinstance(hints, dict)
           and len(hints) == 2 and all(map(_chinese, hints.values())) and len(set(hints.values())) == 2,
           f'{name} 缺答案或两个不同的错项提示')
    options = question['options'] if kind == 'fill' else list(hints)
    if kind != 'fill':
        options.insert(position % 3, answer)
    _check(len(options) == 3 and set(options) == {answer, *hints}
           and all(isinstance(opt, str) and opt.lower() in forms for opt in options)
           and len({forms[opt.lower()] for opt in options}) == 3, f'{name} 选项与错项提示不匹配')
    verb = forms[answer.lower()]
    target = extra.get('target', REVIEWS[verb])
    _check(isinstance(target, str) and (target == REVIEWS[verb] or verb in PAIRS.get(target, ())),
           f'{name} 回看的内容与动词不符')
    image = None
    if kind == 'photo' or 'photo' in question:
        photo = question.get('photo')
        _check(isinstance(photo, str) and photo in photos, f'{name} 找不到照片')
        image = photos[photo]
    if kind != 'fill':
        en = question.get('en')
        _check(isinstance(en, str) and en.isascii() and en.isprintable() and en == en.strip()
               and '  ' not in en and en.count('___') == 1 and re.search(r'(?<!\S)___(?!\w)', en)
               and _chinese(question.get('clue')) and _chinese(question.get('why')),
               f'{name} 需要一个英文空位、中文提示和解析')
        sentence = en.replace('___', answer)
        _check([w for w in re.findall('[a-z]+', sentence.lower()) if w in forms] == [answer.lower()],
               f'{name} 题干只能考一个「看」')
        question = {**question, 'sentence': sentence, 'blank': tuple(en.split('___'))}
    meanings = question.get('meanings')
    if kind == 'listen':
        _check(isinstance(meanings, dict) and set(meanings) == set(options)
               and all(map(_chinese, meanings.values())) and len(set(meanings.values())) == 3,
               f'{name} 听辨要有三个不同的中文说法')
    choices = [{'word': opt, 'label': meanings[opt] if kind == 'listen' else opt, 'hint': hints.get(opt, '')}
               for opt in options]
    return {**question, 'kind': kind, 'verb': verb, 'image': image, 'target': target,
            'options': options, 'choices': choices, 'answer_label': meanings[answer] if kind == 'listen' else answer}


def validate_quiz(quiz, photos, verbs, data):
    forms = {word: base for base, words in verbs.items() for word in words}
    _check(isinstance(data, dict) and isinstance(data.get('fill'), dict), '缺少原题错因')
    groups, questions, used = [], [], set()
    for kind, label in (('fill', '选词填空'), ('photo', '实景辨析'), ('listen', '听句辨意')):
        items = quiz['questions'] if kind == 'fill' else data.get(kind)
        _check(isinstance(items, list) and items, f'{label}缺题目')
        batch = []
        for q in items:
            name = q.get('id') if isinstance(q, dict) else None
            _check(isinstance(name, str) and re.fullmatch(r'[a-z][a-z0-9-]*', name) and name not in used,
                   f'{label}的 ID 缺失或重复')
            used.add(name)
            extra = data['fill'].get(name) if kind == 'fill' else q
            _check(isinstance(extra, dict), f'{name} 缺少错因')
            batch.append(_enrich(q, kind, extra, forms, photos, len(batch)))
        if kind == 'fill':
            _check(set(data['fill']) == used, '存在无法对应原题的错因')
        else:
            _check(len(batch) == len(verbs) and {q['verb'] for q in batch} == set(verbs),
                   f'{label}要为每个动词各出一题')
        groups.append({'kind': kind, 'label': label, 'questions': batch})
        questions.extend(batch)
    _check(len({q['sentence'] for q in questions}) == len(questions), '出现了重复例句')
    return {**quiz, 'groups': groups, 'questions': questions}


def prepare_quiz(quiz, photos, verbs):
    with DATA_PATH.open(encoding='utf-8') as source:
        return validate_quiz(quiz, photos, verbs, json.load(source))
