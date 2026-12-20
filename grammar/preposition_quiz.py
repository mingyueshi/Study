"""时空指南的四组练习。题目按来源校验，作答状态只在当前页面中维护。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

QUIZ_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-prepositions-quiz.json'
KINDS = ('look', 'listen', 'fill', 'fix')
PREPS = {'in', 'on', 'at'}
BLANK = '___'


def _check(ok, message):
    if not ok:
        raise ImproperlyConfigured(f'时空指南练习：{message}')


def _text(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def _english(value):
    return _text(value) and value.isascii() and '  ' not in value and bool(re.search('[a-zA-Z]', value))


def _line(q, kind, photos):
    """听图题用完整句，其他题从同一空位生成题面、正确读音和改错词块。"""
    label = q['id']
    en = q.get('en')
    _check(_english(en), f'{label} 的英文题干不完整')
    if kind == 'listen':
        _check(BLANK not in en, f'{label} 缺听力原文')
        # 听交通工具选图，原句须说出目标车名，不能同时提及干扰项。
        names = {q['answer'], *q['hints']}
        _check(names.intersection(re.findall('[a-z]+', en.lower())) == {q['answer']},
               f'{label} 的原文与答案照片不匹配')
        return {'sentence': en}
    _check(en.split().count(BLANK) == 1 and en.count(BLANK) == 1, f'{label} 必须有一个独立的空位')
    before, after = en.split(BLANK)
    sentence = ' '.join(en.replace(BLANK, '' if q['answer'] == 'none' else q['answer']).split())
    _check(not re.search(r'\b(?:in|on|at|by)\b', en, re.I), f'{label} 只考一个介词')
    result = {'before': before, 'after': after, 'sentence': sentence}
    if kind == 'look':
        image = q.get('photo')
        _check(_text(image) and image in photos, f'{label} 缺少实景照片')
        result['image'] = photos[image]
    if kind == 'fix':
        wrong = q.get('wrong')
        _check(_text(wrong) and wrong in PREPS and wrong in q['hints'], f'{label} 需标明原句用错的介词')
        result['tokens'] = [{'word': wrong if word == BLANK else word, 'error': word == BLANK}
                            for word in en.split()]
    return result


def _question(q, kind, photos, targets, used):
    _check(isinstance(q, dict) and _text(q.get('id')) and re.fullmatch(r'[a-z][a-z0-9-]*', q['id']),
           '题目缺少有效 ID')
    label = q['id']
    _check(label not in used, f'{label} ID 重复')
    used.add(label)
    _check(_text(q.get('target')) and q['target'] in targets, f'{label} 回看位置无效')
    _check(all(_text(q.get(k)) for k in ('clue', 'why', 'answer')) and _english(q.get('example')),
           f'{label} 缺提示、解析、答案或对照例句')
    hints, answer = q.get('hints'), q['answer']
    _check(isinstance(hints, dict) and 2 <= len(hints) <= 3 and answer not in hints
           and all(_text(k) and _text(v) for k, v in hints.items())
           and len(set(hints.values())) == len(hints), f'{label} 需为每个错误选项提供不同的线索')
    choices = [answer, *hints]
    if kind == 'listen':
        _check(all(key in photos for key in choices), f'{label} 听音选图缺照片')
    else:
        _check(PREPS <= set(choices) <= PREPS | {'none', 'by'}, f'{label} 的备选介词不完整')
    line = _line(q, kind, photos)
    options = [{'value': key, 'hint': hints.get(key), 'image': photos[key] if kind == 'listen' else None}
               for key in choices]
    return {**q, **line, 'options': options, 'kind': kind}


def validate_quiz(data, photos, targets):
    _check(isinstance(data, dict) and _text(data.get('title')) and _text(data.get('intro')), '缺少练习标题或说明')
    groups = data.get('groups')
    _check(isinstance(groups, list) and all(isinstance(g, dict) for g in groups)
           and tuple(g.get('kind') for g in groups) == KINDS, '需要看图、听音、填空、改错四组练习')
    prepared, questions, used = [], [], set()
    for group in groups:
        items = group.get('questions')
        _check(_text(group.get('label')) and isinstance(items, list) and items, '题组缺名称或题目')
        batch = [_question(q, group['kind'], photos, targets, used) for q in items]
        prepared.append({**group, 'questions': batch})
        questions.extend(batch)
    _check(PREPS | {'none'} <= {q['answer'] for q in questions}, '答案应覆盖 in、on、at 和不填')
    _check(len({q['sentence'] for q in questions}) == len(questions), '请避免重复使用相同的例句')
    return {**data, 'groups': prepared, 'questions': questions}


def prepare_quiz(photos, targets):
    with QUIZ_PATH.open(encoding='utf-8') as source:
        return validate_quiz(json.load(source), photos, targets)
