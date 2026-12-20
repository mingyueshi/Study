"""从两次数值生成起点、终点和变化量的读法与练习。"""
import json

from .rising import DATA_PATH as TOPIC_PATH
from .rising import FAMILY, TOPIC, VERB

DATA_PATH = TOPIC_PATH.with_name('english-rise-changes.json')
SCENES = ('thermometer', 'river', 'price', 'balloon')
PREPOSITIONS = ('from', 'to', 'by')


def _questions(scene, hints):
    key = scene['id']
    start, end = scene.get('start'), scene.get('end')
    # 例句的计量单位用复数。三个选项必须能区分起点、终点和变化量。
    TOPIC.require(all(type(n) is int and n > 1 for n in (start, end)), f'{key} 需要大于 1 的整数读数')
    values = {'from': start, 'to': end, 'by': abs(end - start)}
    TOPIC.require(len(set(values.values())) == 3 and values['by'] > 1, f'{key} 的三个数要各不相同且都大于 1')
    lines = TOPIC.list(scene.get('lines'), key)
    TOPIC.require(len(lines) == 3 and all(TOPIC.fields(line, 'prep', 'en', 'zh', 'prompt') for line in lines)
                  and {line['prep'] for line in lines} == set(PREPOSITIONS), f'{key} 需各练一次 from、to 和 by')
    higher, lower = max(start, end), min(start, end)
    questions = []
    for line in lines:
        prep, prefix, zh = line['prep'], line['en'], line['zh']
        forms = VERB.findall(prefix)
        verbs = ('rose', 'raised') if end > start else ('fell', 'lowered', 'dropped')
        TOPIC.require(prefix.isascii() and len(forms) == 1 and forms[0] in verbs, f'{key} 的动词与变化方向不符')
        value = values[prep]
        suffix = (f' to {end}' if prep == 'from' else '') + f" {scene['unit']}."
        word = f'{prep} {value}'
        unit = scene['unit_zh']
        if prep == 'from':
            translation = f"{zh} {start} {unit}{scene['direction']}到 {end} {unit}。"
        else:
            translation = f'{zh} {value} {unit}。'
        questions.append({
            'id': prep, 'value': value, 'family': FAMILY[forms[0]], 'prompt': line['prompt'], 'hints': hints[prep],
            'calculation': f'{higher} − {lower} = {value}' if prep == 'by' else '',
            'before': prefix + ' ', 'word': word, 'after': suffix,
            'en': prefix + ' ' + word + suffix, 'zh': translation,
        })
    return questions, sorted(values.values())


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '数值练习缺少说明和小结')
    hints = data.get('hints')
    TOPIC.require(isinstance(hints, dict) and set(hints) == set(PREPOSITIONS)
                  and all(TOPIC.fields(row, 'prep', 'value') for row in hints.values()), '缺少介词或数字提示')
    scenes = TOPIC.list(data.get('scenes'), '数值练习')
    TOPIC.require(tuple(s.get('id') for s in scenes) == SCENES, '需要气温、水位、价格和热气球四组数值')
    result = []
    for scene in scenes:
        key = scene['id']
        TOPIC.require(TOPIC.fields(scene, 'label', 'caption', 'unit', 'unit_zh', 'direction', 'tip')
                      and scene['unit'].isascii(), f'{key} 缺少情境、单位或提示')
        questions, values = _questions(scene, hints)
        up = scene['end'] > scene['start']
        TOPIC.require(scene['direction'] in (('升', '涨') if up else ('降', '跌')), f'{key} 的中文升降方向不符')
        photo = TOPIC.photo(key, photos, '数值练习')
        result.append({**scene, 'photo': {**photo, 'caption': scene['caption']}, 'up': up,
                       'numbers': values, 'questions': questions})
    return {**data, 'prepositions': PREPOSITIONS, 'scenes': result}


def prepare_changes(photos):
    return _prepare(json.loads(DATA_PATH.read_text(encoding='utf-8')), photos)
