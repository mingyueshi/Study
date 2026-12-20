"""动词辨析共用三类练习。各专题单独校验容易产生歧义的选项。"""
import re
from collections import Counter

from django.core.exceptions import ImproperlyConfigured


def _groups(size):
    # 每个词六题，一半用来填空，其余平分给改错和听辨。
    half = size * 3
    return (('fill', '选词填空', half), ('fix', '实景改错', (half + 1) // 2), ('listen', '听句辨意', half // 2))


def _check(condition, message):
    if not condition:
        raise ImproperlyConfigured(message)


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _question(row, kind, photos, position, forms, verb, reviews, check_options):
    name = row['id']
    hints, answer = row.get('hints'), row.get('answer')
    _check(isinstance(hints, dict) and len(hints) == 2 and all(map(_chinese, hints.values()))
           and len(set(hints.values())) == 2, f'{name} 需要两条不同的错项提示')
    options = list(hints)
    options.insert(position % 3, answer)
    _check(all(isinstance(opt, str) and opt and opt.strip() == opt for opt in options)
           and len({opt.lower() for opt in options}) == 3, f'{name} 需要三个不同的选项')
    _check(kind == 'fix' or 'wrong' not in row, f'{name} 只有改错题能指定错词')
    if kind == 'listen':
        _check(all(map(_chinese, options)), f'{name} 听辨应提供三种中文意思')
        sentence = row.get('sentence')
    else:
        en = row.get('en')
        _check(isinstance(en, str) and en.count('___') == 1 and re.search(r'(?<!\S)___(?!\w)', en),
               f'{name} 只允许一个独立的空位')
        _check(all(opt.lower() in forms for opt in options), f'{name} 选项应使用学过的词形')
        check_options(name, options)
        if kind == 'fix':
            _check(isinstance(row.get('wrong'), str) and row['wrong'] in hints,
                   f'{name} 画线处应对应一个错项')
        sentence = en.replace('___', answer)
        row = {**row, 'blank': tuple(en.split('___'))}
    verbs = verb.findall(sentence) if isinstance(sentence, str) else []
    _check(len(verbs) == 1 and sentence.isascii() and sentence.isprintable()
           and sentence.strip() == sentence and '  ' not in sentence and '_' not in sentence
           and _chinese(row.get('clue')) and _chinese(row.get('why')),
           f'{name} 需要只含一个目标动词的英文句子、中文提示和解析')
    family = forms[verbs[0].lower()]
    target = row.get('target', f'word-{family}')
    _check(isinstance(target, str) and (target == f'word-{family}' or family in reviews.get(target, ())),
           f'{name} 回看内容与动词不符')
    photo = row.get('photo')
    _check((kind == 'fill' and photo is None) or (isinstance(photo, str) and photo in photos),
           f'{name} 找不到照片')
    choices = [{'word': opt, 'hint': hints.get(opt, '')} for opt in options]
    return {**row, 'choices': choices, 'kind': kind, 'sentence': sentence, 'family': family,
            'target': target, 'image': photos.get(photo)}


def validate_quiz(data, photos, *, family, verb, pairs, label, check_options):
    try:
        return _validate(data, photos, family, verb, pairs, check_options)
    except ImproperlyConfigured as error:
        raise ImproperlyConfigured(f'{label}的练习：{error}') from error


def _validate(data, photos, family, verb, pairs, check_options):
    words = set(family.values())
    reviews = {f'pair-{key}': verbs for key, verbs in pairs.items()}
    _check(isinstance(data, dict) and _chinese(data.get('title')) and _chinese(data.get('intro')),
           '缺少标题或说明')
    groups, questions, ids = [], [], set()
    for kind, label, count in _groups(len(words)):
        rows = data.get(kind)
        _check(isinstance(rows, list) and len(rows) == count, f'{label} 需要 {count} 题')
        batch = []
        for position, row in enumerate(rows):
            name = row.get('id') if isinstance(row, dict) else None
            _check(isinstance(name, str) and re.fullmatch(r'[a-z][a-z0-9-]*', name) and name not in ids,
                   f'{label} 题目 ID 缺失或重复')
            ids.add(name)
            batch.append(_question(row, kind, photos, position, family, verb, reviews, check_options))
        _check({item['family'] for item in batch} == words, f'{label} 要覆盖本课全部动词')
        groups.append({'kind': kind, 'label': label, 'questions': batch})
        questions.extend(batch)
    _check(len({q['sentence'] for q in questions}) == len(questions), '出现重复例句')
    _check(Counter(q['family'] for q in questions) == dict.fromkeys(words, 6), '每个动词应有六题')
    return {'title': data['title'], 'intro': data['intro'], 'groups': groups, 'questions': questions}
