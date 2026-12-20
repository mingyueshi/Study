"""把同一个对象的两种描述并排呈现，练习形容词和 like 短语。"""
import json
import re

from .senses import TOPIC

DATA_PATH = TOPIC.path.with_name('english-senses-like.json')
VERBS = {'cloud': 'look', 'bell': 'sound', 'rose': 'smell', 'soup': 'taste', 'scarf': 'feel'}


def _line(scene, kind, before):
    item = scene.get(kind)
    key = scene['id']
    TOPIC.require(TOPIC.fields(item, 'en', 'zh') and re.fullmatch(r"[a-z]+(?: [a-z]+)*", item['en'])
                  and 'like' not in item['en'].split(), f'{key} 的 {kind} 需要不带 like 的英文词块和中文译文')
    compare = kind == 'noun'
    TOPIC.require('像' in item['zh'] if compare else '像' not in item['zh'], f'{key} 的译文要区分特点和比喻')
    word = ('like ' if compare else '') + item['en']
    return {'kind': kind, 'ending': item['en'], 'before': before, 'word': word, 'after': '.',
            'en': before + word + '.', 'zh': item['zh']}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), 'like 练习缺少说明或提示')
    scenes = TOPIC.list(data.get('scenes'), 'like 练习')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == tuple(VERBS), 'like 练习需要云、铃、玫瑰、汤和围巾')
    panels = []
    for index, scene in enumerate(scenes):
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption'), f'{key} 缺少名称或图注')
        family = VERBS[key]
        before = f'This {key} {TOPIC.forms[family][1]} '
        # 轮换两种说法的先后次序，避免学生只看位置选答案。
        kinds = ('noun', 'adj') if index % 2 else ('adj', 'noun')
        rows = [_line(scene, kind, before) for kind in kinds]
        TOPIC.require(rows[0]['ending'] != rows[1]['ending'], f'{key} 需要两种不同的词块')
        photo = TOPIC.photo(key, photos, 'like 练习')
        panels.append({'id': key, 'family': family, 'label': scene['label'], 'rows': rows,
                       'photo': {**photo, 'caption': scene['caption']}})
    return {'intro': data['intro'], 'tip': data['tip'], 'scenes': panels}


def prepare_like(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
