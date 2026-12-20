"""在篮球场换人称、时间和说法。肯定句和否定句共享主语与句尾。"""
import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-negation-builder.json'

# 每行依次对应 She、I、They。can 只讨论现在的能力。
SUBJECTS = ('She', 'I', 'They')
VERBS = {
    'play': {'present': ('plays', 'play', 'play'), 'past': ('played',) * 3},
    'be': {'present': ('is', 'am', 'are'), 'past': ('was', 'was', 'were')},
    'can': {'present': ('can play',) * 3},
}
NEGATIVES = {
    'plays': "doesn't play", 'play': "don't play", 'played': "didn't play",
    'is': "isn't", 'am': 'am not', 'are': "aren't", 'was': "wasn't", 'were': "weren't",
    'can play': "can't play",
}


def _require(valid, message):
    if not valid:
        raise ImproperlyConfigured(f'篮球场否定句：{message}')


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _pair(subject, pronoun, verb, time):
    before, after = subject + ' ', ' ' + time['end']

    def sentence(word, zh):
        return {'before': before, 'word': word, 'after': after, 'en': before + word + after, 'zh': pronoun + zh}

    return {'yes': sentence(verb, time['yes']), 'no': sentence(NEGATIVES[verb], time['no'])}


def _prepare(data, photos):
    _require(isinstance(data, dict) and _chinese(data.get('prompt')) and _chinese(data.get('ability_note')), '缺提示')
    _require('basketball' in photos, '缺篮球场照片')
    people, modes, rules = (data.get(field) for field in ('people', 'modes', 'rules'))
    _require(isinstance(people, dict) and set(people) == set(SUBJECTS) and all(map(_chinese, people.values())),
             '需给 She、I、They 配上中文')
    _require(isinstance(rules, dict) and rules.keys() == NEGATIVES.keys(), '动词的变化规则不全或多余')
    for verb, negative in NEGATIVES.items():
        rule = rules[verb]
        _require(isinstance(rule, dict) and _chinese(rule.get('why')) and negative in rule['why'],
                 f'{verb} 缺少 {negative} 的解释')
        hints = rule.get('hints')
        _require(isinstance(hints, dict) and len(hints) == 2 and all(map(_chinese, hints.values()))
                 and len(set(hints.values())) == 2 and negative not in hints
                 and all(isinstance(choice, str) and re.fullmatch(r"[a-z']+( [a-z']+)*", choice) for choice in hints),
                 f'{verb} 需要两个不同的错项和各自的提示')

    _require(isinstance(modes, dict) and modes.keys() == VERBS.keys(), '需要打球、在球场和会打球三种说法')
    frames = {}
    for mode, times in VERBS.items():
        row = modes[mode]
        _require(isinstance(row, dict) and _chinese(row.get('label')) and row.keys() == {'label', *times},
                 f'{mode} 说法或时间不合适')
        frames[mode] = {}
        for key, verbs in times.items():
            time = row[key]
            _require(isinstance(time, dict) and all(_chinese(time.get(name)) for name in ('label', 'yes', 'no'))
                     and time['yes'] != time['no'] and isinstance(time.get('end'), str)
                     and re.fullmatch(r'[a-zA-Z]+( [a-zA-Z]+)*\.', time['end'])
                     and ('yesterday' in time['end'][:-1].split()) == (key == 'past'),
                     f'{mode} 的 {key} 句尾或译文不正确')
            frames[mode][key] = {name: _pair(name, people[name], verb, time)
                                 for name, verb in zip(SUBJECTS, verbs)}

    return {
        'prompt': data['prompt'], 'ability_note': data['ability_note'], 'image': photos['basketball'],
        'modes': [(mode, modes[mode]['label']) for mode in VERBS],
        'people': [(name, people[name]) for name in SUBJECTS],
        'activity': {'frames': frames, 'rules': rules,
                     'labels': {mode: {key: modes[mode][key]['label'] for key in times}
                                for mode, times in VERBS.items()}},
    }


def prepare_builder(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
