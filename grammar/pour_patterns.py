"""同一组实物分别用 pour、fill、empty 表达，作答词块和朗读句共用一份内容。"""
import json
import re

from .pouring import DATA_PATH as TOPIC_PATH
from .pouring import TOPIC

DATA_PATH = TOPIC_PATH.with_name('english-pour-patterns.json')
VESSELS = ('glass', 'bottle', 'cup', 'bucket')
PATTERNS = {
    'pour': ('liquid', 'into', 'vessel'),
    'fill': ('vessel', 'with', 'liquid'),
    'empty': ('vessel', 'into', 'dest'),
}


def _questions(scene, hints, reverse):
    label, liquid = scene['label'], scene['liquid_zh']
    prompts = {
        'pour': f'把{liquid}倒进{label}里。',
        'fill': f'用{liquid}装满{label}。',
        'empty': f'把{label}里的{liquid}全倒进{scene["dest_zh"]}里。',
    }
    nouns = {'liquid': scene['liquid'], 'vessel': 'the ' + scene['id'], 'dest': 'the ' + scene['dest']}
    TOPIC.require(len(set(nouns.values())) == 3, '句型练习要区分液体、容器和去处')
    questions = []
    for verb, (first, prep, last) in PATTERNS.items():
        # 同组前两题保留名词位置，换动词时更容易看到宾语的变化。
        choices = [key for key in nouns if key in (first, last)]
        if reverse:
            choices.reverse()
        before, word, after = verb.capitalize() + ' ', nouns[first] + ' ' + prep, ' ' + nouns[last] + '.'
        questions.append({
            'id': verb, 'first': first, 'prep': prep, 'hints': hints[verb],
            'choices': [(key, nouns[key]) for key in choices],
            'prepositions': ('with', 'into') if reverse else ('into', 'with'),
            'before': before, 'word': word, 'after': after, 'en': before + word + after, 'zh': prompts[verb],
        })
    return questions


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '句型练习缺少说明或小结')
    hints = data.get('hints')
    TOPIC.require(isinstance(hints, dict) and set(hints) == set(PATTERNS)
                  and all(TOPIC.fields(item, 'first', 'prep') for item in hints.values()), '缺少宾语或介词提示')
    scenes = TOPIC.list(data.get('scenes'), '句型练习')
    TOPIC.require(tuple(row.get('id') for row in scenes) == VESSELS, '句型练习需要玻璃杯、瓶子、杯子和水桶')
    result = []
    for index, scene in enumerate(scenes):
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption', 'liquid', 'liquid_zh', 'dest', 'dest_zh')
                      and all(re.fullmatch(r'[a-z]+(?: [a-z]+)*', scene[field]) for field in ('liquid', 'dest')),
                      f'{key} 缺少情境或中英文词块')
        photo = TOPIC.photo(key, photos, '句型练习')
        result.append({**scene, 'photo': {**photo, 'caption': scene['caption']},
                       'questions': _questions(scene, hints, index % 2)})
    return {**data, 'scenes': result}


def prepare_patterns(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
