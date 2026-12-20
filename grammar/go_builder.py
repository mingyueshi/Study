"""出行造句。人称和时间决定句框，地点与活动共用同一套动词变化。"""
import json
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DATA_PATH = Path(__file__).resolve().parents[1] / 'content_sources' / 'english-go-builder.json'
SUBJECTS = ('I', 'You', 'He', 'She', 'We', 'They')
TIMES = ('often', 'yesterday', 'tomorrow')
DESTINATIONS = {'classroom': 'to school', 'school': 'to the school', 'home': 'home', 'park': 'to the park'}
ACTIVITIES = {'swim': 'swimming', 'walk': 'for a walk', 'camp': 'camping', 'picnic': 'on a picnic'}
TRANSPORT = {'bus': 'by bus', 'bike': 'by bike', 'foot': 'on foot', 'none': ''}


def _require(valid, detail):
    if not valid:
        raise ImproperlyConfigured(f'go 出行造句：{detail}')


def _text(item, key):
    return isinstance(item, dict) and isinstance(item.get(key), str) and bool(item[key].strip())


def _choices(data, key, expected):
    rows = data.get(key)
    _require(isinstance(rows, list) and all(_text(row, 'id') and _text(row, 'label') for row in rows)
             and [row['id'] for row in rows] == list(expected), f'{key} 的选项、名称或顺序有误')
    return rows


def _frame(person, when):
    subject, time = person['id'], when['id']
    present = 'goes' if subject in ('He', 'She') else 'go'
    return {
        'before': subject + (' often ' if time == 'often' else ' '),
        'verb': {'often': present, 'yesterday': 'went', 'tomorrow': 'will go'}[time],
        'end': '.' if time == 'often' else f' {time}.',
        'start_zh': person['label'] + when['zh'],
        'end_zh': '了。' if time == 'yesterday' else '。',
    }


def _sample(frame, place, via):
    after = ' ' + place['en'] + ' ' + via['en'] + frame['end']
    return {'before': frame['before'], 'word': frame['verb'], 'after': after,
            'en': frame['before'] + frame['verb'] + after,
            'zh': frame['start_zh'] + via['zh'] + place['label'] + frame['end_zh']}


def _prepare(data, photos):
    _require(_text(data, 'prompt') and _text(data, 'activity_note'), '缺拼句提示')
    forms = data.get('forms')
    _require(all(_text(forms, verb) and verb in forms[verb] for verb in ('go', 'goes', 'went', 'will go')),
             '需分别解释 go、goes、went 和 will go')
    people = _choices(data, 'subjects', SUBJECTS)
    times = _choices(data, 'times', TIMES)
    _require(all(_text(when, 'zh') for when in times), '缺中文时间表达')
    locations = DESTINATIONS | ACTIVITIES
    places = _choices(data, 'places', locations)
    for place in places:
        key = place['id']
        _require(place.get('en') == locations[key] and _text(place, 'tip'), f'{key} 的搭配或提示有误')
        _require(key in photos, f'缺照片 {key}')
        place.update(image=photos[key], activity=key in ACTIVITIES)
    via = _choices(data, 'via', TRANSPORT)
    for mode in via:
        key = mode['id']
        _require(mode.get('en') == TRANSPORT[key] and
                 (mode.get('zh') == '' if key == 'none' else _text(mode, 'zh')), f'{key} 的交通表达有误')
        if key != 'none':
            photo = 'walk' if key == 'foot' else key
            _require(photo in photos, f'缺照片 {photo}')
            mode.update(image=photos[photo], photo=photo)

    frames = {person['id']: {when['id']: _frame(person, when) for when in times} for person in people}
    # 保持去处和方式不变，未启用脚本时也可看清四种动词变化。
    samples = [_sample(frames[person][time], places[0], via[0]) for person, time in (
        ('I', 'often'), ('She', 'often'), ('She', 'yesterday'), ('She', 'tomorrow'))]
    return {**data, 'frames': frames, 'samples': samples}


def prepare_builder(photos):
    with DATA_PATH.open(encoding='utf-8') as source:
        return _prepare(json.load(source), photos)
