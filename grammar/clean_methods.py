"""同一件事，用 with 说明所用的物品，用 by 说明做法。"""
import json

from .cleaning import TOPIC

DATA_PATH = TOPIC.path.with_name('english-clean-methods.json')
SCENES = {'hands': ('wash', 'water'), 'table': ('wipe', 'cloth'), 'floor': ('sweep', 'broom')}


def _scene(item, photos):
    key = item['id']
    family, noun = SCENES[key]
    TOPIC.require(TOPIC.fields(item, 'label', 'stem', 'compare') and item['stem'][-1].isalpha(),
                  f'{key} 缺少标签、共同句首或对照')
    rows = TOPIC.list(item.get('rows'), key)
    TOPIC.require([row.get('role') for row in rows] in (['action', 'tool'], ['tool', 'action']),
                  f'{key} 需要各问一次物品和动作')
    before = item['stem'] + ' '
    answers = []
    for row in rows:
        TOPIC.require(TOPIC.fields(row, 'question', 'ask', 'ending', 'zh', 'hint'), f'{key} 问答或提示不完整')
        question, phrase = row['question'], row['ending']
        TOPIC.require(all(s.isascii() and s.isprintable() and s.strip() == s and '  ' not in s
                          for s in [question, item['stem'], phrase]) and question.endswith('?')
                      and phrase[-1].isalpha(), f'{key} 英语问句或句尾格式不对')
        if row['role'] == 'tool':
            TOPIC.require(phrase.startswith('with ') and noun in phrase.split() and not TOPIC.verb.search(phrase),
                          f'{key} 需要 with 和对应的物品')
        else:
            verb = TOPIC.forms[family][-1]
            TOPIC.require(phrase.startswith(f'by {verb} '), f'{key} 需要 by 和 {verb}')
            TOPIC.sentence({'before': before + 'by ', 'word': verb, 'after': phrase.removeprefix(f'by {verb}') + '.',
                            'zh': row['zh']}, key)
        # 答句中突出整段句尾，让读者能直接对照两种接法。
        answers.append({**row, 'before': before, 'word': phrase, 'after': '.', 'en': before + phrase + '.'})
    TOPIC.require(all(rows[0][field] != rows[1][field] for field in ('question', 'ask', 'zh', 'hint')),
                  f'{key} 两种问法、译文和提示不能相同')
    photo = TOPIC.photo(key, photos, '说说做法')
    return {**item, 'family': family, 'rows': answers, 'photo': {**photo, 'caption': photo['alt']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '说说做法缺少引导或总结')
    items = TOPIC.list(data.get('scenes'), '说说做法')
    TOPIC.require(tuple(item.get('id') for item in items) == tuple(SCENES), '需要洗手、擦桌和扫地三组实景')
    scenes = [_scene(item, photos) for item in items]
    return {**data, 'scenes': scenes, 'total': sum(len(scene['rows']) for scene in scenes)}


def prepare_methods(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
