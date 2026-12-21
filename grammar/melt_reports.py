"""同一幅照片配三种观察记录，用时间线索选完整的谓语。"""
import json

from .melting import DATA_PATH as TOPIC_PATH
from .melting import FORMS, TOPIC

DATA_PATH = TOPIC_PATH.with_name('english-melt-reports.json')
SCENES = {'icecream': 'melt', 'lake': 'freeze', 'sugar': 'dissolve', 'glass': 'condense'}
TENSES = ('usual', 'now', 'past')


def _questions(scene, hints):
    key = scene['id']
    lines = TOPIC.list(scene.get('lines'), key)
    TOPIC.require(len(lines) == len(TENSES) and all(TOPIC.fields(line, 'id') for line in lines)
                  and {line['id'] for line in lines} == set(TENSES), f'{key} 需各练一次平时、此刻和过去')
    # 这四组的主语均为单数或不可数名词。进行时把 is 和 -ing 一起挖空。
    _, simple, past, ongoing = FORMS[SCENES[key]]
    verbs = {'usual': simple, 'now': ongoing, 'past': past}
    phrases = {**verbs, 'now': 'is ' + ongoing}
    choices = [{'id': t, 'text': phrases[t], 'hint': hints[t]} for t in TENSES]
    questions = []
    for line in lines:
        tense = line['id']
        TOPIC.require(TOPIC.fields(line, 'before', 'after', 'prompt', 'cue', 'hint', 'zh')
                      and line['after'].endswith('.'), f'{key} 观察记录缺少句子、任务或线索')
        before = line['before'] + ' '
        after = ' ' + line['after']
        TOPIC.require(before.split()[-1].lower() not in ('is', 'are', 'was', 'were'), f'{key} 应挖空完整的谓语')
        TOPIC.require((line['cue'] in before or line['cue'] in after) and line['cue'] in line['hint'],
                      f'{key} 的提示应指向题干中的线索')
        sentence = TOPIC.sentence({
            'before': before + ('is ' if tense == 'now' else ''),
            'word': verbs[tense], 'after': after, 'zh': line['zh'],
        }, key)
        questions.append({
            **sentence, 'before': before, 'word': phrases[tense], 'id': tense,
            'prompt': line['prompt'], 'hint': line['hint'], 'choices': choices,
        })
    return questions


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '观察记录缺少说明和小结')
    hints = data.get('hints')
    TOPIC.require(TOPIC.fields(hints, *TENSES) and len({hints[t] for t in TENSES}) == len(TENSES),
                  '缺少三种时态的错题提示')
    scenes = TOPIC.list(data.get('scenes'), '观察记录')
    TOPIC.require(tuple(scene.get('id') for scene in scenes) == tuple(SCENES), '需要冰激凌、湖面、糖和杯壁四组实景')
    result = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption', 'tip'), f'{key} 缺少场景名称、图注或提示')
        photo = TOPIC.photo(key, photos, '观察记录')
        result.append({**scene, 'photo': {**photo, 'caption': scene['caption']}, 'questions': _questions(scene, hints)})
    return {**data, 'scenes': result}


def prepare_reports(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
