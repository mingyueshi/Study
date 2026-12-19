"""go 出门指南：go、go to、go to the 等用法直接读取内容源，只讲解和点读。"""
import json
import re
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_safe

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-go.json'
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


def _sentence(item, location):
    """例句拆成 before、word、after 便于高亮；拼出的整句供朗读，目标词在句中只出现一次。"""
    _require(isinstance(item, dict) and isinstance(item.get('before'), str) and isinstance(item.get('after'), str)
             and _fields(item, 'word', 'zh'), f'{location}的例句不完整')
    sentence = item['before'] + item['word'] + item['after']
    _require(GO_PHRASE.match(item['word']), f'{location}高亮的不是 go 的说法')
    _require(sentence.count(item['word']) == 1 and sentence.isascii() and sentence == sentence.strip()
             and '  ' not in sentence, f'{location}的例句或目标词有误')
    return {**item, 'en': sentence}


def _sentences(items, location, minimum):
    return [_sentence(item, f'{location} 第 {index} 句') for index, item in enumerate(_list(items, location, minimum), 1)]


def _purpose_place(item, location):
    """同一个地方两种说法：「去办正事」是 go to + 地方，不加 the；「那个地方」是 go to the + 地方。"""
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
    observe = data.get('observe')
    _require(_fields(observe, 'prompt'), '缺少观察提示')
    observe = {**observe, 'examples': _sentences(observe.get('examples'), '观察', 3)}
    demo = data.get('demo')
    _require(_fields(demo, 'title', 'pair_title', 'pair_note', 'more_title'), '演示缺标题或说明')
    options = _list(demo.get('options'), '演示', 2)
    _ids(options, DEMO_IDS, '演示需依次是「我去上学」和「妈妈去学校」')
    pairs = _list(demo.get('pairs'), '对照表')
    columns = demo.get('pair_columns')
    _require(isinstance(columns, list) and len(columns) == 2 and all(map(_text, columns)), '对照表缺两个列名')
    for option in options:
        _require(isinstance(option.get('word'), str) and bool(THE_WORD.search(option['word'])) == (option['id'] == 'visit'),
                 '演示里「我去上学」不加 the，「妈妈去学校」要加 the')
    for index, pair in enumerate(pairs, 1):
        _purpose_place(pair, f'对照表第 {index} 行')
    more = _list(demo.get('more'), '常用说法', 2)
    _require(all(_fields(item, 'en', 'zh') and not THE_WORD.search(item['en']) for item in more), '常用说法不加 the')
    demo = {**demo, 'pair_columns': columns,
            'options': [_sentence(option, f'演示「{option["id"]}」') for option in options],
            'pairs': pairs, 'more': more}
    routes = _list(data.get('routes'), '路线图', len(ROUTE_IDS))
    _ids(routes, ROUTE_IDS, '六条路的 ID 或顺序不对')
    prepared = []
    for route in routes:
        _require(_fields(route, 'title', 'pattern', 'rule') and _fields(route.get('wrong'), 'bad', 'good'),
                 f'{route["id"]} 缺规则或常见错误')
        prepared.append({**route, 'examples': _sentences(route.get('examples'), f'{route["id"]}', 3)})
    notes = data.get('notes')
    notes = _list(notes, '提醒', 2)
    used = set()
    for note in notes:
        _require(_fields(note, 'id', 'title', 'text') and note['id'] not in used, '提醒缺 ID、标题或正文，或 ID 重复')
        used.add(note['id'])
    notes = [{**note, 'link': _link(note['link'], f'提醒「{note["id"]}」') if 'link' in note else None} for note in notes]
    links = [_link(link, '相关学习') for link in _list(data.get('links'), '相关学习')]
    return {
        'sources': list(sources.values()), 'observe': observe, 'demo': demo,
        'routes': prepared, 'notes': notes, 'links': links,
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
