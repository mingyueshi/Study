"""同一次往返，分别观察去取的全程和拿着东西移动的过程。"""
import json
import re

from django.core.exceptions import ImproperlyConfigured

from .bring import TOPIC

DATA_PATH = TOPIC.path.with_name('english-bring-route.json')
SCENES = ('dog', 'water', 'books')
STEPS = ('fetch', 'carry')


def _require(ok, reason):
    if not ok:
        raise ImproperlyConfigured(f'去取路线：{reason}')


def _chinese(value):
    return isinstance(value, str) and re.search(r'[\u4e00-\u9fff]', value)


def _step(scene, verb, location):
    row = scene.get(verb)
    _require(isinstance(row, dict) and all(_chinese(row.get(k)) for k in ('question', 'hint', 'zh')),
             f'{location} 缺 {verb} 的提问、提示或译文')
    # 两句共享主语，回顾时把练过的原形换成过去式。检查句尾没有第二个目标动词。
    tail = row.get('tail')
    _require(isinstance(tail, str) and re.fullmatch(r"[a-z]+(?: [a-z]+)*\.", tail),
             f'{location} 的 {verb} 句尾应只含宾语和补充说明')
    sentence = TOPIC.sentence({'before': scene['subject'] + ' ', 'word': TOPIC.forms[verb][2],
                               'after': ' ' + tail, 'zh': row['zh']}, f'去取路线 {location}')
    return {'verb': verb, 'question': row['question'], 'hint': row['hint'], 'sentence': sentence}


def _prepare(data, photos):
    _require(isinstance(data, dict) and _chinese(data.get('intro')), '缺活动说明')
    scenes = data.get('scenes')
    _require(isinstance(scenes, dict) and set(scenes) == set(SCENES), '需要小狗、水和书三条路线')
    panels = []
    for key in SCENES:
        scene = scenes[key]
        _require(key in photos, f'缺少照片 {key}')
        _require(isinstance(scene, dict) and all(_chinese(scene.get(field)) for field in
                 ('label', 'start', 'end', 'actor', 'item', 'go', 'back', 'tip'))
                 and scene['start'] != scene['end'], f'{key} 需要不同的起点、取物地点以及去程和回程说明')
        _require(isinstance(scene.get('subject'), str) and re.fullmatch(r'[A-Z][a-z]*(?: [a-z]+)*', scene['subject']),
                 f'{key} 缺少英文主语')
        steps = [_step(scene, verb, key) for verb in STEPS]
        _require(all(steps[0][field] != steps[1][field] for field in ('question', 'hint')),
                 f'{key} 两个角度需要各自的提问和提示')
        panels.append({**scene, 'id': key, 'photo': photos[key], 'steps': steps})
    return {'intro': data['intro'], 'scenes': panels}


def prepare_route(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
