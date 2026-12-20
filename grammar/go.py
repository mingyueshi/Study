"""go 出门指南。实景、搭配、拼句与练习均来自本地课程源。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

from .go_builder import prepare_builder
from .go_practice import prepare_practice
from .word_overview import overview_row, prepare_extensions

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-go.json'
PHOTO_PATH = DATA_PATH.with_name('english-go-photos.json')
GO_FORMS = {
    'go': '动词原形', 'goes': '第三人称单数', 'went': '过去式', 'gone': '过去分词', 'going': '现在分词',
}
DEMO_IDS = ('study', 'visit')
ROUTE_IDS = ('adverb', 'purpose', 'place', 'ing', 'for-on', 'by')
GO_PHRASE = re.compile(r'^(go|goes|went|by)\b')
THE_WORD = re.compile(r'\bthe\b')


def _require(condition, message):
    if not condition:
        raise ImproperlyConfigured(f'go 专题数据异常：{message}')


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


def _overview(items):
    rows = _list(items, '词形速查')
    _ids(rows, GO_FORMS, '词形速查需依次列出 go、goes、went、gone、going')
    prepared = []
    for item in rows:
        word = item['id']
        row = overview_row(item, word, pos='v. ' + GO_FORMS[word])
        sentence = row['example']['en']
        forms = [token for token in re.findall(r'\b[a-z]+\b', sentence.lower()) if token in GO_FORMS]
        _require(sentence.isascii() and forms == [word],
                 f'词形速查的例句应只出现一次 {word}')
        prepared.append(row)
    return prepared


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，目标词在句中只出现一次。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _fields(item, 'word', 'zh'), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    _require(GO_PHRASE.match(item['word']), f'{location}高亮的不是 go 的说法')
    _require(sentence.count(item['word']) == 1 and sentence.isascii() and sentence == sentence.strip()
             and '  ' not in sentence, f'{location}的例句或目标词有误')
    return {**item, 'en': sentence, 'parts': item['word'].partition(' the ')}


def _sentences(items, location, minimum):
    return [_sentence(item, f'{location} 第 {index} 句') for index, item in enumerate(_list(items, location, minimum), 1)]


def _photos(manifest):
    _require(isinstance(manifest, dict) and manifest, '缺实景清单')
    photos = {}
    for key, item in manifest.items():
        _require(re.fullmatch(r'[a-z][a-z0-9-]*', key) and _fields(
            item, 'file', 'alt', 'caption', 'author', 'url', 'license', 'license_url'
        ) and all(item[k].startswith('https://') for k in ('url', 'license_url')), f'照片 {key} 缺说明、来源或许可')
        _require(item['file'] == f'{key}.jpg', f'照片 {key} 文件名无效')
        src = 'english_go/photos/' + item['file']
        _require((DATA_PATH.parents[1] / 'static' / src).is_file(), f'照片 {key} 文件不存在')
        photos[key] = {**item, 'src': src, 'id': key}
    return photos


def _illustrated(item, photos, location):
    key = item.get('photo')
    _require(_text(key) and key in photos, f'{location}引用的照片不存在')
    return {**item, 'photo': photos[key]}


def _pair(items, location):
    phrases = _list(items, location, 2)
    _require(len(phrases) == 2 and all(
        _fields(p, 'en', 'zh') and p['en'].isascii() and p['en'] == p['en'].strip() for p in phrases
    ) and phrases[0]['en'] != phrases[1]['en'], f'{location}需要两个不同的英文说法和中文解释')
    return phrases


def _purpose_place(item, location):
    """只对表中的约定搭配检查零冠词与特指的对照。"""
    place = item.get('place')
    _require(_text(place) and place.isascii(), f'{location} 缺少地方')
    for key, expected in (('purpose', f'go to {place}'), ('visit', f'go to the {place}')):
        phrase = item.get(key)
        _require(_fields(phrase, 'en', 'zh') and phrase['en'] == expected,
                 f'{location}的两列应为 go to {place} 和 go to the {place}')


def _link(item, location):
    _require(_fields(item, 'route', 'label'), f'{location}的链接不完整')
    try:
        url = reverse(item['route'])
    except NoReverseMatch as error:
        raise ImproperlyConfigured(f'go 专题数据异常：{location}的路由不存在') from error
    # 深链接只带一种参数：语法章用 chapter，场景词卡用 word；锚点可另加。
    keys = [key for key in ('chapter', 'word') if key in item]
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
    _require(_fields(observe, 'title', 'prompt'), '缺少观察提示')
    examples = _sentences(observe.get('examples'), '观察', 3)
    _require(len(examples) == 3 and all(_fields(ex, 'time', 'scene') for ex in examples), '三句观察缺时间或场景')
    observe = {**observe, 'examples': [_illustrated(ex, photos, '观察') for ex in examples]}
    demo = data.get('demo')
    _require(_fields(demo, 'title', 'prompt', 'pair_title', 'pair_note', 'more_title'), '演示缺标题或说明')
    options = _list(demo.get('options'), '演示', 2)
    _ids(options, DEMO_IDS, '演示需依次是「我去上学」和「我去那所学校」')
    pairs = _list(demo.get('pairs'), '对照表')
    columns = demo.get('pair_columns')
    _require(isinstance(columns, list) and len(columns) == 2 and all(map(_text, columns)), '对照表缺两个列名')
    for option in options:
        _require(_fields(option, 'label', 'rule') and option.get('word') == (
            'go to school' if option['id'] == 'study' else 'go to the school'
        ), '演示里「我去上学」不加 the，特指那所学校时加 the')
    _require(all(options[0].get(k) == options[1].get(k) for k in ('before', 'after')),
             '演示要保留同一主语和句尾')
    for index, pair in enumerate(pairs, 1):
        _purpose_place(pair, f'对照表第 {index} 行')
    more = _list(demo.get('more'), '常用说法', 2)
    _require(all(_fields(item, 'en', 'zh') and not THE_WORD.search(item['en']) for item in more), '常用说法不加 the')
    demo = {**_illustrated(demo, photos, '学校演示'), 'pair_columns': columns,
            'options': [_sentence(option, f'演示「{option["id"]}」') for option in options],
            'pairs': pairs, 'more': more}
    routes = _list(data.get('routes'), '路线图', len(ROUTE_IDS))
    _ids(routes, ROUTE_IDS, '六条路的 ID 或顺序不对')
    prepared = []
    for route in routes:
        _require(_fields(route, 'title', 'pattern', 'rule') and _fields(route.get('wrong'), 'bad', 'good'),
                 f'{route["id"]} 缺规则或常见错误')
        prepared.append({**_illustrated(route, photos, route['id']),
                         'compare': _pair(route.get('compare'), route['id'] + ' 对照'),
                         'examples': _sentences(route.get('examples'), route['id'], 3)})
    reading = data.get('reading')
    _require(_fields(reading, 'title', 'prompt', 'explanation'), '缺少课文观察或解释')
    reading = {**reading, 'quotes': _pair(reading.get('quotes'), '课文对照')}
    notes = data.get('notes')
    notes = _list(notes, '提醒', 2)
    used = set()
    for note in notes:
        _require(_fields(note, 'id', 'title', 'text') and note['id'] not in used, '提醒缺 ID、标题或正文，或 ID 重复')
        used.add(note['id'])
    notes = [{**note, 'compare': _pair(note.get('compare'), note['id'] + ' 提醒'),
              'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None} for note in notes]
    links = [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')]
    return {
        'overview': _overview(data.get('overview')), 'extensions': prepare_extensions(data.get('extensions')),
        'sources': list(sources.values()), 'observe': observe, 'demo': demo, 'photos': photos, 'reading': reading,
        'routes': prepared, 'notes': notes, 'links': links,
        'builder': prepare_builder(photos), 'practice': prepare_practice(photos, prepared),
    }


@lru_cache(maxsize=1)
def load_topic():
    with DATA_PATH.open(encoding='utf-8') as source:
        return prepare_topic(json.load(source))


@require_safe
def index(request):
    # 深链接只认已登记的值，其余回到第一项。
    demo = request.GET.get('demo')
    route = request.GET.get('route')
    return render(request, 'english_go/index.html', {
        **load_topic(),
        'demo_id': demo if demo in DEMO_IDS else DEMO_IDS[0],
        'route_id': route if route in ROUTE_IDS else ROUTE_IDS[0],
        'study_area': 'english',
    })
