"""从一场战报的主语、得分和分差推算记分牌上的比分。"""
import json
import re

from .winning import TOPIC

DATA_PATH = TOPIC.path.with_name('english-win-reports.json')
SPORTS = ('soccer', 'pingpong', 'tennis', 'hockey', 'volleyball', 'basketball')
# 已知主语一方的得分。赢球时减去分差得到对方的得分，输球时加上分差。
DIRECTION = {'won': -1, 'beat': -1, 'lost': 1, 'tied': 0}


def _report(row, photos):
    key = row['id']
    TOPIC.require(TOPIC.fields(row, 'label', 'prompt', 'why', 'subject', 'opponent')
                  and row['subject'] != row['opponent'] and type(row.get('reverse')) is bool,
                  f'{key} 缺少双方名称、顺序或讲解')
    line = TOPIC.sentence(row, key)
    word = line['word']
    TOPIC.require(word in DIRECTION and re.search(rf"\b{re.escape(row['subject'])}\b", row['before'])
                  and re.search(rf"\b{re.escape(row['opponent'])}\b", line['en']),
                  f'{key} 的战报要用过去式并交代双方')
    points, margin = row.get('points'), row.get('margin')
    TOPIC.require(all(type(n) is int and n >= 0 for n in (points, margin))
                  and (margin == 0) == (word == 'tied'), f'{key} 得分或分差不符')
    other = points + DIRECTION[word] * margin
    TOPIC.require(other >= 0, f'{key} 分差超过得分')
    players = [row['subject'], row['opponent']]
    score = [points, other]
    if row['reverse']:
        players.reverse()
        score.reverse()

    # 错项直接按记分牌从左到右填写，各有一条针对这次误选的提示。
    wrong = TOPIC.list(row.get('wrong'), key)
    TOPIC.require(len(wrong) == 2 and all(TOPIC.fields(option, 'hint') for option in wrong)
                  and wrong[0]['hint'] != wrong[1]['hint'], f'{key} 需要两组比分与不同提示')
    for option in wrong:
        pair = option.get('score')
        TOPIC.require(isinstance(pair, list) and len(pair) == 2 and all(type(n) is int and n >= 0 for n in pair),
                      f'{key} 错项需提供双方得分')
    choices = [*wrong, {'score': score, 'hint': ''}]
    TOPIC.require(len({tuple(item['score']) for item in choices}) == 3, f'{key} 的比分选项重复')
    photo = TOPIC.photo(key, photos, '听战报')
    return {**line, 'players': players, 'score': score, 'choices': choices, 'photo': {**photo, 'caption': photo['alt']}}


def _prepare(data, photos):
    TOPIC.require(TOPIC.fields(data, 'intro', 'tip'), '听战报缺少活动说明或小结')
    rows = TOPIC.list(data.get('items'), '听战报')
    TOPIC.require(tuple(row.get('id') for row in rows) == SPORTS, '听战报应有六项运动')
    items = [_report(row, photos) for row in rows]
    TOPIC.require({item['word'] for item in items} == DIRECTION.keys(), '听战报应覆盖四个动词')
    return {**data, 'items': items}


def prepare_reports(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
