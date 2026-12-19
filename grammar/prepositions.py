"""in、on、at 时空指南：地点和时间两套用法直接读取内容源，只讲解、点读和页面内即时反馈。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_slug
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-prepositions.json'
PREPS = ('in', 'on', 'at')
SPOT_IDS = ('box', 'table', 'door')
ZOOM_IDS = ('year', 'month', 'day', 'clock')
ZOOM_PREPS = ('in', 'in', 'on', 'at')
PART_IDS = ('morning', 'noon', 'afternoon', 'evening', 'night')
PART_PREPS = ('in', 'at', 'in', 'in', 'at')
WEEKDAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'in、on、at 专题数据异常：{message}')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _fields(item, *keys):
    return isinstance(item, dict) and all(_text(item.get(key)) for key in keys)


def _list(value, location, minimum=1):
    _require(isinstance(value, list) and len(value) >= minimum and all(isinstance(item, dict) for item in value),
             f'{location} 缺内容')
    return value


def _ids(items, expected, message):
    _require([item.get('id') for item in items] == list(expected), message)


def _claim_id(item_id, used):
    try:
        validate_slug(item_id)
    except ValidationError as error:
        raise ImproperlyConfigured(f'in、on、at 专题数据异常：{item_id} 不是有效锚点') from error
    _require(item_id not in used, f'{item_id} 锚点重复')
    used.add(item_id)


def _preps(text):
    """句子里出现的 in、on、at，按整词计：morning 里的 in 不算。"""
    return [prep for prep in PREPS if re.search(rf'\b{prep}\b', text, re.IGNORECASE)]


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，整句只出现这一个介词。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _fields(item, 'word', 'zh'), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    _require(item['word'] in PREPS, f'{location}高亮的不是 in、on 或 at')
    _require(_preps(sentence) == [item['word']] and sentence.isascii() and sentence == sentence.strip()
             and '  ' not in sentence, f'{location}的例句有误：整句只能出现这一个介词')
    return {**item, 'en': sentence}


def _sentences(items, location, minimum):
    return [_sentence(item, f'{location} 第 {index} 句')
            for index, item in enumerate(_list(items, location, minimum), 1)]


def _phrase(item, location):
    """短语里只出现一个介词，记下来给页面配色。"""
    _require(_fields(item, 'en', 'zh') and item['en'].isascii() and item['en'] == item['en'].strip()
             and len(_preps(item['en'])) == 1, f'{location}的短语应只含 in、on、at 中的一个')
    return {**item, 'prep': _preps(item['en'])[0]}


def _card(card, prep, section):
    location = f'{section}的 {prep} 卡'
    _require(isinstance(card, dict) and card.get('prep') == prep and _fields(card, 'label', 'rule')
             and _fields(card.get('wrong'), 'bad', 'good'), f'{location}缺提法、规则或常见错误')
    examples = _sentences(card.get('examples'), location, 3)
    _require(all(example['word'] == prep for example in examples), f'{location}的例句应都用 {prep}')
    _require(prep in _preps(card['wrong']['good']) and set(_preps(card['wrong']['bad'])) - {prep},
             f'{location}的常见错误应写出用错的介词和正确说法')
    return {**card, 'examples': examples}


def _cards(items, section):
    cards = _list(items, section, len(PREPS))
    _require([card.get('prep') for card in cards] == list(PREPS), f'{section}的三张卡需依次是 in、on、at')
    return [_card(card, prep, section) for card, prep in zip(cards, PREPS)]


def _zoom(items):
    _ids(items, ZOOM_IDS, '嵌套图的四层需依次是年、月、星期几、时刻')
    prepared = []
    for item, prep in zip(items, ZOOM_PREPS):
        _require(_fields(item, 'label', 'frame', 'phrase', 'zh', 'rule') and item['phrase'].isascii()
                 and item['phrase'].split(' ')[0] == prep, f'嵌套图的 {item["id"]} 层应以 {prep} 开头')
        prepared.append({**item, 'prep': prep})
    return prepared


def _parts(items):
    _ids(items, PART_IDS, '一天的时段需依次是早上、中午、下午、晚上、夜里')
    prepared = []
    for item, prep in zip(items, PART_PREPS):
        _require(_fields(item, 'label', 'phrase', 'zh', 'emoji') and item['phrase'].isascii()
                 and _preps(item['phrase']) == [prep], f'时段 {item["id"]} 应以 {prep} 开头')
        prepared.append({**item, 'prep': prep})
    return prepared


def _shift(items):
    """只说时段用 in 或 at；点明星期几之后，同一个时段换成 on。"""
    rows = []
    for index, row in enumerate(_list(items, '点明哪一天的对照', 2), 1):
        location = f'点明哪一天的对照 第 {index} 行'
        plain = _phrase(row.get('plain'), location)
        dated = _phrase(row.get('dated'), location)
        words = dated['en'].split(' ')
        _require(plain['prep'] in ('in', 'at') and dated['prep'] == 'on' and len(words) == 3
                 and words[1] in WEEKDAYS and words[2] == plain['en'].split(' ')[-1],
                 f'{location}应是同一个时段在点明星期几之前和之后的说法')
        rows.append({'plain': plain, 'dated': dated})
    return rows


def _pair(item, used):
    _require(_fields(item, 'id', 'title', 'tip'), '对照缺 ID、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    _require(sides[0]['prep'] != sides[1]['prep'], f'{location}两边要用不同的介词')
    _require(all(side['sentence']['word'] == side['prep'] for side in sides),
             f'{location}的例句应和短语用同一个介词')
    return {**item, 'sides': sides}


def _groups(items):
    used, prepared = set(), []
    for group in _list(items, '易混对照'):
        _require(_fields(group, 'title'), '对照分组缺名称')
        prepared.append({**group, 'items': [_pair(item, used)
                                            for item in _list(group.get('items'), '对照分组')]})
    return prepared


def _question(item, index):
    location = f'选一选第 {index} 题'
    options = item.get('options') if isinstance(item, dict) else None
    _require(_fields(item, 'en', 'clue', 'why') and isinstance(options, list)
             and all(isinstance(option, str) for option in options) and sorted(options) == sorted(PREPS),
             f'{location}缺题干、提示或解析，或选项不是 in、on、at 各一个')
    _require(item['en'].count('___') == 1, f'{location}应只有一个空')
    before, after = item['en'].split('___')
    sentence = before + item.get('answer') + after
    _require(item.get('answer') in PREPS and sentence.isascii()
             and _preps(sentence) == [item['answer']] and re.search(r'[\u4e00-\u9fff]', item['clue']),
             f'{location}填上答案后，整句应只出现这一个介词，提示应为中文')
    return {**item, 'sentence': sentence, 'blank': (before, after)}


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    try:
        url = reverse(item['route'])
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'in、on、at 专题数据异常：{location}的路由不存在') from error
    # 深链接只带一种参数：语法章用 chapter，场景词卡用 word，时间分块用 block；锚点可另加。
    keys = [key for key in ('chapter', 'word', 'block') if key in item]
    _require(len(keys) <= 1 and all(isinstance(item.get(key), str) and item[key] for key in keys)
             and isinstance(item.get('anchor', ''), str), f'{location}的链接参数无效')
    if keys:
        url = reverse(item['route'], query={keys[0]: item[keys[0]]})
    if item.get('anchor'):
        url += '#' + item['anchor']
    return {**item, 'url': url}


def prepare_topic(data):
    _require(isinstance(data, dict), '内容文件必须是对象')
    sources = data.get('sources')
    _require(isinstance(sources, dict) and sources and all(
        _fields(source, 'label', 'url') and source['url'].startswith('https://') for source in sources.values()
    ), '来源资料或链接无效')
    observe = data.get('observe')
    _require(_fields(observe, 'title', 'prompt', 'takeaway'), '观察缺标题、提示或结论')
    examples = _sentences(observe.get('examples'), '观察', len(SPOT_IDS))
    _require([example.get('spot') for example in examples] == list(SPOT_IDS)
             and [example['word'] for example in examples] == list(PREPS)
             and all(_text(example.get('gist')) for example in examples),
             '观察的三句应依次落在盒子、桌子、门口，各用 in、on、at')
    place = data.get('place')
    _require(_fields(place, 'title', 'intro'), '地点一节缺标题或说明')
    time = data.get('time')
    _require(_fields(time, 'title', 'intro', 'zoom_title', 'parts_title', 'parts_note', 'shift_title', 'shift_note')
             and _fields(time.get('rhyme'), 'text'), '时间一节缺标题或说明')
    columns = time.get('shift_columns')
    _require(isinstance(columns, list) and len(columns) == 2 and all(map(_text, columns)),
             '点明哪一天的对照缺两个列名')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    quiz = data.get('quiz')
    _require(_fields(quiz, 'title', 'intro'), '选一选缺标题或说明')
    questions = [_question(item, index)
                 for index, item in enumerate(_list(quiz.get('questions'), '选一选', 4), 1)]
    _require({question['answer'] for question in questions} == set(PREPS), '选一选的答案应覆盖 in、on、at')
    notes, used = [], set()
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        notes.append({**note, 'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    return {
        'sources': list(sources.values()),
        'observe': {**observe, 'examples': examples},
        'place': {**place, 'cards': _cards(place.get('cards'), '地点')},
        'time': {**time, 'shift_columns': columns,
                 'rhyme': {**time['rhyme'], 'link': _link(time['rhyme']['link'], '时间口诀')},
                 'zoom': _zoom(time.get('zoom')), 'parts': _parts(time.get('parts')),
                 'shift': _shift(time.get('shift')), 'cards': _cards(time.get('cards'), '时间')},
        'pairs': {**pairs, 'groups': _groups(pairs.get('groups'))},
        'quiz': {**quiz, 'questions': questions},
        'notes': notes,
        'links': [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')],
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    return render(request, 'english_prepositions/index.html', {**load_topic(), 'study_area': 'english'})
