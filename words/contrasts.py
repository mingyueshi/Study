"""拼读辨析：字母、读音和练习语境共用一份例词。"""
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-contrasts.json'
KINDS = {'ending', 'homophone', 'letters', 'final-e', 'vowel', 'silent'}


def require(ok, message):
    if not ok:
        raise ImproperlyConfigured(f'拼读辨析数据异常：{message}')


def chinese(value):
    return isinstance(value, str) and re.search('[一-鿿]', value) and not re.search('[<>\r\n]', value)


def validate(data):
    require(isinstance(data, dict) and data.get('schema_version') == 1, '版本')
    groups = data.get('groups')
    require(isinstance(groups, list) and groups, '分组')
    kinds, seen = set(), set()
    for group in groups:
        require(isinstance(group, dict), '组格式')
        kind = group.get('id')
        require(isinstance(kind, str) and kind in KINDS - kinds, '分组 ID')
        kinds.add(kind)
        pairs = group.get('pairs')
        require(chinese(group.get('title')) and isinstance(pairs, list) and pairs, kind)
        for pair in pairs:
            require(isinstance(pair, dict) and chinese(pair.get('hint')), '辨析提示')
            words = pair.get('words')
            require(isinstance(words, list) and len(words) == 2, '每组需要一对单词')
            for w in words:
                require(isinstance(w, dict), '例词格式')
                en, ipa, focus, sound = (w.get(k) for k in ('en', 'ipa', 'focus', 'sound'))
                require(isinstance(en, str) and re.fullmatch('[a-z]+', en) and chinese(w.get('zh')), '拼写与释义')
                require(isinstance(ipa, str) and re.fullmatch(r'/[^/\s<>"]+/', ipa), en)
                require(isinstance(focus, str) and focus and en.count(focus) == 1, f'高亮字母 {en}')
                require(sound == '' if kind == 'silent' else isinstance(sound, str) and sound and sound in ipa[1:-1],
                        f'目标读音 {en}')
                if kind == 'ending':
                    require(en.endswith(focus) and ipa[1:-1].endswith(sound), f'词尾读音 {en}')
                example = w.get('example')
                require(isinstance(example, dict) and chinese(example.get('zh')) and isinstance(example.get('en'), str)
                        and not re.search('[一-鿿<>\r\n]', example['en'])
                        and len(re.findall(r'\b' + en + r'\b', example['en'], re.I)) == 1, f'双语例句 {en}')
            a, b = words
            key = '-'.join(w['en'] for w in words)
            require(pair.get('id') == key and a['en'] != b['en'] and key not in seen, f'例词 ID {key}')
            seen.add(key)
            require(a['zh'] != b['zh'] and a['example']['zh'] != b['example']['zh'], f'提示重复 {key}')
            for w, other in ((a, b), (b, a)):
                require(not re.search(r'\b' + other['en'] + r'\b', w['example']['en'], re.I), f'句中出现两个选项 {key}')
            require((a['ipa'] == b['ipa']) == (kind == 'homophone'), f'同音判断 {key}')
            if kind in ('letters', 'ending', 'silent'):
                require(a['focus'] == b['focus'], f'目标字母不同 {key}')
            if kind == 'final-e':
                require(b['en'] == a['en'] + 'e' and a['focus'] == b['focus'], f'词尾 e {key}')
            if kind not in ('homophone', 'silent'):
                require(a['sound'] != b['sound'], f'未区分读音 {key}')
    require(kinds == KINDS, '缺少辨析类型')


@lru_cache(maxsize=1)
def load_data():
    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    validate(data)
    return data
