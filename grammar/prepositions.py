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

from .preposition_labs import prepare_labs
from .preposition_quiz import prepare_quiz
from .word_overview import overview_row, prepare_extensions

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-prepositions.json'
PREPS = ('in', 'on', 'at')
SPOTS = {'box': 'in', 'lid': 'on', 'table': 'on', 'door': 'at'}
PHOTO_PATH = DATA_PATH.with_name('english-prepositions-photos.json')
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
    return re.findall(r'\b(?:in|on|at)\b', text.lower())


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


def _overview(items, examples, zoom):
    """地点搭配取自苏苏的观察句，时间搭配取自相应的日历层级。"""
    rows = _list(items, '介词速查')
    _ids(rows, PREPS, '介词速查需依次列出 in、on、at')
    spots = {item['spot']: item for item in examples}
    levels = {item['id']: item for item in zoom}
    prepared = []
    for item in rows:
        prep = item['id']
        _require(_fields(item, 'spot', 'level') and item['spot'] in spots and item['level'] in levels,
                 f'{prep} 速查的观察位置或时间层级不存在')
        spot, level = spots[item['spot']], levels[item['level']]
        _require(spot['word'] == level['prep'] == prep and _preps(level['phrase']) == [prep],
                 f'{prep} 速查的地点和时间搭配都应使用 {prep}')
        _require(re.search(r'[\u4e00-\u9fff]', level['zh']), f'{prep} 速查的时间搭配缺中文释义')
        place = {'en': prep + spot['after'].removesuffix('.'), 'zh': '在' + spot['target']}
        row = overview_row(item, prep, pos='prep. 介词', example=place)
        row['time_example'] = {'en': level['phrase'], 'zh': level['zh']}
        prepared.append(row)
    return prepared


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


def _pair(item, used, photos):
    _require(_fields(item, 'id', 'title', 'label', 'tip'), '对照缺 ID、标签、标题或分辨方法')
    location = f'对照「{item["id"]}」'
    _claim_id(item['id'], used)
    sides = [{**_phrase(item.get(key), location), 'sentence': _sentence(item[key].get('sentence'), location)}
             for key in ('a', 'b')]
    _require(sides[0]['prep'] != sides[1]['prep'], f'{location}两边要用不同的介词')
    _require(all(side['sentence']['word'] == side['prep'] for side in sides),
             f'{location}的例句应和短语用同一个介词')
    for side in sides:
        if 'photo' in side:
            name = side['photo']
            _require(_text(name) and name in photos, f'{location}引用的照片不存在')
            _require('focus' in photos[name], f'{location}缺局部标注')
            side['photo'] = photos[name]
    _require(('photo' in sides[0]) == ('photo' in sides[1]), f'{location}的实景需要成对')
    return {**item, 'sides': sides}


def _groups(items, photos):
    used, prepared = set(), []
    for group in _list(items, '易混对照'):
        _require(_fields(group, 'title'), '对照分组缺名称')
        prepared.append({**group, 'items': [_pair(item, used, photos)
                                           for item in _list(group.get('items'), '对照分组')]})
    return prepared


def _photos(manifest):
    _require(isinstance(manifest, dict) and manifest, '缺实景清单')
    folder = Path('english_prepositions/photos')
    photos = {}
    for key, item in manifest.items():
        _require(_fields(item, 'file', 'alt', 'caption', 'author', 'url', 'license', 'license_url')
                 and all(item[field].startswith('https://') for field in ('url', 'license_url')),
                 f'实景 {key} 缺少说明、来源或许可')
        _require(re.fullmatch(r'[a-zA-Z0-9_-]+\.(?:jpg|jpeg|webp|png)', item['file']),
                 f'实景 {key} 文件名无效')
        if 'focus' in item:
            focus = item['focus']
            _require(_fields(focus, 'label')
                     and all(type(focus.get(k)) is int and 0 < focus[k] < 100 for k in ('x', 'y', 'w', 'h'))
                     and focus['x'] + focus['w'] <= 100 and focus['y'] + focus['h'] <= 100,
                     f'实景 {key} 的标注应在画面内')
        src = folder / item['file']
        _require((DATA_PATH.parents[1] / 'static' / src).is_file(), f'实景 {key} 文件不存在')
        photos[key] = {**item, 'src': src.as_posix(), 'id': key}
    return photos


