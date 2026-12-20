"""把电器名和代词分别放进开关指令，生成词块和全部可点读的语序。"""
import json

from .opening import DATA_PATH as TOPIC_PATH
from .opening import TOPIC

DATA_PATH = TOPIC_PATH.with_name('english-open-order.json')
ITEMS = {'lamp': 'it', 'lights': 'them', 'fan': 'it', 'radio': 'it'}
ACTIONS = {'turn-on': '打开', 'turn-off': '关掉'}


def _answer(key, first, second, blocks, zh):
    # 答案和点读句共用同一组词块。高亮的是位置可以改变的宾语。
    before, word, after = 'Turn ', blocks[first], f' {blocks[second]}.'
    if key == 'end':
        before, word, after = f'Turn {blocks[first]} ', blocks[second], '.'
    return {'id': key, 'sequence': f'{first} {second}', 'before': before, 'word': word, 'after': after,
            'en': before + word + after, 'zh': zh}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '排词练习缺少说明或小结')
    TOPIC.require(TOPIC.fields(data.get('hints'), 'object', 'particle', 'on', 'off', 'it', 'them', 'position'),
                  '排词练习缺少词块、动作或代词提示')
    scenes = TOPIC.list(data.get('scenes'), '排词练习')
    TOPIC.require(tuple(item.get('id') for item in scenes) == tuple(ITEMS),
                  '排词练习需要台灯、多盏灯、风扇和收音机')
    result = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'action', 'label', 'caption') and scene['action'] in ACTIONS,
                      f'{key} 需要开关动作、电器名称和情境说明')
        action = scene['action']
        particle = TOPIC.forms[action][0].split()[1]
        pronoun = ITEMS[key]
        blocks = {'noun': 'the ' + key, 'it': 'it', 'them': 'them', 'on': 'on', 'off': 'off'}
        zh = ACTIONS[action] + scene['label'] + '。'
        short = '把' + ('它们' if pronoun == 'them' else '它') + ACTIONS[action] + '。'
        answers = [
            _answer('end', particle, 'noun', blocks, zh),
            _answer('middle', 'noun', particle, blocks, zh),
            _answer('pronoun', pronoun, particle, blocks, short),
        ]
        photo = TOPIC.photo(key, photos, '排词练习')
        result.append({**scene, 'photo': {**photo, 'caption': scene['caption']}, 'zh': zh,
                       'particle': particle, 'pronoun': pronoun, 'blocks': blocks, 'answers': answers})
    TOPIC.require({scene['action'] for scene in result} == set(ACTIONS), '排词练习要同时练习开和关')
    return {**data, 'scenes': result}


def prepare_order(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
