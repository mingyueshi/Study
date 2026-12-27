"""复合词工坊。按词块配对，沿用同一份课程的拆分、讲解和图示。"""
import json
import re
from functools import lru_cache
from random import choice, sample

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse

from .pedigrees import chinese, text
from .pronunciation import valid_word_ipa

SOURCE = settings.BASE_DIR / 'content_sources' / 'word-compounds.json'
KINDS = {'plain': '透明词义', 'image': '引申词义', 'special': '特殊词义'}


def require(ok, where):
    if not ok:
        raise ImproperlyConfigured(f'复合词工坊课程异常：{where}')


def validate(data):
    require(isinstance(data, dict) and data.get('schema_version') == 1, '版本')
    parts = data.get('parts')
    require(isinstance(parts, dict) and parts and all(
        text(key) and re.fullmatch('[a-z]+', key) and chinese(value) for key, value in parts.items()), '词块')
    part_ipa = data.get('part_ipa')
    require(isinstance(part_ipa, dict) and part_ipa.keys() == parts.keys(), '词块音标与词块不对应')
    for en, ipa in part_ipa.items():
        require(valid_word_ipa(ipa), f'{en} 的词块音标')
    groups = data.get('groups')
    require(isinstance(groups, list) and groups, '主题')
    topics, used, words, senses, sentences, kinds = set(), set(), set(), set(), set(), set()
    rows = []
    for group in groups:
        require(isinstance(group, dict), '主题格式')
        topic, items = group.get('topic'), group.get('words')
        require(chinese(topic) and topic not in topics, '主题名称缺失或重复')
        topics.add(topic)
        require(isinstance(items, list) and len(items) >= 3, f'{topic} 至少三个词供选义')
        for item in items:
            require(isinstance(item, dict), f'{topic} 的词条格式')
            left, right, en = (item.get(field) for field in ('left', 'right', 'en'))
            require(text(left) and left in parts and text(right) and right in parts, f'{en} 词块未登记')
            require(en == left + right and en not in words, f'{en} 拼写不符或重复')
            require(valid_word_ipa(item.get('ipa')), f'{en} 的整词音标')
            zh, kind = item.get('zh'), item.get('kind')
            require(chinese(zh) and zh not in senses and chinese(item.get('note')), f'{en} 释义重复或缺少说明')
            require(text(kind) and kind in KINDS, f'{en} 词义类型')
            example = item.get('example')
            require(isinstance(example, dict) and chinese(example.get('zh')) and text(example.get('en'))
                    and not chinese(example['en']) and example['en'] not in sentences
                    and len(re.findall(r'\b' + en + r'\b', example['en'], re.I)) == 1, f'{en} 双语例句')
            used.update((left, right))
            words.add(en)
            senses.add(zh)
            sentences.add(example['en'])
            kinds.add(kind)
            rows.append({**item, 'left_zh': parts[left], 'right_zh': parts[right],
                         'left_ipa': part_ipa[left], 'right_ipa': part_ipa[right],
                         'topic': topic, 'kind_name': KINDS[kind]})
    require(used == parts.keys(), '有未使用的词块')
    require(kinds == KINDS.keys(), '未覆盖三种词义')
    return rows


@lru_cache(maxsize=1)
def get_compounds():
    try:
        data = json.loads(SOURCE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ImproperlyConfigured(f'无法读取复合词课程文件 {SOURCE.name}') from exc
    return validate(data)


def compound_url(en, split=False):
    params = {'root': 'compound', 'word': en}
    if split:
        params['mode'] = 'split'
    return reverse('words-tree', query=params, fragment='tree-workspace')


def compound_context(request):
    rows = get_compounds()
    lefts = {row['left']: row['left_zh'] for row in rows}
    rights = {row['right']: row['right_zh'] for row in rows}
    en = request.GET.get('word', '').strip().lower()
    left = request.GET.get('left', '').strip().lower()
    right = request.GET.get('right', '').strip().lower()
    fallback = False
    if en:
        word = next((row for row in rows if row['en'] == en), None)
        fallback = word is None
    elif left in lefts and right in rights:
        # 只认完整登记的左右搭配，不按拼接字符串猜测拆分边界。
        word = next((row for row in rows if row['left'] == left and row['right'] == right), None)
    else:
        fallback = bool(left or right)
        word = rows[0]
    if fallback:
        word = rows[0]
    if word:
        left, right = word['left'], word['right']
    split = bool(word and request.GET.get('mode') == 'split')
    nearby = [row for row in rows if row is not word and (row['left'] == left or row['right'] == right)]
    current = word or nearby[0]
    if not nearby:
        nearby = [row for row in rows if row['topic'] == current['topic'] and row is not current][:3]
    next_word = rows[(rows.index(current) + 1) % len(rows)]
    if split:
        next_word = choice([row for row in rows if row is not word])
    options = []
    if split:
        others = [row['zh'] for row in rows if row['topic'] == word['topic'] and row is not word]
        options = sample([word['zh'], *sample(others, 2)], 3)
    return {
        'compound': word, 'compound_words': rows, 'compound_left': left, 'compound_right': right,
        'compound_topic': current['topic'], 'compound_fallback': fallback, 'compound_split': split,
        'compound_parts': [
            {'name': 'left', 'label': '左边的词', 'selected': left, 'zh': lefts[left],
             'options': sorted(lefts.items())},
            {'name': 'right', 'label': '右边的词', 'selected': right, 'zh': rights[right],
             'options': sorted(rights.items())},
        ],
        'compound_next': compound_url(next_word['en'], split),
        'compound_nearby': nearby,
        'compound_options': options,
        'compound_pairings': [[row['left'], row['right']] for row in rows],
    }