def _no_prep(block):
    _require(_fields(block, 'title', 'rule'), '不加介词的对照缺标题或说明')
    rows = []
    for row in _list(block.get('rows'), '不加介词的对照', 5):
        plain = _phrase(row.get('plain'), '时间短语')
        changed = row.get('changed')
        _require(_fields(changed, 'en', 'zh') and changed['en'].isascii()
                 and not _preps(changed['en'])
                 and re.match(r'^(this|next|last|every) ', changed['en'])
                 and changed['en'].split()[-1] == plain['en'].split()[-1],
                 '时间词前不加介词，前后要保留同一个时段或日期')
        rows.append({'plain': plain, 'changed': changed})
    examples = _list(block.get('examples'), '见面时间', 2)
    _require(all(_fields(item, 'en', 'zh') and item['en'].isascii() for item in examples),
             '见面时间缺英文例句或中文释义')
    return {**block, 'rows': rows}


def _journey(block, photos):
    _require(_fields(block, 'title', 'intro', 'retell'), '苏苏的路线缺少说明')
    steps = _list(block.get('steps'), '苏苏的路线')
    _ids(steps, ('morning', 'every', 'turn', 'inside', 'ride'), '苏苏的路线有缺漏或次序不对')
    prepared = []
    for step, answer in zip(steps, ('in', '', 'at', 'in', 'on')):
        _require(_fields(step, 'label', 'en', 'zh', 'hint', 'why')
                 and step['en'].isascii() and step['en'].count('___') == 1
                 and not _preps(step['en']) and step.get('answer') == answer,
                 f'苏苏的路线第 {len(prepared) + 1} 步题干或答案不对')
        photo = step.get('photo')
        _require(photo is None or (_text(photo) and photo in photos), '苏苏的路线缺少照片')
        before, after = step['en'].split('___')
        sentence = ' '.join((before + answer + after).split())
        prepared.append({**step, 'before': before, 'after': after, 'sentence': sentence,
                         'photo': photos.get(photo)})
    return {**block, 'steps': prepared}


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
    photos = _photos(json.loads(PHOTO_PATH.read_text(encoding='utf-8')))
    observe = data.get('observe')
    _require(_fields(observe, 'title', 'prompt', 'takeaway'), '观察缺标题、提示或结论')
    examples = _sentences(observe.get('examples'), '观察', len(SPOTS))
    _require([example.get('spot') for example in examples] == list(SPOTS)
             and [example['word'] for example in examples] == list(SPOTS.values())
             and all(_fields(example, 'gist', 'target', 'hint', 'instruction')
                     and example['instruction'].isascii() and _preps(example['instruction']) == [example['word']]
                     for example in examples),
             '观察应依次为箱子里、箱盖上、桌面和门口，并有对应的指令')
    place = data.get('place')
    _require(_fields(place, 'title', 'intro'), '地点一节缺标题或说明')
    time = data.get('time')
    _require(_fields(time, 'title', 'intro', 'zoom_title', 'parts_title', 'parts_note', 'shift_title', 'shift_note')
             and _fields(time.get('rhyme'), 'text'), '时间一节缺标题或说明')
    zoom = _zoom(time.get('zoom'))
    columns = time.get('shift_columns')
    _require(isinstance(columns, list) and len(columns) == 2 and all(map(_text, columns)),
             '点明哪一天的对照缺两个列名')
    pairs = data.get('pairs')
    _require(_fields(pairs, 'title', 'intro'), '对照一节缺标题或说明')
    groups = _groups(pairs.get('groups'), photos)
    targets = {'place', 'time', 'observe', 'no-prep', 'lab-train', 'lab-transport', 'lab-calendar', 'lab-map'}
    targets.update('pair-' + item['id'] for group in groups for item in group['items'])
    notes, used = [], set()
    for note in _list(data.get('notes'), '提醒', 2):
        _require(_fields(note, 'id', 'title', 'text'), '提醒缺 ID、标题或正文')
        _claim_id(note['id'], used)
        notes.append({**note, 'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None})
    return {
        'overview': _overview(data.get('overview'), examples, zoom),
        'extensions': prepare_extensions(data.get('extensions')),
        'sources': list(sources.values()), 'photos': photos,
        'journey': _journey(data.get('journey'), photos),
        'observe': {**observe, 'examples': examples},
        'place': {**place, 'cards': _cards(place.get('cards'), '地点')},
        'time': {**time, 'shift_columns': columns, 'no_prep': _no_prep(time.get('no_prep')),
                 'rhyme': {**time['rhyme'], 'link': _link(time['rhyme']['link'], '时间口诀')},
                 'zoom': zoom, 'parts': _parts(time.get('parts')),
                 'shift': _shift(time.get('shift')), 'cards': _cards(time.get('cards'), '时间')},
        'pairs': {**pairs, 'groups': groups},
        'quiz': prepare_quiz(photos, targets),
        'labs': prepare_labs(photos),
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
