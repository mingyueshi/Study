"""用上一句和下一句来理解同一句回答。"""
import json
import re

from .good import DATA_PATH as TOPIC_PATH
from .good import TOPIC, WORD

DATA_PATH = TOPIC_PATH.with_name('english-good-replies.json')
SCENES = {
    'greeting': ('friends', ('good', 'well', 'fine')),
    'plan': ('clock', ('fine', 'great', 'well')),
    'soup': ('soup', ('great', 'good', 'nice')),
    'meeting': ('teacher', ('nice', 'good', 'great')),
}


def _chinese(row, *keys):
    return isinstance(row, dict) and all(isinstance(row.get(key), str) and re.search('[一-龥]', row[key])
                                         for key in keys)


def _line(line, name):
    TOPIC.require(_chinese(line, 'zh'), f'{name}缺少中文意思')
    en = line.get('en')
    TOPIC.require(isinstance(en, str) and en.isascii() and en.isprintable() and en == en.strip()
                  and '  ' not in en and re.search('[A-Za-z]', en) and en.endswith(('.', '?', '!')), f'{name}的英文有误')
    return en


def _prepare(data, photos):
    TOPIC.require(_chinese(data, 'title', 'intro'), '对话缺少标题或导语')
    rows = data.get('scenes')
    TOPIC.require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows)
                  and tuple(row.get('id') for row in rows) == tuple(SCENES), '四组对话的顺序或锚点有误')
    scenes = []
    for scene in rows:
        key = scene['id']
        photo_id, words = SCENES[key]
        TOPIC.require(_chinese(scene, 'label', 'caption', 'goal', 'tip'), f'{key} 缺少图注、任务或小结')
        photo = TOPIC.photo(photo_id, photos, key)
        _line(scene.get('prompt'), f'{key} 开场白')
        options = scene.get('options')
        TOPIC.require(isinstance(options, list) and len(options) == len(words), f'{key} 需要三句回应')
        replies = []
        for option, word in zip(options, words):
            en = _line(option, f'{key} 回应')
            _line(option.get('next'), f'{key} 接话')
            TOPIC.require(_chinese(option, 'feedback'), f'{key} 缺少意图解释')
            matches = list(WORD.finditer(en))
            TOPIC.require(len(matches) == 1 and matches[0].group().lower() == word, f'{key} 需要唯一的目标词 {word}')
            start, end = matches[0].span()
            replies.append({**option, 'id': word, 'before': en[:start], 'word': en[start:end], 'after': en[end:]})
        TOPIC.require(len({item['feedback'] for item in replies}) == len(words)
                      and len({item['next']['en'] for item in replies}) == len(words), f'{key} 需要不同的反馈和接话')
        photo = {**photo, 'caption': scene['caption']}
        scenes.append({**scene, 'photo': photo, 'options': replies})
    # 两个场景刻意复用完全相同的回应，才能只换上一句来比较意思。
    repeated = [option for scene in scenes if scene['id'] in ('greeting', 'soup')
                for option in scene['options'] if option['id'] == 'good']
    TOPIC.require(repeated[0]['en'] == repeated[1]['en'] and repeated[0]['zh'] != repeated[1]['zh'],
                  '问候和婉拒需展示同句异义')
    return {**data, 'scenes': scenes}


def prepare_replies(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
