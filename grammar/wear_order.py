"""用同一件衣物生成两种名词语序和一种代词语序。"""
import json

from .wear import TOPIC

DATA_PATH = TOPIC.path.with_name('english-wear-order.json')
ITEMS = {'coat': 'it', 'gloves': 'them', 'boots': 'them', 'hat': 'it'}
ACTIONS = ('put-on', 'take-off')


def _line(key, before, word, after, zh):
    # 目标是可移动的宾语，动词和小品词可以被它隔开。
    return {'id': key, 'before': before, 'word': word, 'after': after,
            'en': before + word + after, 'zh': zh}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '语序练习缺少说明或提示')
    scenes = TOPIC.list(data.get('scenes'), '语序练习')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == tuple(ITEMS), '语序练习需要外套、手套、靴子和帽子')
    panels = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'action', 'label', 'caption', 'zh', 'short') and scene['action'] in ACTIONS,
                      f'{key} 需要穿脱动作、衣物名称、图注和两种译文')
        noun, pronoun = 'your ' + key, ITEMS[key]
        TOPIC.require(scene['label'] in scene['zh'] and '它' in scene['short']
                      and ('它们' in scene['short']) == (pronoun == 'them'), f'{key} 译文应对应衣物和代词')
        verb, particle = TOPIC.forms[scene['action']][0].capitalize().split()
        answers = [
            _line('middle', verb + ' ', noun, f' {particle}.', scene['zh']),
            _line('end', f'{verb} {particle} ', noun, '.', scene['zh']),
            _line('pronoun', verb + ' ', pronoun, f' {particle}.', scene['short']),
        ]
        photo = TOPIC.photo(key, photos, '语序练习')
        panels.append({
            **scene, 'photo': {**photo, 'caption': scene['caption']},
            'verb': verb, 'particle': particle, 'noun': noun, 'pronoun': pronoun, 'answers': answers,
        })
    for action in ACTIONS:
        TOPIC.require({row['pronoun'] for row in panels if row['action'] == action} == {'it', 'them'},
                      f'{action} 语序练习应同时覆盖 it 和 them')
    return {'intro': data['intro'], 'tip': data['tip'], 'scenes': panels}


def prepare_order(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
