"""四下 Unit 4《小种子之歌》实景活动。两句课文原文与看图补句分开标注。"""
import json
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-looking-growth.json'
STAGES = {'root': 'look', 'sprout': 'see', 'flower': 'watch'}
# 课文 4b-u4-d1。原句改编后不可继续标为课文摘句。
QUOTES = {
    'root': ('Look at my roots.', '看看我的根。'),
    'flower': ('And watch me grow.', '看我慢慢长大。'),
}


def _require(valid, detail):
    if not valid:
        raise ImproperlyConfigured(f'看小种子长大：{detail}')


def _fields(row, *keys):
    return isinstance(row, dict) and all(isinstance(row.get(key), str) and row[key].strip() for key in keys)


def _choices(task, expected):
    _require(_fields(task, 'prompt'), '缺少观察任务')
    rows = task.get('choices')
    _require(isinstance(rows, list) and len(rows) == len(expected)
             and all(_fields(row, 'id', 'label', 'feedback') for row in rows)
             and {row['id'] for row in rows} == expected
             and len({row['label'] for row in rows}) == len(rows), '预测或比较选项不全、重复或缺反馈')


def _prepare(data, photos):
    _require(_fields(data, 'intro', 'speak') and _fields(data.get('find'), 'prompt', 'hint'), '缺活动说明、找变化或复述提示')
    _choices(data.get('predict'), {'sprout', 'flower'})
    _choices(data.get('compare'), {'one', 'all'})
    stages = data.get('stages')
    _require(isinstance(stages, list) and all(_fields(row, 'photo', 'label', 'en', 'zh', 'cue') for row in stages)
             and [row['photo'] for row in stages] == list(STAGES), '应按发根、幼苗、开花排列，配齐句子和提示')

    prepared = []
    for row in stages:
        key = row['photo']
        _require(key in photos, f'缺实景照片 {key}')
        en = row['en']
        if key in QUOTES:
            _require((en, row['zh']) == QUOTES[key], f'{key} 必须保留课文原句和译文')
        else:
            _require(en.startswith('I can see ') and en.endswith(' green leaves.') and en.isascii()
                     and en.isprintable() and '  ' not in en, '补充句应当用 I can see 描述绿叶')
        word = 'Look at' if key == 'root' else STAGES[key]
        before, _, after = en.partition(word)
        prepared.append({**row, 'image': photos[key], 'verb': STAGES[key], 'word': word,
                         'before': before, 'after': after, 'original': key in QUOTES})
    return {**data, 'stages': prepared}


def prepare_growth(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
