"""分食物时，分清切法和份数。"""
import json
import re

from .cutting import DATA_PATH as TOPIC_PATH
from .cutting import TOPIC

DATA_PATH = TOPIC_PATH.with_name('english-cut-portions.json')
ROLES = ('action', 'one', 'two')
SCENES = {
    'bread': ('slice', 'a slice of', 'two slices of'),
    'cake': ('into six pieces', 'a piece of', 'two pieces of'),
    'pizza': ('into eight slices', 'one slice', 'two slices'),
    'half': ('in half', 'one half', 'both halves'),
}


def _questions(scene, offset):
    key = scene['id']
    lines = TOPIC.list(scene.get('lines'), key)
    TOPIC.require(len(lines) == len(ROLES) and all(TOPIC.fields(line, 'id') for line in lines)
                  and {line['id'] for line in lines} == set(ROLES), f'{key} 要各练一次切法、一份和两份')
    phrases = dict(zip(ROLES, SCENES[key]))
    # 这里也要识别名词短语。先匹配 a slice of，再匹配单独的动词 slice。
    alternatives = '|'.join(map(re.escape, sorted(phrases.values(), key=len, reverse=True)))
    pattern = re.compile(rf'\b(?:{alternatives})\b')
    questions = []
    choices = []
    for line in lines:
        TOPIC.require(TOPIC.fields(line, 'prompt', 'en', 'zh', 'hint', 'meaning'), f'{key} 缺少任务、例句或提示')
        role, en = line['id'], line['en']
        word = phrases[role]
        matches = list(pattern.finditer(en))
        TOPIC.require(en.isascii() and en.isprintable() and en == en.strip() and '  ' not in en
                      and en.endswith(('.', '?')) and len(matches) == 1 and matches[0].group() == word,
                      f'{key} 的例句应包含唯一且对应的词块')
        start, end = matches[0].span()
        questions.append({**line, 'word': word, 'before': en[:start], 'after': en[end:]})
        choices.append({'id': role, 'text': word, 'meaning': line['meaning']})
    TOPIC.require(len({c['meaning'] for c in choices}) == len(ROLES), f'{key} 的错项提示要分清三种意思')
    for index, question in enumerate(questions):
        # 各题使用同一组词块，变换顺序，避免按位置猜答案。
        start = (offset - index) % len(choices)
        question['choices'] = choices[start:] + choices[:start]
    return questions


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '分食物练习缺少导语和小结')
    scenes = TOPIC.list(data.get('scenes'), '分食物练习')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == tuple(SCENES), '需要面包、蛋糕、比萨和苹果四组实景')
    result = []
    for index, scene in enumerate(scenes):
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption', 'tip'), f'{key} 缺少名称、图注或小结')
        photo = TOPIC.photo(key, photos, '分食物练习')
        result.append({**scene, 'photo': {**photo, 'caption': scene['caption']}, 'questions': _questions(scene, index)})
    return {**data, 'scenes': result}


def prepare_portions(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
