"""摄影对照、日历和赶车演示。日期和时刻由同一份设置生成，以免图文错位。"""
import json
import re
from datetime import date
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-prepositions-labs.json'
# 照片、介词与例句的对应关系。每辆车先说人在哪儿，再说出行方式。
SCENES = {
    'map': {'facade': ('at the museum', 'at the museum'), 'museum': ('in the museum', 'in the museum')},
    'transport': {
        'car': ('in the car', 'by car'),
        'bus': ('on the bus', 'by bus'),
        'train': ('on the train', 'by train'),
        'plane': ('on the plane', 'by plane'),
        'bike': ('on the bike', 'by bike'),
        'taxi': ('in the taxi', 'by taxi'),
    },
}
RESULTS = {'early': 'early', 'punctual': 'on time', 'late': 'late', 'caught': 'in time', 'missed': 'missed'}
MONTHS = 'January February March April May June July August September October November December'.split()
WEEKDAYS = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
HOURS = 'one two three four five six seven eight nine ten eleven twelve'.split()


def _require(valid, detail):
    if not valid:
        raise ImproperlyConfigured(f'介词探索：{detail}')


def _fields(row, *names):
    return isinstance(row, dict) and all(isinstance(row.get(key), str) and row[key].strip() for key in names)


def _example(item, phrase):
    _require(_fields(item, 'en', 'zh') and item['en'].isascii()
             and re.search(rf'\b{phrase}\b', item['en']), f'例句应含 {phrase} 并配中文')
    before, _, after = item['en'].partition(phrase)
    return {**item, 'before': before, 'word': phrase, 'after': after, 'prep': phrase.split()[0]}


def _places(group, key, photos):
    expected = SCENES[key]
    items = group.get('items')
    _require(isinstance(items, list) and all(_fields(row, 'photo', 'label', 'tip') for row in items)
             and [row['photo'] for row in items] == list(expected), f'{key} 的场景、照片顺序或讲解有误')
    views = []
    for row in items:
        name = row['photo']
        _require(name in photos, f'缺照片 {name}')
        examples = row.get('examples')
        phrases = expected[name]
        _require(isinstance(examples, list) and len(examples) == len(phrases), f'{name} 的例句数量有误')
        views.append({**row, 'image': photos[name],
                      'examples': [_example(item, phrase) for item, phrase in zip(examples, phrases)]})
    return {**group, 'id': key, 'items': views}


def _ordinal(day):
    ending = 'th' if 11 <= day <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
    return f'{day}{ending}'


def _calendar(group):
    _require(_fields(group, 'date', 'sentence', 'translation'), '日历缺日期或约见例句')
    try:
        start = date.fromisoformat(group['date'])
    except ValueError as exc:
        raise ImproperlyConfigured('介词探索：日历日期不存在') from exc
    _require(start.year >= 1000 and 'at {hour} on {weekday}, {date}' in group['sentence']
             and group['sentence'].isascii()
             and sorted(re.findall(r'{(.*?)}', group['sentence'])) == ['date', 'hour', 'weekday']
             and sorted(re.findall(r'{(.*?)}', group['translation'])) == ['day', 'hour', 'month', 'weekday'],
             '约见例句缺时刻、星期或日期')
    slots = group.get('slots')
    _require(isinstance(slots, list) and len(slots) >= 2 and all(
        isinstance(slot, str) and re.fullmatch(r'(?:[1-9]|1[01]):(?:00|30)', slot)
        for slot in slots) and len(slots) == len(set(slots)), '日历需提供不同的上午时刻（整点或半点）')
    months = [{'label': f'{n} 月', 'en': word} for n, word in enumerate(MONTHS, 1)]
    days = [{'label': f'{n} 日', 'en': _ordinal(n)} for n in range(1, 32)]
    weekdays = [{'label': f'星期{zh}', 'en': en} for zh, en in zip('一二三四五六日', WEEKDAYS)]
    hours = [{'label': slot, 'en': HOURS[int(slot.split(':')[0]) - 1] + (' thirty' if slot.endswith('30') else '')}
             for slot in slots]
    fields = []
    for key, label, prep, options, selected in (
        ('month', '月份', 'in', months, start.month),
        ('day', '日期', 'on', days, start.day),
        ('weekday', '星期', 'on', weekdays, start.isoweekday()),
        ('hour', '时刻', 'at', hours, 1),
    ):
        current = options[selected - 1]
        word = current['en'] if key != 'day' else f"{MONTHS[start.month - 1]} {current['en']}"
        fields.append({'key': key, 'label': label, 'prep': prep, 'options': options,
                       'selected': selected, 'current': current, 'word': word})
    return {**group, 'year': start.year, 'fields': fields}


def _train(group):
    start = group.get('scheduled')
    _require(type(start) is int and 10 <= start < 24 * 60 - 10, '计划发车时间应以分钟表示，左右各留十分钟')
    results = group.get('results')
    _require(isinstance(results, dict) and results.keys() == RESULTS.keys(), '缺发车或乘车结果')
    outcomes = {key: _example(results[key], phrase) for key, phrase in RESULTS.items()}
    return {**group, 'results': outcomes,
            'ticks': [f'{minute // 60}:{minute % 60:02d}' for minute in (start - 10, start, start + 10)]}


def prepare_labs(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        data = json.load(source)
    _require(isinstance(data, dict) and all(_fields(data.get(key), 'title', 'prompt')
             for key in ('map', 'transport', 'calendar', 'train')), '四项探索都要有标题和提示')
    return {'place': [_places(data[key], key, photos) for key in SCENES],
            'calendar': _calendar(data['calendar']), 'train': _train(data['train'])}
