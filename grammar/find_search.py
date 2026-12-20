"""使用同一组实物，比较只说搜索范围、只说目标和同时说两者。"""
import json

from .finding import TOPIC

DATA_PATH = TOPIC.path.with_name('english-find-search.json')
TARGETS = {'bag': 'keys', 'drawer': 'glasses', 'field': 'ball'}
TASKS = {
    'place': ('只说搜哪里', ('place',)),
    'target': ('只说找什么', ('for', 'target')),
    'both': ('两个都说', ('place', 'for', 'target')),
}


def _noun(item, key, photos):
    TOPIC.require(TOPIC.fields(item, 'en', 'zh') and item['en'] in (f'my {key}', f'the {key}'),
                  f'{key} 需要与实物对应的英文词块和中文名称')
    photo = TOPIC.photo(key, photos, '搜索句型')
    return {**item, 'photo': {**photo, 'caption': item['zh']}}


def _scene(scene, photos):
    key = scene['id']
    place = _noun(scene.get('place'), key, photos)
    target = _noun(scene.get('target'), TARGETS[key], photos)
    TOPIC.require(scene.get('subject') in ('I', 'We') and TOPIC.fields(scene.get('lines'), *TASKS),
                  f'{key} 需要主语和三种说法的中文译文')
    start = scene['subject'] + ' ' + TOPIC.forms['search'][2]
    blocks = {'target': target['en'], 'place': place['en'], 'for': 'for'}
    lines = []
    for kind, (label, parts) in TASKS.items():
        zh = scene['lines'][kind]
        TOPIC.require((place['zh'] in zh) == ('place' in parts)
                      and (target['zh'] in zh) == ('target' in parts), f'{key} 的 {kind} 译文与搜索范围或目标不符')
        words = ' '.join(blocks[part] for part in parts)
        lines.append({'kind': kind, 'label': label, 'parts': ' '.join(parts),
                      'before': start + ' ', 'word': words, 'after': '.', 'en': f'{start} {words}.', 'zh': zh})
    return {'id': key, 'place': place, 'target': target, 'start': start, 'blocks': blocks, 'lines': lines}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '搜索句型缺少说明或提示')
    scenes = TOPIC.list(data.get('scenes'), '搜索句型')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == tuple(TARGETS), '搜索句型需要书包、抽屉和球场')
    return {'intro': data['intro'], 'tip': data['tip'], 'scenes': [_scene(scene, photos) for scene in scenes]}


def prepare_search(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
